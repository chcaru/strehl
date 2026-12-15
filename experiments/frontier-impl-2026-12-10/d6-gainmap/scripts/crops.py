"""Three-panel pictures cut from the headless Edge screenshots (native, no resampling): the SDR rendition (8-bit
PNG), today's HDR Web file (stand-in with Strehl's clli), the gain-map AVIF. Each panel 400 x 400, 6 px gap."""
import pathlib
import numpy as np
from PIL import Image, ImageDraw
S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
KEEP = [(0, 'SDR rendition'), (2, 'today HDR Web file'), (3, 'gain-map AVIF')]
for shot in ('moth-highlights-x1950-y0-s400', 'scarab-highlights-x1350-y650-s400', 'moth-colour-x200-y750-s400',
             'harl-colour-x1600-y550-s400'):
    a = np.asarray(Image.open(S / 'shots' / f'{shot}.png').convert('RGB'))
    c = Image.new('RGB', (3 * 400 + 12, 416), (90, 90, 90))
    d = ImageDraw.Draw(c)
    for k, (i, lab) in enumerate(KEEP):
        c.paste(Image.fromarray(np.ascontiguousarray(a[:, i * 406:i * 406 + 400])), (k * 406, 0))
        d.text((k * 406 + 2, 402), lab, fill=(255, 255, 0))
    out = S / 'pictures' / f'd6g-edge159-{shot}-sdr-vs-today-vs-gainmap.png'
    c.save(out)
    print(out)
