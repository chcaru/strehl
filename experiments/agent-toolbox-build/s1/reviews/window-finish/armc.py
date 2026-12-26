"""Point C: arms that change the merge, against whole renders that exist, and how far the measured numbers move.
armc.py scarab|beetle"""
import sys; from w import *
name = sys.argv[1]; d = WIN[name]; rec = json.loads(REC(name).read_text()) if REC(name).exists() else None
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
RL = {'STREHL_GLINT_LAYER_RING': 'layer'}
if name == 'beetle':
    r = json.loads((R/'tb3-window/fin/w1/beetle/it6.record.json').read_text()); r['restoration'] = json.loads((R/'tb3-window/fin/w1/beetle/kernels.json').read_text()); r['subject'] = 49.2; rec = r
    f = G/'out/beetle-finish.json'; f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(r)); RF = f
else: RF = REC(name)
C27 = R/'qf-c27/masters'
WH = {'scarab': {'haze and ring': (HAZE|RL, C27/'green-scarab/ring-floor/master.tiff', 81.0), 'today': ({}, C27/'green-scarab/unset/master.tiff', 81.5)},
      'beetle': {'today': ({}, R/'qf-pitfloor/masters/be-off/master.tiff', 49.2), 'haze contrast': (HAZE, R/'qf-pitfloor/masters/be-contrast/master.tiff', 49.3), 'haze relative': ({'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative'}, R/'qf-pitfloor/masters/be-relative/master.tiff', 49.7),
                 'haze and ring': (HAZE|RL, C27/'black-jewel-beetle/ring-floor/master.tiff', 49.3)}}[name]
base = target(MASTER[name], d); h = head(d); print(name, 'rect', h['rect'])
def depth(a):
    hh, w = a.shape[:2]; x, y, ww, wh = h['rect']; yy, xx = np.mgrid[:hh, :w]; far = np.full((hh, w), 10**6)
    if x: far = np.minimum(far, xx)
    if y: far = np.minimum(far, yy)
    if x+ww < h['grid'][0]: far = np.minimum(far, w-1-xx)
    if y+wh < h['grid'][1]: far = np.minimum(far, hh-1-yy)
    return far
def say(t, a, b):
    far = depth(a); q = np.abs(a.astype(np.float64)-b)*65535
    print('  ', t, ' | '.join(f'from {e} px: {np.median(q[far >= e]):.4f} / {np.percentile(q[far >= e], 99):.3f} / {q[far >= e].max():.1f}' for e in (256, 500, min(700, int(far.max())-60))), flush=True)
for arm, (sets, m, lev) in WH.items():
    t = target(m, d); print(arm); say('the arm itself moved the master by', t, base)
    a, mg, _ = finish(d, f'c-{name}', sets, RF); say('window with today\'s numbers against the arm\'s whole render', a, t); np.save(G/'cols'/f'c-{name}-{arm.replace(" ", "-")}.npy', a)
    f = G/'out'/f'{name}-lev.json'; f.write_text(json.dumps(rec | {'subject': lev})); a2, _, _ = finish(d, f'c-{name}', sets, f); say('and with that render\'s own subject level', a2, t); say('the level alone moves it by', a2, a)
