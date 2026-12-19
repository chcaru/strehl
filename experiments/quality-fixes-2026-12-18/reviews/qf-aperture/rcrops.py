"""Review qf-review-aperture: native crops of the finished pictures, the same places in each arm.

    python -I rcrops.py <set>        set `off` (the single-shot default) or `on` (restoration on)

Pictures: the owner's GlitterWeevil develop preset (scratch copy of develop-presets.json), its spatial look fitted once
on r1-f800-off's master (step-pair-develop `fit`), exported by the product's own export path (step-pair-develop
`export`, sRGB 16-bit TIFF, full size and the owner's Web size) with ONE display placement for every arm: r1-f800-off's
own (black -0.000216, white 0.1292). So every panel is the same function of its linear samples; f/5.6 is 8 % darker
for that reason (its RAW level).

Places, by rule (fixed before any crop was made), from mas.py's detail tiles on r1-f800-off:
  `fine`   the detail tile with the most 0.25-0.35 cycles/px contrast power in r1-f800-off;
  `typical` the detail tile at the median of that power among the top tenth;
  `centre`  the detail tile nearest the frame's centre;
  `glint`   the detail tile with the brightest green sample.
Each arm's crop is placed on r1-f800-off's by the arm's affine (mas.py place) and then by a whole-pixel phase
correlation of the crop itself. Strip order: f/8 r1 | f/7.1 r1 | f/5.6 r1 | f/8 r2 | f/7.1 r2, 384 px each, a 4 px
grey rule between; codes / 257 to 8 bits; a small label in each panel's corner. Also an aid: the central 128 px
of each panel at 3x by pixel repetition, and the Web-size picture's 160 px around the same place.
"""
import json
import pathlib
import sys

import numpy as np
import scipy.fft as sfft
import tifffile
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-review-aperture')
DEV = SCR / 'dev' / 'out'
MAS = SCR / 'mas'
OUTD = HERE / 'crops'
S = 384
ARMS = [('r1-f800', 'f/8 r1'), ('r1-f710', 'f/7.1 r1'), ('r1-f560', 'f/5.6 r1'), ('r2-f800', 'f/8 r2'),
        ('r2-f710', 'f/7.1 r2')]


def places():
    sel = dict(np.load(MAS / 'select.npz'))
    keep = sel['det'] | sel['flat']
    det = sel['det'][keep]
    ys, xs = sel['ys'][keep][det], sel['xs'][keep][det]
    F = np.load(MAS / 'r1-f800-off-F.npy', mmap_mode='r')
    m = np.load(MAS / 'r1-f800-off-m.npy')
    idx = np.nonzero(det)[0]
    f = sfft.fftfreq(64)
    fy, fx = np.meshgrid(f, f, indexing='ij')
    fr = np.hypot(fy, fx).ravel()
    band = (fr >= 0.25) & (fr < 0.35)
    pw = np.array([float((np.abs(np.asarray(F[i])[band]) ** 2).sum()) for i in idx]) / np.maximum(m[idx], 1e-9) ** 2
    out = {}
    out['fine'] = int(np.argmax(pw))
    top = np.argsort(-pw)[:max(1, len(pw) // 10)]
    out['typical'] = int(top[np.argsort(pw[top])[len(top) // 2]])
    H, W = 6336, 9504
    out['centre'] = int(np.argmin(np.hypot(ys + 32 - H / 2, xs + 32 - W / 2)))
    g = None
    mx = []
    with tifffile.TiffFile(str(SCR / 'render' / 'r1-f800-off' / 'master.tiff')) as tf:
        g = tf.asarray()[:, :, 1]
    for y, x in zip(ys, xs):
        mx.append(float(g[y:y + 64, x:x + 64].max()))
    out['glint'] = int(np.argmax(mx))
    return {k: (int(ys[v]) + 32, int(xs[v]) + 32) for k, v in out.items()}


def affine(tag):
    if tag == 'r1-f800-off':
        return np.zeros(3), np.zeros(3)
    j = json.loads((MAS / ('%s-place.json' % tag)).read_text())
    return np.array(j['affine_y']), np.array(j['affine_x'])


def whole_shift(a, b):
    """Whole-pixel (dy, dx) with b(y + dy) ~ a(y), from green of two equal crops."""
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    FA = sfft.fft2((a - a.mean()) * w)
    FB = sfft.fft2((b - b.mean()) * w)
    X = FB * np.conj(FA)
    r = sfft.ifft2(X / (np.abs(X) + 1e-9)).real
    iy, ix = np.unravel_index(np.argmax(r), r.shape)
    n0, n1 = r.shape
    return (iy if iy < n0 // 2 else iy - n0), (ix if ix < n1 // 2 else ix - n1)


def label(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 8 * len(text) + 6, 14], fill=(0, 0, 0))
    d.text((3, 1), text, fill=(255, 255, 255))


def main(which):
    OUTD.mkdir(exist_ok=True)
    pl = places()
    full = {}
    for tag, _ in ARMS:
        full[tag] = tifffile.memmap(str(DEV / ('%s-%s-full.tiff' % (tag, which))), mode='r')
    rec = {}
    caps = []
    for name, (cy, cx) in pl.items():
        ref = None
        panels, aids, used = [], [], {}
        for tag, lab in ARMS:
            ay, ax = affine('%s-off' % tag)
            dy = ay[0] + ay[1] * cy + ay[2] * cx
            dx = ax[0] + ax[1] * cy + ax[2] * cx
            y0, x0 = int(round(cy + dy)) - S // 2, int(round(cx + dx)) - S // 2
            im = full[tag]
            if ref is None:
                ref = np.asarray(im[y0:y0 + S, x0:x0 + S, 1], np.float32)
            else:
                cur = np.asarray(im[y0:y0 + S, x0:x0 + S, 1], np.float32)
                sy, sx = whole_shift(ref, cur)
                y0, x0 = y0 + sy, x0 + sx
            crop = (np.asarray(im[y0:y0 + S, x0:x0 + S, :3]) // 257).astype(np.uint8)
            used[tag] = [int(x0), int(y0)]
            p = Image.fromarray(crop)
            label(p, lab)
            panels.append(p)
            c = crop[S // 2 - 64:S // 2 + 64, S // 2 - 64:S // 2 + 64]
            a = Image.fromarray(np.repeat(np.repeat(c, 3, 0), 3, 1))
            label(a, lab)
            aids.append(a)
        for kind, ims, sz in (('native', panels, S), ('aid3x', aids, 384)):
            strip = Image.new('RGB', (len(ims) * sz + (len(ims) - 1) * 4, sz), (128, 128, 128))
            for i, p in enumerate(ims):
                strip.paste(p, (i * (sz + 4), 0))
            off = S // 2 if kind == 'native' else 64
            fn = '%s-%s-%s-x%d-y%d-%dpx.png' % (which, name, kind, cx - off, cy - off, S if kind == 'native' else 128)
            strip.save(OUTD / fn)
            caps.append('%s: %s, %s, centre (x %d, y %d) in r1-f800-off; panels %s; %s' % (
                fn, which, name, cx, cy, ' | '.join(l for _, l in ARMS),
                'native 384 px, one display transform' if kind == 'native' else
                'the central 128 px at 3x by pixel repetition (an aid only)'))
        rec[name] = dict(centre_xy=[cx, cy], origins_xy=used)
    # Web size: 160 px around the same place in each arm's Web picture (scaled coordinates)
    for name, (cy, cx) in pl.items():
        ims = []
        for tag, lab in ARMS:
            web = tifffile.imread(str(DEV / ('%s-%s-web.tiff' % (tag, which))))
            sc = web.shape[1] / 9504
            ay, ax = affine('%s-off' % tag)
            yy = (cy + ay[0] + ay[1] * cy + ay[2] * cx) * sc
            xx = (cx + ax[0] + ax[1] * cy + ax[2] * cx) * sc
            y0, x0 = int(round(yy)) - 80, int(round(xx)) - 80
            c = (web[y0:y0 + 160, x0:x0 + 160, :3] // 257).astype(np.uint8)
            p = Image.fromarray(np.repeat(np.repeat(c, 2, 0), 2, 1))
            label(p, lab)
            ims.append(p)
        strip = Image.new('RGB', (len(ims) * 320 + (len(ims) - 1) * 4, 320), (128, 128, 128))
        for i, p in enumerate(ims):
            strip.paste(p, (i * 324, 0))
        fn = '%s-%s-web2x-160px.png' % (which, name)
        strip.save(OUTD / fn)
        caps.append('%s: %s, %s, the Web-size picture (2546 px, the owner\'s Web preset numbers) 160 px about the same '
                    'place, shown at 2x by pixel repetition; panels %s' % (fn, which, name, ' | '.join(l for _, l in ARMS)))
    (OUTD / ('crops-%s.json' % which)).write_text(json.dumps(rec, indent=1) + '\n')
    with open(OUTD / 'captions.txt', 'a' if which != 'off' else 'w', encoding='utf-8') as f:
        f.write('\n'.join(caps) + '\n')
    print(json.dumps(rec))


if __name__ == '__main__':
    main(sys.argv[1])
