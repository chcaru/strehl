"""qf-fusion: read the per-frame dump (STREHL_QF_FRAME_DUMP) at a box.

    python -I frames.py <dump dir> <roi x0 y0 (plane px)> <box x y w h (master px)> <sheet.png> [n]

Takes the pass with the most frames (the main fold). Per frame, over the box (camera-native, full resolution from
the site planes, white balance 1.9 : 1 : 1.6 for the colour only): the green maximum / white, whether the frame
was fused, and the colour-scatter score of scatter.py (square root of the smaller eigenvalue of the hue
covariance, pixels over 0.5 white). Lists the n brightest frames and the frames with the largest score, and
writes a sheet of the n brightest frames' crops (one fixed scale, white = 4 x white, x^(1/2.2)).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from finishdump import mosaic  # noqa: E402

W = 15871.0
WB = np.array([1.9, 1.0, 1.6], np.float32)


def score(rgb):
    mx = rgb.max(-1)
    lit = mx > 0.5
    if lit.sum() < 24:
        return 0.0, int(lit.sum())
    fl = np.maximum(mx / 64, 1e-6)
    r, g, b = (np.maximum(rgb[..., i], fl) for i in range(3))
    c = np.stack([np.log2(r / g)[lit], np.log2(b / g)[lit]])
    ev = np.linalg.eigvalsh(np.cov(c))
    return float(np.sqrt(max(ev[0], 0))), int(lit.sum())


def main():
    d = pathlib.Path(sys.argv[1])
    rx, ry = int(sys.argv[2]), int(sys.argv[3])
    x, y, w, h = (int(v) for v in sys.argv[4:8])
    out = sys.argv[8]
    n = int(sys.argv[9]) if len(sys.argv) > 9 else 12
    lines = [json.loads(l) for l in open(d / 'frames.jsonl')]
    # Passes: runs of seq where index restarts; take the largest set of distinct indices per path list.
    lines.sort(key=lambda l: l['seq'])
    passes, cur, seen = [], [], set()
    for l in lines:
        if l['index'] in seen:
            passes.append(cur)
            cur, seen = [], set()
        cur.append(l)
        seen.add(l['index'])
    passes.append(cur)
    main_pass = max(passes, key=len)
    print('passes', [len(p) for p in passes], '-> main pass of', len(main_pass), 'frames')
    sx, sy = x - 2 * rx, y - 2 * ry
    rows = []
    for l in main_pass:
        a = np.load(d / l['file'])
        rgb = np.stack([mosaic(a, c) for c in 'rgb'], -1)[sy:sy + h, sx:sx + w] / W
        s, lit = score(rgb * WB)
        rows.append((float(rgb[..., 1].max()), l['index'], l['fused'], s, lit, pathlib.Path(l['path']).name, rgb))
    rows.sort(key=lambda r: -r[0])
    print('brightest frames (green max / white, index, fused, score, lit px, file):')
    for r in rows[:n]:
        print('  %.2f  i%3d  fused %-5s  score %.3f lit %4d  %s' % (r[0], r[1], r[2], r[3], r[4], r[5]))
    print('largest scores:')
    for r in sorted(rows, key=lambda r: -r[3])[:n]:
        print('  score %.3f  i%3d  fused %-5s  green max %.2f lit %4d  %s' % (r[3], r[1], r[2], r[0], r[4], r[5]))
    from PIL import Image
    tiles = []
    for r in sorted(rows[:n], key=lambda r: r[1]):
        v = (np.clip(r[6] * WB / 4.0, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
        tiles.append(np.pad(v.repeat(3, 0).repeat(3, 1), ((0, 3), (0, 3), (0, 0)), constant_values=255))
    cols = 6
    while len(tiles) % cols:
        tiles.append(np.full_like(tiles[0], 255))
    sheet = np.concatenate([np.concatenate(tiles[i:i + cols], 1) for i in range(0, len(tiles), cols)], 0)
    Image.fromarray(sheet).save(out)
    print('sheet', out, 'frames in index order:', sorted(r[1] for r in rows[:n]))


if __name__ == '__main__':
    main()
