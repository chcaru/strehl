"""What a peek's three frames show, beside a frame of the first jewel beetle. Reads frames only.

    python -X faulthandler -B peek-look.py OUT_DIR PEEK_FOLDER [FIRST_BEETLE_FRAME]

Body: where the green light, smoothed over 32 photosites, stands over the ground by more than a tenth of the way (in stops)
from the ground's level (2nd percentile) to the 95th percentile, and by 4 DN at least. The mask is written as a picture, to
be judged by eye. Noise: the injected model, 0.404 DN per electron, 1.334 DN read noise (one site, one frame).
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import rawpy
from PIL import Image
from scipy.ndimage import gaussian_filter

os.environ.setdefault('JAV_BASE', 'C:/strehl-scratch/impl/qf-sternocera/measure')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paper  # noqa: E402

GAIN, READ, FULL = 0.404, 1.334, 15871
FIRST = 'C:/strehl-scratch/impl/rig/caps/javanica/stack-1797937805213-651'
NAMES = {1048586: '1.6 s', 3932170: '6 s', 16384010: '25 s'}
WB = [2.06, 1.0, 2.18, 1.0]                                         # from the white paper under this lamp
WHITE = 1500.0                                                      # DN of green shown as white; a quarter of it at x4


def opened(straw, then):
    with tempfile.TemporaryDirectory(dir=os.environ['JAV_BASE']) as t:
        subprocess.run([paper.ARCHIVE, 'restore', str(straw), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(next(pathlib.Path(t).iterdir()))) as raw:
            return then(raw)


def bayer(raw):
    return raw.raw_image_visible.copy(), np.array(raw.black_level_per_channel, np.float32), raw.raw_pattern.copy()


def rgb(raw):
    v = raw.postprocess(gamma=(1, 1), no_auto_bright=True, user_wb=WB, output_bps=16, use_camera_wb=False,
                        output_color=rawpy.ColorSpace.sRGB, user_flip=0, highlight_mode=rawpy.HighlightMode.Clip)
    return v


def show(v, white):
    t = np.clip(np.arange(65536) / 65535 * FULL / white, 0, 1)
    return (255 * np.where(t <= .0031308, 12.92 * t, 1.055 * t ** (1 / 2.4) - .055) + .5).astype(np.uint8)[v]


def greens(img, black, pat):
    return [img[y::2, x::2].astype(np.float32) - black[pat[y, x]] for y in (0, 1) for x in (0, 1) if pat[y, x] in (1, 3)]


def body(g):
    s = gaussian_filter(g, 16)
    lo, hi = np.percentile(s, (2, 95))
    lo_, hi_ = max(lo, 1), max(hi, 2)
    return s > max(lo_ * (hi_ / lo_) ** .1, lo + 4), float(lo)


def tell(img, black, pat, mask=None):
    gs = greens(img, black, pat)
    g = (gs[0] + gs[1]) / 2
    m, ground = body(g) if mask is None else (mask, None)
    p = np.percentile(gaussian_filter(g, 4)[m], (10, 50, 90))
    e = p / GAIN
    sig = np.sqrt(READ ** 2 + GAIN * np.maximum(p, 0)) / GAIN
    pin = img >= 16381
    return {'body_share_of_frame': round(float(m.mean()), 3), 'ground_dn': ground, 'dn_p10_50_90': [round(float(x), 1) for x in p],
            'electrons': [round(float(x)) for x in e], 'share_of_clipping_percent': [round(float(100 * x / FULL), 2) for x in p],
            'signal_to_noise_one_site': [round(float(a / b), 1) for a, b in zip(e, sig)],
            'pinned_sites': int(pin.sum()), 'pinned_share_percent': round(float(100 * pin.mean()), 4)}, m, g


def sharpest(g, size=200):
    """The block whose typical fine detail stands highest over the noise (medians, so single glints do not decide)."""
    d = np.abs(gaussian_filter(g, .7) - gaussian_filter(g, 2.5)) / np.sqrt(READ ** 2 + GAIN * np.maximum(gaussian_filter(g, 8), 0))
    best = (0, 0, 0)
    for y in range(0, d.shape[0] - size, size // 2):
        for x in range(0, d.shape[1] - size, size // 2):
            best = max(best, (float(np.percentile(d[y:y + size:3, x:x + size:3], 60)), y, x))
    return best


def main(out, folder, first=None):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fr = dict(paper.frames(folder))
    res = {}
    r6, m, g6 = tell(*opened(fr[3932170], bayer))
    b, y, x = sharpest(g6)
    del g6
    for c, p in fr.items():
        res[NAMES[c]] = r6 if c == 3932170 else tell(*opened(p, bayer), mask=m)[0]
    if first is None:
        ev = [json.loads(x) for x in open(FIRST + '/events.jsonl', encoding='utf-8') if x.strip()]
        d = [e['data'] for e in ev if e['event'] == 'capture_buffered' and (e['data'].get('tier') or 'base') == 'base'][53]
        first = FIRST + '/' + d['response']['files'][0]['name'] + '.straw'
        res['first beetle frame'] = {'plane': d['ordinal'] + 1, 'file': first, 'shutter': d['exposure']['shutter']}
    old, mo, _ = tell(*opened(first, bayer))
    res['first beetle, 6 s'] = old
    res['stops_against_first_beetle_p10_50_90'] = [round(float(np.log2(a / b)), 2) for a, b in zip(
        r6['dn_p10_50_90'], old['dn_p10_50_90'])]
    res['least_soft_crop_origin_xy'], res['least_soft_score'] = [2 * x, 2 * y], round(b, 2)
    edge = {'left': m[:, :20], 'right': m[:, -20:], 'top': m[:20], 'bottom': m[-20:]}
    res['body_share_of_each_edge'] = {k: round(float(v.mean()), 2) for k, v in edge.items()}
    for tag, path in (('peek', fr[3932170]), ('first-beetle', first)):
        v = opened(path, rgb)
        for name, w in (('', WHITE), ('-x4', WHITE / 4)):
            a = Image.fromarray(show(v, w))
            a.resize((1600, round(a.height * 1600 / a.width)), Image.LANCZOS).save(out / ('%s-whole%s.png' % (tag, name)))
            if tag == 'peek':
                Image.fromarray(show(v[2 * y:2 * y + 400, 2 * x:2 * x + 400], w)).save(out / ('peek-crop%s.png' % name))
        del v
    for tag, k in (('peek', m), ('first-beetle', mo)):
        Image.fromarray((k[::8, ::8] * 255).astype(np.uint8)).save(out / (tag + '-mask.png'))
    (out / 'peek.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
