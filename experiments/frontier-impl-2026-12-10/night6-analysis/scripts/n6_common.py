"""Night 6 analysis: shared helpers. The spectral measure is the blur reviewer's, imported unchanged
(`reviews/frame-blur/rb_analyse.py`: load_npz, COL, SEL, YS, XS, direction); `ref_of` and `qa` are copied from
`rb_n4score.py` without change. The in-group measure M (`ingroup`) restates `rb_analyse.main`'s in-group lines and is
checked against night 4's stored Qg rows (n6_settle.py prints the check)."""
import gzip
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
EXP = HERE.parents[2]
sys.path.insert(0, str(EXP / 'reviews' / 'frame-blur'))
sys.path.insert(0, str(EXP / 'frame-blur' / 'scripts'))
import rb_analyse as A  # noqa: E402
import fb_detect  # noqa: E402

MDIR = pathlib.Path('C:/strehl-scratch/impl/night6-analysis/m')
_cache = {}


def rows(tag, base_only=True):
    out = [json.loads(l) for l in gzip.open(MDIR / ('rows-%s.jsonl.gz' % tag), 'rt')]
    if base_only:
        out = [r for r in out if r['tier'] == 'base']
    return sorted(out, key=lambda r: (r['t_ms'], r['member']))


def groups(rs):
    g = {}
    for r in rs:
        g.setdefault(r['group'], []).append(r)
    return {k: sorted(v, key=lambda r: r['member']) for k, v in g.items() if len(v) == 4}


def spec(r):
    k = (r['stack'], r['frame'])
    if k not in _cache:
        _cache[k] = A.load_npz(MDIR, r['stack'], r['frame'])
    return _cache[k]


def ref_of(specs):
    G = np.median(np.stack([sum(s[c]['norm'][:, A.SEL].sum(1) for c in ('G1', 'G2')) for s in specs]), 0)
    clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in A.COL]), 0) for s in specs]), 0)
    tiles = np.argsort(-np.where(clip > 0, -np.inf, G))[:16]
    S = np.array([[s[c]['norm'][tiles].sum(0) for c in A.COL] for s in specs]).mean(0)
    return S, tiles


def qa(s, ref):
    S_ref, tiles = ref
    Sr = np.array([s[c]['norm'][tiles].sum(0) for c in A.COL])
    q = np.sqrt(np.maximum((Sr[:, A.YS].sum(-1) / S_ref[:, A.YS].sum(-1)) /
                           (Sr[:, A.XS].sum(-1) / S_ref[:, A.XS].sum(-1)), 1e-6))
    th, _, _ = A.direction(Sr[1] + Sr[2], S_ref[1] + S_ref[2])
    return float(np.median(q)), float(th)


def ingroup(mem):
    """The reviewer's in-group M for one group of four (rb_analyse.main): per member Qg."""
    sp = [spec(m) for m in mem]
    G = np.median(np.stack([sum(s[c]['norm'][:, A.SEL].sum(1) for c in ('G1', 'G2')) for s in sp]), 0)
    clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in A.COL]), 0) for s in sp]), 0)
    G = np.where(clip > 0, -np.inf, G)
    tiles = np.argsort(-G)[:16]
    S = np.array([[s[c]['norm'][tiles].sum(0) for c in A.COL] for s in sp])
    Y = S[:, :, A.YS].sum(-1)
    X = S[:, :, A.XS].sum(-1)
    out = []
    for i in range(4):
        oth = [j for j in range(4) if j != i]
        qy = np.sqrt(np.maximum(Y[i] / Y[oth].mean(0), 1e-6))
        qx = np.sqrt(np.maximum(X[i] / X[oth].mean(0), 1e-6))
        out.append(float(np.median(qy / qx)))
    return out


def lane_rule2(mem):
    """The frame-blur lane's detector, rule 2, on one group (fb_detect.detector, unchanged)."""
    d = fb_detect.detector(mem, 'sec')
    if d is None:
        return None, None
    return [bool(s is not None and s < 0.94 and a < 0.96) for s, a in zip(d['s'], d['aniso'])], d['s']


def summ(v, line=0.970):
    v = np.asarray(v, float)
    return dict(n=int(len(v)), median=round(float(np.median(v)), 4), p10=round(float(np.percentile(v, 10)), 4),
                min=round(float(v.min()), 4), share_under=round(float((v < line).mean()), 3))
