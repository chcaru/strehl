"""The scarab's five places and the beetle's two pits, by figures: grain of 2 to 8 px in the flat box itself, green, over the sharp plane's: strength / likeness (1/1 is the plane).
The scarab's boxes and the measure are the pit lane's (five5.py): the box's bright px left out, the likeness at its best within one px. The beetle's: 16 px round each centre.
WIN=<window> NP=<planes> python fiveboxes.py      on the folds that judge4.sh put into judge/r4. A place is called mended from 0.75 in both."""
import blocks as b
import numpy as np
import replay as r

BOX = {'scarab': {(3950, 3940): (142, 3942, 3928, 18, 22), (4484, 5320): (124, 4485, 5301, 15, 22), (4371, 4937): (131, 4362, 4926, 20, 18), (4290, 4640): (134, 4305, 4639, 10, 10), (4500, 4720): (126, 4471, 4720, 24, 31)},
       'beetle': {(4945, 3577): (84, 4937, 3569, 16, 16), (4587, 3807): (95, 4579, 3799, 16, 16)}}[r.W]
w = r.window()
X, Y = w.where(0, 0)
fine = lambda a: b.fine(np.ascontiguousarray(np.asarray(a, np.float32)[..., 1]))
arms = {n: fine(np.load(r.G / f'out/{f}.npy')) for n, f in (('today', 'my-rule'), ('round 3', 'v-r3'), ('round 4', 'v-r4'), ('noise by hand', 'v-hand'), ('placebo', 'v-p4'))}
for (x, y), (k, x0, y0, wide, high) in BOX.items():
    at = lambda a, i=0, j=0: a[y0 - Y + i:y0 - Y + high + i, x0 - X + j:x0 - X + wide + j]
    plane = np.asarray(w.planes[k], np.float32)
    light, sharp = plane[..., 1], fine(plane)
    keep = (at(b.Gs(np.ascontiguousarray(light), 1)) < 1.6 * np.median(at(light))) & (np.abs(at(sharp)) < .5 * max(np.median(at(light)), 20))
    said = []
    for n, a in arms.items():
        alike, strength = max((np.corrcoef(at(a, i, j)[keep], at(sharp)[keep])[0, 1], at(a, i, j)[keep].std() / at(sharp)[keep].std()) for i in (-1, 0, 1) for j in (-1, 0, 1))
        said.append('%s %.2f/%.2f' % (n, strength, alike))
    print('%s %d,%d plane %d, %.0f DN, %d %% of the box: ' % (r.W, x, y, k, np.median(at(light)), 100 * keep.mean()) + '; '.join(said))
