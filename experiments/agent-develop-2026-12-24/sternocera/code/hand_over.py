"""python hand_over.py in.tiff name [x y w h] : name.jpg (full size, sRGB, quality 92) and name-2400.jpg (area average in linear light)."""
import sys
import numpy as np, tifffile
from PIL import Image, ImageCms
from see import small
W = 'G:/strehl-work/agent-develop-sternocera/out/'
prof = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
f, n = sys.argv[1:3]
a = tifffile.imread(f)
if len(sys.argv) > 3:
    x, y, w, h = map(int, sys.argv[3:7]); a = a[y:y + h, x:x + w]
Image.fromarray(((a.astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8)).save(W + n + '.jpg', quality=92, subsampling=0, icc_profile=prof)
Image.fromarray((small(a, 2400) * 255 + .5).astype(np.uint8)).save(W + n + '-2400.jpg', quality=92, subsampling=0, icc_profile=prof)
