"""My ten complaints and my five without an answer, asked of the shelf. Run: python search-mine.py"""
import contextlib, importlib, io, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
os.environ.pop('BENCH_SHELF', None)
S = importlib.import_module('bench.shelf')
text = (pathlib.Path(__file__).parent / 'complaints.md').read_text('utf-8')
asked = {int(n): w for n, w in re.findall(r'(?m)^(\d+)\. (.+)$', text)}
KEY = {1: 'haze veil-seam ground peel-glow', 2: 'roll-off pure', 3: 'ground soft-floor', 4: 'peel-glow soft-floor',
       5: 'split look-b-deep', 7: 'referee', 8: 'dust-list crumbs-two-lights', 10: 'pointers'}
hits = first = 0
for n, w in asked.items():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = S.shelf(w)
    tools = [e.name + ('(accused)' if e.accused else '') + ('(WORSE)' if e.worse else '') for e in got if e.kind == 'tool']
    names = [e.name for e in got if e.kind == 'tool' and not e.worse]
    ok = bool(set(KEY.get(n, '').split()) & set(names[:3]))
    hits += ok
    first += bool(names) and names[0] in KEY.get(n, '').split()
    print(n, 'HIT ' if ok else 'none' if n not in KEY and not got else 'miss' if n in KEY else 'OFFERS', w, '->', tools,
          [e.name for e in got if e.kind == 'switch'])
    print('      asked by:', S._asked(w)[0], '| pointer:', S.pointer(w)[:110])
print(f'in the first three: {hits} of {len(KEY)}; first: {first}')
