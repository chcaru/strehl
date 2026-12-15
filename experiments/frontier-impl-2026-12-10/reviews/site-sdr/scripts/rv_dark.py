"""Dark gradients next to the black ground, large and medium sizes (review of site-sdr). Reads only.

Window: the 400 px window with the most pixels whose reference luminance is between 0.0003 and 0.01 and that
lie within 12 px of the exactly black ground. Panels: reference (linear area reduce, 8-bit) | today | new,
all three with the same display transform: codes multiplied by 4 and clipped (shows banding; not a picture).
Also counts, over that window's dark pixels, the distinct green codes and the share of 2x2 blocks that are
flat in the size while the reference changes there by more than half a code (a crude banding score).

  python rv_dark.py OUT TAG...
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv_measure import S, W709, area, dec, enc, read, tier_files  # noqa: E402


def main():
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    rows = {}
    for tag in sys.argv[2:]:
        code, top = read(S / 'dev' / tag / 'sdr.avif')
        full = dec(code.astype(np.float32) / top); del code
        today, new = tier_files('staging-old-p', tag), tier_files('staging-new-p', tag)
        for size in ('medium', 'large'):
            n8, _ = read(new[size]); t8, _ = read(today[size])
            h, w = n8.shape[:2]
            ref = area(full, (w, h)); lum = ref @ W709
            black = lum == 0
            near = np.zeros_like(black)
            ys, xs = np.nonzero(black)
            k = np.zeros((h + 24, w + 24), np.int32)
            ii = np.pad(black.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            yy, xx = np.mgrid[0:h, 0:w]
            y0, y1 = np.clip(yy - 12, 0, h), np.clip(yy + 13, 0, h)
            x0, x1 = np.clip(xx - 12, 0, w), np.clip(xx + 13, 0, w)
            near = (ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0]) > 0
            dark = (lum > 0.0003) & (lum < 0.01) & near
            jj = np.pad(dark.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            s = 400
            best, at = -1, (0, 0)
            for y in range(0, h - s + 1, 16):
                for x in range(0, w - s + 1, 16):
                    v = jj[y + s, x + s] - jj[y, x + s] - jj[y + s, x] + jj[y, x]
                    if v > best:
                        best, at = v, (x, y)
            x, y = at
            r8 = np.round(enc(ref) * 255).astype(np.uint8)
            refc = enc(ref)[..., 1] * 255
            stats = {}
            for label, a in (('ref', r8), ('today', t8), ('new', n8)):
                win = a[y:y + s, x:x + s, 1].astype(np.int16)
                m = dark[y:y + s, x:x + s]
                rc = refc[y:y + s, x:x + s]
                flat = (win[:-1, :-1] == win[1:, 1:]) & (win[:-1, :-1] == win[1:, :-1]) & (win[:-1, :-1] == win[:-1, 1:])
                change = np.abs(rc[:-1, :-1] - rc[1:, 1:]) > 0.5
                mm = m[:-1, :-1]
                stats[label] = {'distinct_green_codes': int(len(np.unique(win[m]))),
                                'flat_where_ref_changes_pct': float(100 * (flat & change & mm).sum() / max(1, (change & mm).sum()))}
            gap = np.full((s, 6, 3), 128, np.uint8)
            boost = lambda a: np.clip(a[y:y + s, x:x + s].astype(np.int32) * 4, 0, 255).astype(np.uint8)
            name = f'rv-dark-{tag}-{size}-x{x}-y{y}-s{s}-x4-sdrexport-linear-vs-today-vs-new.png'
            Image.fromarray(np.hstack([boost(r8), gap, boost(t8), gap, boost(n8)]), 'RGB').save(out / name)
            rows[f'{tag}-{size}'] = {'window': [x, y, s], 'dark_px': int(best), **stats}
            print(name, json.dumps(rows[f'{tag}-{size}']), flush=True)
        del full
    (out / 'dark.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
