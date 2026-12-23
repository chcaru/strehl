"""The draft plate: a small picture put together from the survey's frames, and what a critic can read from it.

    python -B draft.py RAWS_DIR OUT_DIR CALIBRATION.json

For the second beetle: the draft of 7, 17 and all long survey frames beside the same picture from the long capture's 131
planes, one display transform (white at 1500 DN of green at 2.5 s, sRGB curve). Numbers: body level, how far under white, how
much of the light the brightest hundredth holds, the product's own outline against the long capture's, the outline from
the live view's stand-in, and the light by depth with what a base time chosen plane by plane would cost.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

import verdict as v

WB = np.array([2.06, 1.0, 2.18], np.float32)
WHITE = 1500.0


def compose(cells, secs, at_seconds=2.5):
    d = nd.uniform_filter(cells[:, 3], (0, 3, 3))
    k = d.argmax(0)
    y, x = np.mgrid[:k.shape[0], :k.shape[1]]
    rgb = np.stack([cells[k, c, y, x] for c in (1, 0, 2)], -1) * (at_seconds / np.asarray(secs)[k])[..., None]
    return rgb, k


def shown(rgb, light=1.0):
    t = np.clip(rgb * WB * light / WHITE, 0, 1)
    return (255 * np.where(t <= .0031308, 12.92 * t, 1.055 * t ** (1 / 2.4) - .055) + .5).astype(np.uint8)


def upright(a):
    return np.rot90(a, 1)


def critic(rgb, m):
    g = np.sort(rgb[..., 1][m])
    med = float(np.median(g))
    return {'body_median_dn_at_2.5s': round(med, 1), 'stops_under_full_scale': round(float(np.log2(15871 / med)), 1),
            'light_held_by_brightest_hundredth': round(float(g[-len(g) // 100:].sum() / g.sum()), 2),
            'body_at_or_under_1_of_255': round(float((shown(rgb, .5)[m].max(1) <= 1).mean()), 3),
            'body_median_of_255': float(np.median(shown(rgb)[m].max(1)))}


def rings_mask(path, shape):
    s = json.load(open(path))['tools']['calibration']['result']['survey']['subject']
    # the outline is over the active area 9504 x 6336; the cells cover the visible area, whose origin is the same to a few px
    h, w = shape
    im = Image.new('L', (w, h), 0)
    q = ImageDraw.Draw(im)
    a = np.zeros((h, w), bool)
    for r in s['rings']:
        im.paste(0, (0, 0, w, h))
        q.polygon([(x * 9504 / v.CELL, y * 6336 / v.CELL) for x, y in r], fill=1)
        a ^= np.asarray(im).astype(bool)
    return a


def live_outline(live):
    """The outline from 1024 px, 8 bit frames: detail over 1 count. The limit was chosen on the second beetle; the first is unseen."""
    det = []
    for a in live:
        a = a.astype(np.float32)
        det.append(nd.uniform_filter(np.abs(nd.gaussian_filter(a, .7) - nd.gaussian_filter(a, 2.5)), 3))
    m = nd.binary_closing(np.pad(nd.median_filter(np.max(det, 0), 3) > 1, 8, 'edge'), np.ones((3, 3)), 4)[8:-8, 8:-8]
    return nd.binary_fill_holes(nd.binary_opening(m, np.ones((3, 3))))


def live_against(raws, survey, truth):
    z = np.load(raws / (survey + '.npz'))
    keep = np.nonzero(z['seconds'] > z['seconds'].max() * .5)[0]
    keep = keep[np.argsort(z['focus'][keep], kind='stable')]
    small = np.asarray(Image.fromarray(truth).resize((z['live'].shape[2], z['live'].shape[1]), Image.NEAREST))
    out = {}
    for n in (3, 7, 17):
        m = live_outline(z['live'][keep[v.spread(z['focus'][keep], n)]])
        out['%d frames' % n] = {'share': round(float(m.mean()), 3), 'iou': round(v.iou(m, small), 3)}
    m = live_outline(z['live'][keep[:1]] * 0 + 10)
    out['a flat frame (must find nothing)'] = {'share': round(float(m.mean()), 3)}
    return out


def main(raws, out, calibration):
    raws, out = pathlib.Path(raws), pathlib.Path(out)
    f, s, c = v.load(raws / 'passA.npz')
    truth, _ = v.outline(c[:, 3].max(0))
    full, _ = compose(c, s)
    res = {'long capture, 131 planes': critic(full, truth)}
    tiles = [('131 planes, the long capture', full)]
    fs, ss, cs = v.load(raws / 'survey.npz')
    for n in (7, 17, len(fs)):
        i = v.spread(fs, n) if n < len(fs) else list(range(len(fs)))
        rgb, _ = compose(cs[i], ss[i])
        m, _ = v.outline(cs[i][:, 3].max(0))
        res['draft of %d frames' % len(i)] = critic(rgb, m)
        tiles.insert(-1, ('draft, %d frames' % len(i), rgb))
    pm = rings_mask(calibration, truth.shape)
    res['product_outline'] = {'share': round(float(pm.mean()), 3), 'iou': round(v.iou(pm, truth), 3), 'missed': round(float((truth & ~pm).sum() / truth.sum()), 3)}
    res['live_view_stand_in'] = {'second beetle': live_against(raws, 'survey', truth)}
    ft, st, ct = v.load(raws / 'jpass1.npz')
    res['live_view_stand_in']['first beetle, limit not chosen on it'] = live_against(raws, 'jsurvey', v.outline(ct[:, 3].max(0))[0])
    del ct
    # light by depth
    at, ok, _ = v.depth(cs, fs, v.outline(cs[:, 3].max(0))[0])
    g = nd.uniform_filter(compose(cs, ss)[0][..., 1], 8)[4::8, 4::8][:at.shape[0], :at.shape[1]]
    edges = np.arange(33600, 36401, 400)
    rows = []
    for a, b in zip(edges[:-1], edges[1:]):
        q = ok & (at >= a) & (at < b)
        if q.sum() > 5:
            rows.append({'focus': [int(a), int(b)], 'tiles': int(q.sum()), 'median_dn_at_2.5s': round(float(np.median(g[q])), 1), 'p10': round(float(np.percentile(g[q], 10)), 1)})
    res['light_by_depth'] = rows
    print(json.dumps(res, indent=1))
    (out / 'draft.json').write_text(json.dumps(res, indent=1) + '\n')
    ims = []
    for name, rgb in tiles:
        a = Image.fromarray(upright(shown(rgb, 4.0)).copy())
        q = ImageDraw.Draw(a)
        q.text((6, a.height - 16), name, fill=(230, 180, 80))
        ims.append(a)
    w = sum(a.width for a in ims) + 6 * (len(ims) - 1)
    sheet = Image.new('RGB', (w, ims[0].height), (44, 51, 64))
    x = 0
    for a in ims:
        sheet.paste(a, (x, 0))
        x += a.width + 6
    sheet.save(out / 'draft-plate.png')
    ov = np.zeros(truth.shape + (3,), np.uint8)
    ov[..., 0] = 255 * (truth & ~pm)
    ov[..., 1] = 255 * (truth & pm)
    ov[..., 2] = 255 * (pm & ~truth)
    Image.fromarray(upright(ov).copy()).save(out / 'product-outline.png')
    np.savez(out / 'draft.npz', rgb=compose(cs, ss)[0], mask=v.outline(cs[:, 3].max(0))[0], at=at, ok=ok)


if __name__ == '__main__':
    main(*sys.argv[1:])
