"""Lines C2, D1, D2, D3, G by the reviewers' own scripts, on this lane's pictures.  python lines.py <window> <name> ...   (pictures v-<name>.npy)"""
import os, sys, json, io, contextlib, numpy as np
W, names = sys.argv[1], sys.argv[2:]; os.environ['WIN'] = W; import replay as r
for n in names:
    q = r.G / 'out' / f'v-{n}.npy'; q.exists() and q.unlink(); os.link(r.G / f'v-{n}.npy', q)
def aloud(f, *a):
    try: f(*a)
    except Exception as e: print('   NOT DONE:', type(e).__name__, str(e)[:200], flush=True)
def script(module, argv, change=()):
    import importlib.util; src = open(importlib.util.find_spec(module).origin, encoding='utf-8').read()
    for a, b in change: assert a in src, a; src = src.replace(a, b)
    old, sys.argv = sys.argv, [module, *argv]
    try: exec(compile(src, module, 'exec'), {'__name__': '__main__'})
    finally: sys.argv = old
import evaluate; print('== evaluate', flush=True); aloud(evaluate.report, [f'v-{n}' for n in names])
print('== ground'); aloud(script, 'ring12', [f'v-{n}' for n in names])
print('== clumps', flush=True); aloud(script, 'clumps', [f'{n}=v-{n}.npy' for n in names])
print('== straight', flush=True); aloud(script, 'straight', [], [("{n:f'lane/v-{n}.npy' for n in ('Q1','Q3')}", '{n:f"out/v-{n}.npy" for n in %r}' % (names,))])
print('== rims', flush=True); aloud(script, 'rims', [f'v-{n}' for n in names])
def thin():
    import hairs as h; P = json.load(open(r.G / 'out/things.json')); own = np.array([p[4] for p in P]); t = h.heights(np.load(r.G / 'out/my-rule.npy'), P); has = t > .5 * own; print('%d thin things, today holds %d' % (len(P), has.sum()))
    for n in names: c = h.heights(np.load(r.G / f'out/v-{n}.npy'), P); q = (c / np.maximum(t, 1e-6))[has]; print('   %-8s of those: under 0.9 of today %.3f (%d), under half %d; least %.2f | of the %d that today lacks, now held %d' % (n, (q < .9).mean(), (q < .9).sum(), (q < .5).sum(), q.min(), (~has).sum(), ((c / own)[~has] > .5).sum()), flush=True)
print('== thin things')
if (r.G / 'out/things.json').exists(): aloud(thin)
def pits():
    import measure as M
    for p, b in M.BOX.items():
        z = np.load(r.G / f'out/place-{p}.npz'); s = M.at(b, 0); print(p, *('%s %.2f/%.2f' % (n, *M.score(np.asarray(np.load(f, mmap_mode='r')[..., 1][s], float), z['ref'], z['m'])) for n, f in {'today': r.G / 'today.npy', 'round 4': r.G.parent.parent / 'qf-pitdiscs/ref/beetle-q3-r4.npy'} .items()), *('%s %.2f/%.2f' % (n, *M.score(np.load(r.G / f'out/v-{n}.npy')[..., 1][s].astype(float), z['ref'], z['m'])) for n in names), '(strength/likeness)', flush=True)
if W == 'beetle': print('== pits'); aloud(pits)
