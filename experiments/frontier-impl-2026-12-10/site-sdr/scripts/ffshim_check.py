"""Lane site-sdr: is the shim's tone map the site's tone map? On the three HDR files this PC's ffmpeg
can open (the macro album's sources, read only), the site's own command (build_photos.py,
tonemap_to_srgb, 3200 px) is run once with ffmpeg and once through ffshim.cmd, and the two 8-bit
frames are compared. A control first: the native command run twice.

  python ffshim_check.py
"""
import io
import pathlib
import subprocess

import numpy as np
from PIL import Image

SHIM = r'C:\strehl-scratch\impl\site-sdr\bin\ffshim.cmd'
SRC = [r'D:\edited\macro\insects\result-edited.avif',
       r'C:\Users\chris\Pictures\Strehl\strehl-1794242079224-12992-0\result-edited.avif',
       r'C:\Users\chris\Pictures\Strehl\strehl-1794131223145-68328-2\result-edited.avif']
VF = ('zscale=tin=smpte2084:min=bt2020nc:pin=bt2020:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,'
      'tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=pc,scale=3200:-2:flags=lanczos,format=rgb24')


def run(exe, src):
    r = subprocess.run([exe, '-y', '-hide_banner', '-loglevel', 'error', '-i', src, '-vf', VF, '-frames:v', '1',
                        '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True)
    assert r.returncode == 0 and r.stdout, r.stderr[-400:]
    return np.asarray(Image.open(io.BytesIO(r.stdout)).convert('RGB')).astype(np.int32)


for i, src in enumerate(SRC):
    a = run('ffmpeg', src)
    if i == 0:
        print('control, native twice: max |d|', int(np.abs(a - run('ffmpeg', src)).max()))
    b = run(SHIM, src)
    d = np.abs(a - b)
    print(pathlib.Path(src).parent.name, a.shape, 'max |d|', int(d.max()), 'mean |d|', round(float(d.mean()), 4),
          '% samples differing', round(float(100 * (d > 0).mean()), 3))
