"""Area-averaged copies of the masters, so that a look can be tried on a whole animal in seconds. One thread, 256 rows at a time.

    python prep.py [SUBJECT ...]

Writes G:/strehl-work/tb3-tone-and-colour/prep/<s>-<n>.npy (n = 2, 4, 8 master pixels to one) and <s>.json (name, path, size and
display baseline). The masters are only read.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

I = pathlib.Path('C:/strehl-scratch/impl')
L = pathlib.Path('C:/Users/chris/Pictures/Strehl')
P = pathlib.Path('G:/strehl-work/tb3-tone-and-colour/prep')
SUBJ = {   # name in the note, master, recipe of the usual develop
    'stern': ('jewel beetle 2 (Sternocera), pass A', I / 'qf-sternocera/stage-c/out/A/master.tiff', I / 'qf-sternocera/stage-c/recipes/A.json'),
    'sternrel': ('the same, haze rule on', I / 'qf-sternocera/stage-c/out/Arel/master.tiff', I / 'qf-sternocera/stage-c/recipes/A.json'),
    'jav': ('jewel beetle 1 (Cyphogastra), pass 1', I / 'qf-javanicafinish/runs/p1/master.tiff', I / 'qf-javanicafinish/work/recipe-final.json'),
    'gs': ('green scarab', I / 'restack/green-scarab/master.tiff', L / 'strehl-1796501579584-8236-0/result.strehl-edits.json'),
    'ggs': ('green-gold scarab', I / 'restack/green-gold-scarab/master.tiff', None),
    'gw': ('weevil', I / 'restack/glitter-weevil/master.tiff', None),
    'dfly': ('dragonfly wings', I / 'restack/dragonfly/master.tiff', None),
}


def baseline(p):
    with tifffile.TiffFile(p) as t:
        x = t.pages[0].tags['ImageDescription'].value
    return json.loads(x[x.index('{'):])


def main():
    for s in sys.argv[1:] or SUBJ:
        name, p, rec = SUBJ[s]
        m = tifffile.memmap(p, mode='r')
        h, w = m.shape[:2]
        out = {n: np.empty((h // n, w // n, 3), np.float32) for n in (2, 4, 8)}
        for y in range(0, h, 256):
            a = np.asarray(m[y:y + 256])
            for n in (2, 4, 8):
                k = a.reshape(a.shape[0] // n, n, w // n, n, 3).mean((1, 3))
                out[n][y // n:y // n + k.shape[0]] = k
        for n in out:
            np.save(P / f'{s}-{n}.npy', out[n])
        (P / f'{s}.json').write_text(json.dumps(dict(name=name, master=str(p), size=[w, h], baseline=baseline(p)), indent=1))
        y = out[8] @ np.array([.2126, .7152, .0722], np.float32)
        print(s, w, h, baseline(p), 'luma pct 1 10 50 90 99 99.9', np.percentile(y, [1, 10, 50, 90, 99, 99.9]).round(6), flush=True)


if __name__ == '__main__':
    main()
