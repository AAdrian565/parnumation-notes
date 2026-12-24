"""Song sheet image: Parnumation notes with the lyrics lined up under them, black on white.

  python -I sheet.py song.txt --out song.png        (- = read the song from stdin; --out song.html writes the page)
Options: --font "/path/to/Parnumation 3.ttf"   --browser "/path/to/chrome"   --scale 2 (sharpness)
Needs the Parnumation 3 font (found the same way as preview.py) and Edge, Chrome or Chromium to draw the picture.

Song file, UTF-8, one item per line:
  # SONG TITLE                  title
  Do = C; 4/4                   any other line is plain text; **bold** and *italic* work
  n: [1] [3 4] {5 . . .} 6 5 '  a row of notes, in the spec of parnum.py: [ ] over-line, 5^ 5_ octave, \\d1 fermata,
                                /4 kres, \\\\7 mol, + final bar, \\{ \\} repeat bars
  l: 1. Ma- ny words {can be sung on the same long} *note* here,     the words under it; one l: line per verse
In notes:  ( ) slur, drawn below the notes, any length.  { } keeps several cells in one column (reciting note).
In words:  one syllable per note, split at spaces.  { } keeps words together.  _ no syllable on this note.
           *note* bold.  A first word like 1. is the verse number.
Bars, dots, rests, breaths and the later notes of a slur take no syllable, so do not write anything for them.
"""
import argparse, html, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parnum import HIGH, LOW, NOTE, PREFIX
from preview import find_font

SPANS = set('jklJKLFGHIfghivbmBMzxcZXC')         # over-lines and slurs: drawn here from [ ] and ( ) instead
MARKS = PREFIX - SPANS                           # zero-width marks that work on a single cell

def parse_notes(spec):
    """Notes spec -> (columns, beams [(first, last, level)], slurs [(first, last)]).
    A column is dict(t=Parnumation text, word=takes a syllable)."""
    cols = []; beams = []; slurs = []; stack = []; opened = []; group = None; pre = ''; i = 0
    def add(ch):
        nonlocal pre
        if group is not None: group.append(pre + ch)
        else: cols.append(dict(t=pre + ch, word=ch in NOTE and ch != '0'))
        pre = ''
    while i < len(spec):
        c = spec[i]; two = spec[i + 1:i + 3]
        if c == '{':
            if group is not None: raise ValueError('{ inside { }')
            group = []
        elif c == '}':
            if group is None: raise ValueError('unmatched }')
            t = ''.join(group).strip(); group = None
            if t: cols.append(dict(t=t, word=any(x in NOTE and x != '0' for x in t)))
        elif c in '[]()' and group is not None: raise ValueError(f'{c} inside {{ }}: put it around the braces')
        elif c == '[': stack.append(len(cols))
        elif c == '(': opened.append(len(cols))
        elif c in '])':
            todo = stack if c == ']' else opened
            if not todo: raise ValueError(f'unmatched {c}')
            a, b = todo.pop(), len(cols) - 1
            if b < a: raise ValueError(f'nothing before {c}')
            if c == ']': beams.append((a, b, len(stack) + 1))
            else:
                slurs.append((a, b))
                for k in range(a + 1, b + 1): cols[k]['word'] = False
        elif c == '\\' and i + 1 < len(spec):
            i += 1
            if spec[i] in MARKS: pre += spec[i]
            elif spec[i] in SPANS: raise ValueError(f'\\{spec[i]}: use [ ] for over-lines and ( ) for slurs in a song sheet')
            else: add(spec[i])
        elif c == ' ':
            if group is not None: group.append(' ')
        elif c in '1234567' and two in ('^^', '__'): pre += '9' if two == '^^' else '8'; add(c); i += 2
        elif c in '1234567' and two[:1] in ('^', '_'): add((HIGH if two[0] == '^' else LOW)[c]); i += 1
        elif spec[i:i + 2] == '||': add('||'); i += 1
        elif c == '/': pre += c
        elif c in NOTE or c in "|.'+": add(c)
        else: raise ValueError(f'{c!r} is not a note')
        i += 1
    if stack or opened or group is not None: raise ValueError('unclosed [ ( or {')
    return cols, beams, slurs

def parse_words(text):
    """Words line -> (verse number or '', syllables)."""
    if text.count('{') != text.count('}'): raise ValueError('unmatched { or }')
    w = re.findall(r'(?:\{[^{}]*\}|[^\s{}])+', text)
    num = w.pop(0) if w and re.fullmatch(r'\d+\.', w[0]) else ''
    return num, ['' if x == '_' else re.sub('[{}]', '', x) for x in w]

def rich(t):
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', html.escape(t, quote=False))
    return re.sub(r'\*(.+?)\*', r'<i>\1</i>', t)

def table(notes, verses):
    cols, beams, slurs = parse_notes(notes); need = sum(c['word'] for c in cols); rows = []
    for text in verses:
        num, words = parse_words(text)
        if len(words) != need:
            raise ValueError(f'{need} notes take a syllable but there are {len(words)} in "l: {text}" '
                             '(use _ for a note without one, { } to keep words together)')
        it = iter(words); rows.append((num, [next(it) if c['word'] else '' for c in cols]))
    numbered = any(n for n, _ in rows); lead = '<td></td>' if numbered else ''
    data = lambda v: ';'.join(','.join(map(str, x)) for x in v)
    out = [f'<table data-beams="{data(beams)}" data-slurs="{data(slurs)}"><tr>{lead}'
           + ''.join(f'<td class=n><span>{html.escape(c["t"])}</span></td>' for c in cols) + '</tr>']
    for num, ws in rows:
        cells = ''.join('<td>' + re.sub(r'\*(.+?)\*', r'<b>\1</b>', html.escape(w, quote=False)) + '</td>' for w in ws)
        out.append('<tr>' + (f'<td>{num}</td>' if numbered else '') + cells + '</tr>')
    return ''.join(out) + '</table>'

PAGE = '''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:P;src:url("%s")}
html{overflow:hidden;background:#fff}
body{margin:0;padding:40px 50px;display:inline-block;position:relative;color:#000;white-space:nowrap;
 font:28px "Times New Roman","Liberation Serif",serif}
h1{font-size:32px;margin:0 0 6px}p{margin:0 0 10px;white-space:pre}
table{border-collapse:collapse;margin:0 0 26px}td{padding:0 14px 3px 0}
.n{font:40px P;padding-top:8px;white-space:pre}.s .n{padding-bottom:12px}
.line{position:absolute;height:3px;background:#000}svg{position:absolute}
</style></head><body>%s<script>
document.fonts.load('40px P').then(()=>{const add=h=>document.body.insertAdjacentHTML('beforeend',h);
for(const t of document.querySelectorAll('table')){const n=[...t.querySelectorAll('.n span')].map(e=>e.getBoundingClientRect());
const get=k=>t.dataset[k].split(';').filter(Boolean).map(x=>x.split(',').map(Number));
const deep=Math.max(1,...get('beams').map(x=>x[2]));   // the outer line is on top, inner ones under it
for(const[a,b,l]of get('beams'))add(`<div class=line style="left:${n[a].left}px;top:${n[a].top+7-(deep-l)*7}px;width:${n[b].right-n[a].left}px"></div>`);
for(const[a,b]of get('slurs')){const w=n[b].right-n[a].left;
add(`<svg style="left:${n[a].left}px;top:${n[a].bottom-4}px" width=${w} height=14><path d="M4 1Q${w/2} 20 ${w-4} 1" fill=none stroke=#000 stroke-width=2.5 /></svg>`)}}
const r=document.body.getBoundingClientRect();document.documentElement.dataset.size=Math.ceil(r.width)+'x'+Math.ceil(r.height)})
</script></body></html>'''

def build(text, font):
    """Song file text -> HTML page."""
    parts = []; notes = None; verses = []; at = 0
    def flush():
        nonlocal notes, verses
        if notes is not None:
            try: t = table(notes, verses)
            except ValueError as e: raise SystemExit(f'line {at}: {e}')
            parts.append(t.replace('<table', '<table class=s', 1) if 'data-slurs=""' not in t else t)
        notes, verses = None, []
    for k, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith('l:'):
            if notes is None: raise SystemExit(f'line {k}: l: without an n: line above it')
            verses.append(s[2:].strip()); continue
        if not s: continue
        flush()
        if s.startswith('n:'): notes, at = s[2:].strip(), k
        elif s.startswith('# '): parts.append(f'<h1>{rich(s[2:])}</h1>')
        else: parts.append(f'<p>{rich(s)}</p>')
    flush()
    if not parts: raise SystemExit('the song file is empty')
    return PAGE % (Path(font).resolve().as_uri(), ''.join(parts))

def find_browser(given=None):
    if given:
        if os.path.isfile(given): return given
        raise SystemExit(f'browser not found: {given}')
    for v in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA'):
        for p in (r'Microsoft\Edge\Application\msedge.exe', r'Google\Chrome\Application\chrome.exe'):
            f = os.path.join(os.environ.get(v, ''), p)
            if os.environ.get(v) and os.path.isfile(f): return f
    for f in ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
              '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'):
        if os.path.isfile(f): return f
    for n in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge'):
        if shutil.which(n): return shutil.which(n)
    raise SystemExit('no Edge, Chrome or Chromium found: give --browser, or use --out song.html')

def stop(p):
    """End the browser we started, with its child processes."""
    if p.poll() is None:
        if os.name == 'nt': subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
        else: p.kill()
    p.wait()

def browse(browser, tmp, args, result, tries=3, limit=20):
    """Run the headless browser until result() gives something. It hangs now and then, so each try has a
    time limit and a new profile."""
    for n in range(tries):
        prof = tempfile.mkdtemp(dir=tmp); log = os.path.join(prof, 'stdout.txt')
        cmd = [browser, '--headless', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
               '--no-first-run', f'--user-data-dir={os.path.join(prof, "p")}', '--virtual-time-budget=4000']
        if hasattr(os, 'geteuid') and os.geteuid() == 0: cmd.append('--no-sandbox')
        with open(log, 'wb') as fh:
            p = subprocess.Popen(cmd + args, stdout=fh, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            end = time.monotonic() + limit
            try:
                while True:
                    ended = p.poll() is not None             # looked at first: a result may come right before the end
                    try: r = result(log)
                    except OSError: r = None             # still being written (locked on Windows)
                    if r: return r
                    if ended or time.monotonic() > end: break
                    time.sleep(.1)
            finally: stop(p)
    raise SystemExit(f'the browser gave no result in {tries} tries: try --browser with another one, or --out song.html')

def shoot(page, out, browser, scale):
    tmp = tempfile.mkdtemp()
    try:
        src = Path(tmp, 'sheet.html'); src.write_text(page, encoding='utf-8'); png = Path(tmp, 'sheet.png')
        size = lambda log: re.search(rb'data-size="(\d+)x(\d+)"', Path(log).read_bytes())
        m = browse(browser, tmp, ['--window-size=6000,6000', '--dump-dom', src.as_uri()], size)   # how big is it?
        w, h = int(m[1]), int(m[2])
        whole = lambda log: png.is_file() and b'IEND' in png.read_bytes()[-12:]
        browse(browser, tmp, [f'--window-size={w},{h}', f'--force-device-scale-factor={scale}',
                              f'--screenshot={png}', src.as_uri()], whole)
        shutil.copyfile(png, out)
        return w * scale, h * scale
    finally: shutil.rmtree(tmp, ignore_errors=True)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('song'); ap.add_argument('--out', required=True); ap.add_argument('--font')
    ap.add_argument('--browser'); ap.add_argument('--scale', type=int, default=2, choices=(1, 2, 3, 4))
    a = ap.parse_args()
    data = sys.stdin.buffer.read() if a.song == '-' else Path(a.song).read_bytes()
    page = build(data.decode('utf-8-sig'), find_font(a.font))
    if a.out.lower().endswith('.html'):
        Path(a.out).write_text(page, encoding='utf-8'); print(f'wrote {a.out}'); return
    w, h = shoot(page, a.out, find_browser(a.browser), a.scale)
    print(f'wrote {a.out} ({w}x{h})')

if __name__ == '__main__': main()
