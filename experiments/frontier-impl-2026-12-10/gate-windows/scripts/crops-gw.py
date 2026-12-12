"""Lane gate-windows, item 5: the places, then native side-by-side crops for the owner.

  python crops-gw.py places <out.json> <tag>=<A master>,<B master>,<A depth.json>,<counts.json> ...
  python crops-gw.py render <places.json> <out dir>

`places` fixes the places from the counts and the depth map alone, before any pixel of either master is looked at:
a 400 px window scores the sum, over its depth cells (A's), of the cell's peak contrast where its in-focus frame
(rounded) is a group that changes fate, weighted 2 when one estimator folds it as one shot and the other assembles it
and 1 for any other change. The three best windows over all stacks, no two in one stack closer than 800 px, at most
two per stack. Separately the "risk" place: the same score restricted to the frame named on the command line as
`risk:<tag>:<frame>` (the worst group the windows accept and the witness refuses, item 4), its best window.

`render` writes, per place, one PNG: A (witness, today) on the left, B (windows-first) on the right, the native 400 px
crops of the linear masters at the same place, one display transform for both (the stack's A green 99.5th percentile
to white, clipped, then the sRGB curve; no other processing), 8 px of black between, the letters drawn in each
panel's top-left corner, no other text. And one overview per stack with a place: A's display image binned to about
1200 px wide, each place outlined and numbered.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

C = 400


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def score_map(depth_p, counts_p, only=None):
    dj = json.load(open(depth_p, encoding='utf-8'))
    img = tifffile.imread(str(pathlib.Path(depth_p).with_name(dj['image'])))
    focus, contrast = img[0], img[1]
    counts = json.load(open(counts_p, encoding='utf-8'))
    weight = {}
    for r in counts['changed']:
        va, vb = r['witness']['verdict'], r['windows']['verdict']
        w = 2.0 if 'one shot' in (va, vb) and 'assembled' in (va, vb) else 1.0
        if only is None or r['frame'] == only:
            weight[r['frame']] = w
    fz = np.rint(focus).astype(int)
    wmap = np.vectorize(lambda f: weight.get(int(f), 0.0))(fz) if weight else np.zeros_like(focus)
    cell = dj['cell_plane_px'] * dj['plane_px_sensor_px']
    return (contrast * wmap).astype(np.float64), cell


def best_windows(s, cell, n, taken, H, W):
    k = C // cell
    ii = np.pad(s, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    win = ii[k:, k:] - ii[:-k, k:] - ii[k:, :-k] + ii[:-k, :-k]
    order = np.argsort(win, axis=None)[::-1]
    out = []
    for idx in order:
        cy, cx = np.unravel_index(idx, win.shape)
        if win[cy, cx] <= 0:
            break
        y, x = int(cy * cell), int(cx * cell)
        if y + C > H or x + C > W:
            continue
        if any(abs(y - ty) < 2 * C and abs(x - tx) < 2 * C for ty, tx in taken + [(o['y'], o['x']) for o in out]):
            continue
        out.append({'y': y, 'x': x, 'score': float(win[cy, cx])})
        if len(out) >= n:
            break
    return out


def cmd_places(out_p, specs):
    stacks, cands, risk = {}, [], None
    for s in specs:
        if s.startswith('risk:'):
            _, tag, frame = s.split(':')
            risk = (tag, int(frame))
            continue
        tag, paths = s.split('=', 1)
        a, b, d, c = paths.split(',')
        stacks[tag] = {'A': a, 'B': b, 'depth': d, 'counts': c}
        H, W = tifffile.TiffFile(a).pages[0].shape[:2]
        stacks[tag]['shape'] = [H, W]
        sm, cell = score_map(d, c)
        for o in best_windows(sm, cell, 2, [], H, W):
            cands.append(dict(o, tag=tag))
    cands.sort(key=lambda o: -o['score'])
    places = cands[:3]
    if risk:
        tag, frame = risk
        st = stacks[tag]
        sm, cell = score_map(st['depth'], st['counts'], only=frame)
        H, W = st['shape']
        r = best_windows(sm, cell, 1, [], H, W)
        if r:
            places.append(dict(r[0], tag=tag, risk_frame=frame))
    for i, p in enumerate(places):
        p['n'] = i + 1
    json.dump({'stacks': stacks, 'places': places, 'crop_px': C}, open(out_p, 'w', encoding='utf-8'), indent=1)
    print(json.dumps(places, indent=1))


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def letter(img, ch):
    d = ImageDraw.Draw(img)
    f = font(36)
    for dx in (-2, 0, 2):
        for dy in (-2, 0, 2):
            d.text((10 + dx, 6 + dy), ch, fill=(0, 0, 0), font=f)
    d.text((10, 6), ch, fill=(255, 255, 255), font=f)


def cmd_render(places_p, out_dir):
    P = json.load(open(places_p, encoding='utf-8'))
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scale = {}
    for tag, st in P['stacks'].items():
        if not any(p['tag'] == tag for p in P['places']):
            continue
        A = tifffile.memmap(st['A'])
        scale[tag] = float(np.percentile(np.asarray(A[::8, ::8, 1], np.float32), 99.5))
    for p in P['places']:
        st = P['stacks'][p['tag']]
        y, x, s = p['y'], p['x'], scale[p['tag']]
        panels = []
        for key, ch in (('A', 'A'), ('B', 'B')):
            M = tifffile.memmap(st[key])
            t = np.asarray(M[y:y + C, x:x + C, :3], np.float32) / s
            im = Image.fromarray((srgb(t) * 255 + 0.5).astype(np.uint8))
            letter(im, ch)
            panels.append(im)
        sbs = Image.new('RGB', (2 * C + 8, C), (0, 0, 0))
        sbs.paste(panels[0], (0, 0))
        sbs.paste(panels[1], (C + 8, 0))
        name = 'place-%d-%s%s.png' % (p['n'], p['tag'], '-risk' if 'risk_frame' in p else '')
        sbs.save(out / name)
        p['png'] = str((out / name).resolve())
        print(p['png'])
    for tag in scale:
        st = P['stacks'][tag]
        A = tifffile.memmap(st['A'])
        H, W = A.shape[:2]
        b = max(1, int(np.ceil(W / 1200)))
        sm = np.asarray(A[: H // b * b, : W // b * b, :3], np.float32)
        sm = sm.reshape(H // b, b, W // b, b, 3).mean((1, 3)) / scale[tag]
        im = Image.fromarray((srgb(sm) * 255 + 0.5).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for p in P['places']:
            if p['tag'] != tag:
                continue
            y0, x0 = p['y'] / b, p['x'] / b
            d.rectangle([x0, y0, x0 + C / b, y0 + C / b], outline=(255, 64, 64), width=3)
            d.text((x0 + C / b + 4, y0), str(p['n']), fill=(255, 64, 64), font=font(24))
        name = 'overview-%s.png' % tag
        im.save(out / name)
        print(str((out / name).resolve()))
    json.dump(P, open(places_p, 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'places':
        cmd_places(sys.argv[2], sys.argv[3:])
    else:
        cmd_render(sys.argv[2], sys.argv[3])
