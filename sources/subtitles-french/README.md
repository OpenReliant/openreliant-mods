# Sous-titres (français): sources

`subtitles.txt` is the mod's whole content: a speech line's name, `=`, and what is said in it, in
French, in the text file format of OpenReliant's `[Text]` section. `|` splits a long line into
pieces that show one after the other. It needs an OpenReliant that shows radio subtitles.

## Where the text comes from

The French is translated, with AI help, from
[Subtitles (English)](../subtitles-english/README.md) as of its version 1.0.2: the same line
names, in the same order, with the same `|` splits. The English is a machine transcription that
nobody has checked by ear, so where it was plainly misheard the translation follows the sense of
the line, and where it was nonsense the translation is a guess that fits the scene.

The translation keeps:

- the call signs, people, ships, fighters, squadrons and places as the game names them (Viper,
  Reliant, Kurgen, Ronin...), with "le 45e" for the 45th and "escadrille" for a wing;
- the radio's words in French: reçu, affirmatif, négatif, Éjection !;
- "tu" between pilots, and "vous" to a whole squadron and to a superior;
- French spacing before `!`, `?`, `:` and `;`, and only letters of the Western European alphabet,
  which is what the game can show.

When Subtitles (English) corrects a line, the French line with the same name may need the same
correction. To correct a subtitle, change its line in `subtitles.txt`.

## The thumbnail

`mod.svg` is the drawing of Subtitles (English) and Polski with its own name. `mod.png` is made
from it:

```bash
rsvg-convert -w 320 -h 240 mod.svg -o ../../mods/translations/subtitles-french/mod.png
```
