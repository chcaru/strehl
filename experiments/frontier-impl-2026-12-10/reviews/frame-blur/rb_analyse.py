"""Review of lane frame-blur: the beetle's members under this review's own spectral measure, and the checks of item 2.

  python rb_analyse.py <measure dir> <out dir>

Inputs: `<measure dir>/rows-n{1..4}.jsonl.gz` (the lane's detector input, recomputed by rb_measure.py) and
`<measure dir>/spec/<stack>/<frame>.npz` (this review's per-colour-plane spectra), and the lane's
`frame-blur/results/members-a.jsonl.gz` and `rows-slim.jsonl.gz` for the reproduction check.

The measure (M). Per group, per colour plane c (R, G1, G2, B, each alone):
- tiles: the 16 tiles with the highest median over the four members of the normalised power in 0.1 <= |f| < 0.35
  cycles per plane pixel, summed over the two green planes, with no clipped site in any member or plane (the choice
  is symmetric in the members);
- S[m, c](bin) = sum over those tiles of the power over the tile's mean squared, minus the noise floor the injected
  A7CR ISO 100 model predicts for that tile (variance 0.404 mean + 1.78 DN^2, white, through the Hann window);
- strips: Y = bins with |fx| < 1/16 and 1/8 <= fy < 3/8 (detail that varies along y), X = bins with fy < 1/16 and
  1/8 <= |fx| < 3/8 (detail that varies along x);
- in-group: Qy[m, c] = sqrt(Y_m / mean of Y over the other three members), Qx likewise; the member's score
  Qg = median over the four planes of sqrt(Qy^2 / Qx^2) (one-axis loss along y, relative to x);
- absolute (beetle only): the same Y and X over n1's group at the same plane (n1's mean member), same tile indices:
  Qa = median over planes of sqrt((Y_m / Y_n1) / (X_m / X_n1)).
- direction: over bins with 0.06 <= |f| < 0.4 and fy > 0, the member's ratio to the other three's mean (green planes
  summed), 1 - R fitted by a fx^2 + b fy^2 + 2 c fx fy (weighted by the reference power); the smear's direction
  theta = 0.5 atan2(2c, a - b) in degrees from the image x axis (90 = along the sensor's columns).

Checks of item 2:
- member index: flags and Qg by member index per stack, n1 included;
- each colour plane alone: Qy / Qx per plane for the lane's flagged members;
- noise: on the 16 darkest tiles (lowest mean), raw power (not normalised) in the high strips (3/8 <= f < 1/2) along
  y over along x; motion blurs the scene, not the sensor's noise, so this ratio should not move with the smear;
- rows: each plane's row profile (mean over the central columns), minus a 31-row running median, RMS over the mean
  level; banding from lamp flicker or a row read-out effect would raise it in the affected members;
- focus: the flagged members' Qx (an isotropic loss lowers x too).
"""
import collections
import gzip
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
LANE = HERE.parents[2] / 'frame-blur'
sys.path.insert(0, str(LANE / 'scripts'))
import fb_detect  # noqa: E402  (the lane's detector, unchanged)

COL = ['R', 'G1', 'G2', 'B']
T = 256
HANN = np.outer(np.hanning(T), np.hanning(T))
W2 = float((HANN ** 2).sum())
fy = (np.arange(16) + 0.5) / 32
fx = (np.arange(32) - 16 + 0.5) / 32
FX, FY = np.meshgrid(fx, fy)
FR = np.hypot(FX, FY)
YS = (np.abs(FX) < 1 / 16) & (FY >= 1 / 8) & (FY < 3 / 8)
XS = (FY < 1 / 16) & (np.abs(FX) >= 1 / 8) & (np.abs(FX) < 3 / 8)
YH = (np.abs(FX) < 1 / 16) & (FY >= 3 / 8)
XH = (FY < 1 / 16) & (np.abs(FX) >= 3 / 8)
SEL = (FR >= 0.1) & (FR < 0.35)
DIRB = (FR >= 0.06) & (FR < 0.4)
STACKS = {'n1': 'stack-1797077710177-12054', 'n2': 'stack-1797078314399-12054', 'n3': 'stack-1797078967033-12054',
          'n4': 'stack-1797079348439-12054'}


def load_npz(mdir, stack, frame):
    d = np.load(mdir / 'spec' / stack / (frame + '.npz'))
    out = {}
    for c in COL:
        sp = d[c + '_spec'].astype(np.float64)
        mu = d[c + '_mean'].astype(np.float64)
        noise = 64 * W2 * (0.404 * np.maximum(mu, 0) + 1.78)
        out[c] = dict(raw=sp, norm=(sp - noise[:, None, None]) / np.maximum(mu, 1.0)[:, None, None] ** 2, mean=mu,
                      clip=d[c + '_clip'], rows=d[c + '_rows'])
    return out


def row_rms(r):
    from scipy.ndimage import median_filter
    hp = r - median_filter(r, size=31, mode='nearest')
    return float(np.sqrt(np.mean(hp[40:-40] ** 2)) / max(np.mean(r), 1.0))


def direction(S_m, S_ref):
    w = S_ref.clip(min=0)
    m = DIRB & (w > 0)
    R = S_m[m] / w[m]
    y = 1 - R
    A = np.stack([FX[m] ** 2, FY[m] ** 2, 2 * FX[m] * FY[m]], 1)
    sw = np.sqrt(w[m] / w[m].max())
    coef, *_ = np.linalg.lstsq(A * sw[:, None], y * sw, rcond=None)
    a, b, c = coef
    th = 0.5 * np.degrees(np.arctan2(2 * c, a - b)) % 180
    # strength: the largest eigenvalue of [[a, c], [c, b]]
    ev = np.linalg.eigvalsh(np.array([[a, c], [c, b]]))
    return float(th), float(ev[-1]), float(ev[0])


def main():
    mdir, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for t in STACKS:
        rows += [json.loads(l) for l in gzip.open(mdir / ('rows-%s.jsonl.gz' % t), 'rt')]
    # reproduction of the lane's detector input and verdicts
    lane_rows = {}
    for l in gzip.open(LANE / 'results' / 'rows-slim.jsonl.gz', 'rt'):
        r = json.loads(l)
        if r['tag'] in STACKS:
            lane_rows[(r['stack'], r['frame'])] = r
    maxrel = 0.0
    for r in rows:
        lr = lane_rows.get((r['stack'], r['frame']))
        if lr is None or 'sec' not in lr:
            continue
        a, b = np.array(r['sec']), np.array(lr['sec'])
        maxrel = max(maxrel, float(np.max(np.abs(a - b) / np.maximum(np.abs(b), 1e-30))))
    lane_mem = {}
    for l in gzip.open(LANE / 'results' / 'members-a.jsonl.gz', 'rt'):
        r = json.loads(l)
        if r['tag'] in STACKS:
            lane_mem[(r['stack'], r['frame'])] = r
    groups = fb_detect.groups_of(rows)
    det = {}
    sdiff = 0.0
    for k, mem in groups.items():
        if len(mem) < 4:
            continue
        d = fb_detect.detector(mem, 'sec')
        for i, m in enumerate(mem):
            det[(m['stack'], m['frame'])] = dict(s=d['s'][i], aniso=d['aniso'][i], axis=d['axis'][i])
            lm = lane_mem.get((m['stack'], m['frame']))
            if lm is not None and lm['s'] is not None:
                sdiff = max(sdiff, abs(lm['s'] - d['s'][i]))
    repro = dict(sec_max_rel_diff=maxrel, frames_compared=len(rows), detector_s_max_abs_diff=sdiff)
    print('reproduction', repro, flush=True)

    # n1 reference spectra per plane (mean member), by ordinal
    n1ref = {}
    res = []
    order = ['n1', 'n2', 'n3', 'n4']
    for t in order:
        for k, mem in groups.items():
            if mem[0]['tag'] != t or len(mem) != 4:
                continue
            sp = [load_npz(mdir, m['stack'], m['frame']) for m in mem]
            # tiles, symmetric in the members
            G = np.median(np.stack([sum(s[c]['norm'][:, SEL].sum(1) for c in ('G1', 'G2')) for s in sp]), 0)
            clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in COL]), 0) for s in sp]), 0)
            G = np.where(clip > 0, -np.inf, G)
            tiles = np.argsort(-G)[:16]
            S = np.array([[s[c]['norm'][tiles].sum(0) for c in COL] for s in sp])        # 4 x 4 x 16 x 32
            dark = np.argsort(np.median(np.stack([s['G1']['mean'] for s in sp]), 0))[:16]
            if t == 'n1':
                n1ref[mem[0]['ordinal']] = (S.mean(0), tiles)
            Y = S[:, :, YS].sum(-1)
            X = S[:, :, XS].sum(-1)
            for i, m in enumerate(mem):
                oth = [j for j in range(4) if j != i]
                qy = np.sqrt(np.maximum(Y[i] / Y[oth].mean(0), 1e-6))
                qx = np.sqrt(np.maximum(X[i] / X[oth].mean(0), 1e-6))
                qg = float(np.median(qy / qx))
                ref = n1ref.get(mem[0]['ordinal'])
                qa = None
                if ref is not None:
                    Sr = np.array([sp[i][c]['norm'][ref[1]].sum(0) for c in COL])
                    Yr, Xr = ref[0][:, YS].sum(-1), ref[0][:, XS].sum(-1)
                    qa = float(np.median(np.sqrt(np.maximum((Sr[:, YS].sum(-1) / Yr) / (Sr[:, XS].sum(-1) / Xr),
                                                            1e-6))))
                g_m = S[i, 1] + S[i, 2]
                g_r = (S[oth, 1] + S[oth, 2]).mean(0)
                th, ev1, ev0 = direction(g_m, g_r)
                nraw_y = np.median([sp[i]['G1']['raw'][dt][YH].sum() for dt in dark])
                nraw_x = np.median([sp[i]['G1']['raw'][dt][XH].sum() for dt in dark])
                d = det[(m['stack'], m['frame'])]
                res.append(dict(tag=t, ordinal=m['ordinal'], group=m['group'], member=m['member'], frame=m['frame'],
                                t_ms=m['t_ms'], s=d['s'], aniso=d['aniso'], axis=d['axis'],
                                flag=bool(d['s'] < 0.94 and d['aniso'] < 0.96), Qg=qg, Qa=qa,
                                qy=[float(v) for v in qy], qx=[float(v) for v in qx], theta=th, ev1=ev1, ev0=ev0,
                                noise_yx=float(nraw_y / nraw_x),
                                rows_rms=[row_rms(sp[i][c]['rows']) for c in COL]))
            print(t, k[2], flush=True) if False else None
    (out / 'members-review.json').write_text(json.dumps(dict(reproduction=repro, members=res)))
    print('written', len(res))


if __name__ == '__main__':
    main()
