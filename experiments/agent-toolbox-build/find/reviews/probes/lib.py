"""The search of this head, in one process: what search() answers, without its text. T: another tree."""
import sys, os, pathlib, json, random, re, functools
TREE = os.environ.get('TREE', 'C:/strehl-scratch/impl/wt/tb-review-find'); P = pathlib.Path('G:/strehl-work/tb-review-find/probes'); FIND = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-find/experiments/agent-toolbox-build/find')
sys.path.insert(0, TREE + '/scripts'); import bench; from bench import asked as A; H = sys.modules['bench.help']
CARDS = {name: (kind, s, said, little) for kind, name, s, said, little in H._cards() if kind != 'word'}
def asker(ways=None):
    if ways is None: return A.Asked([(n, f'{s}, {said}', l) for n, (_, s, said, l) in CARDS.items()])
    old = A.ways; A.ways = lambda: ways
    try: return A.Asked([(n, f'{s}, {said}', l) for n, (_, s, said, l) in CARDS.items()])
    finally: A.ways = old
def answer(a, q, but=None):
    """(does something fit, [names], first score, outside)"""
    found = a.ask(q, but); out = found[0][1].startswith('- ') and found[0][0] >= A.ENOUGH; calls = [(s, n) for s, n in found if n in CARDS and s > 0]
    best = [f for k, f in enumerate(calls[:5]) if f[0] >= calls[0][0] * (.35 if k < 3 else .6)]
    return bool(best) and not out and best[0][0] >= A.ENOUGH, [n for _, n in best], [round(s, 3) for s, _ in best], found[0][1] if out else ''
def rows(f):
    f = pathlib.Path(f); return [(q, [] if c == 'none' else [x for x in c.split() if not x.startswith('shelf:')]) for q, c, *_ in ([p.strip() for p in l.split(' | ')] for l in f.read_text('utf-8').splitlines() if l.strip() and l[0] != '#') if c == 'none' or not all(x.startswith('shelf:') for x in c.split())]
def kept():
    import ast; tree = ast.parse(open('C:/strehl-scratch/impl/wt/tb-review-find/scripts/test-help.py', encoding='utf-8').read()); S = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == 'PHRASES')); return [(q, c.split()) for _, w, _ in S for q, c in w.items()] + [(q, []) for *_, no in S for q in no]
SETS = {'build': rows(FIND / 'build-set.txt'), 'kept': kept(), 'held 1': rows(FIND / 'held-1-own.txt') + rows(FIND / 'held-1-tasks.txt'), 'held 2 tasks': rows(FIND / 'held-2-tasks.txt'), 'held 2 own': rows(FIND / 'held-2-own.txt'), 'third': rows(P / 'set-3.txt') + rows(P / 'none-3.txt'), 'none 4': rows(P / 'none-4.txt')}
def ok(a, q, c, but=None):
    fits, names, *_ = answer(a, q, but); return (fits and bool(set(names[:3]) & set(c))) if c else not fits
