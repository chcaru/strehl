"""Three beetles at one scale: python drawer.py <out-stem> [ppi]
Three stacks taken at three magnifications. No size is typed: each view asks its own ruler, so the sheet cannot
make a small beetle large. The rulers: um a master px from the focus position the lens stood at."""
import sys
sys.path.insert(0, 'C:/strehl-scratch/impl/tb3-plate-and-motion/pylib')
import cv2, numpy as np, tifffile
from PIL import Image
from sheet import Sheet, decode, p3_profile
cv2.setNumThreads(1)
out, ppi = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 300
P = 'C:/strehl-scratch/impl/qf-plates/plates/'


def ruler(focus, k):
    """Magnification .955 at 25174 (slide and join), its rate by focus between the two laws that fit the slide."""
    return 3.76 * k / (.955 * np.exp(3.2e-5 * (focus - 25174)))


#       file, name, across the wing cases in master px, ruler, centre of the view in the developed file
KIND = [('green-scarab-bright', 'Green scarab', 3070, ruler(20108, .9905), (3510, 5265)),
        ('glitter-weevil-plain', 'Glitter weevil', 2640, ruler(25174, .98577), (3680, 5470)),
        ('green-gold-scarab-bright', 'Green-gold scarab', 2720, ruler(23021, .99068), (3381, 5071))]
INK, DIM = (.90, .88, .83), (.62, .61, .58)
NAME, NAME_I = 'ebgaramond-EBGaramond_wght.ttf', 'ebgaramond-EBGaramond-Italic_wght.ttf'
FACT, FACT_M = 'barlowcondensed-BarlowCondensed-Regular.ttf', 'barlowcondensed-BarlowCondensed-Medium.ttf'
TIMES, W, H = 6., 480., 340.
s = Sheet(W, H, ppi)
x = [102., 246., 382.]
wide = [176., 100., 156.]
for (f, name, across, um, c), cx, w in zip(KIND, x, wide):
    a = tifffile.memmap(P + f + '-16bit.tif', mode='r')
    src = np.empty(a.shape, np.float32)
    for y in range(0, len(a), 512):
        src[y:y + 512] = decode(a[y:y + 512].astype(np.float32) / 65535)
    v = s.view(src, (cx - w / 2, 28., w, 244.), (c[0], c[1], w / TIMES * 1000 / um), um=um, name=name)
    s.type((cx, 294), name, NAME_I, 17, INK, 'c', wght=400)
    s.type((cx, 300.6), f'{across * um / 1000:.0f} mm across the wing cases', FACT, 9.5, DIM, 'c', track=25)
    print(name, 'um a px %.3f' % um, 'times %.3f' % v.times)
L = v.mm(10)
s.line((24, 318), (24 + L, 318), INK, .22)
for i in range(11):
    s.line((24 + L * i / 10, 318.11), (24 + L * i / 10, 318 - (2.4 if i % 5 == 0 else 1.4)), INK, .12)
g = s.type((24, 323.4), '10 mm', FACT_M, 10, INK, track=40)
s.type((24 + g + 2.5, 323.4), 'All three six times life size. Each beetle by its own stack\u2019s ruler; sizes good to 6 in 100.', FACT, 9.5, DIM, track=20)
icc = p3_profile()
s.tiff(out + '.tif', icc)
im = Image.fromarray((s.coded() >> 8).astype('u1'))
im.resize((2000, round(2000 * H / W)), Image.LANCZOS).save(out + '.jpg', quality=88, icc_profile=icc)
