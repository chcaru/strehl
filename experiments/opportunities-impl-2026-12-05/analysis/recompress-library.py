"""E12 for photographs already in the library: rewrite each uncompressed result.tiff with Deflate.

  python recompress-library.py <library dir> [--apply]

Without --apply it only lists what it would do. For each run folder's result.tiff that is
uncompressed 16-bit RGB: write result.tiff.recompress-tmp beside it (Deflate level 6, horizontal
predictor, 32-row strips, the same description, software, ICC profile and resolution); read it back
and require identical decoded pixels and identical tags; keep the original's access and
modification times; then replace. Skips runs with temporal-publication.json (their receipt
records the output's identity) and anything already compressed. Prints the sizes.
"""
import os
import pathlib
import sys

import numpy as np
import tifffile

root = pathlib.Path(sys.argv[1])
apply = '--apply' in sys.argv[2:]
TAGS = ('ImageDescription', 'Software', 'InterColorProfile', 'XResolution', 'YResolution',
        'ResolutionUnit', 'PhotometricInterpretation', 'BitsPerSample', 'SamplesPerPixel',
        'SampleFormat', 'ImageWidth', 'ImageLength')


def tags(path):
    with tifffile.TiffFile(path) as t:
        p = t.pages[0]
        return {k: p.tags[k].value for k in TAGS if k in p.tags}, p.compression.value


before = after = 0
for run in sorted(d for d in root.iterdir() if d.is_dir()):
    src = run / 'result.tiff'
    if not src.exists():
        continue
    if (run / 'temporal-publication.json').exists():
        print(f"{run.name}: skipped (temporal publication records its identity)")
        continue
    want, compression = tags(src)
    if compression != 1:
        print(f"{run.name}: skipped (already compressed, {compression})")
        continue
    size = src.stat().st_size
    if not apply:
        print(f"{run.name}: would recompress {size / 1e6:.1f} MB")
        continue
    data = tifffile.imread(src)
    assert data.dtype == np.uint16 and data.ndim == 3 and data.shape[2] == 3, (run, data.shape, data.dtype)
    tmp = run / 'result.tiff.recompress-tmp'
    xres, yres = want['XResolution'], want['YResolution']
    tifffile.imwrite(
        tmp, data, photometric='rgb', compression='zlib', compressionargs={'level': 6},
        predictor=True, rowsperstrip=32, metadata=None, description=want['ImageDescription'],
        software=want['Software'], iccprofile=want['InterColorProfile'],
        resolution=(xres, yres), resolutionunit=want['ResolutionUnit'])
    got, gc = tags(tmp)
    # tifffile will not write SampleFormat for unsigned data: absent means unsigned integer by the
    # TIFF 6.0 default, and Strehl's readers treat it so. Only that exact case is accepted.
    if 'SampleFormat' not in got and tuple(int(v) for v in want.get('SampleFormat', ())) == (1, 1, 1):
        got['SampleFormat'] = want['SampleFormat']
    ok = gc == 8 and got == want and np.array_equal(tifffile.imread(tmp), data)
    if not ok:
        tmp.unlink()
        print(f"{run.name}: CHECK FAILED, original kept; tags differ: "
              f"{ {k: (want.get(k), got.get(k)) for k in TAGS if want.get(k) != got.get(k)} }")
        continue
    st = src.stat()
    os.utime(tmp, ns=(st.st_atime_ns, st.st_mtime_ns))
    os.replace(tmp, src)
    new = src.stat().st_size
    before, after = before + size, after + new
    print(f"{run.name}: {size / 1e6:.1f} -> {new / 1e6:.1f} MB ({new / size:.3f}), pixels and tags identical")
if apply:
    print(f"total {before / 1e9:.2f} -> {after / 1e9:.2f} GB, freed {(before - after) / 1e9:.2f} GB")
