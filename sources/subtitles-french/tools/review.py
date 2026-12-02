"""review_fr.py <scratch> <repo>: writes sources/subtitles-french/REVIEW.md"""
import json, sys

S, R = sys.argv[1:3]
sub = {}
for l in open(f'{R}/mods/translations/subtitles-french/subtitles.txt', encoding='utf-8').read().split('\n'):
    if ' = ' in l and not l.startswith('#'):
        k, t = l.split(' = ', 1)
        sub[k] = t.strip('"').replace(' | ', ' ')
english = {l.split(' = ', 1)[0]: l.split(' = ', 1)[1] for l in
           open(f'{R}/mods/translations/subtitles-english/subtitles.txt', encoding='utf-8').read().split('\n') if ' = ' in l}
whisper = {k.lower(): v for k, v in json.load(open(f'{S}/fr_whisper.json', encoding='utf-8')).items()}
empty = set(open(f'{S}/fr2/empty.txt').read().split())
changed = json.load(open(f'{S}/fr2/changed.json', encoding='utf-8'))
cell = lambda t: t.replace('|', '/').strip()

with open(f'{R}/sources/subtitles-french/REVIEW.md', 'w', encoding='utf-8', newline='\n') as f:
    f.write("# Sous-titres (français): lines to check by ear\n\n"
            "Most subtitles are the French dub as Whisper heard it, with its spelling, names and punctuation "
            "corrected. The lines below are the ones to listen to: extract them from the French release's "
            "`MS_SPEECH\\MSSPEECH.HOG` with `sltool speech extract` and play them.\n\n")
    absent = [k for k in sub if k.lower() not in whisper and sub[k]]
    f.write(f"## Not in the French release ({len(absent)})\n\n"
            "The French release has no recording of these lines, so their text is translated from the English "
            "subtitle.\n\n| Line | English | French |\n|---|---|---|\n")
    for k in absent: f.write(f"| `{k}` | {cell(english[k])} | {cell(sub[k])} |\n")
    silent = [k for k in sub if k in empty]
    f.write(f"\n## Silent in the French release ({len(silent)})\n\n"
            "The French release has these lines as empty recordings, so the English game plays the English voice "
            "and the French text is written from it.\n\n| Line | English | French |\n|---|---|---|\n")
    for k in silent: f.write(f"| `{k}` | {cell(english[k])} | {cell(sub[k])} |\n")
    f.write(f"\n## Much changed from what Whisper heard ({len(changed)})\n\n"
            "Whisper's reading of these lines was far from a sensible sentence, and the subtitle is a correction "
            "made from the sound of the words, the English line and the game's names. Some are guesses.\n\n"
            "| Line | Whisper | Subtitle | English |\n|---|---|---|---|\n")
    for k, w, t in changed: f.write(f"| `{k}` | {cell(w)} | {cell(sub.get(k, t))} | {cell(english.get(k, ''))} |\n")
print(len(absent), len(silent), len(changed))
