"""Review, D6: what the owner's site makes of an HDR export for SDR visitors.

tools/photos/build_photos.py (tonemap_to_srgb, read only) tone-maps the HDR export with ffmpeg:
zscale PQ -> linear (npl=100), BT.709 primaries, tonemap=hable:desat=0, BT.709 transfer, rgb24. The same filter
chain is run here at full size on this review's HDR exports, and the result compared with the SDR export of the
same edits (libavif decode): mean display-linear luminance ratio, share at 255, median OKLab chroma of lit pixels,
and a native 400 px crop of the two side by side.

  python sitemap.py <tag> <x> <y>
"""
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np
from PIL import Image

S = pathlib.Path('C:/strehl-scratch/impl/review-screen2')
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/review-screen/experiments/frontier-impl-2026-12-10/reviews/screen-rest/scripts')
import d3spec  # noqa: E402

FF = r'C:\Users\chris\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe'
tag, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])

src = S / 'files' / tag / 'hdr.avif'
out = S / 'files' / tag / 'site-hable.png'
vf = ('zscale=tin=smpte2084:min=bt2020nc:pin=bt2020:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,'
      'tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=pc,format=rgb24')
ff = FF if pathlib.Path(FF).exists() else 'ffmpeg'
# this ffmpeg cannot open the CLI's (gridded) AVIF, so libavif decodes it and ffmpeg gets the same PQ samples raw
hd = imagecodecs.avif_decode(src.read_bytes())
print('hdr decode', hd.dtype, hd.shape, int(hd.max()))
raw = S / 'files' / tag / 'hdr.rgb48'
(np.clip(hd.astype(np.float64) * 65535.0 / 1023.0, 0, 65535).round().astype('<u2')).tofile(raw)
vf = 'setparams=range=pc:color_primaries=bt2020:color_trc=smpte2084:colorspace=gbr,' + vf  # the tags the AVIF carried
r = subprocess.run([ff, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{hd.shape[1]}x{hd.shape[0]}',
                    '-i', str(raw), '-vf', vf, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', str(out.with_suffix('.rgb'))], capture_output=True, text=True)
raw.unlink()
print('ffmpeg exit', r.returncode, r.stderr[-400:])
site = np.fromfile(out.with_suffix('.rgb'), np.uint8).reshape(hd.shape).astype(np.float64)
sdr = imagecodecs.avif_decode((S / 'files' / tag / 'sdr.avif').read_bytes()).astype(np.float64)
sdr = np.round(sdr * 255.0 / 1023.0) if sdr.max() > 255 else sdr
W = np.array([0.2126, 0.7152, 0.0722])


def st(a):
    lin = d3spec.dec(a / 255.0)
    Y = lin @ W
    lit = Y > 0.01
    lab = d3spec.oklab(lin[::4, ::4])
    l4 = lit[::4, ::4]
    return float(Y.mean()), float(100 * (a == 255).any(-1).mean()), float(np.median(np.hypot(lab[..., 1], lab[..., 2])[l4]))


a, b = st(sdr), st(site)
res = {'tag': tag, 'shape': list(site.shape), 'sdr_export': a, 'site_hable': b, 'light_site_over_sdr': b[0] / a[0]}
print(json.dumps(res))
with open(S / 'sitemap.jsonl', 'a') as f:
    f.write(json.dumps(res) + '\n')
canvas = np.full((400, 806, 3), 90, np.uint8)
canvas[:, :400] = sdr[y:y + 400, x:x + 400].astype(np.uint8)
canvas[:, 406:] = site[y:y + 400, x:x + 400].astype(np.uint8)
p = S / 'shots' / f'site-{tag}-full-x{x}-y{y}-s400-sdrexport-vs-sitehable.png'
Image.fromarray(canvas).save(p)
print(p)
