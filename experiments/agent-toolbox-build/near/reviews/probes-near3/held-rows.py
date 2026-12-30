"""h1.py beetle|scarab: the finish run once on the head; with every row's light still there, `_by` and `_held` of 500e00fc0 and of the head, and of the head with rows put before and after the row TARGET."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import ast, copy, json, os, pathlib, time, types
TREE, OLD = 'C:/strehl-scratch/impl/wt/tb-near3-read/scripts', 'G:/strehl-work/tb-review-near2/old/scripts'
sys.path.insert(0, TREE)
import numpy as np
import bench
from bench import stack, through
T = sys.modules['bench.through']; made = T.made
which = sys.argv[1]
name, master, target, Q = {'beetle': ('black-jewel-beetle-b-deep', 'G:/strehl-work/qf-pitcard/whole/beetle-unset/master.tiff', 'patches', None),
                           'scarab': ('green-scarab-a2', 'G:/strehl-work/qf-scarabglints/mixed-final/master.tiff', 'fill', None)}[which]
src = pathlib.Path(OLD, 'bench/through.py').read_text('utf-8')
space = dict(T.__dict__)
for node in ast.parse(src).body:
    if isinstance(node, ast.FunctionDef) and node.name in ('_by', '_held', '_laid_there'): exec(compile(ast.Module([node], []), 'old', 'exec'), space)
old_by = space['_by']
bad = []
def say(ok, what):
    print('ok    ' if ok else 'WRONG ', what, flush=True); bad.extend([] if ok else [what])
keep = T._keep
def probe(run, shas, f, S, folder):
    work = run.work; tmp = folder / 'v'; tmp.mkdir(exist_ok=True)
    def go(by, rows, last=None):
        g = types.SimpleNamespace(rows=rows, name=f.name)
        names, places = by(S, work, g, tmp)
        return names, places, np.load(tmp / 'held-by.npy').copy(), np.load(tmp / 'toned.npy').copy()
    rows = list(f.rows); k = next(i for i, r in enumerate(rows) if r['name'] == target); r = rows[k]; look = rows[-1]
    shape = lambda n: np.load(work / n, mmap_mode='r').shape if n.endswith('.npy') and (work / n).is_file() else ()
    full = np.rot90(T.ph.opened(S.master), S.turn).shape
    N = next(n for n in r['gives'] if shape(n) == full); P = next(made._file(n) for n in r['reads'] if shape(made._file(n)) == full)
    print('rows', [q['name'] for q in rows], '| target', target, 'reads', P, 'gives', N, flush=True)
    a = go(old_by, rows); b = go(T._by, rows)
    say(a[0] == b[0] and all(np.array_equal(x, y) for x, y in zip(a[1:], b[1:])), f'baseline: names, places, held-by, toned of 500e00fc0 and of the head equal; held-by {int(b[1].sum())} px, toned {int(b[3].sum())} px; names {b[0]}')
    first = go(T._by, rows[:k] + [dict(look, reads=[P])])                       # what was laid before the target
    up, p, n = np.rot90(T.ph.opened(S.master), S.turn), np.load(work / P, mmap_mode='r'), np.load(work / N, mmap_mode='r')
    laid = np.zeros(full[:2], bool)
    for y in range(0, full[0], 256): laid[y:y + 256] = T._laid_there(p[y:y + 256], n[y:y + 256])
    print('the target laid', int(laid.sum()), 'px;', int((laid & b[1]).sum()), 'of them held already for another row', flush=True)
    # a square where the target laid something and nothing was held before: 60 px round the middle of the densest cell
    c = 64; cells = np.add.reduceat(np.add.reduceat((laid & ~first[1]).astype(int), range(0, full[0], c), 0), range(0, full[1], c), 1); i, j = (int(v) * c + 2 for v in np.unravel_index(cells.argmax(), cells.shape))
    q = np.s_[i:i + 60, j:j + 60]; Qm = np.zeros(full[:2], bool); Qm[q] = True
    print('the square', q, 'with', int(laid[q].sum()), 'px of the target; held before', int(first[1][q].sum()), flush=True)
    rule = made.BELONGS in r
    def paint(src_, dst, val=.5):
        out = np.lib.format.open_memmap(work / dst, 'w+', src_.dtype, src_.shape)
        for y in range(0, len(out), 256): out[y:y + 256] = src_[y:y + 256]
        out[q] = val; out.flush(); del out
    paint(p, 'x-P.npy'); paint(p, 'x-P2.npy'); paint(n, 'x-N.npy')
    np.save(work / 'x-mask.npy', Qm.astype(np.float32)); np.save(work / 'x-small.npy', np.zeros((9, 9, 3), np.float32))
    X = lambda gives, mark='drawn', reads=(P,), nm='put': {'name': nm, 'kind': ['rule'], 'mark': mark, 'changes': 'light', 'reads': list(reads), 'gives': list(gives)}
    def reads(row, *some, drop=()): return dict(row, reads=[v for v in row['reads'] if made._file(v) not in drop] + list(some))
    def after(rs, frm, to): return [dict(v, reads=[to if made._file(m) == frm else m for m in v['reads']]) for v in rs]
    ask = lambda what, rs, places, toned, extra='': (lambda g: (say(np.array_equal(g[1], places), f'{what}: held as it must be, {int(g[1].sum())} px (wrong at {int((g[1] != places).sum())})'),
                                                              say(np.array_equal(g[3], toned), f'{what}: let go as it must be, {int(g[3].sum())} px (wrong at {int((g[3] != toned).sum())})'),
                                                              print('        names', [v for v in g[0] if 'put' in v or target in v], flush=True)))(go(T._by, rs))
    H, G, F = b[1], b[3], first[1]
    whole = H | laid                                                            # all that the target laid held too
    none = np.zeros_like(G)
    before = lambda x, t, rest=None: rows[:k] + [x, t] + (rest or rows[k + 1:])
    ask('a mask alone before it, which it does not read', before(X(['x-mask.npy'], 'cut to black'), r), H, G)
    ask('a mask alone before it, which it reads', before(X(['x-mask.npy'], 'cut to black'), reads(r, 'x-mask.npy')), whole, none if rule else G)
    ask('a light of another size before it, not read', before(X(['x-small.npy']), r), H, G)
    ask('a light of another size before it, read', before(X(['x-small.npy']), reads(r, 'x-small.npy of put')), whole, none if rule else G)
    ask('a file nobody can read before it, not read', before(X(['x.npz']), r), H, G)
    onX = after(rows[k + 1:], N, 'x-N.npy')
    rX = dict(reads(r, 'x-P.npy', drop=(P,)), gives=['x-N.npy' if v == N else v for v in r['gives']])
    ask('several lights before it', before(X(['x-P.npy', 'x-P2.npy']), rX, onX), whole | Qm, none if rule else G)
    ask('several lights before it, and it reads the light from before them', before(X(['x-P.npy', 'x-P2.npy']), dict(rX, reads=r['reads']), onX), whole | Qm, none if rule else G)
    ask('a fill before it', before(X(['x-P.npy']), rX, onX), H | Qm, G & ~Qm)
    ask('a cover before it', before(X(['x-P.npy', 'x-mask.npy'], 'drawn'), rX, onX), H | Qm, G & ~Qm)
    ask('a row left out before it, only the light that went past it there', before(X([P, 'gone.npy']), r), H, G)
    then = rows[:k + 1]; rest = rows[k + 1:]
    ask('a mask alone after it', then + [X(['x-mask.npy'], 'cut to black', (N,))] + rest, H, G)
    ask('a fill after it', then + [X(['x-N.npy'], reads=(N,))] + onX, H | Qm, G)
    ask('several lights after it', then + [X(['x-N.npy', 'x-P.npy'], reads=(N,))] + onX, H | Qm, G)
    ask('a file nobody can read after it, and the look reads the same light', then + [X(['x.npz'], reads=(N,))] + rest, H, G)
    del p, n, up; import gc; gc.collect()
    for v in work.glob('x-*.npy'): v.unlink()
    for v in tmp.iterdir(): v.unlink()
    tmp.rmdir()
    return keep(run, shas, f, S, folder)
if 'plain' not in sys.argv: T._keep = probe
began = time.time()
S = stack(master)
try: t = through(name, on=S)
except Exception as why:
    if type(why).__name__ != 'Asks': raise
    print('it asked, and is given the answers of its lane', flush=True)
    t = through(name, on=S, **json.loads(pathlib.Path('G:/strehl-work/qf-scarabglints/final/answers.json').read_text('utf-8')))
print('folder', t._folder.name, '; minutes', round((time.time() - began) / 60, 1))
print('WRONG:', bad)
