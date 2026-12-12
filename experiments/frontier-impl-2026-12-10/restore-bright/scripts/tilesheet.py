"""Lane restore-bright: a contact sheet of a render's planned and spare restoration tiles (for the record's account of
where the tiles near clipping lie). Each tile's crop (core and margin; analysis px x 2 = master px) from the master,
one display transform (value / scale / WHITE, gamma 1/2.2). Frame red: the plan report counts a merged sample over
0.8 of the range in the tile; green: clear. Label: P (planned) or S (spare) and rank, share, count over.

  python tilesheet.py <tag> <scale> <out.png>
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

SCR = pathlib.Path('C:/strehl-scratch/impl/restore-bright/out')
WHITE = 0.12


def main(tag, scale, out):
    scale = float(scale)
    r = json.loads((SCR / tag / 'plan-report.json').read_text())
    m = tifffile.imread(str(SCR / tag / 'master.tiff'), maxworkers=4)[..., :3].astype(np.float32)
    rows = [x for x in r['tiles'] if x['planned'] is not None or x['spare'] is not None]
    rows.sort(key=lambda x: (x['planned'] is None, x['planned'] if x['planned'] is not None else x['spare']))
    side = 2 * (r['tile'] + 2 * r['margin'])
    cols = 6
    sheet = Image.new('RGB', (cols * (side + 4), ((len(rows) + cols - 1) // cols) * (side + 4)), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for i, x in enumerate(rows):
        y0, x0 = 2 * (x['y0'] - r['margin']), 2 * (x['x0'] - r['margin'])
        c = m[y0:y0 + side, x0:x0 + side] / scale
        v = (np.clip(c / WHITE, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)
        px, py = (i % cols) * (side + 4), (i // cols) * (side + 4)
        sheet.paste(Image.fromarray(v), (px, py))
        hot = x['over_clip'] > 0
        d.rectangle([px, py, px + side - 1, py + side - 1], outline=(255, 0, 0) if hot else (0, 200, 0), width=3)
        lab = ('P%d' % x['planned']) if x['planned'] is not None else ('S%d' % x['spare'])
        d.text((px + 6, py + 4), '%s %.2f %d' % (lab, x['share'], x['over_clip']), fill=(255, 255, 0))
    sheet.save(out)
    print(out, len(rows), 'tiles')


if __name__ == '__main__':
    main(*sys.argv[1:4])
