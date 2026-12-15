"""Does Pillow (the site's reader for SDR sources) open the gain-map AVIF, and what does it return?"""
import sys
import numpy as np
import PIL
from PIL import Image
sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import proto as P
print('Pillow', PIL.__version__)
for tag in ('moth', 'scarab'):
    d = P.S / 'dev' / tag
    ref = P.read_png(d / 'web-sdr16.png')
    for f in ('gm-q99.avif', 'sdr-q99.avif'):
        with Image.open(d / 'out' / f) as im:
            a = np.asarray(im.convert('RGB'))
        print(tag, f, a.shape, P.sdr_compare(a, ref))
