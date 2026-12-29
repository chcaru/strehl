"""lens.py CUT.npz MAP.txt GROUPS.json MOVEMENT.json OUT.json : made AFTER the lines were read. Can any light that is nowhere below nothing, seen through a lens as fine as this one at its best,
give the plane at the bar? The lens: a plain round opening, cutoffs .485 .544 .626 a px (the render's log), a square px. If yes, the bar may be on the animal. If no, the plane is at fault there."""
import json, sys
import numpy as np
from scipy.optimize import nnls
from scipy.special import j1
from scipy.stats import mannwhitneyu
import four
M = np.float32([[2.87, -.34, -.17], [-.26, 1.89, -.24], [-.8, -1.28, 3.86]]); CUT = (.485, .544, .626); MID, H = 16, 5
def table(cut, step=.05, reach=14):
    sub = (np.arange(9) - 4) / 9; g = np.arange(-reach, reach + step / 2, step); X, Y = np.meshgrid(g, g); o = np.zeros_like(X)
    for a in sub:
        for b in sub: t = np.pi * cut * np.hypot(X - a, Y - b) + 1e-9; o += (2 * j1(t) / t) ** 2
    return o / o.sum() / step ** 2
TAB = [table(c) for c in CUT]
def psf(ch, dx, dy): i = np.rint((dy + 14) / .05).astype(int); j = np.rint((dx + 14) / .05).astype(int); return TAB[ch][np.clip(i, 0, 560), np.clip(j, 0, 560)]
F = np.arange(-H - 1.5, H + 1.51, .5); FX, FY = [v.ravel() for v in np.meshgrid(F, F)]
def matrix(ch, src, r=None):
    """rows: the px asked for, lying, -H to H; columns: points of light, half a px apart. `r`: the shots' shifts, put right as the engine does."""
    x0, y0 = int(np.floor(src[0])), int(np.floor(src[1])); n = H + 3; g = np.arange(-n, n + 2); XX, YY = np.meshgrid(x0 + g, y0 + g); r = np.zeros((4, 2)) if r is None else r
    P = np.zeros(XX.shape + (len(FX),)); D = np.zeros(XX.shape + (2,)); c = np.zeros(XX.shape)
    for k, o in enumerate(four.OFF):
        px, py = (XX + o[0]) % 2, (YY + o[1]) % 2; m = np.where(px + py == 0, 0, np.where(px + py == 2, 2, 1)) == ch
        P[m] += psf(ch, (XX - src[0] - r[k][0])[m][:, None] - FX, (YY - src[1] - r[k][1])[m][:, None] - FY); D[m] += r[k]; c[m] += 1
    P /= c[..., None]; D /= c[..., None]
    if np.any(r): gy, gx = np.gradient(P, axis=(0, 1)); P = P + D[..., :1] * gx + D[..., 1:] * gy
    wx, wy = four.cr(src[0] - x0), four.cr(src[1] - y0); i = np.arange(n - H, n + H + 1); t = sum(wx[a] * P[:, i + a - 1] for a in range(4)); return sum(wy[a] * t[i + a - 1] for a in range(4)).reshape(-1, len(FX))
def fit(p, src, srb, r=None):
    """p: upright patch. The nearest plane that the lens allows, upright, and the miss in parts of the noise."""
    l = np.rot90(p, -1).astype(np.float64); c = l.shape[0] // 2; l = l[c - H:c + H + 1, c - H:c + H + 1]; o = np.empty_like(l); z = []
    for ch in range(3):
        y = l[..., ch].ravel(); sg = np.sqrt(4 + .37 * 2 * np.maximum(y, 0) + (.01 * y) ** 2); A = matrix(ch, srb if ch == 2 else src, r); f, _ = nnls(A / sg[:, None], y / sg, maxiter=20000); o[..., ch] = (A @ f).reshape(l.shape[:2]); e = ((l[..., ch] - o[..., ch]) / sg.reshape(l.shape[:2]))[H - 2:H + 3, H - 2:H + 3]; z.append(float(np.sqrt((e ** 2).mean())))
    return np.rot90(o, 1), z
def q(c, i, j): v = np.maximum(c[i, j] @ M, 1); return v[1] / max(v[2], 20)
def s(c, way): m = len(c) // 2; a = q(c, m, m); n = (q(c, m, m - 1), q(c, m, m + 1)) if way == 'upright' else (q(c, m - 1, m), q(c, m + 1, m)); return float(a / max(*n, .02)), float(a)
if __name__ == '__main__':
    z = np.load(sys.argv[1]); S, num = z['S'], [int(v) for v in z['numbers']]; K = json.load(open(sys.argv[1].replace('.npz', '.json'))); P, nb = K['places'], K['bars']; at, (res, _) = four.placed(sys.argv[2]), four.record(sys.argv[3]); mv = json.load(open(sys.argv[4])); E = mv['bars'] + mv['like']; rows = []
    print('failing input: a made light, seen through this lens, with one shot moved and not put right (the bar plane must then miss)')
    for d in (0, .1, .25, .5, 1.):
        c = []
        for m in range(nb, nb + 12):
            n = num.index(E[m]['plane']); k = P[m]; a, b = four.source(at[num[n]], k['x'], k['y']), four.source(at[num[n]], k['x'], k['y'], True); ok, _ = fit(S[n, m], a, b); big = np.pad(ok, ((11, 11), (11, 11), (0, 0)), mode='edge'); r = np.zeros((4, 2)); r[1, 1] = d; t = big[MID - H:MID + H + 1, MID - H:MID + H + 1] + four.moved(four.spline(big), r, a, False, H, b); c.append(fit(np.pad(t, ((0, 0), (0, 0), (0, 0))), a, b)[1])
        print(f'   moved {d}: miss in the noise, middle of 12: red, green, blue', np.round(np.median(c, 0), 2))
    for m, k in enumerate(P):
        if m < nb and not E[m]['has']: continue
        n = num.index(E[m]['plane']); a, b = four.source(at[num[n]], k['x'], k['y']), four.source(at[num[n]], k['x'], k['y'], True); T = S[n, m]; o, zz = fit(T, a, b); _, zr = fit(T, a, b, res[num[n]]); c = T[MID - 2:MID + 3, MID - 2:MID + 3]
        twin = min(float(np.abs(S[t, m][MID - 1:MID + 2, MID - 1:MID + 2] - T[MID - 1:MID + 2, MID - 1:MID + 2]).sum() / np.abs(T[MID - 1:MID + 2, MID - 1:MID + 2]).sum()) for t in (n - 1, n + 1) if 0 <= t < len(S))
        rows.append(dict(x=k['x'], y=k['y'], bar=m < nb, way=k['way'], plane=num[n], s=s(T, k['way']), lens=s(o, k['way']), miss=zz, missr=zr, twin=twin)); R = rows[-1]
        if m < nb: print(k['x'], k['y'], k['way'], num[n], 's %.2f, the nearest the lens allows %.2f (green over blue %.2f)' % (R['s'][0], *R['lens']), 'miss', np.round(zz, 1), 'with the recorded movement', np.round(zr, 1), 'twin' if twin < .03 else '')
    b, c = [r for r in rows if r['bar']], [r for r in rows if not r['bar']]; gone = sum(r['lens'][0] < 1.1 or r['lens'][1] <= 1 for r in b)
    print('bars', len(b), '; the lens allows the bar at', len(b) - gone); [print(n, 'miss bars', np.round(np.median([r[n] for r in b], 0), 2), 'like lights', np.round(np.median([r[n] for r in c], 0), 2), 'p', [round(float(mannwhitneyu([r[n][q] for r in b], [r[n][q] for r in c])[1]), 3) for q in range(3)]) for n in ('miss', 'missr')]
    print('planes whose light there comes from a shorter group (the same as a neighbour plane within 3 %): bars', sum(r['twin'] < .03 for r in b), 'like', sum(r['twin'] < .03 for r in c)); json.dump(rows, open(sys.argv[5], 'w'))
