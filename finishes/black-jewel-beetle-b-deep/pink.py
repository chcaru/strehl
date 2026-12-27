"""Grains in one pit that a newer merge gives in pink, where the shots have them pale. Their form is right, so nothing is drawn: each keeps its
light and its fine detail, and only the smooth colour under it is exchanged for that of the pale grains beside it. Where there is no pink,
nothing changes."""
import cv2, numpy as np
from place import D
from hand import PINK
from grade import g, ss
DN = 14848.
M = np.load(D + 'fills-3.npy', mmap_mode='r'); np.save(D + 'pink-off.npy', M); m = np.load(D + 'pink-off.npy', mmap_mode='r+')
x, y, rx, ry = PINK; R = 60; s = np.s_[y - R:y + R, x - R:x + R]
v = np.asarray(m[s]) * np.float32(DN); q = np.maximum(v, 0); low = np.stack([g(q[..., i], 1.8) for i in range(3)], -1) + .5
inside = np.zeros(v.shape[:2], np.uint8); cv2.ellipse(inside, (R, R), (rx, ry), 0, 0, 360, 1, -1); inside = g(inside.astype(np.float32), 2)
red, blue, light = low[..., 0] / low[..., 1], low[..., 2] / low[..., 1], low.mean(-1)
pink = inside * ss(red, .85, 1.05) * ss(blue, .7, .9) * ss(light, 40, 80)                                # red nearly as strong as green, and blue too: no shell, no gold
pale = (inside < .02) * (np.abs(red - .85) < .2) * (np.abs(blue - .95) < .35) * (light > 150) * (light < 1500)       # the grains beside it, by their own colour
there = ((inside > .5) & (red > 1.2) & (blue > .9) & (light > 60)).sum()                                    # the fault itself, not a warm edge
a = np.zeros(m.shape[:2], np.uint8); said = 'no pink there'
if there >= 60 and pale.sum() >= 60:
    t = low[pale > 0] / light[pale > 0][:, None]; t = np.median(t, 0); t /= t.mean()
    gain = t * light[..., None] / low; w = pink[..., None]; out = v * (1 - w + gain * w)
    m[s] = np.where(w > .003, out / np.float32(DN), m[s]); a[s] = pink > .003
    said = '%d px of pink grains toned to the colour of the pale ones beside them' % (pink > .5).sum()
m.flush(); np.save(D + 'pinks.npy', a); print(said)
