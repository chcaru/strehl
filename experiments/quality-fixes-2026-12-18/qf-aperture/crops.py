"""qf-aperture, step 3: native crops of the same places at each aperture's own best focus (round 1).

    python -I crops.py        crops/*.png, crops/crops.json, crops/captions.txt

Places, by a rule fixed before any crop was made: among an.py's detail tiles, the two with the largest focus-band
S/N (mean over the ten curves) with radius under 0.36 (the detail tiles nearest the centre: none lies under 0.30),
and the two with the largest S/N at radius 0.6 or more (off axis); picks at least 768 px apart. Each aperture's frame is the
round-1 frame nearest that aperture's own fitted best focus for the place's tile.

Development, identical for every panel at a place: the crop and an 8 px margin (origin even, so RGGB), black 512
removed, bilinear demosaic, the camera's own white balance multipliers of the f/8 frame for all five, no colour
matrix, one gain per place (the f/8 panel's 99.5th percentile of green to 0.9), the sRGB curve, 8 bits. Each
aperture's crop is placed on f/8's by a whole-pixel phase correlation of green (the subject drifts a few px
between runs). 384 px, no resampling. A copy of each strip with every panel at its own level (gain divided by the
panel's level ratio to f/8) is written beside it.
"""
import json
import pathlib
import subprocess

import numpy as np
import rawpy
import scipy.fft as sfft
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
CAP = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day12/aperture')
ARCH = pathlib.Path('C:/strehl-scratch/impl/wt/qf-aperture/target/release/strehl-raw-archive.exe')
TMP = pathlib.Path('C:/strehl-scratch/impl/qf-aperture/tmp-crops')
OUTD = HERE.parent / 'qf-aperture' / 'crops'
FS = [560, 630, 710, 800, 1100]
S = 384
MARGIN = 8
T, NX = 64, 148


def decode(rel):
    TMP.mkdir(parents=True, exist_ok=True)
    src = CAP / rel
    path = TMP / src.name[:-len('.straw')]
    if path.exists():
        path.unlink()
    r = subprocess.run([str(ARCH), 'restore', str(src), '--output-dir', str(TMP)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            wb = np.array(raw.camera_whitebalance[:3], float)
    finally:
        path.unlink()
    return img[20:20 + 6336, 32:32 + 9504].astype(np.float32) - 512, wb / wb[1]


def demosaic(c):
    """Bilinear on an RGGB crop (origin even)."""
    h, w = c.shape
    R = np.zeros_like(c)
    G = np.zeros_like(c)
    B = np.zeros_like(c)
    R[0::2, 0::2] = c[0::2, 0::2]
    G[0::2, 1::2] = c[0::2, 1::2]
    G[1::2, 0::2] = c[1::2, 0::2]
    B[1::2, 1::2] = c[1::2, 1::2]
    kg = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], float) / 4
    krb = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], float) / 4

    def conv(x, k):
        p = np.pad(x, 1, mode='reflect')
        out = np.zeros_like(x)
        for dy in range(3):
            for dx in range(3):
                out += k[dy, dx] * p[dy:dy + h, dx:dx + w]
        return out
    return np.stack([conv(R, krb), conv(G, kg), conv(B, krb)], -1)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def shift_to(ref, img):
    a = (ref - ref.mean()) * np.hanning(ref.shape[0])[:, None] * np.hanning(ref.shape[1])[None]
    b = (img - img.mean()) * np.hanning(img.shape[0])[:, None] * np.hanning(img.shape[1])[None]
    X = sfft.fft2(b) * np.conj(sfft.fft2(a))
    r = sfft.ifft2(X / (np.abs(X) + 1e-9)).real
    iy, ix = np.unravel_index(np.argmax(r), r.shape)
    n0, n1 = r.shape
    return (iy if iy < n0 // 2 else iy - n0), (ix if ix < n1 // 2 else ix - n1)


def main():
    OUTD.mkdir(parents=True, exist_ok=True)
    man = json.loads((CAP / 'manifest.json').read_text())
    pos = np.array(man['positions'], float)
    rows = {(r['f_set'], r['position_commanded'], r['round']): r for r in man['raws']}
    z = np.load(HERE / 'results' / 'detail-tiles.npz')
    tiles, rad, snr = z['tiles'], z['radius'], z['snr']
    ty, tx = np.divmod(tiles, NX)
    yc, xc = ty * T + T // 2, tx * T + T // 2
    picks = []

    def pick(mask, k, label):
        order = np.argsort(-np.where(mask, snr, -np.inf))
        n = 0
        for j in order:
            if not mask[j] or n >= k:
                break
            if all(np.hypot(yc[j] - yc[p], xc[j] - xc[p]) >= 768 for p, _ in picks):
                y0 = int(np.clip(yc[j] - S // 2, 40, 6336 - S - 40)) // 2 * 2
                x0 = int(np.clip(xc[j] - S // 2, 40, 9504 - S - 40)) // 2 * 2
                if y0 < MARGIN or x0 < MARGIN:
                    continue
                picks.append((j, label))
                n += 1
    pick(rad < 0.36, 2, 'nearest-centre')
    pick(rad >= 0.6, 2, 'off-axis')
    meta = []
    caps = []
    for j, label in picks:
        y0 = int(np.clip(yc[j] - S // 2, 40, 6336 - S - 40)) // 2 * 2
        x0 = int(np.clip(xc[j] - S // 2, 40, 9504 - S - 40)) // 2 * 2
        panels = {}
        info = {}
        wb = None
        for f in FS:
            z0 = float(z['z0_r1_f%d' % f][j])
            i = int(np.argmin(np.abs(pos - z0)))
            row = rows[(f, int(pos[i]), 1)]
            img, wbf = decode(row['file'])
            if f == 800:
                wb = wbf
            # a generous window, so the whole-pixel placement on f/8 can be applied after
            Y0, X0 = y0 - 32, x0 - 32
            win = img[Y0:Y0 + S + 64, X0:X0 + S + 64].copy()
            panels[f] = win
            info[f] = dict(file=row['file'], position=int(pos[i]), z0=round(z0, 1),
                           level=float(win[32:32 + S, 32:32 + S].mean()))
            del img
        ref = panels[800][32:32 + S, 32:32 + S]
        out = {}
        for f in FS:
            if f == 800:
                dy = dx = 0
            else:
                dy, dx = shift_to(ref, panels[f][32:32 + S, 32:32 + S])
                dy, dx = int(2 * round(dy / 2)), int(2 * round(dx / 2))   # keep the colour pattern
                dy, dx = int(np.clip(dy, -24, 24)), int(np.clip(dx, -24, 24))
            c = panels[f][32 + dy - MARGIN:32 + dy + S + MARGIN, 32 + dx - MARGIN:32 + dx + S + MARGIN]
            rgb = demosaic(c)[MARGIN:-MARGIN, MARGIN:-MARGIN] * wb[None, None, :]
            out[f] = rgb
            info[f]['placed'] = [y0 + dy, x0 + dx]
        gain = 0.9 / np.percentile(out[800][..., 1], 99.5)
        for mode in ('one', 'level'):
            strip = Image.new('RGB', (S * len(FS) + 8 * (len(FS) - 1), S + 22), (0, 0, 0))
            dr = ImageDraw.Draw(strip)
            for k, f in enumerate(FS):
                g = gain if mode == 'one' else gain * info[800]['level'] / info[f]['level']
                im = (srgb(out[f] * g) * 255 + 0.5).astype(np.uint8)
                strip.paste(Image.fromarray(im), (k * (S + 8), 22))
                dr.text((k * (S + 8) + 4, 4), 'f/%g  %.1f s  pos %d' % (f / 100, {560: .5, 630: .6, 710: .8, 800: 1,
                                                                            1100: 2}[f], info[f]['position']),
                        fill=(255, 255, 255))
            name = '%s-%s-x%d-y%d-%dpx.png' % (label, mode, x0, y0, S)
            strip.save(OUTD / name)
            caps.append('%s: %s, f/5.6 | f/6.3 | f/7.1 | f/8 | f/11, round 1, each at the frame nearest its own best '
                        'focus for the tile at (%d, %d); origin x %d y %d of the active area (f/8), %d px native; '
                        '%s.' % (name, label, xc[j], yc[j], x0, y0, S,
                                 'one display transform for all five' if mode == 'one'
                                 else 'each panel at its own level (gain over its level ratio to f/8)'))
        meta.append(dict(label=label, tile=int(tiles[j]), tile_centre=[int(xc[j]), int(yc[j])], radius=float(rad[j]),
                         snr=float(snr[j]), origin_xy=[x0, y0], size=S, gain=float(gain), wb=wb.tolist(),
                         panels={str(f): info[f] for f in FS},
                         h_r1={str(f): z['h_r1_f%d' % f][j].tolist() for f in FS}))
        print(label, x0, y0, {f: (info[f]['position'], round(info[f]['level'] / info[800]['level'], 3)) for f in FS},
              flush=True)
    (OUTD / 'crops.json').write_text(json.dumps(meta, indent=1) + '\n')
    (OUTD / 'captions.txt').write_text('\n'.join(caps) + '\n')


if __name__ == '__main__':
    main()
