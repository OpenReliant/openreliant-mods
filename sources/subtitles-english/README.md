# Subtitles (English): sources

`subtitles.txt` is the mod's whole content: a speech line's name, `=`, and what is said in it,
in the text file format of OpenReliant's `[Text]` section. `|` splits a long line into pieces
that show one after the other. It needs an OpenReliant that shows radio subtitles.

## Where the text comes from

1. **The transcript.** Paweł (Paxiu1984) extracted the game's speech recordings and had them
   transcribed by machine: several runs of Whisper large-v3, with two other models as a second
   and third opinion. He did not check it by ear.
2. **The names.** Each of its 4298 lines is matched to the name of a speech line that
   `sltool text export` lists from the game. 51 lines of the game have no text: Enriquez's last
   words after the loadout, the cockpit computer, and two others.
3. **A second reading.** Every line was transcribed again with whisper.cpp (large-v3-turbo),
   this time with the game's names as a hint: its ships, pilots and squadrons. 3352 lines read
   the same in both, and 195 differ in style only.
4. **Corrections.** A line was changed only where something settles the difference: the
   game's own text (the fighter is the Kurgen, the carrier the Krasnaya), the same stock sentence
   as most other pilots say it, or the second reading together with the sense of the line.
   [`REVIEW.md`](REVIEW.md) lists every change with the text before it, and the lines that still
   read wrong.

Nobody has listened to the lines against the text, so some subtitles are wrong. To correct one,
change its line in `subtitles.txt`.

## The tools

[`tools/`](tools) holds the scripts that made the file, for whoever redoes it:

- `parse.py` reads the radio lines out of the transcript.
- `compare.py` compares the transcript with the second reading.
- `family.py` finds the stock lines where one pilot's text differs from most pilots'.
- `build.py` applies the corrections, splits long lines, and writes `subtitles.txt` and
  `REVIEW.md`.

## The thumbnail

`mod.svg` is an original drawing: the language's name, a voice as a wave of bars, and a subtitle
beneath it. Polski's thumbnail is the same drawing with its own name.
`mod.png` is made from it:

```bash
rsvg-convert -w 320 -h 240 mod.svg -o ../../mods/translations/subtitles-english/mod.png
```
