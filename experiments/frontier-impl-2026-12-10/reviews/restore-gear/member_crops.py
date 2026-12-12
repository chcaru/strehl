"""Review of lane restore-gear, beetle pass: one four-shot group's four RAW frames side by side, native pixels,
to show a member blurred during its own exposure.

  python member_crops.py <codec exe> <frames2.jsonl> <stack folder> <ordinal> <out.png>

The tile shown is the one, among the tiles in focus at that plane (within one plane of their best by ring 2), where
the group's weakest member reads lowest against its sharpest (ring 2). Each panel: the frame's full-resolution
green (red and blue sites filled with the mean of their four green neighbours), 400 px centred on that tile; one
display transform for every panel (the first panel's 99.5th percentile to white, sRGB curve); letters A to D in
member order, no other text. Origin and size in the JSON beside the PNG. The RAWs are restored into a private
temporary folder and deleted.
"""
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, pathlib.Path(__file__).resolve().parent.as_posix())
from frames import T, green_plane  # noqa: E402

GW = pathlib.Path(__file__).resolve().parents[2] / 'gate-windows' / 'scripts' / 'crops-gw.py'
_s = importlib.util.spec_from_file_location('cg', GW)
cg = importlib.util.module_from_spec(_s)
_s.loader.exec_module(cg)


def main(codec, frames_path, folder, ordinal, out):
    folder = pathlib.Path(folder)
    rows = [json.loads(l) for l in open(frames_path) if folder.name in l]
    first = {}
    for r in rows:
        if r['member'] == 1:
            first[r['ordinal']] = r
    F = np.array([first[k]['fine'] for k in sorted(first)])[:, :, 1]
    best = F.argmax(0)
    grp = [r for r in rows if r['ordinal'] == ordinal]
    gid = grp[-1]['group']
    grp = sorted([r for r in grp if r['group'] == gid], key=lambda r: r['member'])
    tiles = np.where(np.abs(best - ordinal) <= 1)[0]
    p = np.array([[m['fine'][i][1] for i in tiles] for m in grp])
    rel = p / p.max(0)
    k = int(tiles[np.argmin(rel.min(0))])
    h2, w2 = 3168, 4752
    xs = list(range(T, w2 - 2 * T, T))
    ys = list(range(T, h2 - 2 * T, T))
    ty, tx = ys[k // len(xs)], xs[k % len(xs)]
    cy, cx = 2 * ty + T, 2 * tx + T
    y0, x0, px = cy - 200, cx - 200, 400
    panels = []
    with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/impl/review-gear/tmp') as td:
        for m in grp:
            src = folder / m['frame']
            subprocess.run([codec, 'restore', str(src), '--output-dir', td], check=True, capture_output=True)
            arw = next(pathlib.Path(td).glob('*.ARW'))
            g = green_plane(arw, full=True)
            arw.unlink()
            panels.append(g[y0:y0 + px, x0:x0 + px].copy())
    white = float(np.percentile(panels[0], 99.5))
    img = Image.new('RGB', (4 * px + 24, px), (0, 0, 0))
    for i, t in enumerate(panels):
        v = np.clip(t / white, 0, 1)
        im = Image.fromarray((cg.srgb(np.repeat(v[..., None], 3, 2)) * 255 + 0.5).astype(np.uint8))
        cg.letter(im, 'ABCD'[i])
        img.paste(im, (i * (px + 8), 0))
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    meta = dict(stack=folder.name, ordinal=ordinal, group=gid, origin_x=x0, origin_y=y0, px=px, white=white,
                panels={'ABCD'[i]: m['frame'] for i, m in enumerate(grp)},
                ring2_over_sharpest_at_tile=[float(np.sqrt(v)) for v in rel[:, list(tiles).index(k)]],
                note='full-resolution green of each RAW frame, R and B sites filled from green neighbours')
    out.with_suffix('.json').write_text(json.dumps(meta, indent=1) + '\n')
    print(meta)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
