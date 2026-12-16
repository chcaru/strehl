"""Round 2 review of site-sdr: is the linear bicubic softer than round 1, and does it show?

Per photograph, at thumb and medium: the window (at most 400 px) with the most fine detail in the
reference (mean squared Laplacian of the area-reduced export's sRGB-coded luminance, 8 px steps).
Panels: area reference | round 1 (Lanczos on codes) | round 2 (linear bicubic), and at medium also
Strehl's own 1600 px Web rendition, unsharpened then sharpened (the lane's 16-bit TIFFs, rounded).
Detail = mean squared Laplacian of coded luminance in the window, as a ratio. Control first: a 64 px
window of exactly black ground (detail must be about 0), and round 2 blurred by sigma 0.7 px (must drop).
Display transform: the decoded sRGB codes as they are, the same for every panel.

  python r2_soft.py OUTDIR TAG...
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv_measure import S, area, dec, enc, read  # noqa: E402

R1 = S / 'staging-new-p' / 'pairs'
R2 = S / 'round2' / 'staging-lin' / 'pairs'
YW = np.array([0.2126, 0.7152, 0.0722])


def tier(base, tag, size):
    return read(next((base / tag).glob(f'{size}.*.avif')))[0]


def lap(c8):
    y = c8.astype(np.float64) @ YW / 255
    l = 4 * y[1:-1, 1:-1] - y[:-2, 1:-1] - y[2:, 1:-1] - y[1:-1, :-2] - y[1:-1, 2:]
    return l


def detail(c8):
    return float((lap(c8) ** 2).mean())


def main():
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    rows = {}
    for tag in sys.argv[2:]:
        code, top = read(S / 'dev' / tag / 'sdr.avif')
        full = dec(code.astype(np.float32) / top)
        black = (code.max(axis=2) == 0).astype(np.float32); del code
        for size in ('thumb', 'medium'):
            r1, r2 = tier(R1, tag, size), tier(R2, tag, size)
            h, w = r2.shape[:2]
            ref = np.round(enc(area(full, (w, h))) * 255).astype(np.uint8)
            if r1.shape[0] < h:  # round 1's medium is 1066 rows, round 2's 1067: pad the last row
                r1 = np.pad(r1, ((0, h - r1.shape[0]), (0, 0), (0, 0)), mode='edge')
            arms = {'ref': ref, 'r1': r1, 'r2': r2}
            if size == 'medium':
                for k, f in (('web_plain', 'web1600-plain.tiff'), ('web', 'web1600-sharp.tiff')):
                    t = imagecodecs.tiff_decode((S / 'dev' / tag / f).read_bytes())[..., :3]
                    t = np.round(t.astype(np.float64) / 257).astype(np.uint8)
                    arms[k] = t[:h, :w] if t.shape[0] >= h else np.pad(t, ((0, h - t.shape[0]), (0, 0), (0, 0)))
            L = (lap(ref) ** 2)
            ii = np.pad(L.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            s = min(400, h - 2, w - 2)
            best, at = -1, (0, 0)
            for y in range(0, h - 2 - s + 1, 8):
                for x in range(0, w - 2 - s + 1, 8):
                    v = ii[y + s, x + s] - ii[y, x + s] - ii[y + s, x] + ii[y, x]
                    if v > best:
                        best, at = v, (x, y)
            x, y = at
            g = np.asarray(Image.fromarray(black, 'F').resize((w, h), Image.BOX)) >= 0.9999
            gi = np.pad(g.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            flat = None
            for yy in range(0, h - 64, 16):
                for xx in range(0, w - 64, 16):
                    if gi[yy + 64, xx + 64] - gi[yy, xx + 64] - gi[yy + 64, xx] + gi[yy, xx] == 64 * 64:
                        flat = (xx, yy); break
                if flat:
                    break
            win = {k: v[y:y + s, x:x + s] for k, v in arms.items()}
            res = {'window': [x, y, s], 'detail': {k: detail(v) for k, v in win.items()}}
            blurred = np.asarray(Image.fromarray(win['r2']).filter(ImageFilter.GaussianBlur(0.7)))
            res['control_r2_blur0.7_ratio'] = detail(blurred) / res['detail']['r2']
            if flat:
                fx, fy = flat
                res['control_flat_ground'] = {k: detail(v[fy:fy + 64, fx:fx + 64]) for k, v in arms.items()}
            res['r2_over_r1'] = res['detail']['r2'] / res['detail']['r1']
            res['r2_over_ref'] = res['detail']['r2'] / res['detail']['ref']
            if 'web' in arms:
                res['r2_over_web_plain'] = res['detail']['r2'] / res['detail']['web_plain']
                res['r2_over_web'] = res['detail']['r2'] / res['detail']['web']
            gap = np.full((s, 6, 3), 128, np.uint8)
            parts = []
            for k in [k for k in ('ref', 'r1', 'r2', 'web_plain', 'web') if k in win]:
                parts += [win[k], gap]
            names = '-vs-'.join(k.replace('_', '') for k in ('ref', 'r1', 'r2', 'web_plain', 'web') if k in win)
            Image.fromarray(np.hstack(parts[:-1]), 'RGB').save(out / f'r2-soft-{tag}-{size}-x{x}-y{y}-s{s}-{names}.png')
            rows[f'{tag}-{size}'] = res
            print(tag, size, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in res.items() if k != 'detail'}), flush=True)
        del full
    (out / 'soft.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
