"""Native crops of a master developed in numpy with a given ground membership (../../../qf-plates scratch dev.py, the port that lane checked
against the product's own export). Same develop in every column; only the membership differs.

    crop(s, m, x, y, w, h, ev)      m: share of ground per pixel (0 to 1) for that rectangle, or None for no key
"""
import json
import sys

import numpy as np
import tifffile

import common as K

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-plates/scripts')
_c = sys.modules.pop('common')
import dev as D  # noqa: E402  (it imports its own common)

sys.modules['common'] = _c


def recipe(s, ev=0.0):
    r = json.loads((K.S / 'rec' / (K.files(s)[2] + '.json')).read_text())
    if ev:      # the view the owner was shown: three stops up, highlights and whites held
        r['global'].update(exposure=r['global']['exposure'] + ev, highlights=-100.0, whites=-100.0)
    return r


def baseline(s):
    with tifffile.TiffFile(K.files(s)[0]) as t:
        x = t.pages[0].tags['ImageDescription'].value
    return json.loads(x[x.index('{'):])


def crop(s, m, x, y, w, h, ev=0.0, code=True):
    r = recipe(s, ev)
    b = baseline(s)
    v = np.array(K.master(s)[y:y + h, x:x + w])
    if m is not None:
        v = v * (1 - m[..., None])
    u, t = np.meshgrid((np.arange(x, x + w) + .5) / K.W, (np.arange(y, y + h) + .5) / K.H)
    o = np.clip(D.develop(v, u, t, r, b), 0, 1)
    if not code:
        return o
    o = np.where(o <= .0031308, o * 12.92, 1.055 * o ** (1 / 2.4) - .055)
    return (o * 255 + .5).astype(np.uint8)


def sheet(rows, path, zoom=1):
    """rows of lists of (label, rgb uint8)"""
    import cv2
    out = []
    for r in rows:
        line = []
        for lab, im in r:
            im = np.ascontiguousarray(im[..., ::-1])
            if zoom != 1:
                im = cv2.resize(im, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
            bar = np.full((18, im.shape[1], 3), 60, np.uint8)
            cv2.putText(bar, lab, (3, 13), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
            line += [np.vstack([bar, im]), np.full((im.shape[0] + 18, 4, 3), 60, np.uint8)]
        out.append(np.hstack(line[:-1]))
    cv2.imwrite(str(path), np.vstack(out))
