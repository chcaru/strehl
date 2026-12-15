"""Lane site-sdr: a 1200 px overview of a Strehl SDR export with a tenths grid, for choosing crop
places. Orientation only; nothing is measured from it.

  python overview.py <tag> [<tag> ...]     writes C:/strehl-scratch/impl/site-sdr/overview/<tag>.png
"""
import pathlib
import sys

from PIL import Image, ImageDraw
import pillow_avif  # noqa: F401

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
(S / 'overview').mkdir(exist_ok=True)
for tag in sys.argv[1:]:
    with Image.open(S / 'dev' / tag / 'sdr.avif') as im:
        im = im.convert('RGB')
        im.thumbnail((1200, 1200), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    w, h = im.size
    for k in range(1, 10):
        d.line([(w * k // 10, 0), (w * k // 10, h)], fill=(255, 0, 255), width=1)
        d.line([(0, h * k // 10), (w, h * k // 10)], fill=(255, 0, 255), width=1)
        d.text((w * k // 10 + 2, 2), f'{k / 10:.1f}', fill=(255, 255, 0))
        d.text((2, h * k // 10 + 2), f'{k / 10:.1f}', fill=(255, 255, 0))
    im.save(S / 'overview' / f'{tag}.png')
    print(tag, im.size)
