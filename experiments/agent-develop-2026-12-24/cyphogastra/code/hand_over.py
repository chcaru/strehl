"""python hand_over.py in.tiff name : the one framing for every picture, the bar too. out/name.tiff (16 bit), name.jpg (full size), name-2400.jpg.

Frame: MARGIN px on all four sides of the animal. The master ends before that on the right: the last columns are black that was added.
2400 px: area average in linear light, then one light output sharpening (0.4, sigma 0.6 px, on luminance), the same for the bar and the versions."""
import sys, cv2, numpy as np, tifffile
from PIL import Image, ImageCms
from see import small, dec, enc
from where import W
from hand import FRAME
prof = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()


def framed(a):
    x0, y0, x1, y1 = FRAME; o = np.zeros((y1 - y0, x1 - x0) + a.shape[2:], a.dtype)
    c = a[max(y0, 0):y1, max(x0, 0):x1]; o[max(-y0, 0):max(-y0, 0) + c.shape[0], max(-x0, 0):max(-x0, 0) + c.shape[1]] = c; return o


def screen(a, long=2400):
    v = dec(small(a, long).astype(np.float32)); y = v @ np.array([.2126, .7152, .0722], np.float32); l = np.cbrt(np.maximum(y, 0))
    d = .4 * (l - cv2.GaussianBlur(l, (0, 0), .6)); k = np.where(y > 1e-5, (np.maximum(l + d, 0) / np.maximum(l, 1e-3)) ** 3, 1)
    return enc(v * k[..., None])


if __name__ == '__main__':
    f, n = sys.argv[1:3]; a = framed(tifffile.imread(f)); o = W + 'out/' + n
    tifffile.imwrite(o + '.tiff', a, photometric='rgb', iccprofile=prof)
    Image.fromarray(((a.astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8)).save(o + '.jpg', quality=92, subsampling=0, icc_profile=prof)
    Image.fromarray((screen(a) * 255 + .5).astype(np.uint8)).save(o + '-2400.jpg', quality=92, subsampling=0, icc_profile=prof)
    print(o, a.shape)
