"""Point A: made stacks for what the guard does where nothing can be vouched for. control.py OUT NOISE_SEED PLANES
Four shots a plane and a shorter exposure, 1536 x 1280 (upright of the file: columns, rows). A textured frame of 160 px round it lets it align. Inside:
top left: flat lit ground with smooth round glints; top right: flat ground near black with the same glints; bottom left: lit ground, glints with a lit line in
another plane beside each (the good case); bottom right: the lines alone, no glint. Ground and glints have no grain: all fine structure there is noise."""
import hashlib, json, pathlib, sys
import numpy as np
from scipy import ndimage as nd
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-glintlines/scripts'); sys.dont_write_bytecode = True
import importlib; made = importlib.import_module('bench.made')
W, H, N = 1536, 1280, int(sys.argv[3]); out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); SX, SY = made.SIDE; PAD = 24; M = 160; f = np.float32
rng = np.random.default_rng(4471); noise = np.random.default_rng(int(sys.argv[2])); h, w = H+2*PAD, W+2*PAD; y, x = np.mgrid[:h, :w].astype(f); y -= PAD; x -= PAD
g = lambda s: (lambda a: a/a.std())(nd.gaussian_filter(rng.standard_normal((h, w)).astype(f), s)); frame = (x < M) | (x >= W-M) | (y < M) | (y >= H-M)
L = np.where(frame, 900*np.exp(.4*g(.8)+.3*g(3)), np.where((x < W/2) | (y >= H/2), 900, 12)).astype(f); L = np.stack([.7*L, L, .5*L]); z = np.full((h, w), N/2, f); z[:, :] = np.where(frame, 2+(N-5)*(x/W), N/2); T = []
def disc(cx, cy, r, v, zz):
    s = np.s_[max(int(cy-r-2)+PAD, 0):int(cy+r+3)+PAD, max(int(cx-r-2)+PAD, 0):int(cx+r+3)+PAD]; m = np.clip(r-np.hypot(x[s]-cx, y[s]-cy), 0, 1); L[(slice(None), *s)] = L[(slice(None), *s)]*(1-m)+m*np.array([.8, 1, .9], f)[:, None, None]*f(v); z[s] = np.where(m > 0, zz, z[s])
def line(cx, y0, y1, v, zz):
    s = np.s_[int(y0)+PAD:int(y1)+PAD, int(cx)-3+PAD:int(cx)+4+PAD]; m = np.clip(1.7-np.abs(x[s]-cx), 0, 1); L[(slice(None), *s)] = L[(slice(None), *s)]*(1-m)+m*np.array([.9, 1, 1], f)[:, None, None]*f(v); z[s] = np.where(m > 0, zz, z[s])
step = 64
for gy in range(M+40, H-M-30, step):
    for gx in range(M+40, W-M-30, step):
        if abs(gx-W/2) < 34 or abs(gy-H/2) < 34: continue
        low, right = gy > H/2, gx > W/2; r = rng.uniform(1.5, 8); v = 10**rng.uniform(4.2, 5.4); zz = rng.integers(2, N-3)
        if not (low and right): disc(gx, gy, r, v, zz); T.append(('glint', gx, gy, round(float(r), 1), round(float(v)), int(zz), 'lit' if not right else 'dark'))
        if low:
            zl = int((zz+N//2-1) % (N-4))+2; q = r+rng.uniform(5, 9); line(gx+q, gy-22, gy+22, 8000, zl); T.append(('line', gx+round(float(q), 1), gy, 0, 8000, zl, 'beside' if not right else 'alone'))
(out.parent/f'{out.name}.truth.json').write_text(json.dumps(T)); L = (L*np.array(made.NEUTRAL, f)[:, None, None]).astype(f)
S = np.array([.45, 1.2, 2.4, 4.5, 8, 13, 20, 30]); B = [np.stack([nd.gaussian_filter(c, s, truncate=3) for c in L]) for s in S]; events, came, n_ = [], [], 0
for k in range(N):
    r = np.clip(.45+1.7*np.abs(z-k), S[0], S[-1]-1e-3); at = np.clip(np.searchsorted(S, r, 'right')-1, 0, len(S)-2); t = ((r-S[at])/(S[at+1]-S[at])).astype(f)
    # the blur of a plane is by the depth of what lies there: smoothed over the depth map so that a glint's haze reaches past its own disc
    light = np.zeros((3, h, w), f)
    for zz in np.unique(z[~frame]).tolist():
        rr = min(max(.45+1.7*abs(zz-k), S[0]), 29.9); i = min(max(int(np.searchsorted(S, rr, 'right'))-1, 0), len(S)-2); u = (rr-S[i])/(S[i+1]-S[i]); m = (z == zz) & ~frame; part = L*m
        if zz == N/2: base = np.where(m | frame, L, np.median(L[:, m], 1)[:, None, None]) if False else L*(m | frame); part = base
        light += (1-u)*np.stack([nd.gaussian_filter(c, S[i], truncate=3) for c in part])+u*np.stack([nd.gaussian_filter(c, S[i+1], truncate=3) for c in part])
    fr = sum(b*(np.where(at == q, 1-t, 0)+np.where(at+1 == q, t, 0)).astype(f) for q, b in enumerate(B)); e = nd.binary_erosion(frame, iterations=12); light = np.where(e, fr, light)
    for tier, shutter in (('base', (25 << 16) | 10), ('highlight', (1 << 16) | 30)):
        gain = (shutter >> 16)/(shutter & 0xffff)/2.5; files = []
        for m, (ax, ay) in enumerate(made.MEMBERS):
            fh, fw = H+2*SY, W+2*SX; sig = np.empty((fh, fw), f)
            for sy in (0, 1):
                for sx in (0, 1): sig[sy::2, sx::2] = light[(0, 1, 2)[sy+sx]][np.ix_(np.arange(sy, fh, 2)-SY-ay+PAD, np.arange(sx, fw, 2)-SX-ax+PAD)]
            sig = np.maximum(sig, 0)*gain; v = sig+np.sqrt(made.GAIN*sig+made.READ**2)*noise.standard_normal(sig.shape).astype(f)+made.BLACK
            data = made._file(np.clip(np.rint(v), 0, made.WHITE).astype('<u2')); n_ += 1; name = f'mine-{n_:04}.ARW'; (out/name).write_bytes(data); files.append(dict(name=name, plane=k+1, sha256=hashlib.sha256(data).hexdigest(), group_id=f'g{k}-{tier}', member_index=m+1, members=4))
        events.append({'event': 'capture_buffered', 'data': {'target': 1000+10*k, 'tier': tier, 'exposure': {'iso': 100, 'shutter': shutter}, 'response': {'files': files}}}); came += [dict(logical_name=q['name'], sha256=q['sha256'], durable=True, ok=True) for q in files]
for n, rows in (('events.jsonl', events), ('transfer-receipts.jsonl', came)): (out/n).write_text(''.join(json.dumps(q)+'\n' for q in rows), newline='\n')
print('done', n_, len(T))
