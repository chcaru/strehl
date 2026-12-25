"""The two sheets for a phone, from my own arrays through Strehl's own Develop. phone.py scarab|dragonfly"""
import sys, os, shutil; from w import *
name = sys.argv[1]; H = G/'bench'; H.mkdir(exist_ok=True)
os.environ.update(BENCH_STORE=str(H), BENCH_PROGRAM=str(EXE), BENCH_AUTHOR='tb-review-window-finish', TEMP=str(G/'temp'), TMP=str(G/'temp'), LOCALAPPDATA=str(G/'local'))
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-window-finish/scripts')
import bench, cv2; from bench import develop
e = {'renders': [str(MASTER[name])], 'turn': 1}
if name == 'scarab': shutil.copyfile(R/'tb3-eye-and-hand/gs/owner-edits.json', H/'scarab-edits.json'); e['settings'] = str(H/'scarab-edits.json')
(H/'stacks.json').write_text(json.dumps({'stacks': {name: e}})); S = bench.stack(name)
X, Y = corner(WIN[name]); out = G/'cols'/name; own = 0.5 if name == 'scarab' else 0.0
PL = {'scarab': [((4137,4517), 'a small green glint (at 4137, 4517)'), ((3960,4561), 'a blue glint in a dark pit (at 3960, 4561)')] and [((4137,4517), 'Place 1: two gold glints'), ((4595,4212), 'Place 2: one gold glint in its pit')],
      'dragonfly': [((1820,5552), 'Place 1: a lit hair over a glint'), ((3155,4707), 'Place 2: a ridge')]}[name]
COLS = {'scarab': [('shot', 'one single shot,', 'in focus here'), ('today', 'the picture', 'as it is today'), ('pit-cure', 'mended pits', ''), ('pit-cure-ring-8', 'mended pits,', 'wider glint patch'), ('join-mended', 'mended join of', 'short exposures')],
        'dragonfly': [('shot', 'one single shot,', 'in focus here'), ('today', 'the picture', 'as it is today'), ('layer-off', 'without the', 'glint patch'), ('ring-8', 'wider glint patch', '')]}[name]
K = {'scarab': 3, 'dragonfly': 4}[name]; Rr = {'scarab': 34, 'dragonfly': 34}[name]
def lay(a, x0, y0, trim=0):
    def f(p):
        o = p.light.copy(); (px, py), (h, w) = p.at, a.shape[:2]
        q0, r0, q1, r1 = max(px, x0+trim), max(py, y0+trim), min(px+o.shape[1], x0+w-trim), min(py+o.shape[0], y0+h-trim)
        if q0 < q1 and r0 < r1: o[r0-py:r1-py, q0-px:q1-px] = a[r0-y0:r1-y0, q0-x0:q1-x0]
        return o
    return f
TONES = [('as Strehl develops it', own), ('2.5 stops darker: is the glint whole?', own-2.5), ('2 stops brighter: is the ground clean?', own+2)]
def text(t, w, h=30, s=.62, col=(235,)*3): b = np.zeros((h, w, 3), np.uint8); cv2.putText(b, t, (4, h-9), cv2.FONT_HERSHEY_SIMPLEX, s, col, 1, cv2.LINE_AA); return b
side = 2*Rr*K; rows = []; full = len(COLS)*(side+6); raw = {}
for (x, y), title in PL:
    rows += [text(title, full, 40, .85, (120, 220, 255)), np.hstack([text(c[1], side+6, 24, .55) for c in COLS]), np.hstack([text(c[2], side+6, 26, .55) for c in COLS])]
    for tone, ev in TONES:
        line = []
        for c, *_ in COLS:
            f = lay(np.load(out/f'shot-{x}-{y}.npy'), max(x-75, X), max(y-75, Y)) if c == 'shot' else lay(np.load(out/f'{c}.npy'), X, Y, 112)
            im = np.asarray(develop(f, {'exposure': ev}, like=S).crop((x-Rr, y-Rr, 2*Rr, 2*Rr))); im = (im/257).round().astype(np.uint8); raw[f'{x}-{y}|{c}|{ev}'] = im
            line.append(np.pad(im.repeat(K, 0).repeat(K, 1), ((0, 5), (0, 6), (0, 0))))
        rows += [text(tone, full, 26, .55, (170,)*3), np.hstack(line)]
    rows.append(np.zeros((16, full, 3), np.uint8))
im = np.vstack(rows); cv2.imwrite(str(G/f'phone-{name}.png'), im[..., ::-1]); np.savez_compressed(G/f'phone-{name}.npz', **raw); print(im.shape)
# against the author's own pixels
d = np.load(R/f'tb3-window/fin/first/{name}/pictures.npz'); bx, by, *_ = d['box']
names = {'today': 'today', 'pit-cure': 'pit cure', 'pit-cure-ring-8': 'pit cure, ring, 8', 'join-mended': 'join mended', 'layer-off': 'layer off', 'ring-8': 'ring, 8'}
for k, v in raw.items():
    p, c, ev = k.split('|'); x, y = map(int, p.split('-')); ev = float(ev)
    t = {own: 'as developed', own-2.5: 'dark', own+2: 'bright'}[ev]
    for key in ([f'{names[c]}|{t}'] if c != 'shot' else [q for q in d.files if q.startswith('shots') and q.endswith(t)]):
        a = d[key][y-by-Rr:y-by+Rr, x-bx-Rr:x-bx+Rr].astype(int); print(p, key, 'pixels that differ', int((a != v).any(2).sum()), 'greatest', int(np.abs(a-v).max()))
