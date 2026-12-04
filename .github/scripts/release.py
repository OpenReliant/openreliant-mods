"""Releases every mod whose mod.ini gives a version that has no release yet: packs its folder into
<mod>.hog with sltool, with <mod>.hog.sha256 beside it, tags the version as <mod>-v<version>, and
publishes a release with both attached. Each new release is announced on Discord if
DISCORD_MOD_RELEASES_WEBHOOK is set, and each mod's newest release goes in the mod's own post of the
forum behind DISCORD_MOD_FORUM_WEBHOOK if that's set.

    python3 .github/scripts/release.py [--dry-run]

--dry-run packs every mod into dist/ and publishes nothing, to check that they pack. SLTOOL names
the sltool to run; sltool on the PATH by default.
"""

import http.client
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from mods import REPOSITORY, ROOT, SITE_URL, Mod, git, problems, tree, version_tuple

DIST = ROOT / "dist"


def pack(mod) -> pathlib.Path:
    # A file whose contents weren't fetched would go into the archive as its pointer.
    if pointers := mod.lfs_pointers():
        sys.exit(f"{mod.id}: {len(pointers)} of its files are Git LFS pointers, such as {pointers[0].relative_to(ROOT)}; "
                 "fetch them first, as the README says")
    DIST.mkdir(exist_ok=True)
    archive = DIST / mod.archive
    subprocess.run([os.environ.get("SLTOOL", "sltool"), "hog", "pack", str(mod.files), str(archive), "--checksum"], check=True)
    return archive


def pin_at(tag: str, submodule: str) -> str | None:
    """The commit `submodule` was pinned to at `tag`; None if it wasn't there yet."""
    found = git("ls-tree", tag, submodule).split()
    return found[2] if len(found) >= 3 and found[1] == "commit" else None


def changes(mod, earlier: str | None) -> str:
    """What changed in the mod since its release `earlier`, as a list: the commits that touch its
    folder, here, or for an artist's mod, in their repository between the two pins."""
    if mod.artist:
        before = pin_at(earlier, mod.artist.submodule) if earlier else None
        if before is None:
            return ""
        return git("-C", str(mod.artist.root), "log", "--format=- %s", f"{before}..{mod.artist.commit()}", "--", mod.kept_in())
    since = [f"{earlier}..HEAD"] if earlier else []
    return git("log", "--format=- %s", *since, "--", mod.path, f"sources/{mod.id}")


def credits(mod) -> str:
    """The notes' line for the mod's credits and licence, and for an artist's mod, where it's
    kept."""
    if not mod.artist:
        return f"Credits and licence: [license.txt](https://github.com/OpenReliant/openreliant-mods/blob/{mod.tag}/{mod.path}/license.txt)."
    label, address = mod.credits()
    name = urllib.parse.unquote(address.rsplit("/", 1)[-1])
    kept = f"From {mod.author}'s repository: [{mod.kept_in()}]({mod.source_page()})."
    return kept if label == "Source" else f"{kept} Credits and licence: [{name}]({address})."


def notes(mod) -> str:
    """The release's notes: what the mod is, what it needs, how to install it, and its changes
    since its last release."""
    earlier = [tag for tag in git("tag", "--list", f"{mod.id}-v*", "--sort=-creatordate").splitlines() if tag]
    changed = changes(mod, earlier[0] if earlier else None)
    lines = [
        mod.description,
        "",
        f"Needs OpenReliant {mod.needs} or later." if mod.needs else "",
        "",
        "## Installing",
        "",
        f"Put `{mod.archive}` and `{mod.archive}.sha256` in the `mods` folder of your game folder, next to "
        "`resource.hog`, and turn the mod on in OpenReliant's mods screen. OpenReliant checks the "
        "archive against its checksum as it loads it.",
        "",
        credits(mod),
        "",
        "## Changes" if not earlier else f"## Changes since {earlier[0]}",
        "",
        changed or ("- First release." if not earlier else "- No changes to its files."),
    ]
    return "\n".join(line for line in lines if line is not None)


def send(webhook: str, payload: dict, thread: str | None = None) -> tuple[int, dict]:
    """Post `payload` to a Discord webhook, into the forum post `thread` when given: the HTTP status
    and Discord's answer, the message posted when it's 200; 0 when Discord can't be reached or its
    answer can't be read, so that Discord never stops the release job."""
    query = {"wait": "true"} | ({"thread_id": thread} if thread else {})
    request = urllib.request.Request(
        f"{webhook}?{urllib.parse.urlencode(query)}",
        data=json.dumps(payload | {"allowed_mentions": {"parse": []}}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "OpenReliant Mods GitHub Actions"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            with error:
                try:
                    answer = json.load(error)
                except (OSError, ValueError, http.client.HTTPException):
                    answer = {}
                if error.code != 429 or attempt == 3:
                    return error.code, answer
                delay = float(error.headers.get("Retry-After", "1"))
            time.sleep(delay)
        # A connection dropped while the answer is read: OSError (URLError and TimeoutError among
        # them), IncompleteRead (an HTTPException) or a truncated JSON (ValueError).
        except (OSError, ValueError, http.client.HTTPException):
            return 0, {}
    return 0, {}


def links(mod: Mod, tag: str) -> str:
    page = SITE_URL + urllib.parse.quote(mod.page)
    release = f"https://github.com/{REPOSITORY}/releases/tag/{urllib.parse.quote(tag, safe='')}"
    return f"[Mod page]({page}) · [Release notes]({release})"


# The most characters Discord takes in a message.
MESSAGE_LIMIT = 2000


def message(text: str, footer: str) -> str:
    """`text` then `footer` on its own line, `text` cut short with … so that the whole fits in a
    Discord message, whatever the footer's length."""
    room = MESSAGE_LIMIT - len(footer) - 1
    if len(text) > room:
        text = text[:max(room - 1, 0)].rstrip() + "…"
    return f"{text}\n{footer}"


def announce(mod: Mod, webhook: str) -> None:
    """Post the mod's page and release notes once GitHub has the files."""
    status, _ = send(webhook, {"content": message(f"**{mod.name} {mod.version}**", links(mod, mod.tag))})
    if status != 200:
        print(f"::warning::Could not post {mod.tag} to Discord (HTTP {status}).", file=sys.stderr)


# A forum post's ID, kept at the end of the notes of the release it was posted for. GitHub doesn't
# show it, and the site reads only the notes' list of changes.
THREAD = re.compile(r"<!-- discord-thread: (\d+) -->")
UNKNOWN_CHANNEL = 10003
# The forum's tag for each folder of mods/, by its ID. A mod in a folder that has none is tagged
# Other.
TAGS = {
    "environment": "1577810262839398420",
    "gameplay": "1577810300550512700",
    "interface": "1577810441294323772",
    "missions": "1577810463155032095",
    "ships": "1577810482046181457",
    "sound": "1577810500014710967",
    "translations": "1577810526132641962",
    "weapons": "1577810546764546048",
}
OTHER_TAG = "1577810561905725610"


def tag_of(mod: Mod) -> str:
    """The forum's tag for the mod's folder of mods/."""
    folder = mod.category.split("/")[0]
    if folder not in TAGS:
        print(f"::warning::{mod.id} is in mods/{folder}, which has no forum tag, so it's tagged Other.", file=sys.stderr)
    return TAGS.get(folder, OTHER_TAG)


def published() -> list[dict]:
    """The published releases, each with its tag, title and notes. Those just made may be missing:
    GitHub can take a few seconds to list them."""
    return [json.loads(line) for line in subprocess.run(
        ["gh", "api", f"repos/{REPOSITORY}/releases", "--paginate",
         "--jq", '.[] | select(.draft | not) | {tag: .tag_name, title: .name, notes: (.body // "")}'],
        capture_output=True, text=True, check=True,
    ).stdout.splitlines() if line]


def listed_changes(notes: str) -> list[str]:
    """The lines of the list under the notes' `## Changes` heading."""
    under = False
    listed = []
    for line in notes.splitlines():
        if line.startswith("## "):
            under = line.startswith("## Changes")
        elif under and line.startswith("- "):
            listed.append(line)
    return listed


def to_forum(mod: Mod, releases: list[dict], webhook: str) -> None:
    """Make sure the mod's newest published release is in its forum post: the post a release of the
    mod recorded, or a new one named after the mod and tagged with its folder of mods/ when none
    did or it's gone. So a mod's first
    release opens its post, its later ones go in it, and a release that couldn't be posted is
    posted on the next run."""
    prefix = f"{mod.id}-v"
    own = sorted((release for release in releases if re.match(rf"{re.escape(prefix)}\d", release["tag"])),
                 key=lambda release: version_tuple(release["tag"][len(prefix):]), reverse=True)
    if not own or THREAD.search(own[0]["notes"]):
        return
    newest = own[0]
    thread = next((found.group(1) for release in own if (found := THREAD.search(release["notes"]))), None)
    if thread:
        changed = "\n".join(listed_changes(newest["notes"]))
        status, answer = send(webhook, {"content": message(f"**{newest['title']}**\n{changed}", links(mod, newest['tag']))}, thread)
        if status != 200 and answer.get("code") != UNKNOWN_CHANNEL:
            print(f"::warning::Could not post {newest['tag']} to its forum post (HTTP {status}).", file=sys.stderr)
            return
    if not thread or status != 200:
        content = message(f"**{newest['title']}**\n{mod.description}", links(mod, newest['tag']))
        status, answer = send(webhook, {"thread_name": mod.name[:100], "applied_tags": [tag_of(mod)], "content": content})
        if status != 200:
            print(f"::warning::Could not open a forum post for {newest['tag']} (HTTP {status}).", file=sys.stderr)
            return
        thread = answer["channel_id"]
    notes = DIST / f"{mod.id}-forum.md"
    DIST.mkdir(exist_ok=True)
    notes.write_text(f"{newest['notes'].rstrip()}\n\n<!-- discord-thread: {thread} -->\n", encoding="utf-8")
    if subprocess.run(["gh", "release", "edit", newest["tag"], "--notes-file", str(notes)]).returncode:
        print(f"::warning::{newest['tag']} is in forum post {thread}, but its notes couldn't record it.", file=sys.stderr)
        return
    print(f"{mod.id}: {newest['tag']} is in forum post {thread}")


def main() -> int:
    dry_run = "--dry-run" in sys.argv[1:]
    webhook = os.environ.get("DISCORD_MOD_RELEASES_WEBHOOK")
    forum = os.environ.get("DISCORD_MOD_FORUM_WEBHOOK")
    root = tree()
    # A layout that's wrong releases nothing.
    if found := problems(root):
        for problem in found:
            print(problem, file=sys.stderr)
        return 1
    failed = False
    made = []
    for mod in root.all_mods():
        if not mod.version:
            print(f"{mod.id}: mod.ini gives no Version, so it isn't released", file=sys.stderr)
            failed = True
            continue
        if dry_run:
            pack(mod)
            continue
        if mod.released():
            print(f"{mod.id}: {mod.tag} is released already")
            continue
        archive = pack(mod)
        (DIST / f"{mod.id}-notes.md").write_text(notes(mod), encoding="utf-8")
        subprocess.run(
            [
                "gh", "release", "create", mod.tag, str(archive), f"{archive}.sha256",
                "--title", f"{mod.name} {mod.version}",
                "--notes-file", str(DIST / f"{mod.id}-notes.md"),
                "--target", os.environ.get("GITHUB_SHA") or git("rev-parse", "HEAD"),
                "--latest=false",
            ],
            check=True,
        )
        print(f"{mod.id}: released {mod.tag}")
        made.append({"tag": mod.tag, "title": f"{mod.name} {mod.version}",
                     "notes": (DIST / f"{mod.id}-notes.md").read_text(encoding="utf-8")})
        if webhook:
            announce(mod, webhook)
    if forum and not dry_run:
        made_tags = {release["tag"] for release in made}
        try:
            releases = made + [release for release in published() if release["tag"] not in made_tags]
        except subprocess.CalledProcessError:
            # The releases are out: the site is still rebuilt, and the forum caught up next run.
            print("::warning::Could not list the releases, so nothing is posted to the forum.", file=sys.stderr)
            releases = []
        for mod in root.all_mods():
            to_forum(mod, releases, forum)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
