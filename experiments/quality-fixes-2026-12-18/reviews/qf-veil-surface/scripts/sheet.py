"""Review qf-review-veil-surface: contact sheets of the audit's crop pairs at native scale (no resampling), with the
rank written above each pair, for looking at every region. python -I sheet.py <out prefix> <cols> <png> ..."""
import sys

import numpy as np
from PIL import Image, ImageDraw

out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
per = cols * 6
for s in range(0, len(files), per):
    ims = [Image.open(f).convert('RGB') for f in files[s:s + per]]
    w = max(i.width for i in ims) + 8
    h = max(i.height for i in ims) + 18
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * w, rows * h), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for k, (im, f) in enumerate(zip(ims, files[s:s + per])):
        x, y = (k % cols) * w, (k // cols) * h
        sheet.paste(im, (x, y + 16))
        dr.text((x + 2, y + 2), f.replace('\\', '/').split('/')[-1][:-4], fill=(0, 0, 0))
    sheet.save('%s-%d.png' % (out, s // per))
    print('%s-%d.png' % (out, s // per))
