"""`learn`: a small network taught by this stack alone. It is shown a place through planes that missed it and is asked for the plane that
did not. Then it is used where the stack ended too early and no plane was ever sharp.

    python learn.py train       W/learn.pt and the held-out score
    python learn.py use         the front of the head

Input: four planes going away from focus (p, p+3, p+6, p+9), and how far from focus the first is, for each pixel (planes).
Truth: the light of the place's own sharp plane, gathered by the depth map. Every fifth place is never trained on."""
import json
import sys
import time

import cv2
import numpy as np
import psutil
import tifffile
import torch
import torch.nn.functional as F
from torch import nn

from common import DEPTHS, W

J = json.load(open(W / 'planes/planes.json')) if (W / 'planes/planes.json').exists() else {}
DEP = tifffile.imread(DEPTHS['cyphogastra'])[0]
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
STEPS = (0, 3, 6, 9)
enc = lambda u: torch.sqrt(torch.clamp(u, min=0) / 4 / 4096)                                        # noqa: E731


class Net(nn.Module):
    def __init__(self, c=48):
        super().__init__()
        b = lambda i, o: nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.GELU(), nn.Conv2d(o, o, 3, padding=1), nn.GELU())      # noqa: E731
        self.a, self.b, self.c, self.d = b(13, c), b(c, 2 * c), b(2 * c, 4 * c), b(4 * c, 4 * c)
        self.uc, self.ub, self.ua = b(8 * c, 2 * c), b(4 * c, c), b(2 * c, c)
        self.o = nn.Conv2d(c, 3, 3, padding=1)
        nn.init.zeros_(self.o.weight)
        nn.init.zeros_(self.o.bias)

    def forward(self, x):
        up = lambda v: F.interpolate(v, scale_factor=2, mode='bilinear', align_corners=False)       # noqa: E731
        a = self.a(x)
        b = self.b(F.avg_pool2d(a, 2))
        c = self.c(F.avg_pool2d(b, 2))
        d = self.d(F.avg_pool2d(c, 2))
        c = self.uc(torch.cat([up(d), c], 1))
        b = self.ub(torch.cat([up(c), b], 1))
        return x[:, :3] + self.o(self.ua(torch.cat([up(b), a], 1)))


def depth_at(x, y, w, h):
    m = np.float32([[1 / 16, 0, (x + .5) / 16 - .5], [0, 1 / 16, (y + .5) / 16 - .5]])
    return cv2.warpAffine(DEP, m, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def data():
    t = np.load(W / 'planes/tiles.npy', mmap_mode='r')
    n = t.shape[1]
    keep = []
    for i in range(n):
        x, y, w, h = J['rects']['t%03d' % i]
        d = depth_at(x, y, w, h)
        lo = int(np.floor(d.min())) - 1
        if lo < 0 or d.max() + 24 > t.shape[0] or np.percentile(d, 98) - np.percentile(d, 2) > 14:
            continue
        v = np.array(t[lo:lo + 42, i])
        if len(v) < 42:
            v = np.concatenate([v, np.repeat(v[-1:], 42 - len(v), 0)])
        z = np.clip(d - lo, 0, 40)
        f = np.floor(z).astype(int)
        a = (z - f)[..., None]
        yy, xx = np.mgrid[0:h, 0:w]
        keep.append((v, d - lo, (v[f, yy, xx] * (1 - a) + v[f + 1, yy, xx] * a).astype(np.float32)))
    print('places', len(keep), 'of', n)
    return keep


def sample(v, z, y, p, box):
    q = np.s_[box[0]:box[0] + box[2], box[1]:box[1] + box[2]]
    x = np.concatenate([v[min(p + s, len(v) - 1)][q] for s in STEPS], -1).astype(np.float32)
    return x, (p - z[q]).astype(np.float32), y[q]


def tens(x, d, y=None):
    a = torch.cat([enc(torch.from_numpy(x)).permute(2, 0, 1), torch.from_numpy(d)[None] / 12], 0)
    return a if y is None else (a, enc(torch.from_numpy(y)).permute(2, 0, 1))


def disc(r):
    n = int(np.ceil(r)) + 1
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    k = np.clip(r + .5 - np.hypot(yy, xx), 0, 1)
    return (k / k.sum()).astype(np.float32)


def wiener(u, r, k=.004):
    p = np.zeros(u.shape[:2], np.float32)
    q = disc(r)
    p[:q.shape[0], :q.shape[1]] = q
    p = np.roll(p, (-(q.shape[0] // 2), -(q.shape[1] // 2)), (0, 1))
    P = np.fft.rfft2(p)
    return np.stack([np.fft.irfft2(np.fft.rfft2(u[..., c]) * np.conj(P) / (np.abs(P) ** 2 + k), u.shape[:2]) for c in range(3)], -1)


def score(q, y):
    f = lambda v: np.log(np.maximum(v @ np.float32([.25, .5, .25]), 1) / 4 + 60)                    # noqa: E731
    b = lambda v: cv2.GaussianBlur(f(v), (0, 0), .8) - cv2.GaussianBlur(f(v), (0, 0), 4)            # noqa: E731
    a, t = b(q.astype(np.float32))[24:-24, 24:-24], b(y.astype(np.float32))[24:-24, 24:-24]
    return np.corrcoef(a.ravel(), t.ravel())[0, 1], a.std() / t.std()


if __name__ == '__main__':
    torch.manual_seed(1)
    rng = np.random.default_rng(1)
    net = Net().to(DEV)
    if sys.argv[1] == 'train':
        K = data()
        test, train = K[::5], [k for i, k in enumerate(K) if i % 5]
        opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-4)
        steps = int(sys.argv[2]) if len(sys.argv) > 2 else 9000
        sch = torch.optim.lr_scheduler.OneCycleLR(opt, 1.2e-3, steps)
        t0 = time.time()
        for i in range(steps):
            X, Y = [], []
            for _ in range(8):
                v, z, y = train[rng.integers(len(train))]
                by, bx = rng.integers(0, 320 - 160, 2)
                x, d, yy = sample(v, z, y, int(np.median(z)) + int(rng.integers(1, 15)), (by, bx, 160))
                g = np.float32(np.exp(rng.normal(0, .25, 3)))
                x = np.maximum(x - 256, 0) * np.tile(g, 4) + 256
                yy = np.maximum(yy - 256, 0) * g + 256
                a, b = tens(x, d, yy)
                k = int(rng.integers(4))
                a, b = torch.rot90(a, k, (1, 2)), torch.rot90(b, k, (1, 2))
                if rng.random() < .5:
                    a, b = a.flip(2), b.flip(2)
                X.append(a), Y.append(b)
            X, Y = torch.stack(X).to(DEV), torch.stack(Y).to(DEV)
            P = net(X)
            hp = lambda v: v - F.avg_pool2d(v, 5, 1, 2)                                             # noqa: E731
            loss = (P - Y).abs().mean() + 2 * (hp(P) - hp(Y)).abs().mean()
            opt.zero_grad(), loss.backward(), opt.step(), sch.step()
            if i % 500 == 0:
                print(i, '%.4f' % loss.item(), '%.0f s' % (time.time() - t0), flush=True)
        torch.save(net.state_dict(), W / 'learn.pt')
        print('parameters', sum(p.numel() for p in net.parameters()), 'trained in %.0f s' % (time.time() - t0))
        print('held-out places', len(test), '  likeness r to the sharp plane, and detail energy over it (3 to 15 px)')
        print('planes off   the plane as it is      disc undone (Wiener)      learned       learned, told the wrong distance')
        keep = []
        for off in (2, 4, 6, 8, 10, 12, 14):
            S = [[], [], [], []]
            for n, (v, z, y) in enumerate(test):
                p = int(np.median(z)) + off
                x, d, yy = sample(v, z, y, p, (0, 0, 320))
                with torch.no_grad():
                    o = [(net(tens(x, dd)[None].to(DEV))[0].permute(1, 2, 0).cpu().numpy()) ** 2 * 4096 * 4 for dd in (d, np.full_like(d, 1.))]
                S[0].append(score(x[..., :3], yy)), S[1].append(score(np.maximum(wiener(x[..., :3], 1.75 * off), 0), yy))
                S[2].append(score(o[0], yy)), S[3].append(score(o[1], yy))
                if off in (4, 8, 12) and n < 6:
                    keep.append((n, off, x[..., :3], o[0], yy))
            print('%6d      ' % off + '      '.join('%.2f  %.2f      ' % tuple(np.median(s, 0)) for s in S), flush=True)
        np.save(W / 'learn-samples.npy', np.array([np.stack(k[2:]) for k in keep], np.float32))
        json.dump([(k[0], k[1]) for k in keep], open(W / 'learn-samples.json', 'w'))
    else:
        net.load_state_dict(torch.load(W / 'learn.pt', map_location=DEV, weights_only=True))
    v = np.load(W / 'planes/front.npy', mmap_mode='r')
    x = np.concatenate([np.array(v[s]) for s in STEPS], -1).astype(np.float32)
    H, Wd = x.shape[0] // 8 * 8, x.shape[1] // 8 * 8
    x = x[:H, :Wd]
    res = {}
    with torch.no_grad():
        for off in (3, 6, 9, 12, 15):
            out = np.zeros((H, Wd, 3), np.float32)
            for y0 in range(0, H, 512):
                a, b = max(0, y0 - 64), min(H, y0 + 576)
                q = net(tens(x[a:b], np.full((b - a, Wd), off, np.float32))[None].to(DEV))[0].permute(1, 2, 0).cpu().numpy()
                out[y0:min(y0 + 512, H)] = q[y0 - a:min(y0 + 512, H) - a]
            res['o%d' % off] = (np.maximum(out, 0) ** 2 * 4096 * 4).astype(np.float32)
    np.savez(W / 'learn-front.npz', p0=x[..., :3], **res)
    if DEV == 'cuda':
        print('peak card %.1f GB' % (torch.cuda.max_memory_allocated() / 2 ** 30))
    print('peak of this process %.1f GB' % (psutil.Process().memory_info().peak_wset / 2 ** 30))
