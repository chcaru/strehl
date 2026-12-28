"""Reach, and the subject's level: python -B reach.py"""
import sys
sys.argv = [sys.argv[0], r'G:\strehl-work\tb-review-engine-recipe\bin\strehl-0a1d03718.exe', 'reach', 'none']
exec(open('G:/strehl-work/tb-review-engine-recipe/win.py').read())
import cv2
own = KEPT / OF['scarab-3'] / 'finish.json'; R = json.loads(own.read_text())
def rec(name, **kw):
    f = G / 'out' / name; f.write_text(json.dumps(R | kw)); return str(f)
w = place('scarab-3'); base = w.recipe
def fin(recipe=None, light=None, **more):
    with render.held('review reach', need=14):
        return bench.finish(place('scarab-3'), {k: v for k, v in (recipe or {}).items()}, light=light, filled_by=w.build, **more)
first = fin(base); merge = np.asarray(first.merge); h, v = merge.shape[:2]; print('merge', merge.shape, flush=True)
A = fin({FROM: str(own)}, light=merge)
print('light handed in, own restoration, against the fold carried on: px that differ', int((A.light != first.light).any(-1).sum()), flush=True)
rng = np.random.default_rng(3)
def patch(size, kind, at):
    b = merge.copy(); i, j = at; s = np.s_[i:i + size, j:j + size]
    if kind == 'other place': b[s] = merge[h - i - size:h - i, v - j - size:v - j]          # light of the far corner
    if kind == 'bright': b[s] = b[s] * 1.5 + 400
    if kind == 'black': b[s] = 0
    return b
y = merge.max(-1); hot = np.unravel_index(cv2.boxFilter(y[500:-500, 500:-500].copy(), -1, (65, 65)).argmax(), (h - 1000, v - 1000)); hot = (int(hot[0]) + 500, int(hot[1]) + 500)
def far(d, m):
    off = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_C, 3); q = d.max(-1); n = q > 0
    return f'{int(n.sum())} px differ, farthest {off[n].max() if n.any() else 0:.0f} px; over 1e-6 to {off[q > 1e-6].max() if (q > 1e-6).any() else 0:.0f} px, over 1e-4 to {off[q > 1e-4].max() if (q > 1e-4).any() else 0:.0f} px'
sw = json.loads(json.dumps(R)); k = sw['restoration']['Kernels']
for c in k:                                                       # a control milder than swapped kernels: one thousandth more lift
    n = len(c['taps']) // 2; t = np.array(c['taps']); t *= 1.001; t[n] -= .001; c['taps'] = t.tolist()
mild = rec('mild.json', restoration=sw['restoration'])
for size, kind, at in ((1, 'black', (h // 3, v // 3)), (64, 'black', hot), (64, 'bright', (h // 2, v // 3)), (333, 'other place', (600, 700)), (333, 'bright', (h // 2, v // 2))):
    b = patch(size, kind, at); m = (b != merge).any(-1)
    B = fin({FROM: str(own)}, light=b); C = fin({FROM: mild}, light=b)
    print(f'{size} px {kind} at {at}: ONE restoration: {far(np.abs(B.light - A.light), m)}', flush=True); print(f'     CONTROL a thousandth more lift: {far(np.abs(C.light - A.light), m)}', flush=True)
# The subject's level is the render's own: the cure's whole master had 83.9, the one-exposure master 80.0 (their logs).
S = [fin({FROM: str(own)}, light=merge, measured=rec(f'subject-{x}.json', subject=x)).light for x in (83.9, 80.0)]
d = np.abs(S[0] - S[1]).max(-1); lit = S[0].max(-1) > .002
print(f'one merge, one restoration, subject 83.9 against 80.0: {(d > 0).mean():.4%} of px differ ({int((d > 0).sum())}), over 1e-4 {int((d > 1e-4).sum())}, over 5e-4 {int((d > 5e-4).sum())}, the most {d.max():.5f}; 99 % of the lit within {np.quantile(d[lit], .99):.7f}', flush=True)
np.save(G / 'out/subject-a.npy', S[0]); np.save(G / 'out/subject-b.npy', S[1])
