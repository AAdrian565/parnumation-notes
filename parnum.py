"""Parnumation 3 notation helper: write and read number notation (not angka) in the Parnumation font.

  python -I parnum.py encode "[3 5] [56] 6 . . |"      -> j3j 5 j56 6 . . |
  python -I parnum.py decode "j3j 5 j56 6 . . |"        -> [3 5] [56] 6 . . |
  python -I parnum.py selftest [folder]                 (encode cases + round-trip of every Parnumation
                                                         line found in .pro files under folder)
  ... encode -   /   decode -                           (reads lines from stdin instead)
On Linux and macOS the command is python3; use single quotes there, because ! and $ are special to the shell.
Import it from Python:  from parnum import encode, decode

Spec syntax (what you write; one character = one cell of the monospaced font, spaces are cells too):
  1-7, 0        notes / rest          .  hold dot      |  bar     ||  double bar     '  breath
  5^  5_        high / low octave   (-> % / t)          5^^ 5__  two octave dots  (-> 95 / 85)
  [ ... ]       one over-line (eighths)       [[ ... ]] two lines (16ths)       [[[ ... ]]] three
  ( ... )       slur over 2 or more cells      \\x       the raw Parnumation character x
  /4  \\\\7       kres (sharp) 4, mol (flat) 7   +  final bar   _  double bar   {  }  repeat bars
Everything else is copied as is, so raw Parnumation (with j k l already in it) also passes through.
"""
import sys, os, re

HIGH = dict(zip('1234567', '!@#$%^&'))
LOW = dict(zip('1234567', 'qwertyu'))
BEAM = {1: 'j', 2: 'k', 3: 'l'}                 # zero-width: line(s) from this cell over the next cell
SLUR = {2: 'F', 3: 'G', 4: 'H', 5: 'I'}         # zero-width slur over 2..5 cells, written before the first note
# every zero-width character of the font (selftest compares this with the font); they belong to the next cell.
# ':' is really 1/7 cell wide. 'V' looks like 'v' but is a full cell wide, so it is not here. See glyphs.md.
PREFIX = (set('jklJKL') | set('FGHIfghi') | set('as89dbmvnopcxz') | set('ASDBMNOPCXZ') | set('-\u00ad?:;/\\')
          | set('QWERTYU') | set('\u00c0\u00c1\u00c2\u00c3\u00c4\u00c5\u00c6') | set('\u00a5\u00a6\u00a8\u00bc\u00bd\u00be\u00bf\u221a'))
NOTE = set('01234567') | set(HIGH.values()) | set(LOW.values())

# ---------------------------------------------------------------- encode
def encode(spec):
    """spec -> Parnumation text."""
    cells = []          # each: dict(ch=str, pre=str, depth=int)
    depth = 0; slurs = []; i = 0; pending = ''
    def add(ch, pre=''):
        nonlocal pending
        cells.append(dict(ch=ch, pre=pending + pre, depth=depth)); pending = ''
    while i < len(spec):
        c = spec[i]
        if c == '\\' and i + 1 < len(spec):
            if spec[i + 1] in PREFIX: pending += spec[i + 1]     # zero-width mark: belongs to the next cell
            else: add(spec[i + 1])
            i += 2; continue
        if c == '[': depth += 1; i += 1; cells.append(dict(open=depth)); continue
        if c == ']':
            if depth == 0: raise ValueError(f'unmatched ] at {i}')
            cells.append(dict(close=depth)); depth -= 1; i += 1; continue
        if c == '(': slurs.append(len(cells)); i += 1; continue
        if c == ')':
            if not slurs: raise ValueError(f'unmatched ) at {i}')
            cells.append(dict(slur_end=slurs.pop())); i += 1; continue
        if c in '1234567' and spec[i + 1:i + 3] in ('^^', '__'):
            add(c, '9' if spec[i + 1] == '^' else '8'); i += 3; continue
        if c in '1234567' and i + 1 < len(spec) and spec[i + 1] in '^_':
            add((HIGH if spec[i + 1] == '^' else LOW)[c]); i += 2; continue
        if c in PREFIX: pending += c; i += 1; continue           # e.g. /4, or raw Parnumation text
        add(c); i += 1
    if pending: add('')
    if depth or slurs: raise ValueError('unclosed [ or (')

    # beams: a group covers cells a..b; the mark goes on a..b-1 (or on a alone when a == b)
    real = []; marks = []          # real cells in order; markers point at positions in real
    stack = []
    for c in cells:
        if 'open' in c: stack.append(len(real))
        elif 'close' in c:
            a = stack.pop(); b = len(real) - 1
            while b > a and real[b]['ch'] == ' ': b -= 1   # '[3 ]' -> group ends on the note
            level = c['close']
            for k in (range(a, b) if b > a else [a]):
                real[k]['lvl'] = max(real[k].get('lvl', 0), level)
        elif 'slur_end' in c:
            marks.append(c)
        else:
            real.append(c)
    # slurs: index in `cells` -> index in `real`
    pos = 0; cell_to_real = {}
    for idx, c in enumerate(cells):
        cell_to_real[idx] = pos
        if 'ch' in c: pos += 1
    for idx, c in enumerate(cells):
        if 'slur_end' in c:
            a = cell_to_real[c['slur_end']]; b = cell_to_real[idx] - 1
            while b > a and real[b]['ch'] == ' ': b -= 1
            span = b - a + 1
            if span < 2: raise ValueError('a slur needs 2 cells or more')
            if span in SLUR: real[a]['pre'] = SLUR[span] + real[a]['pre']
            else:                                          # longer: start v, middle b, end m
                for k in range(a, b + 1): real[k]['pre'] = ('v' if k == a else 'm' if k == b else 'b') + real[k]['pre']
    out = []
    for c in real:
        out.append((BEAM[c['lvl']] if c.get('lvl') else '') + c['pre'] + c['ch'])
    return ''.join(out).rstrip()

# ---------------------------------------------------------------- decode
def split_cells(text):
    """Parnumation text -> list of (prefix marks, cell char)."""
    cells = []; pre = ''
    for ch in text:
        if ch in PREFIX: pre += ch
        else: cells.append((pre, ch)); pre = ''
    if pre: cells.append((pre, ''))
    return cells

def decode(text):
    """Parnumation text -> spec (inverse of encode for anything encode can write)."""
    cells = [(p.translate(str.maketrans('JKL', 'jkl')), ch) for p, ch in split_cells(text)]   # drawn the same
    n = len(cells)
    lvl = [max([lv for lv, ch in BEAM.items() if ch in p] or [0]) for p, _ in cells]
    opens = [[] for _ in range(n + 1)]; closes = [0] * (n + 1)
    for L in (1, 2, 3):
        k = 0
        while k < n:
            if lvl[k] >= L:
                a = k
                while k < n and lvl[k] >= L: k += 1
                b = k                                   # run a..k-1 reaches over cell k
                if b >= n or cells[b][1] in (' ', ''): b -= 1   # 'j3 ' -> just the 3
                if b < a: b = a
                opens[a].append(L); closes[b] += 1
            else: k += 1
    out = []
    for k, (p, ch) in enumerate(cells):
        out.append('[' * len(opens[k]))
        slur = [c for c in p if c in SLUR.values()]
        rest = ''.join(c for c in p if c not in BEAM.values() and c not in SLUR.values())
        if slur:
            out.append('(')
        if '9' in rest and ch in '1234567': out.append(ch + '^^'); rest = rest.replace('9', '')
        elif '8' in rest and ch in '1234567': out.append(ch + '__'); rest = rest.replace('8', '')
        else:
            out.append(''.join('\\' + c for c in rest))
            inv_h = {v: k_ + '^' for k_, v in HIGH.items()}; inv_l = {v: k_ + '_' for k_, v in LOW.items()}
            out.append(inv_h.get(ch) or inv_l.get(ch) or ('\\' + ch if ch in '[]()\\^_' else ch))
        out.append(']' * closes[k])
        # close slurs that end here
        for j in range(k + 1):
            for c in cells[j][0]:
                if c in SLUR.values():
                    span = {v: s for s, v in SLUR.items()}[c]
                    end = j + span - 1
                    if end == k: out.append(')')
    return ''.join(out)

# ---------------------------------------------------------------- selftest
def library_lines(root):
    for d, _, fs in os.walk(root):
        for f in fs:
            if not f.endswith('.pro'): continue
            b = open(os.path.join(d, f), 'rb').read().decode('latin-1')
            for m in re.finditer(r'\\fnil Parnumation3;.*?\\cb2 (.*?)\}', b, re.S):
                yield f, rtf_text(m.group(1))

def rtf_text(body):
    """The characters of an RTF run: escapes decoded, formatting (e.g. theme-ready's \\expnd spacing) dropped,
    the leading offset spaces removed, and J/K (upper-case over-lines, drawn like j/k) written as j/k."""
    body = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), body)
    body = re.sub(r'\\u(-?\d+) ?\??', lambda m: chr(int(m.group(1)) % 65536), body)
    body = re.sub(r'\\([\\{}])', lambda m: '\x00' + m.group(1), body)
    body = re.sub(r'\\[a-zA-Z]+-?\d* ?', '', body).replace('\x00', '')
    return body.lstrip(' ').translate(str.maketrans('JK', 'jk'))

def check_font():
    """PREFIX must be exactly the zero-width characters of the font (the logos left out)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from preview import Font, find_font
    try: f = Font(find_font())
    except SystemExit: print('font not found: character widths not checked'); return 0
    logos = set('\u2020\u2021\u220f\u2211\u222b\u2248')
    zero = {chr(c) for c, g in f.cmap.items() if f.outline(g) and f.advance(g) < 200} - logos
    if zero != PREFIX: print('FAIL zero-width characters:', ascii(sorted(zero ^ PREFIX))); return 1
    return 0

def selftest(root):
    cases = {'[3 5] [56] 6 . . |': 'j3j 5 j56 6 . . |', '[3]  [56] 6 ...': 'j3  j56 6 ...',
             '[6  6 6]': 'j6j j j6j 6', '[3 [56]]': 'j3j k56', '[5[67]]': 'j5k67', '1^ 2_ 3^^': '! w 93',
             '[/4 5] \\\\7 /4^': 'j/4j 5 \\7 /$', '(5 6 7)': 'I5 6 7', '(5 6 5 4)': 'v5b b6b b5b m4',
             '[\\d5 6] +': 'jd5j 6 +', '{ 5 }': '{ 5 }',
             '(3 5)': 'G3 5', "5 . . | 3 ' 2 . . ||": "5 . . | 3 ' 2 . . ||"}
    bad = 0
    for s, want in cases.items():
        got = encode(s)
        if got != want: print(f'FAIL encode {s!r}: {got!r} != {want!r}'); bad += 1
        if encode(decode(got)) != got: print(f'FAIL round trip {got!r}: {decode(got)!r}'); bad += 1
    bad += check_font()
    n = 0; other = {}
    for f, line in library_lines(root):
        n += 1
        back = encode(decode(line))
        if back != line.rstrip():
            # hand-typed with extra marks (e.g. 'j5j j5', 'jj4j') or marks decode() does not know (the triplet):
            # not an error in this code, but worth a preview if a line looks wrong on screen
            other.setdefault(line.rstrip(), []).append(f)
    for line, fs in other.items():
        print(f'typed another way ({", ".join(sorted(set(fs)))}): {line!r} -> encode(decode()) gives {encode(decode(line))!r}')
    print(f'{len(cases)} encode cases, {n} library lines round-tripped, {bad} failures'
          + (f', {len(other)} line(s) typed another way (listed above)' if other else ''))
    return bad

if __name__ == '__main__':
    a = sys.argv[1:]
    LIB = os.path.join(os.path.expanduser('~'), 'Documents', 'ProPresenter', 'Libraries')
    if not a: print(__doc__); sys.exit(1)
    if a[0] in ('encode', 'decode'):
        fn = encode if a[0] == 'encode' else decode
        if a[1:] == ['-']:                       # lines from stdin: no shell quoting to worry about
            for line in sys.stdin.buffer.read().decode('utf-8-sig').splitlines(): print(fn(line))
        else: print(fn(' '.join(a[1:])))
    elif a[0] == 'selftest': sys.exit(1 if selftest(a[1] if len(a) > 1 else LIB) else 0)
    else: print(__doc__); sys.exit(1)
