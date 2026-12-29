"""Crops, shot | chosen | trial (and the one colour of each, grey): the 24 largest real falls by own measure, and 40 of the author's 'not settled' lights of own choosing: the 20 largest falls of height and the 20 largest gains, no two within 24 px, none of the author's 40."""
from base import *
C, T, S = (np.asarray(part(n), np.float32) / k for n, k in (('chosen', 257), ('trial', 257), ('shot', 1))); rows = json.load(open(O / 'fell.json')); real = sorted([r for r in rows if r['shot'] >= .8 * r['h']], key=lambda r: r['now'] - r['h'])
def one(x, y, c, words, h=14, z=6):
    i, j = y - Y0, x - X0; b = np.s_[max(i - h, 0):i + h + 1, max(j - h, 0):j + h + 1]; return tile([v[b] for v in (S, C, T)] + [np.repeat(v[b][..., c:c + 1], 3, 2) for v in (S, C, T)], words, z)
for k in (0, 12): sheet(f'fell-{k // 12}', [one(r['x'], r['y'], r['c'], f"{k + n + 1}: {r['x']},{r['y']} {'RGB'[r['c']]} {r['h']}>{r['now']} shot {r['shot']} level {r['lv']}>{r['lv_now']} shot {r['lv_shot']}" + ' D' * r['disc']) for n, r in enumerate(real[k:k + 12])], 2)
U = REC['fell or was added, not settled by the shots']; done = {tuple(v[:3]) for v in json.load(open(A / 'besides.json'))['read by eye']}; got = []
for sign in (1, -1):
    n = 0
    for v in sorted(U, key=lambda v: sign * (v[4] - v[3])):
        if n < 20 and tuple(v[:3]) not in done and all(max(abs(v[0] - g[0]), abs(v[1] - g[1])) > 24 for g in got): got.append(v); n += 1
print(len(U), [(v[0], v[1], v[2], round(v[3]), round(v[4]), v[5]) for v in got])
for k in range(0, 40, 10): sheet(f'uns-{k // 10}', [one(v[0], v[1], 'red green blue'.split().index(v[2]), f"{k + n + 1}: {v[0]},{v[1]} {v[2]} {v[3]:.0f}>{v[4]:.0f}") for n, v in enumerate(got[k:k + 10])], 2)
