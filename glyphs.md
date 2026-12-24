# Every character of Parnumation 3

Version 3.00 (2014): 151 characters, read from the font file and checked by drawing each one. A normal character is one
**cell** (1229 units). "Zero-width" characters take no room and are written **before** the cell they mark.
`parnum.py selftest` checks the zero-width list against the font. Where the use is marked *shape only*, the font does not
say what the sign means: compare with the source before using it.

## Notes
| characters | drawn |
|---|---|
| `0`-`7` | rest and notes |
| `! @ # $ % ^ &` | 1-7 with a dot above |
| `q w e r t y u` | 1-7 with a dot below |
| `.` | hold dot, on the line (`·` U+00B7 and `∙` U+2219 are higher up: not the hold dot) |
| `Q W E R T Y U` | the plain digits 1 2 3 4 5 6 7, zero-width (the next cell is drawn on top of them): **not** low notes |

## Marks on one note (zero-width, before the note)
| character | drawn |
|---|---|
| `/` | rising stroke through the note: kres (sharp), `/4` |
| `\` | falling stroke through the note: mol (flat), `\7`; in a spec write `\\7` |
| `a` `A` / `9` | one / two dots above |
| `s` `S` / `8` | one / two dots below |
| `d` `D` | fermata |
| `o` `O` | big dot high above (looks like staccato) |
| `-`, U+00AD | short line high above (looks like tenuto) |
| `n` `N` / `p` `P` | small arc above / below one note (*shape only*) |
| `?` | rising stroke high above (*shape only*) |
| `√` | cross-like sign over the note itself (*shape only*) |

## Over-lines (zero-width; from this cell over the next)
`j` `J` one line, `k` `K` two, `l` `L` three.

## Slurs (zero-width)
| cells | 2 | 3 | 4 | 5 | any length |
|---|---|---|---|---|---|
| above | `F` | `G` | `H` | `I` | `v` first cell, `b` (`B`) every cell between, `m` (`M`) last cell |
| below | `f` | `g` | `h` | `i` | `z` (`Z`) first, `x` (`X`) between, `c` (`C`) last |

Mark every cell, spaces and dots too: `v5b b6b b5b m4`. `V` looks like `v` but is a full cell wide: do not use it.

## Tuplet numbers and hairpins (zero-width, high above)
| character | drawn |
|---|---|
| `À Á Â Ã Ä Å Æ` | small 1 2 3 4 5 6 7 (U+00C0-U+00C6); triplet with its bracket: `v!b Â7b m6` |
| `:` | `<` crescendo over 2 cells; not quite zero-width, it pushes the rest of the line 1/7 cell to the right |
| `;` | `>` decrescendo over 2 cells |

## Bars (one cell each)
| character | drawn |
|---|---|
| `\|` | bar |
| `_` | double bar (two equal lines) |
| `+` | final bar (thin and thick) |
| `{` `[` | start repeat, dots on the right |
| `}` `]` | end repeat, dots on the left |
| `)` `∞` | tall bar, through two rows |
| `(` `×` | tall double bar |
| `÷` | tall end repeat |
| `£` / `¤` | tall double bar with only the upper / lower repeat dot |
| `<` `>` | tall brackets at the left / right of rows sung together |
| `¥` `¦` `¨` | a single square repeat dot, zero-width, at the left edge of the cell: high / low / middle |

In a spec `[ ] ( )` mean over-line and slur, so use `{ }` for repeats, and `\(` `\)` for the tall bars.
`_` directly after a note means low octave: put a space before it, or write `\_`.

## Breath and text signs (one cell each)
`'` `’` `‘` breath marks, high; `,` low comma; `*` `~` `=` `•` `°` `« »` `¬` `– — −` `⁄ ∕` as in any font.
Accents on their own: `` ` `` `´` `ˆ` `ˇ` `ˉ` `˘` `˙` `˚` `˜` `˝` `¸` `˛`.

## Voice names (zero-width letters)
`¼` S, `½` A, `¾` T, `¿` B. Put spaces after one before the first note.

## Logos (do not use)
`†` `‡` `©` `®` `€` `∏` `∑` `∫` `≈` draw logos, not signs. So `©` in this font is **not** a copyright sign:
type credits in another font.

## Not in the font
Letters as text, `"`, `♯`, `♭` and every other character: `preview.py` reports them as `not in the font`.
