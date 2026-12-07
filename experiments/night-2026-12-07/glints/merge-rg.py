# python merge-rg.py <scratch E>
"""Swap the red-and-green re-measurement (glint-remeasure.py) into the track file the E14 scripts read.

E/glints.npz (glint-track.py, all sites normalised to green, needs a blue gain) is renamed
glints-allsites.npz; E/glints.npz is rewritten with C and ok from glints-rg.npz, and the colour gain
of tracks without a usable blue gain set to (red/green from the re-measurement, 1, NaN): blue
weight zero, as the re-measurement. Everything else (positions, seeds, frames, offsets) is the
tracker's own.
"""
import pathlib, sys
import numpy as np
E = pathlib.Path(sys.argv[1])
src = E / 'glints-allsites.npz'
if not src.exists():
    (E / 'glints.npz').rename(src)
g = dict(np.load(src))
rg = np.load(E / 'glints-rg.npz')
g['C'] = rg['C']
g['ok'] = rg['ok']
gain = g['gain'].copy()
noblue = ~np.isfinite(gain).all(1)
red = rg['red']
gain[noblue] = np.stack([red[noblue], np.ones(noblue.sum()), np.full(noblue.sum(), np.nan)], 1)
g['gain'] = gain
np.savez_compressed(E / 'glints.npz', **g)
print('tracks', len(gain), 'all-site gain', int((~noblue).sum()), 'red/green only', int(noblue.sum()),
      'ok any (rg)', int(rg['ok'].any(1).sum()))
