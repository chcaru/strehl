"""truth.py and line.py for any stack cut by raws2.py: python truth2.py raws.npz <name>:<x>:<y> <master> [...]
12 px patches in 192 px whose brightest short-exposure green is over 0.5 of the base's limit; each patch's own plane is where the short exposure's
finest detail is strongest. Before anything else each place's shift between raws and first master is found (up to 1.5 px) and taken out."""
import sys, pathlib, numpy as np, tifffile
from scipy import ndimage as ndi
from raws2 import Raws
from prof import C
from line import t
def lines(P):
    dip = np.zeros(len(P), bool)
    for j in range(1, 13):
        lo = P[:, j]; up = P[:, j+1:j+7].max(1); dip |= (lo <= P[:, :j+1].min(1) + 1e-9) & (up > 1.15 * lo) & (up > lo + .004)
    return dip
def run(f, n, x, y, masters, s=192, k=12, thr=.5, edge=.3):
    r = Raws(f); x0, y0 = x - s // 2, y - s // 2; pl = [int(p) for p in r.planes(n)]
    cam = lambda m: (np.asarray(tifffile.memmap(m, mode='r')[y0:y0+s, x0:x0+s]).astype(float) @ C.T)[..., 1]
    M = [(pathlib.Path(m).parent.name, cam(m)) for m in masters]
    def cube(dx, dy, tier='short'): return np.stack([r.gather(n, tier, p, x0, y0, s, s, dx=dx, dy=dy)[0][..., 1] for p in pl])
    def tiles(a): m = s // k; return a[..., :m*k, :m*k].reshape(*a.shape[:-2], m, k, m, k).swapaxes(-3, -2).reshape(*a.shape[:-2], m * m, k * k)
    def best(R): E = tiles(np.stack([ndi.gaussian_laplace(q, .8) for q in R]) ** 2).mean(-1); return E.argmax(0)
    R = cube(0, 0); b = best(R); mid = pl[int(np.median(b[tiles(R).max((0, 2)) > thr]))]
    hp = lambda q: ndi.gaussian_filter(q, 1) - ndi.gaussian_filter(q, 3)
    sc = {(dx, dy): np.corrcoef(hp(r.gather(n, 'short', mid, x0, y0, s, s, dx=dx, dy=dy)[0][..., 1]).ravel(), hp(M[0][1]).ravel())[0, 1] for dx in np.arange(-1.5, 1.6, .5) for dy in np.arange(-1.5, 1.6, .5)}
    d = max(sc, key=sc.get); print(n, (x, y), 'main plane', mid, 'shift', d, 'correlation %.3f' % sc[d]); R = cube(*d); b = best(R); T = np.arange(b.size)
    peak = tiles(R)[b, T].max(-1); use = np.nonzero(peak > thr)[0]; G = np.stack([ndi.gaussian_filter(q, 1) for q in R]); tr = tiles(G)[b, T]; fr = tiles(R - G)[b, T]
    m = s // k; comp = R[b].reshape(m, m, -1) if False else tiles(R)[b, T].reshape(m, m, k, k).swapaxes(1, 2).reshape(m * k, m * k)
    lab = ndi.gaussian_filter(comp, .7) > edge; l, c = ndi.label(lab); big = np.isin(l, 1 + np.nonzero(ndi.sum(lab, l, range(1, c + 1)) > 80)[0]); D = ndi.distance_transform_edt(~big) - ndi.distance_transform_edt(big) + np.where(big, .5, -.5)
    gy, gx = np.gradient(ndi.gaussian_filter(D, 1.5)); g = np.hypot(gx, gy) + 1e-9; ys, xs = np.nonzero((D > 0) & (D < 1.2) & (g > .5)); core = big & (D < -4)
    print('  patches %d, planes %d to %d; outline %d px, inside over 4 px %d px; short exposure fine grain %.4f' % (len(use), pl[b[use].min()], pl[b[use].max()], len(ys), core.sum(), np.median(fr[use].std(-1) / tr[use].mean(-1))))
    for nm, q in [('raws', comp)] + M:
        P = np.stack([ndi.map_coordinates(q, [ys + v * (gy / g)[ys, xs], xs + v * (gx / g)[ys, xs]], order=1) for v in t], 1)
        gq = ndi.gaussian_filter(q, 1); a, e = tiles(gq), tiles(q - gq); z = (a * tr).sum(-1) / (tr * tr).sum(-1); er = np.sqrt(((a - z[:, None] * tr) ** 2).mean(-1)) / a.mean(-1)
        print('  %-12s dark line %5.1f %%; light inside over the raws: median %.3f, 10 %% %.3f, sum %.3f; patches: light %.3f (10 %% %.3f), error %.3f (90 %% %.3f), fine grain %.4f' % (
            nm, 100 * lines(P).mean(), *np.percentile(q[core] / comp[core], [50, 10]), q[core].sum() / comp[core].sum(), *np.percentile(z[use], [50, 10]), *np.percentile(er[use], [50, 90]), np.median(e[use].std(-1) / a[use].mean(-1))))
if __name__ == '__main__':
    q = [a for a in sys.argv[2:] if a.count(':') == 2 and not a.endswith('.tiff')]; ms = [a for a in sys.argv[2:] if a.endswith('.tiff')]
    for p in q: n, x, y = p.split(':'); run(sys.argv[1], n, int(x), int(y), ms)
