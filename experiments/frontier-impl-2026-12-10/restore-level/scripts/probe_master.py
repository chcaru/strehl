"""Lane restore-level: print a linear master's layout and a few statistics (read only).

    python -I probe_master.py <master.tiff>
"""
import sys

import numpy as np
import tifffile


def main(path):
    with tifffile.TiffFile(path) as t:
        p = t.pages[0]
        print('shape', p.shape, 'dtype', p.dtype, 'compression', p.compression, 'photometric', p.photometric)
        for tag in p.tags.values():
            if tag.name not in ('StripOffsets', 'StripByteCounts', 'TileOffsets', 'TileByteCounts'):
                v = str(tag.value)
                print(' tag', tag.name, v[:160])
        a = t.asarray(out='memmap') if p.is_memmappable else t.asarray()
    sub = np.asarray(a[::8, ::8])
    for c in range(sub.shape[2]):
        ch = sub[..., c]
        print('channel', c, 'p50 %.4f p99 %.4f p99.9 %.4f max %.4f' % tuple(
            np.percentile(ch, [50, 99, 99.9]).tolist() + [float(ch.max())]))


if __name__ == '__main__':
    main(*sys.argv[1:])
