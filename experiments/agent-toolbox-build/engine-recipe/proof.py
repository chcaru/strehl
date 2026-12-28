"""Two merges of one kept window with one restoration: python -B proof.py <program>"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(6)
import hashlib, json, os, pathlib
G, TREE = pathlib.Path('G:/strehl-work/tb-engine-recipe'), pathlib.Path('C:/strehl-scratch/impl/wt/tb-engine-recipe')
BIN = pathlib.Path(sys.argv[1])
os.environ.update(BENCH_PROGRAM=str(BIN), BENCH_STORE=str(G / 'store'), BENCH_HOME=str(G / 'home'), BENCH_LANE='tb-engine-recipe', BENCH_LOCKS=r'C:\strehl-scratch\impl\locks',
                  LOCALAPPDATA=str(G / 'local'), APPDATA=str(G / 'local'), TEMP=str(G / 'tmp'), TMP=str(G / 'tmp'), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
os.environ.pop('BENCH_NEED_GB', None)
for d in ('store', 'home', 'out'): (G / d).mkdir(exist_ok=True)
sys.path.insert(0, str(TREE / 'scripts'))
import cv2, numpy as np
import bench
from bench import render
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')
OF = {'scarab-3': '0d51e8906c6fe35784abf9c0', 'scarab-2': '300be2a2eb35247acef07706'}
AFTER = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_CONSERVE': '3'}
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
ARM = {'cure': {'STREHL_PYRAMID_PITS': 'two-reads'}, 'one': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}}
FROM = 'STREHL_RESTORE_FROM'
# Both windows are of one stack, and an older build filled them, so their records do not say it. What the refusal advises: copies that do.
def named(window, to):
    to.write_text(json.dumps(json.loads((KEPT / window / 'finish.json').read_text('utf-8')) | {'files': 'the green scarab, by hand'}), 'utf-8')
    return to
NUMBERS = {n: named(key, G / 'out' / f'numbers-{n}.json') for n, key in OF.items()}
GIVEN = NUMBERS['scarab-3']

def place(name):
    w = bench.Window(KEPT / OF[name], BIN, G / 'store', 1).wide
    x, y, a, b = w._rect; W, H = w._size
    l, t = (256 if x else 0), (256 if y else 0); r, q = (256 if x + a < W else 0), (256 if y + b < H else 0)
    w._place = [x + l, y + t, a - l - r, b - t - q]
    return w

def finish(w, recipe, **more):
    more['measured'] = next(NUMBERS[n] for n, key in OF.items() if key == w.folder.name)
    with render.held('proof', need=14):
        return bench.finish(w, ({} if 'light' in more else HAZE) | AFTER | recipe, filled_by=w.build, **more)

GRAIN, REACH = 0.5, 32                                       # of 14848 sensor steps; px

def beyond(a, b, merges):
    """Of the finished difference, what lies over REACH px from any px where the merges part by over GRAIN."""
    m = (np.abs(merges[0] - merges[1]) > GRAIN).any(-1)
    near = cv2.dilate(m.astype(np.uint8), np.ones((2 * REACH + 1,) * 2, np.uint8)) > 0
    d = np.abs(a - b).max(-1)[~near]
    lit = np.abs(a - b).max(-1)[~near & (a.max(-1) > .002)]
    say = lambda q: f'99 % {np.quantile(q, .99):.7f}, most {q.max():.7f}' if q.size else 'none'
    return f'{(~near).mean():.1%} of the px lie beyond; there {say(d)}; of them lit {lit.size}: {say(lit)}'

if __name__ == '__main__':
    r = json.loads(GIVEN.read_text()); swapped = G / 'out/swapped.json'
    k = r['restoration']['Kernels']; k[0], k[2] = k[2], k[0]; swapped.write_text(json.dumps(r))
    for name in OF:
        w = place(name); one = {n: finish(w, v | {FROM: str(GIVEN)}) for n, v in ARM.items()}
        own = finish(w, ARM['cure'])
        print(name, w.shape, 'the cure with its record\'s own restoration, against the one handed in: px that differ', int((own.light != one['cure'].light).any(-1).sum()), flush=True)
        merges = [one[n].merge for n in ('cure', 'one')]
        for n, a in one.items(): np.save(G / 'out' / f'{name}-{n}.npy', a.light); np.save(G / 'out' / f'{name}-merge-{n}.npy', a.merge)
        print('  merges part in any bit on %.1f %%, by over %.1f DN on %.1f %%' % (100 * (merges[0] != merges[1]).any(-1).mean(), GRAIN, 100 * (np.abs(merges[0] - merges[1]) > GRAIN).any(-1).mean()))
        print('  ONE restoration:', beyond(one['cure'].light, one['one'].light, merges), flush=True)
        other = finish(w, ARM['one'] | {FROM: str(swapped)})
        print('  CONTROL, red\'s and blue\'s kernels changed about in the second:', beyond(one['cure'].light, other.light, merges), flush=True)
        # To the bit: one merge, and the same with a patch of the other in it.
        a = one['one'].merge.copy(); h, v = a.shape[0] // 2, a.shape[1] // 2; b = a.copy(); b[h:h + 200, v:v + 200] = merges[0][h:h + 200, v:v + 200]
        A, B, C = (finish(w, {FROM: str(f)}, light=q).light for q, f in ((a, GIVEN), (b, GIVEN), (b, swapped))); m = (a != b).any(-1)
        for what, z in (('ONE restoration', B), ('CONTROL, another', C)):
            d = (A != z).any(-1); off = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_C, 3)
            print(f'  a patch of 200 px of the one merge in the other, {what}: {int(d.sum())} px differ in any bit, the farthest {off[d].max():.0f} px from the patch', flush=True)
