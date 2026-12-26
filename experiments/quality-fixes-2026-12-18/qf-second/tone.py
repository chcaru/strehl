"""Whose is the global change of `untied` as shown: its pixels in the FILE of `unset` (its tags), through the same Develop, against its own file.   python -B tone.py"""
from lib import *
import shutil
from dev import develop
t = TMP / 'laid.tiff'
for a in ('unset', 'untied'):
    v = {n: np.asarray(seen(n)[4::8, 4::8], 'f4').mean(-1) / 257 for n in (f'harsh-{a}',)}; print(a, 'as shown, 50, 90, 99 % of the animal:', np.percentile(v[f'harsh-{a}'][animal('harsh')[4::8, 4::8]], (50, 90, 99)).round(2))
shutil.copyfile(where('harsh', 'unset') / 'master.tiff', t); m = tifffile.memmap(t, mode='r+'); s = tifffile.memmap(where('harsh', 'untied') / 'master.tiff', mode='r')
for y in range(0, m.shape[0], 512): m[y:y + 512] = s[y:y + 512]
m.flush(); del m; develop(t, 'harsh-untied-in-unset-file'); t.unlink()
print('its pixels in the file of unset:', np.percentile((np.asarray(seen('harsh-untied-in-unset-file')[4::8, 4::8], 'f4').mean(-1) / 257)[animal('harsh')[4::8, 4::8]], (50, 90, 99)).round(2))
