"""Kept windows under one program, by bytes: python -B win.py <exe> <tag> <off|on>"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
import hashlib, json, os, pathlib
G = pathlib.Path('G:/strehl-work/tb-review-engine-recipe'); TREE = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-engine-recipe')
EXE, TAG, WHAT = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
os.environ.update(BENCH_PROGRAM=str(EXE), BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'home'), BENCH_LANE='tb-review-engine-recipe', BENCH_LOCKS=r'C:\strehl-scratch\impl\locks')
os.environ.pop('BENCH_NEED_GB', None)
for d in ('store', 'home', 'out'): (G / d).mkdir(exist_ok=True)
sys.path.insert(0, str(TREE / 'scripts'))
import numpy as np, bench
from bench import render
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')
OF = {'scarab-3': '0d51e8906c6fe35784abf9c0', 'scarab-2': '300be2a2eb35247acef07706', 'beetle': 'beetle', 'dragonfly': 'dragonfly'}
PITS = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_PYRAMID_PITS': 'two-reads'}
ONE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}
FROM = 'STREHL_RESTORE_FROM'
def place(name):
    w = bench.Window(KEPT / OF[name], EXE, G / 'store', 1).wide
    x, y, a, b = w._rect; W, H = w._size
    l, t = (256 if x else 0), (256 if y else 0); r, q = (256 if x + a < W else 0), (256 if y + b < H else 0)
    w._place = [x + l, y + t, a - l - r, b - t - q]
    return w
sha = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]
OUT = json.loads((G / f'out/{TAG}.json').read_text()) if (G / f'out/{TAG}.json').exists() else {}
def go(case, name, recipe, keep=False, **more):
    if case in OUT: return
    w = place(name)
    try:
        with render.held('review ' + case, need=14):
            f = bench.finish(w, recipe, filled_by=w.build, **more)
        OUT[case] = [sha(f.light), sha(f.merge) if f.merge is not None else None, f.measured]
        if keep: np.save(G / f'out/{TAG}-{case}.npy', f.light); np.save(G / f'out/{TAG}-{case}-merge.npy', f.merge)
    except Exception as e:
        OUT[case] = ['REFUSED', type(e).__name__, str(e)[-700:]]
    print(case, OUT[case], flush=True)
    (G / f'out/{TAG}.json').write_text(json.dumps(OUT, indent=1))
if WHAT == 'off':
    for on in ('card', 'processor'):
        go(f'scarab-3 filled {on}', 'scarab-3', None, on=on)
        go(f'scarab-3 pits {on}', 'scarab-3', PITS, on=on)
        go(f'scarab-2 one {on}', 'scarab-2', ONE, on=on)
        go(f'beetle alone {on}', 'beetle', None, on=on, alone=True, camera='ILCE-7CR:100')
        go(f'dragonfly alone {on}', 'dragonfly', None, on=on, alone=True, camera='ILCE-7CR:100')
        go(f'scarab-3 alone {on}', 'scarab-3', None, on=on, alone=True)
        go(f'scarab-3 no-restoration {on}', 'scarab-3', None, on=on, without='restoration')

if WHAT == 'off2':
    r = json.loads((KEPT / OF['scarab-3'] / 'finish.json').read_text()); r['key'] = None; r['from'] = 'the scarab, lent for a comparison of two programs'
    lent = G / 'out/lent.json'; lent.write_text(json.dumps(r))
    for on in ('card', 'processor'):
        for n in ('beetle', 'dragonfly'):
            go(f'{n} lent {on}', n, None, on=on, measured=lent)
            go(f'{n} lent alone {on}', n, None, on=on, measured=lent, alone=True)
