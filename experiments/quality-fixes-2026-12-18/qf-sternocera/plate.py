"""The upright plate of pass A: the photograph with its own ground key applied, turned by one quarter turn to the left (the head is on the
right), nothing resampled. The frame is 6336 x 9504 as it comes, which is 2:3. From ../../qf-plates scratch scripts bake.py and canvas.py.

    python plate.py MASTER RECIPE KEYED-LOG OUT-MASTER OUT-RECIPE EXPOSURE WHITES

KEYED-LOG: a develop log of the same master and recipe that prints the seeded key.
"""
import json
import pathlib
import re
import sys

import numpy as np
import tifffile

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-plates/scripts')
import dev  # noqa: E402  (the plates' port of the product's develop and key)

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def tohex(a):
    return 'f32hex:' + np.ascontiguousarray(a, np.float32).astype('>f4').tobytes().hex()


def main(master, recipe, log, out, outrec, exposure, whites):
    text = pathlib.Path(log).read_text(encoding='utf-8', errors='replace')
    bd = {k: float(re.search(k + r'\D{1,4}([0-9.eE+-]+)', text).group(1)) for k in ('threshold', 'pedestal')}
    bd['softness'] = 1.0     # GROUND_SOFT_STOPS in ground-key.rs; the log does not print it
    print('key', bd)
    m = tifffile.memmap(master)
    with tifffile.TiffFile(master) as t:
        desc = t.pages[0].tags['ImageDescription'].value
    h, w = m.shape[:2]
    c = np.empty((w, h, 3), np.float32)
    black = 0
    member = np.zeros((h // 8, w // 8), np.float32)
    for y in range(0, h, 512):
        a, z = max(0, y - 24), min(h, y + 512 + 24)
        s = np.array(m[a:z])
        k = dev.ground_membership(s @ LUMA, bd)
        n = min(512, h - y)
        k, s = k[y - a:y - a + n], s[y - a:y - a + n]
        black += int((k >= 1).sum())
        q = k[: n // 8 * 8, : w // 8 * 8].reshape(n // 8, 8, w // 8, 8).mean((1, 3))
        member[y // 8:y // 8 + n // 8] = q
        c[:, y:y + n] = np.where(k[..., None] <= 0, s, s * (1 - k[..., None])).swapaxes(0, 1)[::-1]     # one quarter turn left
    np.save(out + '.member.npy', member)
    print('share the key takes to black, ground and body %.4f' % (black / h / w), 'canvas', c.shape)
    pathlib.Path(out).unlink(missing_ok=True)
    tifffile.imwrite(out, c, photometric='rgb', description=desc, metadata=None, rowsperstrip=16, software='Strehl scene-linear master v1')
    r = json.loads(pathlib.Path(recipe).read_text())
    for f in r['spatial']:
        sh = (f['height'], f['width'], f['levels'])
        a, g = np.rot90(dev.hexf(f['tone_ev']).reshape(sh)), np.rot90(dev.hexf(f['color_gain']).reshape(sh))
        f['height'], f['width'], f['tone_ev'], f['color_gain'] = a.shape[0], a.shape[1], tohex(a), tohex(g)
    r.pop('backdrop', None)
    r['ground_key_seeded'] = True
    r['global']['exposure'] = float(exposure)
    r['global']['whites'] = float(whites)
    pathlib.Path(outrec).write_text(json.dumps(r))


if __name__ == '__main__':
    main(*sys.argv[1:])
