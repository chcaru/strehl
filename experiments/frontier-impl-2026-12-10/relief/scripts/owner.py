"""Lane relief: the owner's pairs. Today against Relief 1.00 from the build itself, native 400 px crops, one display
transform (the SDR rendition's 16-bit sRGB codes rounded to 8 bits), at full size and at the Web size (the Web
preset's SDR rendition: Mitchell to 2546 px, sharpening 0.5 / 0.8 / 0.016), best and worst place of each photograph
(analyse.py's places). Origins and sizes are in the file names, in that picture's own pixels.

  python owner.py tag...
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

SCR = pathlib.Path('C:/strehl-scratch/impl/relief')
OUT = SCR / 'pictures' / 'owner'
OUT.mkdir(parents=True, exist_ok=True)
T = 400


def pair(name, a, b, labels):
    h, w = a.shape[:2]
    canvas = Image.new('RGB', (2 * w + 6, h + 16), (90, 90, 90))
    canvas.paste(Image.fromarray(a), (0, 0))
    canvas.paste(Image.fromarray(b), (w + 6, 0))
    d = ImageDraw.Draw(canvas)
    d.text((2, h + 2), labels[0], fill=(255, 255, 0))
    d.text((w + 8, h + 2), labels[1], fill=(255, 255, 0))
    canvas.save(OUT / f'{name}.png')
    return f'{name}.png'


# The best place: the approved crop where there is one (harlequin, scarab); the weevil's pronotum by eye (its
# automatic pick was an edge); the moth's automatic pick (mid-tone hair).
BEST = {'harl': (6800, 3000), 'scarab': (6400, 3000), 'weevil': (6000, 2300)}
made = {}
for tag in sys.argv[1:]:
    r = json.loads((SCR / 'results' / f'{tag}.json').read_text())
    M = SCR / 'm' / tag
    W, H = json.loads((M / 'report-0.00.json').read_text())['size_full']
    WW, WH = json.loads((M / 'report-0.00.json').read_text())['size_web']

    def img(kind, s, w, h, x, y):
        a = np.memmap(M / f'sdr-{kind}-{s}.u16', np.uint16, 'r', shape=(h, w, 3))[y:y + T, x:x + T]
        return ((a.astype(np.uint32) + 128) // 257).astype(np.uint8)

    for place in ('best', 'worst'):
        x, y = BEST[tag] if place == 'best' and tag in BEST else r['places'][place]
        made[f'{tag}-full-{place}'] = pair(f'relief-{tag}-full-{place}-x{x}-y{y}-s{T}-today-vs-relief1.00',
                                           img('full', '0.00', W, H, x, y), img('full', '1.00', W, H, x, y),
                                           ['today', 'Relief 1.00'])
        sc = W / WW
        wx = int(np.clip(round((x + T / 2) / sc) - T // 2, 0, WW - T))
        wy = int(np.clip(round((y + T / 2) / sc) - T // 2, 0, WH - T))
        made[f'{tag}-web-{place}'] = pair(f'relief-{tag}-web-{place}-x{wx}-y{wy}-s{T}-today-vs-relief1.00',
                                          img('web', '0.00', WW, WH, wx, wy), img('web', '1.00', WW, WH, wx, wy),
                                          ['today (Web size)', 'Relief 1.00 (Web size)'])
print(json.dumps(made, indent=1))
