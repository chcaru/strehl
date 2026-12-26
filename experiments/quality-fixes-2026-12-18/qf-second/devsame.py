"""Every arm as shown with the display numbers (black, white) of its capture's `unset`: its pixels in a copy of that file. The arm's own number moves the tone of the whole picture (tone.py), which is no matter of a place.   python -B devsame.py"""
from lib import *
import shutil
from dev import develop
for c in ('harsh', 'crossed'):
    for a in have(c):
        d = tifffile.TiffFile(where(c, a) / 'master.tiff').pages[0].tags[270].value; print(c, a, d[d.index('{'):], flush=True); f = SEEN / f'{c}-{a}.tiff'
        if a in ('unset', 'cure3'): continue
        t = TMP / 'laid.tiff'; shutil.copyfile(where(c, 'unset') / 'master.tiff', t); m = tifffile.memmap(t, mode='r+'); s = tifffile.memmap(where(c, a) / 'master.tiff', mode='r')
        for y in range(0, m.shape[0], 512): m[y:y + 512] = s[y:y + 512]
        m.flush(); del m; f.replace(SEEN / f'own-tone-{c}-{a}.tiff'); develop(t, f'{c}-{a}'); t.unlink()
