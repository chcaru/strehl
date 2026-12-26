"""The search, in the green mean alone and on the merge's grid (a sample is 2 x 2 px): today's merge of that channel with every plane's weight times a factor of mine. Everything lies as the file lies."""
import json, numpy as np, torch, torch.nn.functional as N
from common import OUT
torch.set_grad_enabled(False); torch.set_num_threads(8); T = torch.from_numpy; K5 = torch.tensor([1., 4, 6, 4, 1]) / 16
def conv(a, s): x = N.pad(a[:, None], (2, 2, 2, 2), mode='replicate'); x = N.conv2d(x, K5.view(1, 1, 1, 5), stride=(1, s)); return N.conv2d(x, K5.view(1, 1, 5, 1), stride=(s, 1))[:, 0]
def reduce(a): return conv(a, 2)
def smooth(a): return conv(a, 1)
def up1(a, n): b = torch.cat([a[..., :1], a, a[..., -1:]], -1); o = a.new_empty(a.shape[:-1] + (n,)); o[..., 0::2] = (.125 * b[..., :-2] + .75 * b[..., 1:-1] + .125 * b[..., 2:])[..., :(n + 1) // 2]; o[..., 1::2] = (.5 * (b[..., 1:-1] + b[..., 2:]))[..., :n // 2]; return o
def expand(a, sh): return up1(up1(a, sh[1]).transpose(-1, -2).contiguous(), sh[0]).transpose(-1, -2).contiguous()
class Stack:
    """One file of planes, a plane read when it is asked for: a mapped file would count as this program's memory."""
    def __init__(s, f): a = np.load(f, mmap_mode='r'); s.f, s.at, s.shape = f, a.offset, a.shape; s.one = int(np.prod(a.shape[1:]))
    def __len__(s): return s.shape[0]
    def __getitem__(s, q): return T(np.fromfile(s.f, np.float32, s.one, offset=s.at + 4 * s.one * q).reshape(s.shape[1:]))
class Held(dict):
    def __init__(s, D): s.D = D
    def __missing__(s, k): s[k] = T(np.load(s.D / f'held{k}.npy')); return s[k]
class Green:
    def __init__(s, W, light=False):
        s.D = OUT / W; s.g = [Stack(s.D / f'g{k}.npy') for k in range(7)]; s.sh = [tuple(np.load(s.D / f'level{k}.npy', mmap_mode='r').shape[1:]) for k in range(8)]; s.n = len(s.g[0]); s.W = W
        s.w = [Stack(s.D / f'w{k}.npy') for k in range(8)]; s.level = [T(np.load(s.D / f'level{k}.npy', mmap_mode='c')[4].copy()) for k in range(8)]; s.mean = [T(np.load(s.D / f'mean{k}.npy', mmap_mode='c')[4].copy()) for k in range(8)]
        s.b = [T(np.load(s.D / f'chosen{k}.npy')) if (s.D / f'chosen{k}.npy').exists() else torch.ones(s.sh[k]) for k in range(8)]; s.held = Held(s.D)
        if light: return
        s.lo = torch.full(s.sh[0], 1e9); s.hi = -s.lo; s.T = torch.zeros(s.sh[0]); s.at = s.T.clone(); few = []
        for q in range(s.n):                                  # the darkest and the brightest plane; the brightest under a blur of one sample, and which it is; the middle plane, of 24
            a = s.g[0][q]; s.lo = torch.minimum(s.lo, a); s.hi = torch.maximum(s.hi, a); b = smooth(a[None])[0]; k = b > s.T; s.T[k] = b[k]; s.at[k] = q; q % max(s.n // 24, 1) or few.append(a)
        s.mid = torch.stack(few).median(0).values; s.held[3]; s.held[4]
    def up(s, a, j, k):                                       # [.., h, w] from size j to size k, a finer one (or down to a larger)
        a = a if a.dim() == 3 else a[None]
        for q in range(j, k, -1): a = expand(a, s.sh[q - 1])
        for q in range(j, k): a = reduce(a)
        return a
    def lap(s, q, k): return s.g[k][q] - expand(s.g[k + 1][q][None], s.sh[k])[0]
    def merge(s, factor, sizes=(0, 1, 2, 3, 4, 5), least=1e-30, levels=None):
        """factor(q, k) -> the plane's factor at size k, or None for 1. Where nobody is let in, today's level."""
        L = list(s.level)
        for k in sizes:
            num = torch.zeros(s.sh[k], dtype=torch.float64); den = num.clone()
            for q in range(s.n): f = factor(q, k); v = s.w[k][q].double() * (1 if f is None else f.double()); num += v * s.lap(q, k); den += v
            t = torch.where(den > least, s.mean[k] + s.b[k] * (num / den.clamp(min=1e-300) - s.mean[k]), s.level[k].double()); L[k] = t.float()
        return L
    def total(s, L):
        a = L[7]
        for k in range(6, -1, -1): a = expand(a[None], s.sh[k])[0] + L[k]
        return a
    def light(s, L): return torch.minimum(torch.maximum(s.total(L), s.lo), s.hi)
def upright(a): return np.rot90(np.asarray(a), 1)
def area(v, i, j, r=8, third=None): c = v[i - r:i + r, j - r:j + r]; return int((c > (np.percentile(c, 99) if third is None else third) / 3).sum())
def glints(W): return json.load(open(OUT / f'ref/{W}-glints.json'))
class Judge:
    """Quick figures on the grid: areas (4 px a sample) over the own plane's, tops over today's."""
    def __init__(s, G): s.G = G; s.P = glints(G.W); s.now = upright(G.light(G.level)); s.S = np.array([area(upright(G.g[0][p['plane']]), p['i'] // 2, p['j'] // 2) for p in s.P]); s.T = s.tops(s.now); X = {(p['x'], p['y']) for p in s.P}; s.t13 = [(o['y'] - 3916, o['x'] - 3584, o['plane']) for o in json.load(open(OUT / 'ref/thirteen.json'))] if G.W == 'scarab' else []; s.S13 = [area(upright(G.g[0][q]), i // 2, j // 2) for i, j, q in s.t13]
    def tops(s, v): return np.array([v[p['i'] // 2 - 2:p['i'] // 2 + 3, p['j'] // 2 - 2:p['j'] // 2 + 3].max() for p in s.P])
    def tell(s, name, v):
        v = upright(v); a = np.array([area(v, p['i'] // 2, p['j'] // 2) for p in s.P]) / np.maximum(s.S, 1); t = s.tops(v) / s.T; c = [area(v, i // 2, j // 2) / S for (i, j, q), S in zip(s.t13, s.S13)]
        print('%-26s area all: %.2f %.2f %.2f, over 1.5 %.2f | tops: least %.2f, under 0.9 %d of %d | thirteen %s' % (name, *np.quantile(a, (.1, .5, .9)), (a > 1.5).mean(), t.min(), (t < .9).sum(), len(t), np.round(c, 1)), flush=True); return a, t
