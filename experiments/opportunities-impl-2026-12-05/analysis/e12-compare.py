"""E12: the photograph compressed against uncompressed, from two kept renders.

  python e12-compare.py <off out dir> <deflate out dir> ...   (pairs)

For each pair: result.tiff sizes, compression and predictor tags, decoded pixels identical
(tifffile, which applies the predictor), and the logs' `collapse+write` lines and wall time.
"""
import pathlib
import re
import sys

import numpy as np
import tifffile


def facts(d):
    log = (d / 'log.txt').read_text(encoding='utf-8', errors='replace')
    writes = [float(x) for x in re.findall(r'collapse\+write\s*:\s*([\d.]+) s', log)]
    with tifffile.TiffFile(d / 'result.tiff') as t:
        p = t.pages[0]
        tags = (p.compression.name, p.predictor.name if hasattr(p.predictor, 'name') else p.predictor)
    return (d / 'result.tiff').stat().st_size, tags, writes


args = [pathlib.Path(a) for a in sys.argv[1:]]
for off, on in zip(args[::2], args[1::2]):
    so, to, wo = facts(off)
    sn, tn, wn = facts(on)
    same = np.array_equal(tifffile.imread(off / 'result.tiff'), tifffile.imread(on / 'result.tiff'))
    print(f"{off.name} {to}: {so / 1e6:.1f} MB, collapse+write {wo}")
    print(f"{on.name} {tn}: {sn / 1e6:.1f} MB ({sn / so:.3f}), collapse+write {wn}")
    print(f"  decoded pixels identical: {same}")
