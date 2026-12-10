"""Census lane, part 2: the planted occlusion (control for the inversion).

  python synth.py [c=1.0] [gap=12] [noise=0.004] [seed=1]

Scene: a real in-focus texture as the background (a single-depth patch of the butterfly master), and a planted
foreground `gap` planes nearer: three opaque hairs (1.5, 3 and 6 px wide), a textured slab with a slanted
straight edge, and a second slab leaving a 6 px slit (the unrecoverable case). Frames at planes -2..2 and
gap-2..gap+2 are rendered with the *pupil-sampled* model (layers.render_pupil: every pupil point sees a
displaced pinhole picture; no layered approximation), blurred by an in-focus point spread (Gaussian sigma
1 px) and given noise. Blur law of the plant: radius = c px per plane, geometric disc.

Then, from the frames alone:
  before      the background-focused frame (what the fold's fine bands are made of)
  pyramid     a seven-band Laplacian soft-power fusion of the frames (a stand-in for the fold, NOT the engine)
  oracle      inversion with the true matte and foreground colour, the true law
  estimated   inversion with matte and foreground estimated from the frames (depth label + colour line)
  wrong laws  the oracle inversion with radius x0.6, x1.5, a Gaussian of the same second moment, and a ring
Scored against the true all-in-focus picture over the background pixels within one blur radius of the planted
foreground, in units of the edge contrast: veil = mean error, rms = root-mean-square error; and separately in
the slit. Writes a strip (truth | before | pyramid | oracle | estimated | radius x1.5) at native pixels.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import layers as L  # noqa: E402
from stackview import show  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/frontier/census')
OUT = pathlib.Path('C:/strehl-scratch/frontier/shared/census')
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
c = float(kv.get('c', 1.0))
gap = int(kv.get('gap', 12))
noise = float(kv.get('noise', 0.004))
rng = np.random.default_rng(int(kv.get('seed', 1)))
N = 360


def texture(x, y, level):
    m = tifffile.memmap(str(SCR / 'out' / 'bfly8' / 'master.tiff'), mode='r')
    t = np.clip(np.asarray(m[y:y + N, x:x + N, :3], np.float64), 0, None)
    t = np.minimum(t, np.percentile(t, 99.5))
    return t / t.mean() * level


def line_matte(p0, p1, width):
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    d = np.array(p1, float) - np.array(p0, float)
    n = np.array([-d[1], d[0]]) / np.hypot(*d)
    dist = np.abs((xx - p0[0]) * n[0] + (yy - p0[1]) * n[1])
    return np.clip(width / 2 - dist + 0.5, 0, 1)


def build():
    B = texture(7600, 0, 0.20)
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    M = np.zeros((N, N))
    F = np.zeros((N, N, 3))
    hair_col = np.array([1.0, 0.85, 0.6])
    for (p0, p1, w) in (((10, 40), (250, 150), 1.5), ((20, 250), (240, 60), 3.0), ((30, 330), (260, 230), 6.0)):
        m = line_matte(p0, p1, w)
        F = np.where((m > M)[..., None], hair_col * (0.8 + 0.2 * np.sin(xx / 9.0))[..., None], F)
        M = np.maximum(M, m)
    slab = np.clip((xx - 262 - 0.12 * yy) + 0.5, 0, 1) * (xx < 300 + 0.12 * yy)      # slab one, then the slit
    slab2 = np.clip((xx - 306 - 0.12 * yy) + 0.5, 0, 1)
    tex = texture(5600, 800, 0.55)
    for s in (slab, slab2):
        F = np.where((s > M)[..., None], tex, F)
        M = np.maximum(M, s)
    return F, M, B


def pyramid_fuse(frames, bands=7, power=4.0):
    """Stand-in for the fold: per band, weights = (smoothed band energy of the mean channel)^power / sum."""
    def down(a):
        return ndi.gaussian_filter(a, (1.0, 1.0, 0), mode='reflect')[::2, ::2]

    def up(a, shape):
        z = np.zeros(shape)
        z[::2, ::2] = a
        return 4 * ndi.gaussian_filter(z, (1.0, 1.0, 0), mode='reflect')

    pyr = []
    for f in frames:
        g = [f]
        for _ in range(bands - 1):
            g.append(down(g[-1]))
        lap = [g[i] - up(g[i + 1], g[i].shape) for i in range(bands - 1)] + [g[-1]]
        pyr.append(lap)
    out = None
    for b in range(bands - 1, -1, -1):
        if b == bands - 1:
            fused = np.mean([p[b] for p in pyr], axis=0)
        else:
            e = np.stack([ndi.uniform_filter(p[b].mean(axis=-1) ** 2, 5) for p in pyr])
            w = (e + 1e-12) ** (power / 2)
            w /= w.sum(axis=0)
            fused = sum(w[i][..., None] * pyr[i][b] for i in range(len(pyr)))
        out = fused if out is None else fused + up(out, fused.shape)
    return out


def estimate_layers(frames, ks, zF, zB, c):
    """Matte and premultiplied foreground from the frames: a per-pixel depth label (which of the two focus
    planes has the larger local Laplacian energy), then a colour-line matte against the defocused background."""
    iF, iB = ks.index(zF), ks.index(zB)
    If, Ib = frames[iF], frames[iB]

    def energy(f):
        g = f.mean(axis=-1)
        return ndi.gaussian_filter(ndi.laplace(ndi.gaussian_filter(g, 0.8)) ** 2, 2.0)

    label = energy(If) > 1.5 * energy(Ib)
    label = ndi.binary_opening(label, iterations=1)
    B = Ib.copy()
    M = label.astype(float)
    for _ in range(3):
        Bb = L.conv(B, c * abs(zF - zB))
        core = ndi.binary_erosion(M > 0.9, iterations=2)
        ex = np.clip((If - Bb).mean(axis=-1), 0, None)
        ridge = (ex >= ndi.grey_dilation(ex, size=(5, 5)) * 0.9) & ndi.binary_dilation(label, iterations=2) & (ex > 0.05)
        src = core | ridge
        wgt = ndi.gaussian_filter(src.astype(float), 4.0) + 1e-9
        Fc = np.stack([ndi.gaussian_filter(If[..., ch] * src, 4.0) for ch in range(3)], axis=-1) / wgt[..., None]
        Fc = np.where(core[..., None], If, Fc)
        num = ((If - Bb) * (Fc - Bb)).sum(axis=-1)
        den = ((Fc - Bb) ** 2).sum(axis=-1) + 1e-6
        M = np.clip(num / den, 0, 1) * ndi.binary_dilation(label, iterations=3)
        M = np.where(core, 1.0, M)
        P = L.solve_foreground(If, M, B, c * abs(zF - zB)) * (M > 0.02)[..., None]
        near = [i for i, k in enumerate(ks) if abs(k - zB) <= 2]
        B, _ = L.solve_background([frames[i] for i in near], P, M, [c * abs(ks[i] - zF) for i in near], [c * abs(ks[i] - zB) for i in near], B0=Ib, floor=0.15)
    return P, M


def main():
    F, M, B = build()
    ks = [-2, -1, 0, 1, 2, gap - 2, gap - 1, gap, gap + 1, gap + 2]
    psf0 = lambda a: ndi.gaussian_filter(a, (1.0, 1.0, 0), mode='reflect')
    frames = []
    for k in ks:
        rF, rB = c * abs(k - gap), c * abs(k)
        if rF == 0 or rB == 0:      # one layer in focus: the pupil mean is a plain convolution, exactly
            f = psf0(L.render_layered(F * M[..., None], M, B, rF, rB))
        else:
            f = psf0(L.render_pupil(F, M, B, rF, rB, np.sign(k - gap), np.sign(k), n=int(kv.get('pupil', 25))))
        frames.append(f + rng.normal(0, noise, f.shape))
    truth = psf0(F * M[..., None] + (1 - M[..., None]) * B)
    contrast = float(np.abs(F[M > 0.99].mean() - B.mean()))
    r0 = c * gap
    zone = ndi.binary_dilation(M > 0.5, iterations=int(round(r0))) & (M < 0.02)
    xx = np.mgrid[0:N, 0:N][1]
    slit = zone & (ndi.binary_dilation(M > 0.5, structure=np.ones((1, 9)), iterations=1)) & (xx > 290)
    zone_open = zone & ~slit
    near = [i for i, k in enumerate(ks) if abs(k) <= 2]
    fr = [frames[i] for i in near]
    rFn = [c * abs(ks[i] - gap) for i in near]
    rBn = [c * abs(ks[i]) for i in near]
    P_true = psf0(F * M[..., None])
    M_true = ndi.gaussian_filter(M, 1.0, mode='reflect')

    def score(name, X, composite=True):
        # a background estimate is scored as the composite it would be shown in (true foreground over it)
        e = ((P_true + (1 - M_true[..., None]) * X) if composite else X) - truth
        print('%-22s open zone: veil %+.4f rms %.4f | slit: veil %+.4f rms %.4f' % (
            name, e[zone_open].mean() / contrast, np.sqrt((e[zone_open] ** 2).mean()) / contrast,
            e[slit].mean() / contrast, np.sqrt((e[slit] ** 2).mean()) / contrast))

    print('plant: c %.2f px per plane, gap %d planes (radius %.1f px), noise %.4f, edge contrast %.3f, zone px %d, slit px %d' % (c, gap, r0, noise, contrast, zone_open.sum(), slit.sum()))
    ib = ks.index(0)
    score('before (bg frame)', frames[ib], False)
    fused = pyramid_fuse(frames)
    score('pyramid stand-in', fused, False)
    Bo, Amax = L.solve_background(fr, P_true, M_true, rFn, rBn, floor=0.15)
    score('oracle, true law', Bo)
    B1, _ = L.solve_background([frames[ib]], P_true, M_true, [r0], [0.0], floor=0.15)
    score('oracle, one frame', B1)
    Pe, Me = estimate_layers(frames, ks, gap, 0, c)
    Be, _ = L.solve_background(fr, Pe, Me, rFn, rBn, floor=0.15)
    score('estimated layers', Be)
    print('   matte error: mean |M_est - M_true| over the picture %.4f; over foreground px %.4f' % (np.abs(Me - M_true).mean(), np.abs(Me - M_true)[M_true > 0.5].mean()))
    wrong = {}
    for name, scale, law in (('radius x0.6', 0.6, 'disc'), ('radius x0.8', 0.8, 'disc'), ('radius x1.25', 1.25, 'disc'), ('radius x1.5', 1.5, 'disc'), ('gaussian, same moment', 1.0, 'gauss'), ('ring', 1.0, 'ring')):
        Bw, _ = L.solve_background(fr, P_true, M_true, [r * scale for r in rFn], [r * scale for r in rBn], law=law, floor=0.15)
        wrong[name] = Bw
        score('wrong: ' + name, Bw)
    print('pupil share kept (A) in the zone: min %.3f median %.3f ; in the slit: min %.3f median %.3f' % (
        (1 - L.conv(M_true, r0))[zone_open].min(), np.median((1 - L.conv(M_true, r0))[zone_open]), (1 - L.conv(M_true, r0))[slit].min(), np.median((1 - L.conv(M_true, r0))[slit])))
    comp = lambda Bx, Px, Mx: Px + (1 - Mx[..., None]) * Bx
    panels = [truth, frames[ib], fused, comp(Bo, P_true, M_true), comp(Be, Pe, Me), comp(wrong['radius x1.5'], P_true, M_true)]
    g = 1.6
    img = show([p * g for p in panels], zoom=1)
    f = OUT / ('synth-c%g-gap%d-truth-before-pyramid-oracle-estimated-wrong1p5-s%d.png' % (c, gap, N))
    Image.fromarray(img).save(f)
    print(f)
    d = OUT / ('synth-c%g-gap%d-error-x4-before-pyramid-oracle-estimated-wrong1p5-s%d.png' % (c, gap, N))
    Image.fromarray(show([np.clip(0.18 + 4 * (p - truth), 0, 1) for p in panels[1:]], zoom=1)).save(d)
    print(d)


if __name__ == '__main__':
    main()
