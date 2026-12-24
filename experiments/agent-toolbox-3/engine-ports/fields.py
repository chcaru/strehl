"""Fields for the fold programs, from the depth map a default render writes (STREHL_DEPTH_MAP=on).

    python -B fields.py <result.depth.tif> <planes> <out dir>

surface.npy  (h, w)     the shell's own plane, legs and ground left out, smooth: "where the animal's back is"
sheet.npy    (3, h, w) as (1, 3, h, w)
             0 the last plane that may vote here; 1 how many planes under it make the plain mean; 2 that mean's
             share, so the shares average 1 over the stack.
The picture lies on its side as it was captured: the head at the right (x = 1), the tail at the left (x = 0).
"""
import sys
import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

SLOPE = 4.0      # planes over which a vote fades out; the same number stands in sheet.wgsl


def main(tif, planes, out):
    planes = int(planes)
    with tifffile.TiffFile(tif) as t:
        d, c = [p.asarray().astype('f8') for p in t.pages]
    h, w = d.shape
    good = (np.nan_to_num(d) > 60) & (c >= 8)              # the shell, sure of its focus
    d = np.nan_to_num(d)

    def smooth(s):
        n = gaussian_filter(good * 1.0, s, mode='nearest')
        return gaussian_filter(d * good, s, mode='nearest') / np.maximum(n, 1e-6), n
    fine, nf = smooth(6)
    wide, nw = smooth(40)
    k = np.clip(nf / 0.2, 0, 1)
    surface = fine * k + wide * (1 - k)
    np.save(out + '/surface.npy', surface.astype('<f4'))
    x = (np.arange(w) + .5) / w
    # From the joint behind the pronotum to the tail: how far behind the last voting plane the shell lies.
    ramp = np.clip((0.60 - x) / 0.60, 0, 1)
    off = 62.0 * ramp ** 1.15
    last = np.where(ramp > 0, surface - off + 10 * np.exp(-off / 3), planes + 9.0)
    ease = np.clip(ramp / 0.02, 0, 1)
    last = last * ease + (planes + 9.0) * (1 - ease)
    last = np.maximum(last, 14)
    span = np.where(ramp > 0, 8.0 * ease + (planes + 20.0) * (1 - ease), planes + 20.0)
    z = np.arange(planes)[:, None, None]
    share = np.clip((last + SLOPE - z) / SLOPE, 0, 1) * np.clip((z - (last - span) + SLOPE) / SLOPE, 0, 1)
    norm = planes / np.maximum(share.sum(0), 1e-3)
    span = np.broadcast_to(span, last.shape)
    np.save(out + '/sheet.npy', np.stack([last, span, norm])[None].astype('<f4'))
    for name, a in (('surface', surface), ('last', last), ('norm', norm)):
        print(name, 'min %.2f max %.2f; along the middle row' % (a.min(), a.max()), np.round(a[h // 2, ::66], 1))


main(*sys.argv[1:])
