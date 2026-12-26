"""Line O, the photographs' pixels and what in the files differs."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
import pathlib, re, numpy as np, tifffile
O = pathlib.Path('G:/strehl-work/qf-glintlines/off')
for b in sorted(O.glob('*-base')):
    p = tifffile.imread(b/'photo.tiff'); x = (b/'photo.tiff').read_bytes()
    for m in sorted(O.glob(b.name.replace('-base', '-mine-*'))):
        q = tifffile.imread(m/'photo.tiff'); y = (m/'photo.tiff').read_bytes(); d = [i for i, (u, v) in enumerate(zip(x, y)) if u != v] if m.name[-7:] != 'vouched' else []
        print(m.name, p.shape, 'pixels that differ:', int((p != q).any(-1).sum()), '| bytes that differ:', len(d), len(x)-len(y), (x[d[0]-60:d[0]+50], y[d[0]-60:d[0]+50]) if d and m.name.startswith('today-card') else '')
