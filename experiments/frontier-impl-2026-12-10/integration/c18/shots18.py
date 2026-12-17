"""Candidate 18 (a copy of the lane step-offer's shots.py, one folder deeper, with `--lane-env`): Capture drawn
offscreen by two builds with the same fixture and the same scratch settings, and compared pixel by pixel.
`--lane-env KEY=VALUE` (repeatable) sets a variable for the lane's renders only, after every STREHL_* is
stripped (candidate 18's two switches set `off`).

Lane step-offer's description follows.

    python -I shots.py --base EXE --lane EXE --out DIR [--fixtures plan,plan+calibrated]
                       [--sizes 1680x1050,1440x940,1060x900] [--offer] [--only lane]

Every render uses a scratch Capture settings file (its controller a closed
local port, its receiver config a scratch path), a scratch catalog and a
scratch LOCALAPPDATA under DIR: no camera host, receiver or owner's file is
read. `--offer` writes `capture-step-offer.json` (`{"offer": true}`) beside
the settings; without it there is no such file (the option off).

For each fixture and size the two PNGs are compared: identical, or the rows
where they differ, and whether the lane's picture is the base's with one band
of rows inserted (the option's row) and everything below it moved down by the
band's height. Prints one JSON line per pair; exits 1 if a render failed.
"""
import argparse, json, os, subprocess, sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
LANE_ENV = {}
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')


def settings(folder, offer):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, 'capture.json')
    with open(path, 'w') as f:
        json.dump({'controller': 'http://127.0.0.1:9', 'pairing_key': '5e17' * 12,
                   'receiver_config': os.path.join(folder, 'receiver.json')}, f)
    offer_file = os.path.join(folder, 'capture-step-offer.json')
    if offer:
        with open(offer_file, 'w') as f:
            json.dump({'offer': True}, f)
    elif os.path.exists(offer_file):
        os.remove(offer_file)
    return path


def render(exe, out, tag, fixture, size, offer):
    folder = os.path.join(out, tag, fixture.replace('+', '-'), size)
    local = os.path.join(folder, 'local')
    os.makedirs(local, exist_ok=True)
    cfg = settings(os.path.join(folder, 'settings'), offer)
    png = os.path.join(folder, 'shot.png')
    if os.path.exists(png):
        os.remove(png)
    env = dict(os.environ, LOCALAPPDATA=local)
    for k in list(env):
        if k.startswith('STREHL_'):
            del env[k]
    if tag == 'lane':
        env.update(LANE_ENV)
    p = subprocess.run([sys.executable, '-I', CTL, '--exe', exe, '--timeout', '120', 'screenshot',
                        '--route', 'capture', '--capture-settings', cfg, '--capture-fixture', fixture,
                        '--catalog', os.path.join(folder, 'catalog.json'), '--png', png, '--size', size],
                       capture_output=True, text=True, env=env)
    return p.returncode, png, (p.stdout + p.stderr)[-600:]


def compare(a_path, b_path):
    a = np.asarray(Image.open(a_path).convert('RGBA'))
    b = np.asarray(Image.open(b_path).convert('RGBA'))
    if a.shape != b.shape:
        return {'same': False, 'shapes': [a.shape, b.shape]}
    diff = np.any(a != b, axis=2)
    if not diff.any():
        return {'same': True}
    ys, xs = np.nonzero(diff)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    r = {'same': False, 'pixels': int(diff.sum()), 'box': [x0, y0, x1, y1]}
    # The inspector's scroll bars: the last 36 columns of the window (the
    # body's thumb is longer when the body is taller).
    bars = a.shape[1] - 36
    rest = diff[:, :bars]
    r['outside_scroll_bars'] = int(rest.sum())
    if not rest.any():
        return r
    ys, xs = np.nonzero(rest)
    y0, y1, x0 = int(ys.min()), int(ys.max()) + 1, int(xs.min())
    r['body_box'] = [x0, y0, bars, y1]
    # Everything outside rows y0..y1 is identical (asserted here); inside,
    # the lane's rows are the base's moved down by `h` (the option's row
    # inserted at y0, its height not a whole pixel, so text below it is
    # drawn at another sub-pixel phase: the largest channel difference is
    # reported).
    out_a = np.delete(a[:, :bars], range(y0, y1), axis=0)
    out_b = np.delete(b[:, :bars], range(y0, y1), axis=0)
    r['identical_outside_body_box'] = bool(np.array_equal(out_a, out_b))
    ai, bi = a[:, x0:bars, :3].astype(int), b[:, x0:bars, :3].astype(int)
    best = None
    # The shift with the smallest share of differing pixels over at least
    # 30 compared rows.
    for h in range(1, min(120, y1 - y0 - 30)):
        m = np.abs(ai[y0:y1 - h] - bi[y0 + h:y1])
        n = int((m.max(axis=2) > 0).sum())
        share = n / m[..., 0].size
        if best is None or share < best[4]:
            best = (h, n, int(m.max()), y1 - h - y0, share)
    if best:
        r['moved_down'] = {'rows': best[0], 'pixels_differing': best[1], 'max_channel_diff': best[2],
                           'rows_compared': best[3], 'share_differing': round(best[4], 4)}
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base')
    ap.add_argument('--lane', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--fixtures', default='plan,plan+calibrated,plan+readout')
    ap.add_argument('--sizes', default='1680x1050,1440x940,1060x900')
    ap.add_argument('--offer', action='store_true')
    ap.add_argument('--lane-env', action='append', default=[])
    a = ap.parse_args()
    for kv in a.lane_env:
        k, v = kv.split('=', 1)
        LANE_ENV[k] = v
    failed = False
    for fixture in a.fixtures.split(','):
        for size in a.sizes.split(','):
            row = {'fixture': fixture, 'size': size, 'offer': a.offer}
            code, lane_png, said = render(a.lane, a.out, 'lane', fixture, size, a.offer)
            row['lane'] = {'exit': code, 'png': lane_png}
            if code != 0:
                row['lane']['said'] = said
                failed = True
            if a.base:
                code, base_png, said = render(a.base, a.out, 'base', fixture, size, a.offer)
                row['base'] = {'exit': code, 'png': base_png}
                if code != 0:
                    row['base']['said'] = said
                    failed = True
                elif row['lane']['exit'] == 0:
                    row['compare'] = compare(base_png, lane_png)
            print(json.dumps(row), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
