"""make.py A1 | A2 | A3 | A | B | C | bar ...: the finished files of each picture. Run through locked.py.

A1, A2, A3 share A's frame and tone. A1: nothing cleaned. A2: crumbs filled, rim mended. A3: A2 and hands.DODGE.

For each: out/scarab-NAME.tif (16 bit, sRGB), out/scarab-NAME.jpg (full size, quality 92), out/scarab-NAME-2400.jpg.
The whole animal stands in one frame with the same margin on all four sides, hands.MARGIN px from its outermost pixels;
the master ends 83 px right of a claw, so the frame is filled up with black there. C has the frame hands.PORTRAIT.
"""
import sys, io, numpy as np, cv2, tifffile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageCms
from place import D
import hands, form, finals
from light import Master
Image.MAX_IMAGE_PIXELS = None
ICC = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()


def frame():
    b = np.load(D + 'body.npy', mmap_mode='r'); r, c = np.flatnonzero(b.any(1)), np.flatnonzero(b.any(0)); m = hands.MARGIN
    return r[0] - m, r[-1] + 1 + m, c[0] - m, c[-1] + 1 + m


def save(name, im):
    p = D + 'out/scarab-' + name
    tifffile.imwrite(p + '.tif', im, photometric='rgb', compression='zlib', predictor=True, iccprofile=ICC, rowsperstrip=256)
    rs = np.random.default_rng(1); n8 = np.empty(im.shape, np.uint8)
    for y in range(0, im.shape[0], 512):                       # a last half-step of noise before rounding, but never on pure black
        a = im[y:y + 512].astype(np.float32) / 257; n8[y:y + 512] = np.where(a > 0, np.clip(a + rs.random(a.shape, np.float32), 0, 255), 0)
    Image.fromarray(n8).save(p + '.jpg', quality=92, subsampling=0, icc_profile=ICC); del n8
    k = 2400 / max(im.shape[:2]); lin = np.empty(im.shape, np.float32)
    for y in range(0, im.shape[0], 512): a = im[y:y + 512].astype(np.float32) / 65535; lin[y:y + 512] = np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    s = cv2.resize(lin, (round(im.shape[1] * k), round(im.shape[0] * k)), interpolation=cv2.INTER_AREA); del lin
    s = np.where(s < .0031308, 12.92 * s, 1.055 * np.maximum(s, 1e-9) ** (1 / 2.4) - .055) * 255
    Image.fromarray(np.clip(s + .5, 0, 255).astype(np.uint8)).save(p + '-2400.jpg', quality=92, subsampling=0, icc_profile=ICC)
    print(name, im.shape, flush=True)


def picture(name):
    y0, y1, x0, x1 = hands.PORTRAIT if name == 'C' else frame(); out = np.zeros((y1 - y0, x1 - x0, 3), np.uint16)
    if name == 'bar':
        b = np.rot90(tifffile.imread(D + 'out/bar-careful3-full.tiff'), 1); H, W = b.shape[:2]; a, e, c, f = max(y0, 0), min(y1, H), max(x0, 0), min(x1, W)
        out[a - y0:e - y0, c - x0:f - x0] = b[a:e, c:f]; return save(name, out)
    M = Master(light=None if name in ('A', 'A1') else 'up-clean.npy'); p = getattr(finals, name[0]); g = dict(A=lambda: None, A1=lambda: None, A2=lambda: None, A3=form.dodge, B=form.gain, C=form.fall)[name]()
    if name == 'A1': M.a = np.load(D + 'alpha-matte.npy', mmap_mode='r')             # the outline before rim.py
    M.fields[p['wide']] = M.coarse(p['wide']); a, e, c, f = max(y0, 0), min(y1, M.H), max(x0, 0), min(x1, M.W)

    def one(y): z = min(y + 400, e); out[y - y0:z - y0, c - x0:f - x0] = M.window(y, z, c, f, p, g) * 65535 + .5
    with ThreadPoolExecutor(2) as ex: list(ex.map(one, range(a, e, 400)))
    save(name, out)


if __name__ == '__main__':
    if sys.argv[1] == 'wide': Master(light='up.npy').coarse(finals.A['wide']); sys.exit()                # the wide level is of the matte BEFORE hairs.py, as in the chosen picture
    for n in sys.argv[1:]: picture(n)
