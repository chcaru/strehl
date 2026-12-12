"""Lane gate-windows: detail and noise from two captures of one plan (B5 and B6, 1 s at step 9, session 2), each
rendered under both estimators, with lane pair's instrument (`../../pair/scripts/masters.py`, imported, not copied).

  python replicate.py <out.json> [A capture 1 tag, A capture 2 tag, B capture 1 tag, B capture 2 tag, tiles dir]

Defaults: the isolated renders (b5-wit-iso b6-wit-iso b5-win-iso b6-win-iso, tiles). End to end (as shipped plus the
fixes): b5-wit-dbg b6-wit-gpu b5-win-fix b6-win-fix tiles-e2e.

Why: on one capture, the witness arm's one-shot and rebuilt planes carry demosaicing products and their own noise in
the in-focus tiles, which a noise fit on flat (out-of-focus, many-plane) tiles does not hold, so "ring power less
fitted noise" counts them as detail (`masters-gw.py` reads B5's windows arm at 0.3 to 0.7 of the witness's there).
Two captures of one plan have independent noise and independent sampling phase (the stand sways between them):
  cross  C = sum Re F(B5) conj F(B6)   what both captures carry: detail (and anything deterministic in the scene or
                                       the pipeline at that place)
  noise  N = 1/2 sum |F(B5) - F(B6)|^2 what differs: noise, and whatever else differs between the captures
Arm measures, B (windows-first) over A (witness): detail amplitude sqrt(C_B / C_A), noise N_B / N_A, per ring,
median over tiles with a 95 % bootstrap. Geometry, tile cutting, level matching and the residual registration are the
pair lane's (each render mapped onto B5-witness by an affine field from phase correlation). Tiles: 256 px on B5's
grid; subject = level over 8 % of the 99th percentile; lit texture = the top tenth of the cross power of the witness
arm's B5 with the windows arm's B6 in 0.15-0.35 cycles/px over level^2 (favouring neither arm); smooth = the lowest
third. The controls: lane pair's plants on the witness arm's two captures (white noise added to one, a [1 2 1] blur on
both), which show C ignores noise and reads a blur's squared transfer.
How it can be fooled: C counts a deterministic artefact both captures share (a demosaic leak at a fixed place, a
restoration halo: the restoration is off here) as detail; N overstates noise where focus or drift differ between
the captures.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/review-gate/experiments/frontier-impl-2026-12-10/pair/scripts')
import masters as M  # noqa: E402

M.SCR = pathlib.Path('C:/strehl-scratch/impl/review-gate')
M.OUT = M.SCR / 'out'
M.TIL = M.SCR / 'tiles'
TAGS = ('b5-wit-iso', 'b6-wit-iso', 'b5-win-iso', 'b6-win-iso')
if len(sys.argv) >= 7:
    TAGS = tuple(sys.argv[2:6])
    M.TIL = M.SCR / sys.argv[6]


def select():
    p = M.TIL / 'tiles.json'
    if p.exists():
        return json.loads(p.read_text())
    ref = TAGS[0]
    ref_img = M.load(ref)
    h, w = ref_img.shape[:2]
    pts = M.grid(h, w)
    imgs = {t: (M.geometry(t, ref), M.load(t)) for t in TAGS}
    ring = (M.FR >= 0.15) & (M.FR < 0.35)
    rows = []
    for y, x in pts:
        cs = []
        for t in (TAGS[0], TAGS[3]):
            g, img = imgs[t]
            c = M.cut(img, g, y, x)
            if c is None:
                break
            cs.append((c / np.array(g['scale'], np.float32)).mean(2))
        if len(cs) < 2:
            continue
        lvl = float(np.mean([c.mean() for c in cs]))
        Fa = np.fft.fft2((cs[0] - cs[0].mean()) * M.HANN)
        Fb = np.fft.fft2((cs[1] - cs[1].mean()) * M.HANN)
        rows.append(dict(y=y, x=x, level=lvl, texture=float((Fa[ring] * np.conj(Fb[ring])).real.sum() / max(lvl, 1e-9) ** 2)))
    lv = np.array([r['level'] for r in rows])
    top = np.percentile(lv, 99)
    subj = [r for r in rows if r['level'] > M.GROUND_FRAC * top]
    st = np.array([r['texture'] for r in subj])
    t33, t90 = np.percentile(st, [33.3, 90.0])
    for r in subj:
        r['smooth'] = bool(r['texture'] <= t33)
        r['lit_texture'] = bool(r['texture'] >= t90)
    sel = dict(meta=dict(ref=ref, chosen_on=list(TAGS), subject=len(subj), lit_texture=int(sum(r['lit_texture'] for r in subj)),
                         smooth=int(sum(r['smooth'] for r in subj))), tiles=subj)
    M.TIL.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(sel))
    return sel


def main(out):
    sel = select()
    M.extract(list(TAGS))
    tiles = sel['tiles']
    cls = {k: np.array([t[k] for t in tiles]) for k in ('smooth', 'lit_texture')}
    cls['subject'] = np.ones(len(tiles), bool)
    res = dict(meta=sel['meta'], rings=M.RINGS)
    print('rings', M.RINGS, 'classes', {k: int(v.sum()) for k, v in cls.items()})
    print('windows-first (B) over witness (A), each arm the captures B5 and B6: %s' % (TAGS,))
    M.arm_compare('windows_over_witness', (TAGS[0], TAGS[1]), (TAGS[2], TAGS[3]), cls, res)
    # The controls first in the record, run here after: lane pair's plants on the witness arm's two captures (white
    # noise added to one: N rises as expected, C does not move; a [1 2 1] blur on both: C reads the squared transfer).
    import shutil
    shutil.copyfile(M.TIL / (TAGS[1] + '.npy'), M.TIL / 'B6.npy')
    M._F['B5'] = M.spectra(TAGS[0])
    M._F['B6'] = M.spectra(TAGS[1])
    M.plants(res, cls)
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
