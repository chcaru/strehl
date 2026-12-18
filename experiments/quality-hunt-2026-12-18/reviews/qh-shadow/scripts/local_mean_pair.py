"""Review of qh-shadow: the engine's average of six repeat groups against a locally registered average of the same six
groups (the prototype), matched crops, one fixed display transform.

    python -I local_mean_pair.py <out.png> <x> <y> <size> <zoom> <engine master> <group master> ...

The crop is cut from the engine's master at (x, y). Each group's single render is registered onto that crop by
phase correlation (shadow.phase_corr, up 20, green clipped at 0.5, on the crop plus a 32 px margin) and moved by a
Fourier shift (no resampling loss), then the groups are averaged with equal weights (the engine's mean fold also
weights them equally). Restoration off in every master. Panels: engine | local average | the first group alone.
Display (v - 0.00025) / (1.1539 - 0.00025), sRGB curve, nearest-neighbour zoom. Also prints the two averages'
fine-band power ratio (0.25-0.40 cycles/px, green) and the flat-region control is the caller's second crop.
"""
import json
import sys

import numpy as np
import tifffile

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts')
import shadow as S  # noqa: E402

out, x, y, s, zoom = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
eng = tifffile.memmap(sys.argv[6])
groups = [tifffile.memmap(p) for p in sys.argv[7:]]
M = 32
e = np.asarray(eng[y - M:y + s + M, x - M:x + s + M, :3], np.float64)
acc = np.zeros_like(e)
shifts = []
for g in groups:
    # coarse whole-pixel search first (the single renders sit up to a few px from the engine's gauge)
    big = np.asarray(g[y - M - 16:y + s + M + 16, x - M - 16:x + s + M + 16, :3], np.float64)
    dy, dx = S.phase_corr(np.minimum(e[..., 1], 0.5), np.minimum(big[16:-16, 16:-16, 1], 0.5), up=20)
    moved = np.stack([S.fshift(big[..., c], dy, dx)[16:-16, 16:-16] for c in range(3)], -1)
    acc += moved
    shifts.append((round(dy, 2), round(dx, 2)))
loc = acc / len(groups)
first = np.stack([S.fshift(np.asarray(groups[0][y - M - 16:y + s + M + 16, x - M - 16:x + s + M + 16, c],
                                      np.float64), *shifts[0])[16:-16, 16:-16] for c in range(3)], -1)
crop = (slice(M, M + s), slice(M, M + s))
pe, pl = (S.band_power(v[crop][..., 1], 0.25, 0.40) for v in (e, loc))
panels = []
for v in (e, loc, first):
    d = S.srgb_enc((v[crop] - 0.00025) / (1.1539 - 0.00025))
    panels.append(np.repeat(np.repeat(d, zoom, 0), zoom, 1))
S.save_png(S.row(panels), out)
rec = dict(x=x, y=y, size=s, zoom=zoom, engine=sys.argv[6], groups=sys.argv[7:], shifts_yx=shifts,
           fine_power_0p25_0p40_engine_over_local=round(pe / pl, 3))
json.dump(rec, open(out[:-4] + '.json', 'w'), indent=1)
print(json.dumps(rec)[:400])
