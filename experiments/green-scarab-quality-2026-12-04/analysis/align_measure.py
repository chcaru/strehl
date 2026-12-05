"""Pair registration restricted to what is in focus in BOTH planes (GPU).

Reads cubes/green-sqrt.npy (planes, 3188, 4782; sqrt-domain half-resolution green, glints capped).
For spans 1, 2, 4, 8: weighted Lucas-Kanade per 192 px tile; weight = fine-band energy common to both planes, masked to
places whose energy is within a factor of their own through-focus maximum (so a defocused glint's rim cannot vote).
Writes cubes/align-meas.npz: rows (i, j, px, py, dx, dy, a11, a12, a22, wsum, resid).
"""
import sys
import numpy as np
import torch
import torch.nn.functional as F

ROOT = "C:/strehl-scratch/gs-quality/cubes"
dev = "cuda"
arr = np.load(f"{ROOT}/green-sqrt.npy", mmap_mode="r")
n, H, W = arr.shape
TILE = 192
SPANS = (1, 2, 4, 8)
REF = 91
G_NOM = 9.0e-5
MASK_FRAC = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
OUT = sys.argv[2] if len(sys.argv) > 2 else f"{ROOT}/align-meas.npz"


def gk(sigma):
    r = int(3 * sigma + 0.5)
    x = torch.arange(-r, r + 1, device=dev, dtype=torch.float32)
    k = torch.exp(-0.5 * (x / sigma) ** 2)
    return k / k.sum()


def blur(img, sigma):
    k = gk(sigma)
    r = k.numel() // 2
    x = img[None, None]
    x = F.conv2d(F.pad(x, (r, r, 0, 0), mode="replicate"), k[None, None, None, :])
    x = F.conv2d(F.pad(x, (0, 0, r, r), mode="replicate"), k[None, None, :, None])
    return x[0, 0]


def band_of(k):
    s = torch.from_numpy(np.asarray(arr[k]).astype(np.float32)).to(dev)
    return blur(s, 1.0) - blur(s, 3.0)


def warp_scale(img, g):
    """Resample img (1,1,h,w) so that output(p) = img((1+g) p) about the centre."""
    theta = torch.tensor([[[1 + g, 0, 0], [0, 1 + g, 0]]], device=dev, dtype=torch.float32)
    grid = F.affine_grid(theta, img.shape, align_corners=False)
    return F.grid_sample(img, grid, mode="bilinear", padding_mode="border", align_corners=False)


# pass 1: through-focus maximum of pooled fine energy, on a 1/8 grid, in reference coordinates (nominal breathing)
small = []
for k in range(n):
    b = band_of(k)
    e = blur(b * b, 6.0)
    es = F.avg_pool2d(e[None, None], 8)
    es = blur(es[0, 0], 2.0)[None, None]
    small.append(es)
    if k % 30 == 0:
        print("energy", k, flush=True)
emax = None
for k in range(n):
    # plane k -> reference coordinates: content at p_ref sits at (1+g) p_ref in plane k
    r = warp_scale(small[k], G_NOM * (k - REF))
    emax = r if emax is None else torch.maximum(emax, r)


def mask_for(k):
    # reference-coordinate maximum back into plane k coordinates
    m = warp_scale(emax, -G_NOM * (k - REF))
    ok = (small[k] >= MASK_FRAC * m).float()
    return F.interpolate(ok, size=(H, W), mode="nearest")[0, 0]


ny, nx = H // TILE, W // TILE
oy, ox = (H - ny * TILE) // 2, (W - nx * TILE) // 2
ys = torch.arange(ny, device=dev) * TILE + oy + TILE / 2 - H / 2
xs = torch.arange(nx, device=dev) * TILE + ox + TILE / 2 - W / 2


def tsum(x):
    return F.avg_pool2d(x[None, None, oy:oy + ny * TILE, ox:ox + nx * TILE], TILE)[0, 0] * (TILE * TILE)


yy, xx = torch.meshgrid(torch.arange(H, device=dev, dtype=torch.float32), torch.arange(W, device=dev, dtype=torch.float32), indexing="ij")


def shift_field(img, d):
    """img sampled at x + d(tile) (bilinear)."""
    dxf = F.interpolate(d[None, :1], size=(ny * TILE, nx * TILE), mode="nearest")
    dyf = F.interpolate(d[None, 1:], size=(ny * TILE, nx * TILE), mode="nearest")
    fx = torch.zeros((H, W), device=dev)
    fy = torch.zeros((H, W), device=dev)
    fx[oy:oy + ny * TILE, ox:ox + nx * TILE] = dxf[0, 0]
    fy[oy:oy + ny * TILE, ox:ox + nx * TILE] = dyf[0, 0]
    gx = (xx + fx + 0.5) / W * 2 - 1
    gy = (yy + fy + 0.5) / H * 2 - 1
    grid = torch.stack([gx, gy], dim=-1)[None]
    return F.grid_sample(img[None, None], grid, mode="bicubic", padding_mode="border", align_corners=False)[0, 0]


def grad(a):
    gx = torch.zeros_like(a)
    gy = torch.zeros_like(a)
    gx[:, 1:-1] = 0.5 * (a[:, 2:] - a[:, :-2])
    gy[1:-1, :] = 0.5 * (a[2:, :] - a[:-2, :])
    return gx, gy


cache = {}


def get(k):
    if k not in cache:
        b = band_of(k)
        e = blur(b * b, 6.0)
        cache[k] = (b, e, mask_for(k))
        for old in [o for o in cache if o < k - max(SPANS) - 1]:
            del cache[old]
    return cache[k]


rows = []
for j in range(n):
    bj, ej, mj = get(j)
    for s in SPANS:
        i = j - s
        if i < 0:
            continue
        bi, ei, mi = get(i)
        w = torch.minimum(ei, ej) * mi * mj
        d = torch.zeros((2, ny, nx), device=dev)
        gxa, gya = grad(bi)
        for it in range(5):
            bs = shift_field(bj, d) if it else bj
            gxb, gyb = grad(bs)
            gx, gy = 0.5 * (gxa + gxb), 0.5 * (gya + gyb)
            e = bi - bs
            a11, a12, a22 = tsum(w * gx * gx), tsum(w * gx * gy), tsum(w * gy * gy)
            r1, r2 = tsum(w * gx * e), tsum(w * gy * e)
            det = a11 * a22 - a12 * a12
            ok = det > 1e-12
            # bs(x) = bj(x + d); want bj(x + d + dd) = bi(x): bi - bs ~ grad . dd
            ddx = torch.where(ok, (a22 * r1 - a12 * r2) / det.clamp_min(1e-12), torch.zeros_like(det))
            ddy = torch.where(ok, (a11 * r2 - a12 * r1) / det.clamp_min(1e-12), torch.zeros_like(det))
            d[0] += ddx.clamp(-2, 2)
            d[1] += ddy.clamp(-2, 2)
        bs = shift_field(bj, d)
        e = bi - bs
        wsum = tsum(w)
        resid = tsum(w * e * e) / wsum.clamp_min(1e-12)
        cover = tsum(mi * mj) / (TILE * TILE)
        pack = torch.stack([d[0], d[1], a11, a12, a22, wsum, resid, cover], dim=0).cpu().numpy()
        for ty in range(ny):
            for tx in range(nx):
                if pack[7, ty, tx] > 0.02 and pack[5, ty, tx] > 0:
                    rows.append((i, j, float(xs[tx]), float(ys[ty])) + tuple(float(v) for v in pack[:, ty, tx]))
    if j % 10 == 0:
        print("pairs to plane", j, "rows", len(rows), flush=True)
np.savez_compressed(OUT, rows=np.array(rows, dtype=np.float64), tile=TILE, shape=(H, W))
print("saved", len(rows))
