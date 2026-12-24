---
name: parnumation-notes
description: Write, read and preview number notation (not angka / solmisasi) in the Parnumation 3 font - turn "3 5 6 with an over-line" into Parnumation text (j3j 5, j56, k, l), decode existing Parnumation lines back to readable form, render a PNG preview, and make a song sheet image with the lyrics lined up under the notes (black on white). Use when asked to make, generate, convert, type, fix or check Parnumation notes, over-lines (garis), octave dots or slurs, or for a picture of notes with their words. For putting the notes into ProPresenter slides, use the propresenter-slides skill, which uses this one.
---

# Parnumation notes

Parnumation 3 is a monospaced font for Indonesian number notation. Every character is one
**cell**; marks such as the over-line are **zero-width** and are written *before* the cell they
start on. This folder has `parnum.py` (encode / decode / selftest, also importable),
`preview.py` (PNG preview of notes) and `sheet.py` (song sheet image: notes with lyrics). They run on Windows, Linux, macOS and cloud sandboxes with plain
Python 3.8+, no packages. `preview.ps1` is an older Windows-only preview. Run the commands from
this folder.

On Linux/macOS write `python3` instead of `python`, and put notes in **single quotes** (`!` and `$`
are special to the shell). If a line contains the breath mark `'`, use stdin (`encode -`, `decode -`,
`preview.py --in -`) with a quoted heredoc.

## The font (needed only for pictures)

Encoding and decoding work without the font. `preview.py` and `sheet.py` need `Parnumation 3.ttf`, which is **not
included** (copyright pargodungan, all rights reserved). It looks in `--font`, `PARNUMATION_FONT`,
this folder, the current folder, then the system's font folders (Linux: `~/.local/share/fonts`,
`/usr/share/fonts`). In a cloud session the font is usually missing: ask the user to upload their own
copy and pass it with `--font`. If they cannot, give the encoded text and say that it was not previewed.
Never swap in another font, and do not publish the font file with the skill.

## The one rule that matters: over-lines

`j` draws a line from its cell over the **next** cell. So:

| want | write | spec for `encode` |
|---|---|---|
| line over one note `3` | `j3` (keep the next cell a space) | `[3]` |
| line over `5 6` side by side | `j56` | `[56]` |
| line over `3 _ 5` (space between) | `j3j 5` | `[3 5]` |
| line over `6 _ _ 6 _ 6` | `j6j j j6j 6` | `[6  6 6]` |
| double line (16ths) | `k` instead of `j` | `[[3 5]]` -> `k3k 5` |
| eighth + two 16ths | `j3j k56` | `[3 [56]]` |
| triple line | `l` | `[[[56]]]` -> `l56` |

Mark every cell of the group except the last; a one-note group gets just one mark.

## Character table

The usual ones. **[glyphs.md](glyphs.md) lists every character of the font**: read it for anything not here
(tuplets, hairpins, tall bars, S A T B), and before saying the font cannot do something.

- `1`-`7`, `0` notes/rest; `.` hold dot; `'` breath.
- Bars: `|` bar, `_` double bar, `+` final bar (thin and thick), `{` `}` repeat start and end. Match the source: a thick
  last line is `+`, not `||` (older lines use `||`). Put a space before `_`, because `5_` is a low 5.
- Kres (sharp) `/4`, mol (flat) `\7`, written before the note; in a spec the mol is `\\7`. With a dot: `/4^`.
- High octave: `! @ # $ % ^ &` = dotted 1-7. Low octave: `q w e r t y u` = 1-7 with dot below.
- Upper case `J` `K` `L` draw the same over-lines as `j` `k` `l` (older lines use them). Other capitals can differ:
  `Q`-`U` are not low notes and `V` is not `v`.
- `Â` (RTF `\u194 ?` or `\'c2`) is a zero-width triplet `3` over the next cells; with `v`/`b`/`m` half slurs
  it makes the triplet bracket, e.g. `v!b Â7b m6` = 1^ 7 6 as a triplet.
- Zero-width, written before a note: `9` two dots above, `8` two dots below, `a` dot above,
  `s` dot below, `d` fermata, `F G H I` slur over 2/3/4/5 cells, `f g h i` the same slur below,
  `v` `b` `m` start, middle and end of a longer slur above, `z` `x` `c` the same below.

- Slurs printed **below** the notes, as in most Indonesian song sheets, are the lower-case ones; in a spec write them
  raw: `\f[43]` (2 cells), `\g[2 6]` (3), `\h[6  7]` (4), `\i2^ [. 1^]` (5). Count every cell from the first to the
  last note, spaces and dots too. Longer than 5 cells: `\z5\x \x6\x \x5\x \c4`, one mark on every cell.
  `( )` draws the slur above, any length. Fermata: `\d1`.

## Run (agent path)

```powershell
python -I parnum.py encode "[3 5] [56] 6 . . | 1^ 2_ (3 5)"
```
-> `j3j 5 j56 6 . . | ! w G3 5`. Spec: `[ ]` over-line (nest for k/l), `5^`/`5_` octave,
`5^^`/`5__` two dots, `( )` slur, `\x` a raw Parnumation character. Anything
else passes through, so raw Parnumation text is accepted too.

```powershell
python -I parnum.py decode "j3j j 5 j56 j6j j 6"
```
-> `[3  5] [56] [6  6]` (to read or edit an existing line).

```
python -I preview.py --out notes.png 'j3j 5 j56 6 . . |'
```
For many lines put one per line in a UTF-8 file and use `--in lines.txt`. Then Read the
PNG and look at it. Add `--light` for black on white. ALWAYS preview before telling the user a line is right.

### Song sheet: notes with the words under them

When the user wants to read or print the song (not type it), make a picture, black on white:

```
python -I sheet.py song.txt --out song.png
```
`song.txt` (UTF-8):
```
# SONG TITLE
Do = C; 4/4
n: 1 1 5 5 | 6 1^ [(6 5)] . | [4 4] 3 2 . | \d1 . . . +
l: Here is one word for ev- ery note, un- til the end.
**Verse:** *solo*
n: [5] [6 7] {5 . . .} 4 3 |
l: 1. Ma- ny words {can be sung on the same long} *note* here,
l: 2. Hold _ on {when a word has two} *notes* here,
```
- `n:` is a row of notes in the same spec as `encode`; each `l:` under it is one verse. Other lines are plain text.
- One syllable per note. Bars, dots, rests, breaths and the later notes of a slur take none; `_` skips a note.
  A wrong count stops with the line number: recount against the source instead of padding with `_`.
- Reciting note (one note for many words): `{5 . . .}` in the notes, `{the words}` in the lyrics.
- `( )` slurs are drawn below the notes here, any length; do not use the raw slur or `j k l` marks.
- Kres `/4`, mol `\\7`, final bar `+`, repeat bars `\{` `\}` (plain braces group cells here).
- It does not wrap: start a new `n:` for each printed line. `--scale 3` makes it sharper.
- Copy only what the source shows; if a scan is cut off, say which part is missing.
- It draws with Edge, Chrome or Chromium (`--browser` to choose one). Then Read the PNG and compare it with the source.

From other Python code: `sys.path.insert(0, <this folder>); from parnum import encode, decode`.

### Check

```powershell
python -I parnum.py selftest
```
Runs the encode cases and round-trips every Parnumation line found in .pro files under
`Documents\ProPresenter\Libraries`, if there is one (theme-ready spacing and RTF escapes are stripped first).
It also compares the zero-width characters with the font, if installed. `failures` must be 0. Lines listed as `typed another way` were typed by hand with extra marks
(e.g. `J5J J5`, `JJ4J`), which `decode` cannot rebuild exactly: not a bug;
preview one if it looks wrong on screen. Pass another folder as an argument to test elsewhere.
Run it after any change to `parnum.py`.

## Gotchas

- A lone over-lined note `j3` draws into the next cell: keep that cell a space or the line
  touches the next note.
- `[3 ]` and `[3]` encode the same; trailing spaces inside a group are ignored.
- PIL (Pillow) crashes with an access violation rendering this font: use `preview.py`.
- On Windows the font file is usually per-user: `%LOCALAPPDATA%\Microsoft\Windows\Fonts\Parnumation 3.ttf`.
  Its PostScript name is `Parnumation3`, family `Parnumation 3`.

## Troubleshooting

- `Parnumation 3.ttf not found`: see "The font" above.
- `not in the font, left out`: the line has a character Parnumation lacks; fix the line.
- `A positional parameter cannot be found` from preview.ps1: pass one line with `-Text`,
  several with `-In file`; `powershell -File` cannot take a string array.
- `a slur needs 2 cells or more`: `( )` is around a single note; for a small arc over one note use `\n5`.
