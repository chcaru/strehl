"""Learned lane, shared pieces: masters, the train/test split, the noise map, the network, tiled inference,
spectra and the held-out risk.

Conventions. A master is the engine's float linear BT.709 picture, (H, W, 3). X is the half folded from the
odd planes, Y the half folded from the even planes (independent sensor noise; they also differ by focus
sampling, selection and lamp level, which the scores count against every estimator alike).

Split in space: the picture is cut into 1024 px blocks; block (by, bx) is a TEST block when
(by + bx) % 3 == 0, a TRAIN block otherwise. Training crops lie wholly inside train blocks; every score is
read on 256 px tiles wholly inside test blocks.

Noise map: D = X - Y, high-passed by removing its 9 x 9 box mean (lamp level and placement differences are
smooth), squared, box-averaged over 33 x 33 and halved: the variance of one half per channel. It is smooth
over 1089 pixels, so it tells the network how noisy a neighbourhood is, not what the target pixel is.

The network is bias-free (Mohan et al. 2020): every convolution has no bias, so f(a x, a s) = a f(x, s) for
a > 0. Exposure, units and the fold's scale therefore cannot matter, and the network has no constant it
could paint onto an empty input.
"""
import json
import math
import pathlib

import numpy as np
import tifffile
import torch
import torch.nn as nn
import torch.nn.functional as F

BLOCK = 1024
TILE = 256
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))
RING_EDGES = np.round(np.arange(0.02, 0.5001, 0.02), 4)
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
DEV = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
SCRATCH = pathlib.Path('C:/strehl-scratch/frontier/learned')


# ---------------------------------------------------------------- masters and the split
def load(path):
    if str(path).endswith('.npy'):
        return np.ascontiguousarray(np.load(str(path))[..., :3], dtype=np.float32)
    a = tifffile.imread(str(path))
    if a.ndim == 3 and a.shape[0] in (3, 4) and a.shape[-1] not in (3, 4):
        a = np.moveaxis(a, 0, -1)
    a = np.ascontiguousarray(a[..., :3], dtype=np.float32)
    return a


def to_t(a, dev=DEV):
    """(H, W, 3) numpy -> (3, H, W) float32 tensor on the device."""
    return torch.from_numpy(np.ascontiguousarray(np.moveaxis(a, -1, 0))).to(dev)


def to_n(t):
    return np.moveaxis(t.detach().float().cpu().numpy(), 0, -1)


def blocks(shape):
    """-> (train blocks, test blocks), each a list of (y0, x0)."""
    H, W = shape[:2]
    tr, te = [], []
    for by in range(H // BLOCK):
        for bx in range(W // BLOCK):
            (te if (by + bx) % 3 == 0 else tr).append((by * BLOCK, bx * BLOCK))
    return tr, te


def test_tiles(shape):
    out = []
    for y0, x0 in blocks(shape)[1]:
        for j in range(BLOCK // TILE):
            for i in range(BLOCK // TILE):
                out.append((y0 + j * TILE, x0 + i * TILE))
    return out


def box(t, k):
    """Box mean of odd size k over the last two axes, reflect-padded. t: (C, H, W) or (B, C, H, W)."""
    lead = t.dim() == 3
    if lead:
        t = t[None]
    p = k // 2
    t = F.avg_pool2d(F.pad(t, (p, p, p, p), mode='reflect'), k, stride=1)
    return t[0] if lead else t


def noise_map_mean(x, y, hp=9, win=33, floor=None):
    """First attempt (kept for the record): box mean of the squared high-passed half-difference. Not robust:
    where the halves differ by picture (glints, a different plane elected) it reads that as noise."""
    out = torch.empty_like(x)
    H = x.shape[1]
    step = 2048
    pad = win + hp
    for y0 in range(0, H, step):
        a, b = max(0, y0 - pad), min(H, y0 + step + pad)
        d = x[:, a:b] - y[:, a:b]
        d = d - box(d, hp)
        v = box(d * d, win) * (0.5 * hp * hp / (hp * hp - 1.0))
        out[:, y0:y0 + step] = v[:, y0 - a:y0 - a + min(step, H - y0)].sqrt()
    if floor is None:
        floor = float(out.reshape(3, -1)[:, ::997].median()) * 1e-3
    return out.clamp_min(floor)


def highpass_diff(x, y, hp=9):
    """x - y minus its hp x hp box mean (lamp level and placement differences are smooth), in strips."""
    out = torch.empty_like(x)
    H = x.shape[1]
    step = 2048
    for y0 in range(0, H, step):
        a, b = max(0, y0 - hp), min(H, y0 + step + hp)
        d = x[:, a:b] - y[:, a:b]
        d = d - box(d, hp)
        out[:, y0:y0 + step] = d[:, y0 - a:y0 - a + min(step, H - y0)]
    return out


def _blocks_of(t, blk):
    """(H, W) -> (h, w, blk * blk) of the whole blocks."""
    H, W = t.shape
    h, w = H // blk, W // blk
    return t[:h * blk, :w * blk].reshape(h, blk, w, blk).permute(0, 2, 1, 3).reshape(h, w, blk * blk)


def level_floor(d, yl, blk=16):
    """The level r at which the level-independent noise (read noise) equals the level-dependent noise, from
    the pair itself: per 16 px block the robust variance of the green half-difference against the block's
    level; in 16 level bins under the median level the lower quartile of the variance (the smoothest, most
    averaged blocks); a straight line v = a (level + r)."""
    v = _blocks_of(d[1] ** 2, blk).median(-1).values.flatten() / 0.4549
    m = _blocks_of(yl, blk).mean(-1).flatten()
    med = m.median()
    ok = m < med
    v, m = v[ok], m[ok]
    order = m.argsort()
    n = len(order) // 16
    mm = torch.stack([m[order[i * n:(i + 1) * n]].median() for i in range(16)]).double()
    vv = torch.stack([torch.quantile(v[order[i * n:(i + 1) * n]][::max(1, n // 4000)], 0.25) for i in range(16)]).double()
    A = torch.stack([mm, torch.ones_like(mm)], 1)
    sol = torch.linalg.lstsq(A, vv[:, None]).solution[:, 0]
    a, b = float(sol[0]), float(sol[1])
    r = b / a if a > 0 else float(med)
    return float(min(max(r, 1e-3 * float(med)), float(med)))


def noise_map(x, y, floor=None, hp=9, blk=16, d=None, r=None, info=None):
    """Per-channel noise sd of ONE half from the two halves. Model: variance = k (Yl + r), Yl the luminance
    of the half-mean (3 x 3 box, so a glint's own shot noise is followed pixel by pixel), r the read-noise
    level (level_floor), k per channel and per 16 x 16 block: the ROBUST scale of the high-passed
    half-difference there (median of d^2 / (Yl + r), / 0.4549 / 2), smoothed 3 x 3 over blocks and
    interpolated. A glint or a different elected plane in up to half of a block does not move k; how many
    planes the fold averaged there does (that is what k is for). (3, H, W) tensors -> (3, H, W)."""
    if d is None:
        d = highpass_diff(x, y, hp)
    _, H, W = d.shape
    w3 = torch.tensor(LUMA, device=x.device)
    yl = torch.zeros(H, W, device=x.device)
    for c in range(3):
        yl += w3[c] * 0.5 * (x[c] + y[c])
    yl = box(yl[None], 3)[0].clamp_min(0)
    if r is None:
        r = level_floor(d, yl, blk)
    if info is not None:
        info['r'] = r
    yl += r
    h, w = H // blk, W // blk
    k = torch.empty(3, h, w, device=d.device)
    for c in range(3):
        k[c] = _blocks_of(d[c] ** 2 / yl, blk).median(-1).values
    k = k * (1.0 / 0.4549 / 2.0 * hp * hp / (hp * hp - 1.0))
    k = box(k, 3)
    k = F.interpolate(k[None], size=(h * blk, w * blk), mode='bilinear', align_corners=False)[0]
    if (h * blk, w * blk) != (H, W):
        k = F.pad(k[None], (0, W - w * blk, 0, H - h * blk), mode='replicate')[0]
    s = (k * yl[None]).sqrt()
    if floor is None:
        floor = float(s.reshape(3, -1)[:, ::997].median()) * 1e-3
    return s.clamp_min(floor)


def mismatch(x, y, s, lo=4.0, hi=6.0, hp=9, d=None):
    """Where the halves differ by more than their noise allows (glints that change from plane to plane, a
    different plane elected, hot photosites): 0 = agree, 1 = differ. z = |high-passed x - y| / (sqrt 2 s),
    largest channel, rms over 3 x 3; ramp from lo to hi; grown by 4 px and feathered. For Gaussian noise the
    chance of z > 4 over nine pixels is far below 1e-9, so the mask does not select on the noise itself.
    (3, H, W) tensors -> (H, W)."""
    if d is None:
        d = highpass_diff(x, y, hp)
    z2 = ((d / (math.sqrt(2.0) * s)) ** 2).amax(0)
    z = box(z2[None], 3)[0].sqrt()
    g = ((z - lo) / (hi - lo)).clamp(0, 1)
    g = F.max_pool2d(g[None, None], 9, stride=1, padding=4)[0, 0]
    return box(g[None], 5)[0]


# ---------------------------------------------------------------- networks
class BFNet(nn.Module):
    """Bias-free residual CNN. Input: picture (3) and noise sd (3). Output: picture + correction."""

    def __init__(self, ch=48, depth=10, cin=6):
        super().__init__()
        layers = [nn.Conv2d(cin, ch, 3, padding=1, bias=False), nn.ReLU(inplace=True)]
        for _ in range(depth - 2):
            layers += [nn.Conv2d(ch, ch, 3, padding=1, bias=False), nn.ReLU(inplace=True)]
        layers += [nn.Conv2d(ch, 3, 3, padding=1, bias=False)]
        self.net = nn.Sequential(*layers)
        self.cin = cin
        self.rf = depth                      # receptive-field radius in pixels
        nn.init.zeros_(self.net[-1].weight)  # starts as the identity

    def forward(self, x, s):
        inp = torch.cat([x, s], 1) if self.cin == 6 else x
        return x + self.net(inp)


class BFUNet(nn.Module):
    """Bias-free two-scale U-Net (wider context for the low band). Same contract as BFNet."""

    def __init__(self, ch=32, cin=6):
        super().__init__()

        def blk(a, b, n=2):
            layers = []
            for i in range(n):
                layers += [nn.Conv2d(a if i == 0 else b, b, 3, padding=1, bias=False), nn.ReLU(inplace=True)]
            return nn.Sequential(*layers)
        self.e0 = blk(cin, ch)
        self.e1 = blk(ch, 2 * ch)
        self.e2 = blk(2 * ch, 4 * ch, 3)
        self.d1 = blk(4 * ch + 2 * ch, 2 * ch)
        self.d0 = blk(2 * ch + ch, ch)
        self.out = nn.Conv2d(ch, 3, 3, padding=1, bias=False)
        self.cin = cin
        self.rf = 40
        nn.init.zeros_(self.out.weight)

    def forward(self, x, s):
        inp = torch.cat([x, s], 1) if self.cin == 6 else x
        a = self.e0(inp)
        b = self.e1(F.avg_pool2d(a, 2))
        c = self.e2(F.avg_pool2d(b, 2))
        b2 = self.d1(torch.cat([F.interpolate(c, scale_factor=2, mode='bilinear', align_corners=False), b], 1))
        a2 = self.d0(torch.cat([F.interpolate(b2, scale_factor=2, mode='bilinear', align_corners=False), a], 1))
        return x + self.out(a2)


def make(kind):
    if kind == 'cnn':
        return BFNet()
    if kind == 'cnn-blind':
        return BFNet(cin=3)
    if kind == 'cnn-small':
        return BFNet(ch=32, depth=8)
    if kind == 'unet':
        return BFUNet()
    raise SystemExit('kind: cnn | cnn-blind | cnn-small | unet')


def save_model(path, model, kind, meta):
    torch.save({'kind': kind, 'state': model.state_dict(), 'meta': meta}, str(path))


def load_model(path):
    d = torch.load(str(path), map_location=DEV)
    m = make(d['kind']).to(DEV)
    m.load_state_dict(d['state'])
    m.eval()
    return m, d


@torch.no_grad()
def apply_net(model, x, s, tile=1024, pad=48, half=True):
    """Tiled inference over a (3, H, W) picture with its noise map; each tile is scaled into noise units by
    its own median noise sd (exact for a bias-free network) so half precision is safe."""
    _, H, W = x.shape
    out = torch.empty_like(x)
    for y0 in range(0, H, tile):
        for x0 in range(0, W, tile):
            a, b = max(0, y0 - pad), min(H, y0 + tile + pad)
            c, d = max(0, x0 - pad), min(W, x0 + tile + pad)
            xs, ss = x[:, a:b, c:d], s[:, a:b, c:d]
            # the U-Net needs sizes divisible by 4
            hh, ww = xs.shape[1], xs.shape[2]
            ph, pw = (-hh) % 4, (-ww) % 4
            if ph or pw:
                xs = F.pad(xs[None], (0, pw, 0, ph), mode='reflect')[0]
                ss = F.pad(ss[None], (0, pw, 0, ph), mode='reflect')[0]
            scale = ss.median().clamp_min(1e-20)
            with torch.autocast('cuda', dtype=torch.float16, enabled=half and DEV.type == 'cuda'):
                z = model((xs / scale)[None], (ss / scale)[None])[0].float() * scale
            z = z[:, :hh, :ww]
            out[:, y0:min(H, y0 + tile), x0:min(W, x0 + tile)] = z[:, y0 - a:y0 - a + min(tile, H - y0),
                                                                    x0 - c:x0 - c + min(tile, W - x0)]
    return out


# ---------------------------------------------------------------- spectra on test tiles
_setup = {}


def spec_setup(n=TILE):
    if n in _setup:
        return _setup[n]
    f = np.fft.fftfreq(n)
    fy, fx = f[:, None], f[None, :]
    fr = np.hypot(fy, fx)
    axis = (np.abs(fy) < 1.5 / n) | (np.abs(fx) < 1.5 / n)
    band = np.full(fr.shape, -1, int)
    for k, (lo, hi) in enumerate(BANDS):
        band[(fr >= lo) & (fr < hi) & ~axis] = k
    ring = np.digitize(fr, RING_EDGES) - 1
    ring[(fr < RING_EDGES[0]) | (fr >= RING_EDGES[-1]) | axis] = -1
    hann = np.outer(np.hanning(n), np.hanning(n))
    _setup[n] = dict(band=band, ring=ring, hann=hann, wE=float((hann ** 2).sum()), nb=len(BANDS), nr=len(RING_EDGES) - 1)
    return _setup[n]


def tile_ft(img, tiles, ref_mean=None, n=TILE):
    """img (H, W) -> windowed FFTs (ntiles, n, n) of (tile - mean) and the tile means. With ref_mean the given
    means are removed instead (so differences of pictures keep their level difference out of the DC bin
    only through the window, as bands.py does with the pair's common mean)."""
    s = spec_setup(n)
    st = np.stack([img[y:y + n, x:x + n] for y, x in tiles]).astype(np.float64)
    m = st.mean((1, 2)) if ref_mean is None else ref_mean
    return np.fft.fft2((st - m[:, None, None]) * s['hann']), m


def by_label(lbl, vals, k):
    flat = lbl.ravel()
    ok = flat >= 0
    out = np.zeros((vals.shape[0], k))
    for t in range(vals.shape[0]):
        out[t] = np.bincount(flat[ok], vals[t].ravel()[ok], minlength=k)[:k]
    return out


def spectra(pics, tiles, n=TILE):
    """pics: dict name -> (H, W) luminance picture. -> dict with per-tile, per-band and per-ring sums of the
    auto power of every picture and the real cross power of every pair, plus the difference power of every
    pair (|F(a - b)|^2), all in raw units (divide by level^2 for contrast), and tile means of the first."""
    s = spec_setup(n)
    names = list(pics)
    ft = {}
    first_m = None
    for k in names:
        ft[k], m = tile_ft(pics[k], tiles, None, n)
        if first_m is None:
            first_m = m
    norm = s['wE'] * n * n
    out = {'level': first_m, 'names': names}
    for i, a in enumerate(names):
        pa = np.abs(ft[a]) ** 2 / norm
        out['auto', a] = (by_label(s['band'], pa, s['nb']), by_label(s['ring'], pa, s['nr']))
        for b in names[i + 1:]:
            c = (ft[a] * np.conj(ft[b])).real / norm
            d = np.abs(ft[a] - ft[b]) ** 2 / norm
            out['cross', a, b] = (by_label(s['band'], c, s['nb']), by_label(s['ring'], c, s['nr']))
            out['diff', a, b] = (by_label(s['band'], d, s['nb']), by_label(s['ring'], d, s['nr']))
    return out


def luma(a):
    """(H, W, 3) numpy or (3, H, W) tensor -> (H, W) numpy BT.709 luminance."""
    if isinstance(a, torch.Tensor):
        w = torch.tensor(LUMA, device=a.device)[:, None, None]
        return (a * w).sum(0).cpu().numpy()
    return a @ LUMA


def get(sp, kind, a, b=None, which=0):
    if kind == 'auto':
        return sp['auto', a][which]
    key = (kind, a, b) if (kind, a, b) in sp else (kind, b, a)
    return sp[key][which]


def strata(level, ground_frac=0.02):
    """Tile strata by tone from the tile means of the input: ground (under ground_frac of the 90th percentile
    of tile means), then dark / mid / bright thirds of the rest."""
    ref = np.percentile(level, 90)
    g = level < ground_frac * ref
    sub = np.where(~g)[0]
    order = sub[np.argsort(level[sub])]
    k = len(order) // 3
    st = {'ground': np.where(g)[0], 'dark': order[:k], 'mid': order[k:2 * k], 'bright': order[2 * k:], 'subject': sub}
    return st


def dump(path, obj):
    def conv(o):
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        raise TypeError(type(o))
    pathlib.Path(path).write_text(json.dumps(obj, default=conv, indent=1))
