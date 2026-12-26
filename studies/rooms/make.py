"""Many pictures found inside one. With `--places` somebody chose the frames: a middle [x, y], or two corners. Without, a rule does:
each frame full of light and dark and of more than one colour, and none like another."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, frames=11, side=0)
P = kit.picture(G.master, G.turn, px=1500)
V, s = kit.encode(P.light), P.step
G.side = G.side or min(1000, .16 * max(P.size))
found = []
if G.places:
    for name, p in kit.places(G.places, []).items():
        p = p.reshape(-1, 2)
        a, b = (p[0] - G.side / 2, p[0] + G.side / 2) if len(p) == 1 else (p.min(0), p.max(0))
        found.append((name.replace('_', ' '), (*a, *(b - a))))
else:
    A = kit.animal(P, G.outline)
    L = V.mean(-1)
    lab = cv2.cvtColor(V.astype(np.float32), cv2.COLOR_RGB2LAB)
    taken, seen = np.zeros(L.shape, np.float32), []
    shapes = [(1.5, .8), (1, 1), (.8, 1.25), (1.3, 1), (1, 1.4), (.75, .75), (1.7, .72)]
    while len(found) < G.frames:
        w, h = (int(G.side * q / s) for q in shapes[len(found) % len(shapes)])
        mean = lambda a: cv2.blur(np.asarray(a, np.float32), (w, h))
        spread = lambda a: np.sqrt(np.maximum(mean(a * a) - mean(a) ** 2, 0))
        score = spread(L) * 1.4 + .004 * (spread(lab[..., 1]) + spread(lab[..., 2])) + .12 * np.minimum(mean(L), .5)
        score *= mean(A > .5) ** 1.5
        score[mean(taken) > .02] = -1
        for m, c in seen:                                                      # no frame like one that hangs already
            score *= 1 - .6 * np.exp(-(np.abs(mean(lab[..., 1]) - c[1]) + np.abs(mean(lab[..., 2]) - c[2]) + .5 * np.abs(100 * mean(L) - m)) / 9)
        score[:h // 2 + 1] = score[-h // 2 - 1:] = -1
        score[:, :w // 2 + 1] = score[:, -w // 2 - 1:] = -1
        i, j = np.unravel_index(score.argmax(), score.shape)
        if score[i, j] <= 0:
            break
        y, x = i - h // 2, j - w // 2
        taken[y:y + h, x:x + w] = 1
        part = lab[y:y + h, x:x + w].reshape(-1, 3).mean(0)
        seen.append((100 * L[y:y + h, x:x + w].mean(), part))
        found.append((str(len(found) + 1), (x * s, y * s, w * s, h * s)))
if len(found) < 3:
    kit.lacks(f'it needs three frames at least, and its file of places names {len(found)}' if G.places else
              'fewer than three places of this picture stand by themselves: a smaller side= finds more')
W, gap, rows, row = 2400, 56, [], []
for f in found:                                                                # hung in rows of one height, each row as wide as the wall
    row.append(f)
    if sum(q[1][2] / q[1][3] for q in row) > 4.1:
        rows.append(row)
        row = []
rows += [row] * bool(row)
wall, y = [], 70
for row in rows:
    wide = sum(q[1][2] / q[1][3] for q in row)
    h = int(min((W - 2 * 70 - gap * (len(row) - 1)) / wide, 760))
    x = int((W - wide * h - gap * (len(row) - 1)) / 2)
    for name, at in row:
        w = int(at[2] / at[3] * h)
        im = kit.picture(G.master, G.turn, at=at).light
        wall.append((x, y, kit.u8(np.clip(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), 0, 1)), name, at))
        x += w + gap
    y += h + 84
page = np.full((y + 40, W, 3), 14, np.uint8)
text = []
for x, y0, im, name, at in wall:
    h, w = im.shape[:2]
    page[y0:y0 + h, x:x + w] = im
    page = kit.lines(page, [([(x - 9, y0 - 9), (x + w + 8, y0 - 9), (x + w + 8, y0 + h + 8), (x - 9, y0 + h + 8), (x - 9, y0 - 9)], kit.HAIR, 1)])
    text += [(x, y0 + h + 40, name, 24, kit.INK, 'ls'), (x + w, y0 + h + 40, f'{at[0] + at[2] / 2:.0f}, {at[1] + at[3] / 2:.0f}', 18, kit.HAIR, 'rs')]
text.append((70, page.shape[0] - 24, f'{len(wall)} pictures inside one photograph. nothing is changed: each is a frame laid on it, at the place that stands under it', 24, kit.DIM, 'ls'))
file = kit.save(G, 'rooms.jpg', kit.words(page, text))
kit.done(G, 'captured light, cropped; ' + ('chosen by a person or an agent' if G.places else 'chosen by a rule, and by nobody\'s eye'), file, pictures=len(wall))
