"""Review of round 14: the owner's capture of 2026-11-29 (`D:\\StrehlCaptures\\stack-1795947971615-23060`, read only),
its flagged stretch looked at in the frames.

  python rb_owner_panel.py <codec exe> <out dir> <plane> [<plane> ...]

Per plane: the four members of the base group the checker judged (from the lane's replay journal), their first
green lattice (native lattice pixels, black subtracted), a 128 x 128 crop at the in-focus place (rb_panels.place: the
window with the most high-band power in the members' median, no clipped site), shown 3 x by pixel repetition in a
2 x 2 grid, members 1 to 4 left to right, top to bottom, with one display transform for the panel (linear over its
99.5th percentile, sRGB curve). Also printed: each member's checker score and axis.
"""
import gzip
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_panels  # noqa: E402

CAP = pathlib.Path('D:/StrehlCaptures/stack-1795947971615-23060')
JOURNAL = HERE.parents[2] / 'frame-blur' / 'results' / 'r14' / 'journals' / 'o-1795947971615-23060.jsonl.gz'
codec, out = sys.argv[1], pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
rb_panels.TMP.mkdir(parents=True, exist_ok=True)
lines = {}
for l in gzip.open(JOURNAL, 'rt'):
    if l.strip():
        v = json.loads(l)
        if v.get('tier', 'base') == 'base' and v.get('members') == 4 and 'smear' in v:
            lines[v['plane']] = v
C, Z = 128, 3
info = {}
for p in map(int, sys.argv[3:]):
    v = lines[p]
    gs, top = [], None
    for n in v['names']:
        g, top = rb_panels.green(CAP / (n + '.straw'), codec)
        gs.append(g)
    y, x = rb_panels.place(gs, top)
    crops = [g[y:y + C, x:x + C] for g in gs]
    hi = float(np.percentile(np.stack(crops), 99.5))
    S = C * Z
    img = np.full((2 * S + 4, 2 * S + 4), 255, np.uint8)
    for j, c in enumerate(crops):
        t = np.clip(c / hi, 0, 1)
        t = np.where(t <= 0.0031308, 12.92 * t, 1.055 * t ** (1 / 2.4) - 0.055)
        t = np.kron((t * 255 + 0.5).astype(np.uint8), np.ones((Z, Z), np.uint8))
        r0, c0 = (j // 2) * (S + 4), (j % 2) * (S + 4)
        img[r0:r0 + S, c0:c0 + S] = t
    im = Image.fromarray(img).convert('RGB')
    d = ImageDraw.Draw(im)
    for j in range(4):
        r0, c0 = (j // 2) * (S + 4), (j % 2) * (S + 4)
        d.rectangle([c0, r0, c0 + 14, r0 + 14], fill=(255, 255, 0))
        d.text((c0 + 3, r0 + 1), str(j + 1), fill=(0, 0, 0))
    im.save(out / ('owner-plane%03d.png' % p))
    info[p] = dict(origin_lattice_yx=[int(y), int(x)], display_max=hi, verdict=v.get('verdict'), reason=v.get('reason'),
                   members=[(m['score'], m['axis'], m['flagged']) for m in v['smear']['members']])
    print(p, json.dumps(info[p]), flush=True)
(out / 'owner-panels.json').write_text(json.dumps(info, indent=1))
