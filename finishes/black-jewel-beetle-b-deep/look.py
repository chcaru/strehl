"""B-deep: the shell as lacquer, with the bar's depth of colour. The skin falls to near black, so that the colour left stands pure against it;
the mirrors keep their relief; a little light along the rim holds the outline; the cut end sinks into the black. Every number set by
hand stands in hand.py. Writes the TIFF, the JPG and the small JPG."""
import os
import cv2, numpy as np, tifffile
from PIL import Image, ImageCms
from grade import curve, ss, g, run
from hand import SHOWPIECE_DEEP as H
from place import D
from see import small


def light(F):
    """The light laid by hand: seven spots, the legs down, the sinking end."""
    F['leg'] = np.load(D + 'legs.npz')['arr_0']; h, w = F['m'].shape; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); G = np.zeros(X.shape, np.float32)
    for x, y, a, b, s in H['dodge']: G += s * np.exp(-(((X - x) / a) ** 2 + ((Y - y) / b) ** 2) ** 1.5)
    F['gain'] = G * (1 - F['leg']) + H['leg'] * F['leg'] - H['sink'][2] * ss(Y, H['sink'][0], H['sink'][1]) ** 1.4
    F['quiet'] = (1 - H['quiet'] * ss(Y, H['sink'][0], H['sink'][1])).astype(np.float32)


def limb_colour(o, sat, v, n, l, up, F): return o, sat * (1 - .25 * up(F['leg']))


def fields(F):
    light(F); X = F['m']; far = cv2.distanceTransform((X > .5).astype(np.uint8), cv2.DIST_L2, 5)
    Y = np.arange(X.shape[0], dtype=np.float32)[:, None]; end = ss(Y, *H['sink'][:2])
    F['gain'] = (F['gain'] + H['rim'][0] * np.exp(-(far / H['rim'][1]) ** 2) * (1 - F['leg']) * (1 - end)).astype(np.float32)
    F['calm'] = np.broadcast_to(1 - H['calm'] * end, X.shape).astype(np.float32)


p = dict(H['num'], source='clean-deep.npy', fields=fields, own=limb_colour, T=curve(H['T']), tone=curve(H['tone']))
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes(); os.makedirs(D + 'out', exist_ok=True); O = run(p)[0]
name = D + 'out/black-jewel-beetle-b-deep'; tifffile.imwrite(name + '.tiff', O, photometric='rgb', iccprofile=SRGB)
Image.fromarray((small(O, 2400) * 255 + .5).astype(np.uint8)).save(name + '-2400.jpg', quality=92, subsampling=0, icc_profile=SRGB)
b = np.concatenate([((O[y:y + 528].astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8) for y in range(0, len(O), 528)]); del O
Image.fromarray(b).save(name + '.jpg', quality=92, subsampling=0, icc_profile=SRGB)
