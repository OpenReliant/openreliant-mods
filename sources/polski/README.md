# Polski: spolszczenie StarLancera dla OpenReliant

Fanowskie tłumaczenie gry StarLancer, przygotowane z pomocą AI. Autor: Paxiu1984.

[English below](#english)

## Co jest po polsku

- menu i wyświetlacz w kokpicie,
- ITAC,
- napisy do rozmów radiowych.

Głosy pozostają angielskie. Odprawy i filmy nie mają napisów. Tłumaczenie nie zostało jeszcze
sprawdzone w całości w grze.

## Instalacja

Potrzebny jest OpenReliant w wersji 1.1.0-rc.5 lub nowszej i własna kopia StarLancera.

1. Skopiuj folder `mods/translations/polski` do folderu `mods` w katalogu gry.
2. Włącz mod „Polski” w grze: **GAME OPTIONS → MODS**.

Polskie litery wymagają czcionek konturowych (domyślnych). Z opcją `--bitmap-fonts` lub
`--original` nie będą się wyświetlać.

## Jak powstał

Mod to trzy pliki tekstowe z sekcji `[Text]`, przygotowane na podstawie eksportu
`sltool text export`.

- `strings.txt`, `itac.txt`: tłumaczenie z pomocą AI, według słownika, po korekcie. Linie
  identyczne z angielskimi pominięto, więc gra pokazuje własne.
- `subtitles.txt`: tłumaczenie maszynowej transkrypcji mowy (Whisper large-v3, dwa inne modele
  pomocniczo), w kolejności moda Subtitles (English) i porównane z jego poprawkami. Nikt nie
  sprawdził całości ze słuchu.

Aby poprawić tekst, zmień odpowiednią linię.

## Miniaturka

`mod.png` powstaje z rysunku [`mod.svg`](mod.svg), takiego samego jak w modzie Subtitles (English),
z nazwą języka:

```bash
rsvg-convert -w 320 -h 240 mod.svg -o ../../mods/translations/polski/mod.png
```

## English

Polski is a fan translation of StarLancer into Polish for OpenReliant, AI-assisted. Author:
Paxiu1984. It is built as `docs/guide/translating.md` describes.

### What is in Polish

- the menus and the flight display,
- the ITAC,
- subtitles for the radio's lines.

The voices stay in English. Briefings and movies have no subtitles. OpenReliant's own settings and
buttons stay in English, because a text mod doesn't change them. The translation hasn't been checked
all through in the game yet.

### Installing

You need OpenReliant 1.1.0-rc.5 or later and your own copy of StarLancer.

1. Copy the folder `mods/translations/polski` into the `mods` folder of the game's folder.
2. Turn on the mod “Polski” in the game: **GAME OPTIONS → MODS**.

The Polish letters need the outline fonts (the default). They don't show with `--bitmap-fonts` or
`--original`.

### How it was made

The mod is the three text files of its `[Text]` section, made from the export of
`sltool text export`.

- `strings.txt`, `itac.txt`: translated with AI help to a glossary, then proofread. Lines identical
  to the English are left out, so the game shows its own.
- `subtitles.txt`: translated from a machine transcription of the speech (Whisper large-v3, with two
  other models to help), in the order of the Subtitles (English) mod and compared with its
  corrections. Nobody has checked all of it by ear.

To correct a text, change its line. `mod.png` is made from [`mod.svg`](mod.svg), the drawing of
Subtitles (English) with this language's name:

```bash
rsvg-convert -w 320 -h 240 mod.svg -o ../../mods/translations/polski/mod.png
```
