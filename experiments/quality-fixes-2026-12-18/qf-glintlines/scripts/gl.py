"""Common: windows, the engine's layer replayed per plane, addresses. Lying master px X,Y; plane px = //2."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
import json, os, pathlib, sys, hashlib
import numpy as np, cv2, psutil
ME = pathlib.Path('G:/strehl-work/qf-glintlines'); ST = pathlib.Path('G:/strehl-work/tb3-window/store3'); REPO = pathlib.Path('C:/strehl-scratch/impl/wt/qf-glintlines')
os.environ.update(LOCALAPPDATA=str(ME/'local'), TEMP=str(ME/'tmp'), TMP=str(ME/'tmp'))
sys.path.insert(0, str(REPO/'scripts')); sys.dont_write_bytecode = True
SUBJ = dict(scarab=81.5, dragonfly=114.7, beetle=49.2)
PLACES = dict(dragonfly=[(1820,5552),(3155,4707)], scarab=[(3960,4561),(4137,4517),(3889,5698),(4143,4786),(4240,4515),(4266,4286),(4263,5029),(4100,4904),(4595,4212),(3835,5157)], beetle=[(5294,3247)])
F = np.float32
def room():
    if psutil.virtual_memory().available < 12*2**30: raise SystemExit('under 12 GB available: stopped')
class W:
    def __init__(s, name):
        s.name = name; s.dir = ST/name; s.about = json.loads((s.dir/'window.json').read_text()); s.x, s.y, s.w, s.h = s.about['rect']; s.gw, s.gh = s.about['grid']; s.fr = s.about['frames']; s.f = open(s.dir/'planes.bin', 'rb')
    def read(s, k, want=None):
        n = s.w*s.h; out = []
        for i, (at, listed, sha) in enumerate(s.fr[k]['blocks']):
            if want is not None and i not in want: continue
            s.f.seek(at)
            if listed > n: p = np.frombuffer(s.f.read(4*n), '<f4')
            else:
                b = s.f.read(2*n+8*listed); p = np.frombuffer(b, '<u2', n).astype(F)
                if listed: p[np.frombuffer(b, '<u4', listed, 2*n)] = np.frombuffer(b, '<f4', listed, 2*n+4*listed)
            out.append(p.reshape(s.h, s.w))
        return np.array(out)
    def site(s, X, Y):
        """upright place (turn 1) -> column, row of the window's plane grid."""
        # np.rot90(lying, 1): upright[i, j] = lying[j, W-1-i]
        lx, ly = 2*s.gw-1-Y, X
        return lx/2-s.x, ly/2-s.y
def taps(sg): r = int(np.ceil(3*sg)); x = np.arange(-r, r+1); k = np.exp(-x*x/2/sg/sg); return (k/k.sum()).astype(F)
def blur(a, sg): k = taps(sg); return cv2.sepFilter2D(a.astype(F), -1, k, k, borderType=cv2.BORDER_REPLICATE)
def cells(a): h, w = a.shape; return a[:h//8*8, :w//8*8].reshape(h//8, 8, w//8, 8).astype(float).mean((1, 3))
def three(a): return cv2.boxFilter(a, -1, (3, 3), normalize=False, borderType=cv2.BORDER_REPLICATE)
def grow(c, h, w):
    f = lambda n, m: np.clip((np.arange(n)-3.5)/8, 0, m-1); y, x = f(h, c.shape[0]), f(w, c.shape[1]); y0, x0 = y.astype(int), x.astype(int); y1, x1 = np.minimum(y0+1, c.shape[0]-1), np.minimum(x0+1, c.shape[1]-1); a, b = (x-x0)[None], (y-y0)[:, None]
    return (c[y0][:, x0]*(1-a)+c[y0][:, x1]*a)*(1-b)+(c[y1][:, x0]*(1-a)+c[y1][:, x1]*a)*b
k1 = taps(1.); KV = (1-2*k1[len(k1)//2]**2+(k1*k1).sum()**2)
def body(y, sub):
    h, w = y.shape; bh, bw = -(-h//16), -(-w//16); med = np.array([[np.sort(y[i*16:i*16+16, j*16:j*16+16].ravel())[y[i*16:i*16+16, j*16:j*16+16].size//2] for j in range(bw)] for i in range(bh)])
    g = np.maximum(cv2.dilate(med.astype(F), np.ones((3, 3), np.uint8)), .5*sub); f = lambda n, m: np.clip((np.arange(n)+.5-8)/16, 0, m-1); a, b = f(h, bh), f(w, bw); i0, j0 = a.astype(int), b.astype(int); i1, j1 = np.minimum(i0+1, bh-1), np.minimum(j0+1, bw-1); t, v = (b-j0)[None], (a-i0)[:, None]
    return (g[i0][:, j0]*(1-t)+g[i0][:, j1]*t)*(1-v)+(g[i1][:, j0]*(1-t)+g[i1][:, j1]*t)*v
def box(a, n): return cv2.boxFilter(a.astype(F), -1, (2*n+1,)*2, borderType=cv2.BORDER_REFLECT_101)
def big(a, n): return cv2.dilate(a.astype(F), np.ones((2*n+1,)*2, np.uint8))
class Layer:
    """the glint layer in luma: g (layer), den, core, mask, kcore, from the kept stack"""
    def __init__(s, name, light=None, R=4):
        s.name = name; s.w = W(name); s.L = np.load(ME/f'stack/{name}-l.npy', mmap_mode='r'); s.V = np.load(ME/f'stack/{name}-v.npy', mmap_mode='r'); s.Z = np.load(ME/f'stack/{name}-z.npy'); s.K = len(s.L)
        f = ME/f'stack/{name}-g.npz'
        if not f.exists():
            num = np.zeros(s.L.shape[1:]); den = num.copy()
            for k in range(s.K): g = grow(np.minimum(s.Z[k]**4, 1e30), *num.shape); num += g*s.L[k]; den += g
            np.savez(f, g=np.where(den > 0, num/np.where(den > 0, den, 1), 0).astype(F), den=den)
        z = np.load(f); s.g, s.den = z['g'], z['den']
        m = np.fromfile(s.w.dir/'whole.f32', '<f4').reshape(12, s.w.h, s.w.w) if light is None else light; s.m12 = m; s.m = .5*(m[1]+m[2])
        s.b = body(s.m, SUBJ[name]); r = lambda v: np.clip((v/s.b-4)/4, 0, 1)
        s.held = np.clip((s.m/s.b-2)/2, 0, 1); s.ask = r(np.maximum(s.m, s.g)); c = np.where(s.den > 0, s.ask*s.held, 0); s.cons = np.clip((2.5-box(s.g, R+2)/np.maximum(box(s.m, R+2), 1e-6))/.5, 0, 1); s.core = (c*s.cons).astype(F)
        s.R = R; s.mask = np.where(s.den > 0, box(big(s.core, R), R//2), 0); s.kcore = big(s.core, 1)
