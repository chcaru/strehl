"""A labelled plate. The names and their places come from a file that somebody wrote who looked at the animal; the program sets
them at the sides, in the order of their height, and counts what went wrong: hairlines
that cross, and names whose place lies beside the animal. Both should be 0."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, title='', wide=2400)
P = kit.picture(G.master, G.turn, px=3400)
A = kit.animal(P, G.outline)
y0, y1, x0, x1 = kit.box(A, .01)
named = kit.places(G.places, [])
if len(named) < 2:
    kit.lacks(f'it needs two named places at least, and its file of places has {len(named)}')
W, side = G.wide, int(G.wide * .215)
f = min((W - 2 * side) / (x1 - x0), 1.6 * W / (y1 - y0))
h, w = int((y1 - y0) * f), int((x1 - x0) * f)
top, left = int(W * .07) + (60 if G.title else 0), (W - w) // 2
page = np.zeros((h + top + int(W * .075), W, 3), np.uint8)
page[top:top + h, left:left + w] = kit.u8(np.clip(cv2.resize(P.light[y0:y1, x0:x1] * A[y0:y1, x0:x1, None], (w, h),
                                                              interpolation=cv2.INTER_AREA), 0, 1))
size, gap = W / 62, W / 40
rows, beside = [], 0
for name, p in named.items():
    at = (p.reshape(-1, 2).mean(0) / P.step - (x0, y0)) * f + (left, top)
    if not (left - 2 <= at[0] <= left + w + 2 and top - 2 <= at[1] <= top + h + 2):
        kit.lacks(f'its place {name!r} does not lie on this animal: was the file of places written for another picture?')
    q = p.reshape(-1, 2).mean(0) / P.step
    beside += not (A[tuple(slice(max(int(v) - 6, 0), int(v) + 7) for v in q[::-1])] > .5).any()
    rows.append((name.replace('_', ' '), at))
half = [[r for r in rows if r[1][0] < W / 2], [r for r in rows if r[1][0] >= W / 2]]
for a, b in ((0, 1), (1, 0)):                                                  # both sides carry about as many names
    while len(half[a]) > len(half[b]) + 1:
        near = min(half[a], key=lambda r: abs(r[1][0] - W / 2))
        half[a].remove(near)
        half[b].append(near)


def apart(ys, least):
    """The heights nearest to `ys`, in the same order, no two nearer than `least`."""
    blocks = []
    for y in np.array(ys, float) - np.arange(len(ys)) * least:
        blocks.append([y, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            (a, n), (b, m) = blocks[-2:]
            blocks[-2:] = [[(a * n + b * m) / (n + m), n + m]]
    return np.concatenate([[y] * n for y, n in blocks]) + np.arange(len(ys)) * least


def cross(a, b):
    turn = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return any(turn(p, q, r) * turn(p, q, s) < 0 and turn(r, s, p) * turn(r, s, q) < 0
               for p, q in zip(a, a[1:]) for r, s in zip(b, b[1:]))


leads, text = [], []
for k, some in enumerate(half):
    some.sort(key=lambda r: r[1][1])
    if not some:
        continue
    ys = np.clip(apart([r[1][1] for r in some], size * 1.9), size * 2, page.shape[0] - size * 3)
    end, knee = (side - gap, left - gap * .4) if k == 0 else (W - side + gap, left + w + gap * .4)
    order = list(range(len(some)))
    lead = lambda: [[(end, ys[n]), (knee, ys[n]), tuple(some[o][1])] for n, o in enumerate(order)]      # level at the word, then straight
    for _ in range(40):                                                        # two that cross change their words
        now = lead()
        hit = next(((p, q) for p in range(len(now)) for q in range(p) if cross(now[p], now[q])), None)
        if hit is None:
            break
        order[hit[0]], order[hit[1]] = order[hit[1]], order[hit[0]]
    leads += lead()
    text += [(end + (-.5 if k == 0 else .5) * size, y + size * .33, some[o][0], size, kit.INK, 'rs' if k == 0 else 'ls') for y, o in zip(ys, order)]
crossed = sum(cross(a, b) for i, a in enumerate(leads) for b in leads[:i])
lines = [(l, kit.DIM, 1) for l in leads] + [([(l[2][0] - 3, l[2][1]), (l[2][0] + 3, l[2][1])], kit.INK, 6) for l in leads]
if G.title:
    text.append((W / 2, W * .05, G.title, W / 40, kit.INK, 'ms'))
text.append((W / 2, page.shape[0] - W * .018, 'photograph; the lines and the names lie over it', W / 100, kit.DIM, 'ms'))
file = kit.save(G, 'plate.jpg', kit.words(kit.lines(page, lines), text))
kit.done(G, 'photograph with drawn lines; the names are those of its file of places', file, names=len(rows), lines_that_cross=int(crossed),
         names_beside_the_animal=int(beside))
