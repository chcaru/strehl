"""My own made stack for W1: four shots a plane and a shorter exposure, 3072 x 2560, a camera with a white balance and a
colour matrix of its own. Drawn from my seed: skin of three grains on a wavy slope, dark pits, hairs, glints in colours.
mystack.py OUT PLANES"""
import hashlib, json, pathlib, sys
import numpy as np
from scipy import ndimage as nd
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-window-finish/scripts'); sys.dont_write_bytecode = True
import importlib; made = importlib.import_module('bench.made')
W, H, N = 3072, 2560, int(sys.argv[2]); out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
SX, SY = made.SIDE; PAD = 24
rng = np.random.default_rng(90210)
h, w = H+2*PAD, W+2*PAD; f = np.float32
g = lambda s: (lambda a: a/a.std())(nd.gaussian_filter(rng.standard_normal((h, w)).astype(f), s))
y, x = np.mgrid[:h, :w].astype(f)
z = 2+(N-5)*(0.5+0.5*np.sin(x/410+0.6*np.sin(y/530)))*(0.55+0.45*np.cos(y/700))     # height, planes
skin = np.exp(0.30*g(0.8)+0.25*g(2.5)+0.35*g(14)); hue = 0.12*g(5)
L = np.stack([600*skin*(1+hue), 900*skin, 420*skin*(1-hue)])
for _ in range(260):                                                              # pits
    cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(12, 40); s = np.s_[max(int(cy-r-2), 0):int(cy+r+3), max(int(cx-r-2), 0):int(cx+r+3)]
    m = np.clip(r-np.hypot(x[s]-cx, y[s]-cy), 0, 1); L[(slice(None), *s)] *= 1-0.95*m; z[s] += 2*m
for _ in range(150):                                                              # hairs, standing two planes over the skin
    cx, cy, a, n = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, np.pi), rng.uniform(60, 260)
    s = np.s_[max(int(cy-n), 0):int(cy+n), max(int(cx-n), 0):int(cx+n)]; dx, dy = x[s]-cx, y[s]-cy
    u, v = dx*np.cos(a)+dy*np.sin(a), -dx*np.sin(a)+dy*np.cos(a)+(dx*np.cos(a)+dy*np.sin(a))**2/900; m = np.clip(1.6-np.abs(v), 0, 1)*(np.abs(u) < n/2)
    L[(slice(None), *s)] = L[(slice(None), *s)]*(1-m)+m*rng.uniform(1500, 5000); z[s] = np.where(m > 0, z[s]-1.5, z[s])
for k in range(420):                                                              # glints, 4 to 300 times over the skin
    cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(1.2, 9); c = rng.dirichlet((2, 3, 2))*3
    s = np.s_[max(int(cy-r-2), 0):int(cy+r+3), max(int(cx-r-2), 0):int(cx+r+3)]; m = np.clip(r-np.hypot(x[s]-cx, (y[s]-cy)*rng.uniform(1, 2)), 0, 1)
    L[(slice(None), *s)] = L[(slice(None), *s)]*(1-m)+m*c[:, None, None].astype(f)*f(10**rng.uniform(3.6, 5.6))
L = (L*np.array(made.NEUTRAL, f)[:, None, None]).astype(f)
S = np.array([0.45, 1.2, 2.4, 4.5, 8, 13, 20, 30]); B = [np.stack([nd.gaussian_filter(c, s, truncate=3) for c in L]) for s in S]; del L
events, came, sample = [], [], 0
for k in range(N):
    r = np.clip(0.45+1.7*np.abs(z-k), S[0], S[-1]-1e-3); at = np.clip(np.searchsorted(S, r, 'right')-1, 0, len(S)-2); t = ((r-S[at])/(S[at+1]-S[at])).astype(f)
    light = np.zeros((3, h, w), f)
    for q, b in enumerate(B): light += b*(np.where(at == q, 1-t, 0)+np.where(at+1 == q, t, 0)).astype(f)
    grown, mx, my = 1+3e-5*k, 0.31*np.sin(k), 0.27*np.cos(1.7*k)
    light = np.stack([nd.affine_transform(c, [1/grown]*2, [h/2-(h/2+my)/grown, w/2-(w/2+mx)/grown], order=3, mode='nearest') for c in light])
    for tier, shutter in (('base', (25 << 16) | 10), ('highlight', (1 << 16) | 30)):
        gain = (shutter >> 16)/(shutter & 0xffff)/2.5; files = []
        for m, (ax, ay) in enumerate(made.MEMBERS):
            fh, fw = H+2*SY, W+2*SX; sig = np.empty((fh, fw), f)
            for sy in (0, 1):
                for sx in (0, 1):
                    r_, c_ = np.arange(sy, fh, 2)-SY-ay+PAD, np.arange(sx, fw, 2)-SX-ax+PAD; sig[sy::2, sx::2] = light[(0, 1, 2)[sy+sx]][np.ix_(r_, c_)]
            sig = np.maximum(sig, 0)*gain; v = sig+np.sqrt(made.GAIN*sig+made.READ**2)*rng.standard_normal(sig.shape).astype(f)+made.BLACK
            data = made._file(np.clip(np.rint(v), 0, made.WHITE).astype('<u2')); sample += 1; name = f'mine-{sample:04}.ARW'; (out/name).write_bytes(data)
            files.append(dict(name=name, plane=k+1, sha256=hashlib.sha256(data).hexdigest(), group_id=f'g{k}-{tier}', member_index=m+1, members=4))
        events.append({'event': 'capture_buffered', 'data': {'target': 1000+10*k, 'tier': tier, 'exposure': {'iso': 100, 'shutter': shutter}, 'response': {'files': files}}})
        came += [dict(logical_name=q['name'], sha256=q['sha256'], durable=True, ok=True) for q in files]
for n, rows in (('events.jsonl', events), ('transfer-receipts.jsonl', came)): (out/n).write_text(''.join(json.dumps(q)+'\n' for q in rows), newline='\n')
print('done', sample)
