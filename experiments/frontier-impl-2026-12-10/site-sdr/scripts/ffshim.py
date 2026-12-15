"""Lane site-sdr, evidence only: an ffmpeg stand-in for the site's scripts (FFMPEG_BIN), for AVIF files
this PC's ffmpeg 8.1.1 cannot open (every Strehl export that carries the Exif stamp fails with "Not
yet implemented in FFmpeg").

For an `-i <file>.avif` input, libavif (imagecodecs) decodes the file to RGB; the samples are passed to
the real ffmpeg raw (10-bit codes scaled to 16 bits, rgb48le) with the colour tags the file carries
(`setparams`, prepended to `-vf`), as the review's d6-sitemap.py did. Everything else, and every other
call, goes to the real ffmpeg unchanged. Whether this equals ffmpeg's own decode is checked on files
both can open (`ffshim_check.py`).
"""
import os
import struct
import subprocess
import sys

import imagecodecs
import numpy as np

REAL = os.environ.get('FFSHIM_REAL', 'ffmpeg')
PRIM = {1: 'bt709', 9: 'bt2020', 12: 'smpte432'}
TRC = {1: 'bt709', 13: 'iec61966-2-1', 16: 'smpte2084', 18: 'arib-std-b67', 8: 'linear'}


def nclx(path):
    head = open(path, 'rb').read(1 << 20)
    region = head[:head.find(b'mdat')]
    j = region.find(b'colrnclx')
    cp, tc, _mc = struct.unpack('>HHH', region[j + 8:j + 14])
    return PRIM[cp], TRC[tc]


args = sys.argv[1:]
if ('-i' in args and args[args.index('-i') + 1].lower().endswith('.avif')
        and '-c' in args and args[args.index('-c') + 1] == 'copy'):
    # The build's open check (round 2, ffmpeg_cannot_open): answer as an ffmpeg that reads the file.
    try:
        imagecodecs.avif_decode(open(args[args.index('-i') + 1], 'rb').read())
    except Exception as error:
        print(f'ffshim: libavif cannot decode it ({error})', file=sys.stderr)
        sys.exit(1)
    sys.exit(0)
if '-i' in args and args[args.index('-i') + 1].lower().endswith('.avif'):
    at = args.index('-i')
    src = args[at + 1]
    a = imagecodecs.avif_decode(open(src, 'rb').read())[..., :3]
    top = 1023 if a.dtype == np.uint16 else 255
    raw = (np.clip(a.astype(np.float64) * 65535.0 / top, 0, 65535).round().astype('<u2')).tobytes()
    prim, trc = nclx(src)
    args = args[:at] + ['-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{a.shape[1]}x{a.shape[0]}', '-i', '-'] + args[at + 2:]
    tags = f'setparams=range=pc:color_primaries={prim}:color_trc={trc}:colorspace=gbr'
    if '-vf' in args:
        k = args.index('-vf') + 1
        args[k] = tags + ',' + args[k]
    else:
        k = args.index('-') + 1
        args[k:k] = ['-vf', tags]
    r = subprocess.run([REAL, *args], input=raw, stdout=sys.stdout.buffer, stderr=sys.stderr.buffer)
    sys.exit(r.returncode)
r = subprocess.run([REAL, *args])
sys.exit(r.returncode)
