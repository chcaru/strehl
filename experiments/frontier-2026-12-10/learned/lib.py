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

The network is bias-free (Mohan et al. 2020) and works in noise units: z = x + s~ net(x / s~, rho), s~ a
smooth noise sd map made from the input and the pair's block scale, rho the pixel's own noise sd over s~
(the reference a bias-free network needs to know where one noise sd is); the network reads x / s~ with its
local mean removed (net_input). The whole map is unchanged when
picture and noise are scaled together, and a change of noise level enters through s~ alone.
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


def level_of(x):
    """Luminance of a picture, 3 x 3 box, floored at 0: the level its shot noise follows. (3, H, W) or
    (B, 3, H, W) -> (H, W) or (B, 1, H, W)."""
    w3 = torch.tensor(LUMA, device=x.device)
    if x.dim() == 3:
        yl = (x * w3[:, None, None]).sum(0)
        return box(yl[None], 3)[0].clamp_min(0)
    yl = (x * w3[None, :, None, None]).sum(1, keepdim=True)
    return box(yl, 3).clamp_min(0)


def noise_model(x, y, hp=9, blk=16, d=None, r=None):
    """The noise of ONE half from the two halves, as a model: variance = k (level + r).
    level = luminance, r = the read-noise level (level_floor), k per channel and per 16 x 16 block: the
    ROBUST scale of the high-passed half-difference there (median of d^2 / (level + r), / 0.4549 / 2),
    smoothed 3 x 3 over blocks and interpolated. A glint or a different elected plane in up to half of a
    block does not move k; how many planes the fold averaged there does (that is what k is for).
    k is smooth (a median over 256 pixels, then smoothed): it carries no pixel of either half.
    -> k (3, H, W), r."""
    if d is None:
        d = highpass_diff(x, y, hp)
    _, H, W = d.shape
    yl = level_of(0.5 * (x + y)) if x.shape[1] * x.shape[2] < 3e7 else None
    if yl is None:                              # large pictures: by channel, to hold less memory
        w3 = torch.tensor(LUMA, device=x.device)
        yl = torch.zeros(H, W, device=x.device)
        for c in range(3):
            yl += w3[c] * 0.5 * (x[c] + y[c])
        yl = box(yl[None], 3)[0].clamp_min(0)
    if r is None:
        r = level_floor(d, yl, blk)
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
    return k.clamp_min(float(k.reshape(3, -1)[:, ::997].median()) * 1e-6), r


def sd_from(x, k, r):
    """Noise sd map for a picture from the model: sqrt(k (level_of(x) + r)). The level is taken from the
    picture the map is FOR, never from the other half: a map that held the other half's pixels would hand
    the network its training target (the first version did, through a 3 x 3 box of the half-mean, and the
    synthetic control caught it: the score from the other half read far below the true error)."""
    return (k * (level_of(x) + r)).sqrt()


def noise_map(x, y, floor=None, hp=9, blk=16, d=None, r=None, info=None):
    """Symmetric noise sd map of one half, level from the half-mean. For masks and diagnostics only: never
    a network input (see sd_from)."""
    k, r = noise_model(x, y, hp, blk, d, r)
    if info is not None:
        info['r'] = r
    w3 = torch.tensor(LUMA, device=x.device)
    yl = torch.zeros(x.shape[1], x.shape[2], device=x.device)
    for c in range(3):
        yl += w3[c] * 0.5 * (x[c] + y[c])
    yl = box(yl[None], 3)[0].clamp_min(0) + r
    return (k * yl[None]).sqrt()


def mismatch(x, y, s, lo=4.0, hi=6.0, hp=9, d=None, grow=4):
    """Where the halves differ by more than their noise allows (glints that change from plane to plane, a
    different plane elected, hot photosites): 0 = agree, 1 = differ. z = |high-passed x - y| / (sqrt 2 s),
    largest channel, rms over 3 x 3; ramp from lo to hi; grown by `grow` px and feathered (4 px to classify
    pixels; GUARD = 14 px, the receptive field more, where the network is trained and allowed to act: no
    pixel it changes has a mismatch in view). For Gaussian noise the
    chance of z > 4 over nine pixels is far below 1e-9, so the mask does not select on the noise itself.
    (3, H, W) tensors -> (H, W)."""
    if d is None:
        d = highpass_diff(x, y, hp)
    z2 = ((d / (math.sqrt(2.0) * s)) ** 2).amax(0)
    z = box(z2[None], 3)[0].sqrt()
    g = ((z - lo) / (hi - lo)).clamp(0, 1)
    g = F.max_pool2d(g[None, None], 2 * grow + 1, stride=1, padding=grow)[0, 0]
    return box(g[None], 5)[0]


GUARD = 14     # px: the mask grown by the receptive field, for the loss and for the guard in use


# ---------------------------------------------------------------- networks
def smooth_sd(x, k, r, n=33):
    """The normaliser: sqrt(k (level + r)) with the level = luminance of x under an n x n box (wider than
    the network's receptive field). A function of the input picture and of the smooth block scale k only.
    x: (3, H, W); k: (3, H, W) -> (3, H, W)."""
    w3 = torch.tensor(LUMA, device=x.device)
    yl = (x * w3[:, None, None]).sum(0)
    yl = box(yl[None], n)[0].clamp_min(0) + r
    return (k * yl[None]).sqrt()


def rho_of(x, k, r, st):
    """The reference channel: the pixel's own noise sd (level under a 3 x 3 box) over the smooth s~. About 1
    everywhere, above 1 on a bright texel. It is the same for the three channels (k cancels). -> (1, H, W)."""
    return (sd_from(x, k, r)[1:2] / st[1:2])


MEAN_BOX = 33


def net_input(u, rho):
    """What the network reads: the picture in noise units with its local mean (33 px box) removed, and the
    reference channel. Still linear in the picture. Without this a smooth, clean region is a constant of
    several hundred noise units, a bias-free network's features scale with it, and training never leaves the
    identity (the dense chunk: held-out loss 2.7189 against 2.7189 for no correction after 6000 steps).
    u: (3, h, w) or (B, 3, h, w); rho likewise with 1 channel."""
    return torch.cat([u - box(u, MEAN_BOX), rho], -3)


class BFNet(nn.Module):
    """Bias-free CNN (Mohan et al. 2020). Input: the picture in noise units, u = x / s~ (3 channels), and
    the reference channel rho (1 channel, about 1): with no bias anywhere a network cannot know where "one
    noise sd" is, and rho is what it measures the picture against (its thresholds are weights on rho).
    Output: the correction in noise units."""

    def __init__(self, ch=48, depth=10):
        super().__init__()
        layers = [nn.Conv2d(4, ch, 3, padding=1, bias=False), nn.ReLU(inplace=True)]
        for _ in range(depth - 2):
            layers += [nn.Conv2d(ch, ch, 3, padding=1, bias=False), nn.ReLU(inplace=True)]
        layers += [nn.Conv2d(ch, 3, 3, padding=1, bias=False)]
        self.net = nn.Sequential(*layers)
        self.rf = depth                      # receptive-field radius in pixels
        nn.init.zeros_(self.net[-1].weight)  # starts as the identity (zero correction)

    def forward(self, u):
        return self.net(u)


class BFUNet(nn.Module):
    """Bias-free two-scale U-Net (wider context for the low band). Same contract as BFNet."""

    def __init__(self, ch=32):
        super().__init__()

        def blk(a, b, n=2):
            layers = []
            for i in range(n):
                layers += [nn.Conv2d(a if i == 0 else b, b, 3, padding=1, bias=False), nn.ReLU(inplace=True)]
            return nn.Sequential(*layers)
        self.e0 = blk(4, ch)
        self.e1 = blk(ch, 2 * ch)
        self.e2 = blk(2 * ch, 4 * ch, 3)
        self.d1 = blk(4 * ch + 2 * ch, 2 * ch)
        self.d0 = blk(2 * ch + ch, ch)
        self.out = nn.Conv2d(ch, 3, 3, padding=1, bias=False)
        self.rf = 40
        nn.init.zeros_(self.out.weight)

    def forward(self, u):
        a = self.e0(u)
        b = self.e1(F.avg_pool2d(a, 2))
        c = self.e2(F.avg_pool2d(b, 2))
        b2 = self.d1(torch.cat([F.interpolate(c, scale_factor=2, mode='bilinear', align_corners=False), b], 1))
        a2 = self.d0(torch.cat([F.interpolate(b2, scale_factor=2, mode='bilinear', align_corners=False), a], 1))
        return self.out(a2)


def make(kind):
    if kind == 'cnn':
        return BFNet()
    if kind == 'cnn-small':
        return BFNet(ch=32, depth=8)
    if kind == 'cnn-big':
        return BFNet(ch=64, depth=14)
    if kind == 'unet':
        return BFUNet()
    raise SystemExit('kind: cnn | cnn-small | cnn-big | unet')


def save_model(path, model, kind, meta):
    torch.save({'kind': kind, 'state': model.state_dict(), 'meta': meta, 'input': 'mean-removed'}, str(path))


def load_model(path):
    d = torch.load(str(path), map_location=DEV)
    m = make(d['kind']).to(DEV)
    m.load_state_dict(d['state'])
    m.eval()
    # models named *-v3.pt were trained before the local mean was removed from the input (butterfly, scarab)
    m.mean_removed = not str(path).endswith('-v3.pt')
    return m, d


@torch.no_grad()
def apply_net(model, x, st, rho, tile=1024, pad=48):
    """z = x + s~ net(x / s~, rho), tiled, float32 (linear masters span six decades between a glint and the
    noise: half precision overflows in noise units and is too coarse in level units).
    x, st: (3, H, W); rho: (1, H, W)."""
    _, H, W = x.shape
    out = torch.empty_like(x)
    for y0 in range(0, H, tile):
        for x0 in range(0, W, tile):
            a, b = max(0, y0 - pad), min(H, y0 + tile + pad)
            c, d = max(0, x0 - pad), min(W, x0 + tile + pad)
            xs, ss, rs = x[:, a:b, c:d], st[:, a:b, c:d], rho[:, a:b, c:d]
            hh, ww = xs.shape[1], xs.shape[2]
            ph, pw = (-hh) % 4, (-ww) % 4          # the U-Net needs sizes divisible by 4
            if ph or pw:
                xs, ss, rs = (F.pad(v[None], (0, pw, 0, ph), mode='reflect')[0] for v in (xs, ss, rs))
            u = xs / ss
            inp = net_input(u, rs) if getattr(model, 'mean_removed', True) else torch.cat([u, rs], 0)
            z = xs + ss * model(inp[None])[0]
            z = z[:, :hh, :ww]
            out[:, y0:min(H, y0 + tile), x0:min(W, x0 + tile)] = z[:, y0 - a:y0 - a + min(tile, H - y0),
                                                                    x0 - c:x0 - c + min(tile, W - x0)]
    return out


def denoise(model, x, k, r, scale=1.0):
    """The whole application for a picture x with the pair's block scale k and floor r (noise sd x scale)."""
    st = smooth_sd(x, k, r)
    rho = rho_of(x, k, r, st)
    return apply_net(model, x, st * scale, rho)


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
