"""Review: the owner page's darkest-place windows and this review's largest-error windows, from the SDR export
(libavif decode, 8-bit, native 400 px; orientation for the captions), and the same windows of the HDR side with a
diagnostic lift (1 nit shown as white; not what an eye sees): rendition | gain-map file | today's."""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image

sys.path.insert(0, 'C:/strehl-scratch/impl/review-d6c/scripts')
from hdrside import R2020_TO_709, nits_from_png, pq_decode  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/review-d6c')
out = S / 'shots'
for kind in ('owner page window', 'largest-error window'):
    parts = []
    for tag in ('harl', 'moth', 'scarab'):
        r = json.loads((S / 'results' / f'round3-{tag}.json').read_text())[kind]
        a = imagecodecs.avif_decode((S / 'web' / tag / 'web-sdr.avif').read_bytes())
        a = np.round(a.astype(float) * 255 / 1023).astype(np.uint8)
        parts.append(a[r['y']:r['y'] + 400, r['x']:r['x'] + 400])
    c = np.full((400, 3 * 406 - 6, 3), 90, np.uint8)
    for i, p in enumerate(parts):
        c[:, i * 406:i * 406 + 400] = p
    Image.fromarray(c).save(out / f'sdr-{kind.replace(" ", "-")}-harl-moth-scarab-s400.png')


def view(n):
    lin = np.clip((n * 1.0) @ R2020_TO_709.T, 0, 1)   # 1 nit -> 1.0: a 7.7-stop diagnostic lift over 203 nits
    v = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.round(v * 255).astype(np.uint8)


for tag in ('moth', 'scarab'):
    r = json.loads((S / 'results' / f'round3-{tag}.json').read_text())['largest-error window']
    x, y = r['x'] + 100, r['y'] + 100
    rep = json.loads((S / 'web' / tag / 'report.json').read_text())
    W, H = rep['renditions']['width'], rep['renditions']['height']
    ref = np.fromfile(S / 'web' / tag / 'hdr.f32', '<f4').reshape(H, W, 3).astype(np.float64)[y:y + 200, x:x + 200]
    gm = nits_from_png(S / 'web' / tag / 'dec' / 'hfull.png')[y:y + 200, x:x + 200]
    td = pq_decode(imagecodecs.avif_decode((S / 'web' / tag / 'web-hdr.avif').read_bytes()).astype(np.float64) / 1023.0)[y:y + 200, x:x + 200]
    c = np.full((200, 3 * 206 - 6, 3), 90, np.uint8)
    for i, p in enumerate((ref, gm, td)):
        c[:, i * 206:i * 206 + 200] = view(p)
    Image.fromarray(c).save(out / f'diag-{tag}-largest-error-x{x}-y{y}-s200-rendition-gainmap-today-lift203x.png')
print('ok')
