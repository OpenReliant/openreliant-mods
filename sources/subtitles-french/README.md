# Sous-titres (français): sources

`subtitles.txt` is the mod's whole content: a speech line's name, `=`, and what is said in it, in
French, in the text file format of OpenReliant's `[Text]` section. `|` splits a long line into
pieces that show one after the other. It needs an OpenReliant that shows radio subtitles.

## Where the text comes from

StarLancer came out in French with a full French dub. The subtitles are that dub's words, so a
player with the French release reads what they hear, and a player with the English release reads
the official French version of each line.

1. **The recordings.** `sltool speech extract` takes the 4278 lines out of the French release's
   `MS_SPEECH\MSSPEECH.HOG`. Their names are the English release's, so each one goes with the line
   of the same name in [Subtitles (English)](../subtitles-english/README.md).
2. **The transcript.** Whisper (large-v3-turbo) transcribed every line in French
   ([`tools/transcribe.py`](tools/transcribe.py)).
3. **Corrections.** Each line was corrected, with AI help, against its English subtitle and the
   French release's own text: spelling, punctuation and French spacing, the game's names as the
   French release writes them (Vipère, Dragon Rouge, la Garde Noire, Boridin, Morzov...), and words
   Whisper misheard where the sense and the sound settle them. The wording stays the dub's, even
   where it differs from the English.
4. **The gaps.** The French release has no recording of 75 lines, and has 80 others as empty
   recordings (all of Claymore's, among them). Their text is translated from the English subtitle,
   and a comment above each one in `subtitles.txt`, "Traduit de l'anglais", says which gap it fills.
5. **The file.** [`tools/build.py`](tools/build.py) puts the lines in the English mod's order and
   splits a line longer than 110 characters, as the English mod does.

[`REVIEW.md`](REVIEW.md) lists the lines to check by ear: the gaps, and the 255 lines that the
correction changed most from what Whisper heard. To correct a subtitle, change its line in
`subtitles.txt`.

## The thumbnail

`mod.svg` is the drawing of Subtitles (English) and Polski with its own name. `mod.png` is made
from it:

```bash
rsvg-convert -w 320 -h 240 mod.svg -o ../../mods/translations/subtitles-french/mod.png
```
