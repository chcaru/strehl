"""Does the distance to the shot, which lines 3a and 3b judge by, say what a blind reader said? The black beetle's second deck: 81 lights, old light kept (the disc) or not (the mend), the shot, all in
steps of 255 of finished pictures. python -B blind-said.py REF OUT KEYS   REF: a folder with the picture lane's second-deck.py as second_deck.py and its answers.json; OUT, KEYS: that lane's folders, read only.
The answers are sealed and counted already; nothing is read anew."""
import sys
from base import COL, cv2, np
import base64, json, pathlib, zlib                                             # noqa: E401,E402
ref, out, keys = map(pathlib.Path, sys.argv[1:4])
sys.path.insert(0, str(ref))
import second_deck as d                                                        # noqa: E402
key = json.loads(zlib.decompress(base64.b85decode((keys / 'key.sealed').read_bytes())))
said = {int(n): v.split(':')[0].strip().lower() for n, v in json.loads((ref / 'answers.json').read_text('utf-8')).items()}
eye = {}
for n, c in enumerate(key['cards'], 1):
    if c['kind'] == 'asked':
        eye[c['of']] = 'alike' if said[n] == 'alike' else c['left'] if said[n] == 'left' else d.OTHER[c['left']]
r = np.hypot(*np.mgrid[-d.HALF:d.HALF + 1, -d.HALF:d.HALF + 1])
rows = []
for q, p in enumerate(d.lights(out)):
    shot, disc, mend = p['pictures']
    c = COL.index(p['colour'])
    far = lambda u, m, k: float(np.sqrt(((u - shot)[m][:, k] ** 2).mean()))
    lev = lambda u: float(cv2.blur(np.ascontiguousarray(u[..., c]), (3, 3))[d.HALF - 1:d.HALF + 2, d.HALF - 1:d.HALF + 2].max())
    s, o, n = map(lev, (shot, disc, mend))
    a, b = [far(u, r <= 5, slice(c, c + 1)) for u in (disc, mend)]
    a2, b2 = [far(u, r <= 1.5, slice(c, c + 1)) for u in (disc, mend)]
    a3, b3 = [far(u, r <= 5, slice(0, 3)) for u in (disc, mend)]
    rows.append((eye[q], b - a, b2 - a2, b3 - a3, abs(n - s) - abs(o - s), n / max(o, 1e-3), n / max(s, 1e-3), o / max(s, 1e-3)))
print('the reader:', {k: sum(v == k for v in eye.values()) for k in ('mend', 'alike', 'disc')})
for k, name in ((1, 'distance within 5 px, its colour'), (2, 'distance within 1.5 px, its colour'), (3, 'distance within 5 px, all colours'), (4, 'the level: whose is nearer')):
    for least in (0, 2, 4):
        side = lambda v: 'mend' if v < -least else 'disc' if v > least else 'alike'
        t = {(e, m): sum(row[0] == e and side(row[k]) == m for row in rows) for e in ('mend', 'alike', 'disc') for m in ('mend', 'alike', 'disc')}
        print(f'{name:36s} over {least} steps: reader mend: {t["mend", "mend"]} mend, {t["mend", "alike"]} neither, {t["mend", "disc"]} disc; reader alike: {t["alike", "mend"]}, {t["alike", "alike"]}, {t["alike", "disc"]}; reader disc: {t["disc", "mend"]}, {t["disc", "alike"]}, {t["disc", "disc"]}')
for e in ('mend', 'alike', 'disc'):
    v = np.array([row[5:] for row in rows if row[0] == e])
    print(f'reader {e}: level of the mend over the old, 10, 50, 90 of 100: {np.round(np.percentile(v[:, 0], (10, 50, 90)), 2).tolist()}; over the shot {np.round(np.percentile(v[:, 1], (10, 50, 90)), 2).tolist()}; the old over the shot {np.round(np.percentile(v[:, 2], (10, 50, 90)), 2).tolist()}')
