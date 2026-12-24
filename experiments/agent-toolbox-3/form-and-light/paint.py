"""The light you paint becomes a place for a lamp.

    python paint.py       -> out/paint.jpg, paint.json

A stroke says where a reflection is wanted. Each cell of the stroke faces some way, so it names the direction its light must come from. The stroke's directions together are the
lamp: where it stands and how wide it must be. shine() then shows what that lamp would do to the WHOLE shell, wanted or not, before anybody moves anything."""
import json

import numpy as np

import jewel as J
import light as lt
from kit import OUT, cv2, row, save, show, small
from scene import around

STROKES = dict(right_flank=[(300, 330), (306, 400), (308, 470), (306, 540)], left_shoulder=[(120, 285), (160, 275)], neck=[(170, 215), (208, 222), (246, 215)])      # col, row in cells
s = J.beetle()
k, q = s.matte(), J.shell(s)
c = J.calm(s, q)
n = lt.calm(s.F, 6.0)
Z, A, d = around()
pics, res = [], {}
for name, pts in STROKES.items():
    w = np.zeros(s.m.shape, np.float32)
    cv2.polylines(w, [np.array(pts, np.int32)], False, 1.0, 14)
    on = (w > 0) & s.m
    r = lt.mirror(n)[on]
    mean = r.mean(0) / np.linalg.norm(r.mean(0))
    off = np.degrees(np.arccos(np.clip(r @ mean, -1, 1)))
    # the lamp that lights the stroke: every named direction, a little wide
    f = d.reshape(-1, 3).astype(np.float32)[::1]
    E = np.zeros(len(f), np.float32)
    for v in r[:: max(1, len(r) // 200)]:
        E = np.maximum(E, np.exp((f @ v.astype(np.float32) - 1) / np.radians(6) ** 2))
    E = E.reshape(Z.shape)
    got = s.shine(E, lobe=4, s=6, grain=0)[..., 0]
    g = cv2.resize(got, s.m.shape[::-1], interpolation=cv2.INTER_AREA)
    sh = (cv2.resize(q[..., 0].astype(np.float32), s.m.shape[::-1], interpolation=cv2.INTER_AREA) > .5) & s.m
    hot = sh & (g > .5 * g[on].mean())
    res[name] = dict(zenith=float(np.degrees(np.arccos(mean[2]))), azimuth=float(np.degrees(np.arctan2(-mean[1], mean[0]))), half_width_degrees=float(np.percentile(off, 90)),
                     share_of_the_new_light_that_is_on_the_stroke=float((hot & on).sum() / hot.sum()), share_of_the_shell_lit=float(hot.sum() / sh.sum()))
    print(name, {a: round(b, 2) for a, b in res[name].items()})
    a = show(c * k, J.EV)
    line = cv2.resize(w, s.shape[::-1], interpolation=cv2.INTER_LINEAR)[..., None]
    b = show((c + J.sheen(s, q, E, .06)) * k, J.EV)
    pics.append(np.vstack([small(a * (1 - .75 * line) + .75 * line, 900), small(b, 900)]))
save(f'{OUT}/paint.jpg', row(pics))
json.dump(res, open('paint.json', 'w'), indent=1)
