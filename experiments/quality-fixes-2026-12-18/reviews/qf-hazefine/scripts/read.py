"""Foreign light, by the earlier review's judge and by a second one of mine.    FOLD_DEV=cpu python -B read.py <tag> ...      (light, under 4 GB)
Tags: beetle, scarab (the lane's folds, read only), dfly0, dfly2, weevil0, close0 (from-dump.py's windows, my folds), fill (the dragonfly's fresh window, my folds).

First judge: hold.py of the earlier review, its text unchanged and imported; only where the arms come from is new. Its 'foreign' is a px over the brightest of the 17 planes round the
cell's sharp pair by 20 % and 3 DN (Gauss 1.5 px).
Second judge, to catch where the first is fooled:
  sure     cells whose pair is shown to be in focus: grain common to it over 4 times the median of the planes 12 and more away, so no cell judged by a blur ring
  three    kinds of px: 'glint', the sharp plane itself is over 4 times the cell's light, with 12 px round it; 'under', not that, but some other plane is over 4 times that light
           there, so a glint's blur lies over the place and could leak; 'plain', neither
  light    not a share of px but how much light: the sum over the limit, in % of the sharp plane's light. The limit has no margin of 3 DN, only 5 %, and counts the 9 planes round the pair
  under    the same below the darkest of them: a fold that is only dimmed would lower 'light' and raise this
Bars: 200 draws of blocks of 4 x 4 cells for the difference new less old (2.5 and 97.5 %)."""
import json
import os
import pathlib
import sys
import cv2
import numpy as np
E = pathlib.Path(__file__).resolve().parents[2]
tags, sys.argv[1:] = sys.argv[1:], []
os.environ.setdefault('FOLD_DEV', 'cpu')
sys.path[:0] = [str(E / 'qf-pitfloor/scripts'), str(E.parent / 'qf-pitfloor/scripts')]
import hold      # noqa: E402
import fold      # noqa: E402
G0 = pathlib.Path('G:/strehl-work')
MINE = G0 / 'qf-review-hazefine'
sys.path.insert(0, str(E.parents[2] / 'scripts'))
import bench      # noqa: E402
hold.own.OUT = str(MINE) + '/'      # its table of cells goes to my folder
(MINE / 'out').mkdir(exist_ok=True)
C, G, band = 48, hold.G, hold.band
FOLDS = {t: (G0 / 'tb3-window/store2' / t, str(G0 / 'qf-hazefine/folds' / ('mine-' + t + '-%s'))) for t in ('beetle', 'scarab')}
FOLDS |= {t: (MINE / 'store' / t, str(MINE / 'folds' / ('head-' + t + '-%s'))) for t in ('dfly0', 'dfly2', 'weevil0', 'close0')}
FOLDS['fill'] = (next((d for d in (MINE / 'store').iterdir() if len(d.name) == 24), None), str(MINE / 'folds/lane-fill-%s'))


def stack(tag):
    d, f = FOLDS[tag]
    r = json.load(open(d / 'window.json'))['rect']
    w = bench.Window(d, place=[2 * v for v in r])
    h, x = w.about['rect'][3], w.about['rect'][2]
    arm = lambda a: fold.picture(np.fromfile((f % a) + '/light-card.f32', '<f4').reshape(12, h, x), 1)      # noqa: E731
    arms = {'today': arm('off'), 'rule cf': arm('old'), 'NEW from size 1': arm('new')}
    if (pathlib.Path(f % 'plain1') / 'light-card.f32').exists():
        arms |= {'relative': arm('relative'), 'relative from size 1': arm('plain1')}
    whole = fold.picture(np.fromfile(d / 'whole.f32', '<f4').reshape(12, h, x), 1)
    like = arms['rule cf'] if tag == 'fill' else arms['today']
    q = np.abs(whole - like)[384:-384, 384:-384]
    print('%s: the fold against the whole render, 384 px in: %.3f %% of px off by over 5 %% of the light; 99 %% point %.2f DN, most %.1f DN' % (
        tag, 100 * (q > .05 * np.maximum(whole[384:-384, 384:-384], 5)).mean(), np.percentile(q, 99), q.max()))
    arms['plant: rule + 2 % haze'] = arms['rule cf'] + np.float32(.02) * G(arms['today'], 15)
    arms['plant: rule dimmed 5 %'] = arms['rule cf'] * np.float32(.95)
    return len(w.frames), lambda j: fold.picture(w._read(j)[:12], 1), arms, arms['today']


def second(tag):
    n, green, arms, _ = stack.last
    z = np.load(MINE / 'out' / ('hold-%s.npz' % tag))
    pair, ok, A = z['pair'], z['ok'], z['A']
    H, W = A.shape
    R, K = ok.shape
    cut = lambda v: v[:R * C, :K * C].reshape(R, C, K, C).mean((1, 3), dtype=np.float64)      # noqa: E731
    big = lambda v: np.pad(np.kron(v, np.ones((C, C), v.dtype)), ((0, H - C * R), (0, W - C * K)), mode='edge')      # noqa: E731
    P = big(pair)
    top, low, most = np.zeros((H, W), np.float32), np.full((H, W), 1e9, np.float32), np.zeros((H, W), np.float32)
    common, last = np.zeros((n - 1, R, K)), None
    for j in range(n):
        v = green(j)
        d = band(v)
        if last is not None:
            common[j - 1] = cut(d * last) - cut(d) * cut(last)
        last = d
        v = G(v, 1.5)
        most = np.maximum(most, v)
        near = (P - j <= 4) & (j - P <= 5)
        top[near], low[near] = np.maximum(top[near], v[near]), np.minimum(low[near], v[near])
    far = np.abs(np.arange(n - 1)[:, None, None] - pair[None]) >= 12
    away = np.nanmedian(np.where(far, common, np.nan), 0)
    peak = np.take_along_axis(common, pair[None], 0)[0]
    sure = ok & (peak > 4 * np.maximum(away, 1e-9))
    light = big(cut(A).astype(np.float32))
    fat = lambda m: cv2.dilate(m.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0      # noqa: E731
    glint, blur = fat(G(A, 1.5) > 4 * light), most > 4 * light
    print('  second judge: %d of %d judged cells are surely in focus' % (sure.sum(), ok.sum()))
    for kind, use in (('glint', big(sure) & glint), ('under', big(sure) & ~glint & blur), ('plain', big(sure) & ~glint & ~blur)):
        table(kind, use, arms, A, top, low, R, K, big(sure).sum())
    x0 = {m: G(arms[m].astype(np.float32), 1.5) > np.maximum(1.2 * z['top'], z['top'] + 3) for m in ('rule cf', 'NEW from size 1')}
    first(tag, x0, ok, cut, R, K, sure)


def table(kind, use, arms, A, top, low, R, K, every):
    base = np.where(use, G(A, 1.5), 0)
    blocks = [(i, k) for i in range(0, R, 4) for k in range(0, K, 4) if use[i * C:i * C + 4 * C, k * C:k * C + 4 * C].any()]
    print('   %s: %.1f %% of the px' % (kind, 100 * use.sum() / max(1, every)))
    S = {}
    for name, v in arms.items():
        x = G(v.astype(np.float32), 1.5)
        over, under = np.where(use, np.maximum(x - 1.05 * top, 0), 0), np.where(use, np.maximum(low / 1.05 - x, 0), 0)
        px = use & (x > np.maximum(1.2 * top, top + 3))
        S[name] = np.array([[q[i * C:(i + 4) * C, k * C:(k + 4) * C].sum(dtype=np.float64) for i, k in blocks] for q in (over, under, px, base, use)])
    dr = np.random.default_rng(5).integers(0, len(blocks), (200, len(blocks)))
    fig = lambda s: np.array([100 * s[0] / s[3], 100 * s[1] / s[3], 100 * s[2] / s[4]])      # noqa: E731
    for name, s in S.items():
        a, b = fig(s.sum(1)), np.array([fig(s[:, d].sum(1)) - fig(S['rule cf'][:, d].sum(1)) for d in dr])
        q = np.percentile(b, (2.5, 97.5), axis=0)
        print('     %-24s light over the planes %6.3f %% [%+.3f %+.3f] | under %6.3f %% [%+.3f %+.3f] | px over %6.3f %% [%+.3f %+.3f]' % (name, a[0], q[0, 0], q[1, 0], a[1], q[0, 1], q[1, 1], a[2], q[0, 2], q[1, 2]), flush=True)


def first(tag, x0, ok, cut, R, K, sure):
    # the first judge once more with bars, in its own cells
    f0 = {m: cut(v.astype(np.float32)) for m, v in x0.items()}
    d = [(i, k) for i in range(0, R, 4) for k in range(0, K, 4) if ok[i:i + 4, k:k + 4].any()]
    t = np.array([[np.where(ok, f0['NEW from size 1'] - f0['rule cf'], 0)[i:i + 4, k:k + 4].sum(), ok[i:i + 4, k:k + 4].sum()] for i, k in d])
    e = np.array([100 * t[c, 0].sum() / t[c, 1].sum() for c in np.random.default_rng(6).integers(0, len(d), (200, len(d)))])
    g = np.where(ok, f0['NEW from size 1'] - f0['rule cf'], 0)
    print('  first judge, new less old: %+.3f points [%+.3f %+.3f]; cells worse by over 2 %% of px %d, better %d' % ((100 * t[:, 0].sum() / t[:, 1].sum(), *np.percentile(e, (2.5, 97.5)), (g > .02).sum(), (g < -.02).sum())))
    np.savez_compressed(MINE / 'out' / ('second-%s.npz' % tag), sure=sure, change=g)


def once(tag):
    stack.last = stack(tag)
    return stack.last


hold.stack = once
for t in tags:
    hold.main(t)
    second(t)
