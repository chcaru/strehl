"""EXIF exposure time of RAWs and raw ratios against a base frame.

  python -X faulthandler exif_and_medians.py <capture> <base frame no> <frame no> [...]

Prints each file's EXIF ExposureTime (tag 0x829A, read with tifffile from the
ARW's EXIF IFD; archived .straw frames are restored into scratch with the
receiver's strehl-raw-archive.exe), and the median over green photosites of base / frame where
the base is well exposed (0.10-0.60 of the 14-bit container above black) and
the frame is above 20 DN, at the same photosite. Read only.
"""
import os
import pathlib
import subprocess
import sys

import numpy as np
import rawpy
import tifffile

cap = pathlib.Path(sys.argv[1])
nums = [int(a) for a in sys.argv[2:]]


def exposure(path):
    with tifffile.TiffFile(str(path)) as t:
        for page in t.pages:
            exif = page.tags.get('ExifTag')
            if exif is not None:
                v = exif.value.get('ExposureTime')
                if v is not None:
                    return v[0] / v[1] if isinstance(v, tuple) else v
    return None


def green(path):
    with rawpy.imread(str(path)) as r:
        img = r.raw_image_visible.copy()  # inside the context (AGENTS)
        cols = r.raw_colors_visible.copy()
        black = float(np.mean(r.black_level_per_channel))
    return img.astype(np.float32) - black, (cols == 1) | (cols == 3), black


ARCHIVE = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'
TMP = pathlib.Path('C:/strehl-scratch/day/ratio/restored')


def frame(n):
    """The ARW, restored into scratch when the capture holds the archived .straw."""
    arw = cap / f'frame-{n:06d}.ARW'
    if arw.exists():
        return arw
    TMP.mkdir(parents=True, exist_ok=True)
    out = TMP / arw.name
    if not out.exists():
        subprocess.run([str(ARCHIVE), 'restore', str(cap / (arw.name + '.straw')), '--output-dir',
                        str(TMP)], check=True, capture_output=True)
    return out


frames = [frame(n) for n in nums]
base, gmask, black = green(frames[0])
full = 16383.0 - black
print(f'black {black}')
for n, f in zip(nums, frames):
    e = exposure(f)
    if f is frames[0]:
        print(f'{f.name}: EXIF ExposureTime {e}')
        continue
    img, _, _ = green(f)
    sel = gmask & (base > 0.10 * full) & (base < 0.60 * full) & (img > 20)
    r = base[sel] / img[sel]
    print(f'{f.name}: EXIF ExposureTime {e}; base/frame median {np.median(r):.3f} over {sel.sum()} green sites')
    # By the frame's own level: an offset in the shorter frame reads as a ratio that falls
    # toward its dark end.
    fv = img[sel]
    for lo, hi in [(20, 50), (50, 100), (100, 200), (200, 400), (400, 800), (800, 1600), (1600, 3200)]:
        m = (fv >= lo) & (fv < hi)
        if m.sum() >= 1000:
            print(f'    frame {lo:>4}-{hi:<4} DN: base/frame median {np.median(r[m]):.3f} over {m.sum()}')
