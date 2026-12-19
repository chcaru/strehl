"""Lane qf-hdrneg: where black pixels (code 0 in every channel) differ between two HDR exports.

usage: ground.py <pass.avif> <odd.avif> <mask.u8>
For pixels black in one file and not the other: how many lie in the curve's mask (a negative channel
before the curve) and how many outside it (codec only), the largest code they take, and how many sit
more than 16 px from any non-black pixel of the pass file (the open ground, not the subject's edge).
"""
import sys
import numpy as np
import imagecodecs
from scipy import ndimage

a = imagecodecs.avif_decode(open(sys.argv[1], 'rb').read())
o = imagecodecs.avif_decode(open(sys.argv[2], 'rb').read())
h, w, _ = a.shape
m = np.fromfile(sys.argv[3], dtype=np.uint8).reshape(h, w).astype(bool)
za, zo = np.all(a == 0, axis=2), np.all(o == 0, axis=2)
lit = ~za
far = ndimage.distance_transform_edt(za) > 16  # Euclidean distance to the nearest lit pass px
print(f'black px: pass {za.sum()} odd {zo.sum()}; open ground (black and over 16 px from a lit px of pass): {far.sum()}')
for name, sel in (('black in pass, not in odd', za & ~zo), ('black in odd, not in pass', zo & ~za)):
    k = sel.sum()
    inm = (sel & m).sum()
    mx_o = o[sel].max() if k else 0
    mx_a = a[sel].max() if k else 0
    print(f'{name}: {k} px; in the mask {inm}, outside {k - inm}; in the open ground {(sel & far).sum()}; largest code pass {mx_a} odd {mx_o}')
print(f'open ground all black in odd: {bool(np.all(zo[far]))}')
