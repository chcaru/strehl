"""Lane rig-night4, Part 3: score a block of groups at one focus position in the blur reviewer's absolute measure.

    python n4score.py ref  <stack folder> <focus>            spectra of the reference group (the plane nearest FOCUS)
    python n4score.py block <tag> <stack folder> [<refname> ...]   score every frame of a block against the references

The measure is the reviewer's (`reviews/frame-blur/rb_analyse.py` on impl/review-blur, 4acb6d9f5), not changed: each
colour plane alone, 256 px tiles at origin 192, Hann power binned 16 x 32 on the half plane, normalised by the tile
mean squared after the injected A7CR ISO 100 noise floor; the reference's 16 tiles (highest median green power in
0.1 <= |f| < 0.35, no clipped site); per frame Qa = median over the four colour planes of
sqrt((Y / Y_ref) / (X / X_ref)), Y the strip of detail varying along y, X along x. Smeared when Qa < 0.970 (the
reviewer's still range, n1 against its neighbour plane: 0.970 to 1.029). Also: the in-group M (Qg, against the
other three members; smeared under 0.978) and the direction theta of the member's loss against the reference (90 =
along the sensor's y), as the reviewer computes them. The frame spectra are reused from rb_measure.py's my_measure().

Each RAW is restored by the installed receiver's strehl-raw-archive into a temporary folder, read with rawpy
(raw_image_visible copied inside the context), measured and deleted. Outputs: <scratch>/score/<tag>.json.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import rawpy

RB = pathlib.Path('C:/strehl-scratch/impl/wt/review-blur/experiments/frontier-impl-2026-12-10/reviews/frame-blur')
sys.path.insert(0, str(RB))
import rb_measure  # noqa: E402  (identity, my_measure: the reviewer's code, unchanged)
import rb_analyse  # noqa: E402  (strips, noise floor, direction: unchanged)

SCR = pathlib.Path(os.environ.get('STREHL_RIG_SCR', 'C:/strehl-scratch/impl/rig-night4/s'))
OUT = SCR / 'score'
OUT.mkdir(parents=True, exist_ok=True)
ARCH = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'
COL = rb_analyse.COL


def spectra(folder, straw):
    with tempfile.TemporaryDirectory(dir=str(SCR)) as td:
        subprocess.run([str(ARCH), 'restore', str(folder / straw), '--output-dir', td], check=True, capture_output=True)
        arw = pathlib.Path(td) / straw[:-6]
        with rawpy.imread(str(arw)) as raw:
            img = raw.raw_image_visible.copy()
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            black = float(np.mean(raw.black_level_per_channel))
            white = float(raw.white_level)
    m = rb_measure.my_measure(img, pat, desc, black, white)
    out = {}
    for c in COL:
        sp, mu = m[c]['spec'].astype(np.float64), m[c]['mean'].astype(np.float64)
        noise = 64 * rb_analyse.W2 * (0.404 * np.maximum(mu, 0) + 1.78)
        out[c] = dict(norm=(sp - noise[:, None, None]) / np.maximum(mu, 1.0)[:, None, None] ** 2, mean=mu, clip=m[c]['clip'])
    return out


def frames(folder):
    ident = rb_measure.identity(folder)
    rows = [dict(name=k, **v) for k, v in ident.items() if (folder / k).exists()]
    return sorted(rows, key=lambda r: (r['ordinal'], r['member'] or 0))


def ref(folder, focus):
    folder = pathlib.Path(folder)
    rows = frames(folder)
    best = min({r['focus'] or 0 for r in rows if r['focus'] is not None}, key=lambda f: abs(f - focus))
    mem = [r for r in rows if r['focus'] == best and r['tier'] == 'base'][:4]
    sp = [spectra(folder, r['name']) for r in mem]
    G = np.median(np.stack([sum(s[c]['norm'][:, rb_analyse.SEL].sum(1) for c in ('G1', 'G2')) for s in sp]), 0)
    clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in COL]), 0) for s in sp]), 0)
    G = np.where(clip > 0, -np.inf, G)
    tiles = np.argsort(-G)[:16]
    S = np.array([[s[c]['norm'][tiles].sum(0) for c in COL] for s in sp]).mean(0)
    name = '%s@%d' % (folder.name, best)
    np.savez(OUT / ('ref-%s.npz' % folder.name), S=S, tiles=tiles)
    print(json.dumps(dict(ref=name, focus=best, frames=[r['name'] for r in mem])))


def qa(spec, S_ref, tiles):
    Sr = np.array([spec[c]['norm'][tiles].sum(0) for c in COL])
    Yr, Xr = S_ref[:, rb_analyse.YS].sum(-1), S_ref[:, rb_analyse.XS].sum(-1)
    q = np.sqrt(np.maximum((Sr[:, rb_analyse.YS].sum(-1) / Yr) / (Sr[:, rb_analyse.XS].sum(-1) / Xr), 1e-6))
    g_m, g_r = Sr[1] + Sr[2], S_ref[1] + S_ref[2]
    th, ev1, ev0 = rb_analyse.direction(g_m, g_r)
    return float(np.median(q)), th


def block(tag, folder, refs):
    folder = pathlib.Path(folder)
    rows = frames(folder)
    R = {n: np.load(OUT / ('ref-%s.npz' % n)) for n in refs}
    specs = {r['name']: spectra(folder, r['name']) for r in rows}
    res = []
    groups = {}
    for r in rows:
        groups.setdefault(r['group'], []).append(r)
    for g, mem in groups.items():
        sp = [specs[m['name']] for m in mem]
        if len(mem) == 4:
            Gm = np.median(np.stack([sum(s[c]['norm'][:, rb_analyse.SEL].sum(1) for c in ('G1', 'G2')) for s in sp]), 0)
            clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in COL]), 0) for s in sp]), 0)
            tiles = np.argsort(-np.where(clip > 0, -np.inf, Gm))[:16]
            S = np.array([[s[c]['norm'][tiles].sum(0) for c in COL] for s in sp])
            Y, X = S[:, :, rb_analyse.YS].sum(-1), S[:, :, rb_analyse.XS].sum(-1)
        for i, m in enumerate(mem):
            row = dict(frame=m['name'], group=g, ordinal=m['ordinal'], member=m['member'], t_ms=m['t_ms'], focus=m['focus'])
            for n, ref_ in R.items():
                row['Qa_' + n], row['theta_' + n] = qa(sp[i], ref_['S'], ref_['tiles'])
            if len(mem) == 4:
                oth = [j for j in range(4) if j != i]
                qy = np.sqrt(np.maximum(Y[i] / Y[oth].mean(0), 1e-6))
                qx = np.sqrt(np.maximum(X[i] / X[oth].mean(0), 1e-6))
                row['Qg'] = float(np.median(qy / qx))
            res.append(row)
    summ = dict(tag=tag, folder=str(folder), frames=len(res), groups=len(groups))
    for n in refs:
        v = np.array([r['Qa_' + n] for r in res])
        th = np.array([r['theta_' + n] for r in res if r['Qa_' + n] < 0.970])
        summ[n] = dict(median=round(float(np.median(v)), 3), p10=round(float(np.percentile(v, 10)), 3),
                       min=round(float(v.min()), 3), share_smeared=round(float((v < 0.970).mean()), 3),
                       theta_median_smeared=None if len(th) == 0 else round(float(np.median(th)), 1))
    qg = np.array([r['Qg'] for r in res if 'Qg' in r])
    summ['ingroup_share_under_0.978'] = None if len(qg) == 0 else round(float((qg < 0.978).mean()), 3)
    (OUT / ('%s.json' % tag)).write_text(json.dumps(dict(summary=summ, rows=res)))
    print(json.dumps(summ))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'ref':
        ref(a[1], int(a[2]))
    elif a[0] == 'block':
        block(a[1], a[2], a[3:])
    else:
        raise SystemExit(__doc__)
