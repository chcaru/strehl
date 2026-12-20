"""qf-veilseam: the master's TIFF layout (is it one uncompressed contiguous strip block that can be patched?)."""
import sys

import tifffile

with tifffile.TiffFile(sys.argv[1]) as t:
    print('pages', len(t.pages))
    for i, p in enumerate(t.pages):
        print(i, p.shape, p.dtype, 'compression', p.compression, 'planar', p.planarconfig, 'contiguous',
              p.is_contiguous, 'photometric', p.photometric)
        for tag in p.tags.values():
            v = str(tag.value)
            print('   ', tag.code, tag.name, v[:120])
