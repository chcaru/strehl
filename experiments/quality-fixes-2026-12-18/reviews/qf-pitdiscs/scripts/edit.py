"""Edited copies of my own copy of the beetle's window, with their lists made to agree, so that the ENGINE folds them.
python edit.py drop <name> <planes to take out, as a-b,c-d>   |   python edit.py plant"""
import sys, json, hashlib, pathlib, shutil, os, numpy as np
S = pathlib.Path('G:/strehl-work/qf-review-pitdiscs/store'); sha = lambda b: hashlib.sha256(b).hexdigest(); A = json.load(open(S / 'beetle/window.json')); N = A['rect'][2] * A['rect'][3]
size = lambda listed: 4 * N if listed > N else 2 * N + 8 * listed
def seal(d, about):
    t = json.dumps(about).encode(); (d / 'window.json').write_bytes(t); (d / 'window.sha256').write_text(sha(t)); shutil.copy(S / 'beetle/whole.f32', d / 'whole.f32')
def drop(name, out):
    gone = set(); [gone.update(range(int(a), int(b) + 1)) for a, b in (x.split('-') for x in out.split(','))]; d = S / name; d.mkdir(); left = [f for f in A['frames'] if f['plane'] not in gone]
    end = max(f['blocks'][-1][0] + size(f['blocks'][-1][1]) for f in left)
    if end == (S / 'beetle/planes.bin').stat().st_size: os.link(S / 'beetle/planes.bin', d / 'planes.bin'); end = 0
    with open(S / 'beetle/planes.bin', 'rb') as a, open(d / 'planes.bin', 'ab') as b:
        while end: x = a.read(min(end, 1 << 26)); b.write(x); end -= len(x)
    seal(d, A | {'frames': left}); print(name, len(left), 'planes left', flush=True)
def pack(p):
    whole = p.astype(np.uint16); odd = np.flatnonzero(whole.astype(np.float32) != p).astype(np.uint32)
    return (N + 1, p.astype('<f4').tobytes()) if odd.size * 4 > N else (int(odd.size), whole.astype('<u2').tobytes() + odd.astype('<u4').tobytes() + p[odd].astype('<f4').tobytes())
def cone(shape, x, y, R, r0=12., top=15000.):
    """A round glint of radius r0 blurred by a round lens: the overlap of two discs, sampled; light is kept."""
    if R < .5: R = .5
    n = 2 * int(R + r0 + 4) + 1; g = np.arange(n) - n // 2; yy, xx = np.meshgrid(g, g, indexing='ij'); q = np.hypot(yy, xx); soft = lambda rad: np.clip(rad - q + .5, 0, 1); a, k = soft(r0) * top, soft(R); k /= k.sum()
    from scipy.signal import fftconvolve
    o = np.maximum(fftconvolve(a, k, mode='same'), 0); return o, n // 2
def plant():
    import bench
    P = json.load(open(S.parent / 'run/plant.json')); d = S / 'planted'; d.mkdir(); w = bench.Window(S / 'beetle').wide; H = 2592; tint = (.5, 1., .6); frames = []; at = 0; rng = np.random.default_rng(5)
    with open(d / 'planes.bin', 'wb') as out:
        for q, f in enumerate(A['frames']):
            add = np.zeros((H, H), np.float32)
            for s in P:
                if s['kind'] == 'hair': continue
                R = abs(q - s['plane']) * 1.0; o, h = cone(None, 0, 0, R); i, j = s['glint']
                if s['kind'] == 'rim':
                    a0, a1, b0, b1 = max(i - h, 0), min(i + h + 1, H), max(j - h, 0), min(j + h + 1, H); add[a0:a1, b0:b1] += o[a0 - i + h:a1 - i + h, b0 - j + h:b1 - j + h]
                else:
                    fi, fj = s['floor']; dist = int(round(np.hypot(fi - i, fj - j))); v = o[h, h + dist] if dist <= h else 0.; yy, xx = np.ogrid[:H, :H]; z = np.clip((160 - np.hypot(yy - fi, xx - fj)) / 50, 0, 1); add += v * (.5 - .5 * np.cos(np.pi * z)).astype(np.float32)
            p = w._read(q); hide = np.zeros((H, H), np.float32); glow = hide.copy()
            for s in P:
                if s['kind'] != 'hair': continue
                import cv2
                R = abs(q - (s['plane'] - s['nearer'])) * 1.0; n = 401; g = np.arange(n) - 200; yy, xx = np.meshgrid(g, g, indexing='ij'); u, v = yy * np.sin(s['angle']) + xx * np.cos(s['angle']), -yy * np.cos(s['angle']) + xx * np.sin(s['angle'])
                m = (np.clip(s['wide'] / 2 - np.abs(v) + .5, 0, 1) * np.clip(60 - np.abs(u) + .5, 0, 1)).astype(np.float32)
                if R >= .5: rr = int(R + 2); gg = np.arange(2 * rr + 1) - rr; d_ = np.clip(R - np.hypot(*np.meshgrid(gg, gg)) + .5, 0, 1); m = cv2.filter2D(m, -1, (d_ / d_.sum()).astype(np.float32), borderType=cv2.BORDER_CONSTANT)
                i, j = s['floor']; sl = np.s_[i - 200:i + 201, j - 200:j + 201]; hide[sl] += m; glow[sl] += m * s['light']
            hide, glow = np.rot90(hide, -1), np.rot90(glow, -1); clean = p; p = p.copy()
            for t, (dx, dy, c) in enumerate(A['sites']): e, g_ = hide[dy::2, dx::2], glow[dy::2, dx::2] * (.8, 1., .7)[c]; k_ = e > 1e-4; x = p[t] * (1 - e) + g_; p[t] = np.where(k_, np.maximum(np.round(x), 0), p[t])
            ch = (p[1] != clean[1]) | (p[2] != clean[2]); p[-1] = np.where(ch, np.maximum(clean[-1] + .1 * (p[1] + p[2] - clean[1] - clean[2]), .5), p[-1]); lying = np.rot90(add, -1); new = p.copy(); luma = 0
            for t, (dx, dy, c) in enumerate(A['sites']):
                e = lying[dy::2, dx::2] * tint[c]; m = e > .01; x = p[t] + e + rng.standard_normal(e.shape).astype(np.float32) * np.sqrt(.4 * e); new[t] = np.where(m, np.clip(np.round(x), 0, 15360 - 512), p[t])
            e = .5 * (new[1] + new[2] - p[1] - p[2]); new[-1] = np.where(np.abs(e) > 0, np.maximum(p[-1] + .2 * e, .5), p[-1]); blocks = []
            for x in new: listed, b = pack(x.ravel()); out.write(b); blocks.append([at, listed, sha(b)]); at += len(b)
            frames.append(f | {'blocks': blocks})
            if q % 30 == 0: print('plant', q, flush=True)
    seal(d, A | {'frames': frames})
if __name__ == '__main__': drop(*sys.argv[2:]) if sys.argv[1] == 'drop' else plant()
