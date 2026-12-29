"""Line 3 once more by hand, for `fallen` is not reviewed and spoke wrongly here: python -B dimmed.py WINDOW OUT

Each colour by itself, chosen file against mended file. A light is a px that is the highest of 7 x 7 px and stands by FLOOR steps of 255 or more over the ring round it. It is dimmed when its height
over the ring falls by over a fifth. Real is one that the sharp shot of the place still has, taken through the same finish, at .8 of its height or more. ("Any plane shows it" was tried first and held for all 549: with 131 planes it
tells nothing.) First 20 lights are wiped in one colour each, in the mended places, and the search must name them all. dimmed.png shows the real ones: the plane that has it brightest, the finished
shot, the chosen file, the mended one."""
from mends import *                                                             # noqa: F403

k = Work(*sys.argv[1:3])
w, t, (x0, y0) = k.w, k.t, k.w.where(0, 0)
said = json.load(open(k.out / 'record.json'))
a = pickle.loads((k.out / f"fold-mended-{said['key']}.pkl").read_bytes())
base = k.merged('base')['light']
done = k.finished(a['light'])
bare, new = (k.part(t.lay((w, done, mask(a['laid'], discs, x0, y0)))) for discs in ([], said['discs']))
old = k.part(t)
lot, wiped, spoilt = np.random.default_rng(3), [], new.copy()
h, h_old = ([height(v[..., c]) for c in range(3)] for v in (new, old))
for i, j in lot.permutation(np.argwhere(a['laid'] > .9)):
    c = len(wiped) % 3
    if len(wiped) < 20 and 20 < min(i, j) and max(i, j) < w.shape[0] - 20 and h[c][i, j] > 12 and h_old[c][i, j] > FLOOR and h[c][i, j] > .9 * h_old[c][i, j] and old[i, j, c] == old[i - 3:i + 4, j - 3:j + 4, c].max():
        spoilt[i - 3:i + 4, j - 3:j + 4, c] = np.minimum(spoilt[i - 3:i + 4, j - 3:j + 4, c], np.percentile(spoilt[i - 6:i + 7, j - 6:j + 7, c], 20))
        wiped.append((int(i), int(j), c))
named = {(i, j, c) for i, j, c, *_ in search(old, spoilt)}
print('wiped in one colour', len(wiped), 'named', sum(p in named for p in wiped), flush=True)
some = search(old, new)
print('lights of the chosen file that stand lower by over a fifth:', len(some), 'by colour', [sum(v[2] == c for v in some) for c in range(3)], flush=True)
dim = len(some)
own = pickle.loads((k.out / f"shot-{said['key']}.pkl").read_bytes())
h_own = [height(own[0][..., c]) for c in range(3)]
some = [v for v in some if h_own[v[2]][v[0], v[1]] >= .8 * v[3]]
print('of them the finished sharp shot still has:', len(some), flush=True)
best = [(0., None)] * len(some)
for q in range(len(w.numbers)):
    v = np.array(w.planes[q], np.float32)
    hs = [cv2.dilate(height(v[..., c]), np.ones((3, 3), np.uint8)) for c in range(3)]
    for m, (i, j, c, *_) in enumerate(some):
        if hs[c][i, j] > best[m][0]:
            best[m] = float(hs[c][i, j]), q
rows, tiles = [], []
for m in sorted(range(len(some)), key=lambda m: some[m][4] - some[m][3]):
    i, j, c, was, now = some[m]
    rows.append({'x': x0 + j, 'y': y0 + i, 'colour': 'red green blue'.split()[c], 'height before': round(was, 1), 'after': round(now, 1), 'in the finished shot': round(float(h_own[c][i, j]), 1),
                 'plane': int(w.numbers[best[m][1]])})
    if len(tiles) < 99:
        b = np.s_[i - 14:i + 15, j - 14:j + 15]
        v = np.array(w.planes[best[m][1]][b], np.float32)
        v = np.sqrt(np.clip(v / max(np.percentile(v, 99.5), 1), 0, 1)) * 255
        tile = np.hstack([np.pad(np.uint8(np.clip(u, 0, 255)).repeat(4, 0).repeat(4, 1), ((12, 2), (1, 1), (0, 0))) for u in (v, own[0][b], old[b], new[b])])
        cv2.putText(tile, f"{x0 + j},{y0 + i} {rows[-1]['colour']} {was:.0f}>{now:.0f} plane {rows[-1]['plane']} | it, sharp shot, chosen, mended", (2, 9), 0, .33, (255,) * 3, 1, cv2.LINE_AA)
        tiles.append(tile)
tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 3) if tiles else []
if tiles:
    cv2.imwrite(str(k.out / 'dimmed.png'), np.vstack([np.hstack(tiles[q:q + 3]) for q in range(0, len(tiles), 3)])[..., ::-1])
json.dump({'floor, steps of 255': FLOOR, 'wiped, named': [len(wiped), sum(p in named for p in wiped)], 'dimmed': dim, 'that the finished shot has': rows}, open(k.out / 'dimmed.json', 'w'), indent=1)


def page(name, rows, half, times, across, head):
    """Small crops beside one another: rows = [(row, column, words)], pictures as in `head`."""
    tiles = []
    for i, j, words in rows:
        b = np.s_[max(i - half, 0):i + half + 1, max(j - half, 0):j + half + 1]
        tile = np.hstack([np.pad(np.uint8(np.clip(u[b], 0, 255)).repeat(times, 0).repeat(times, 1), ((12, 2), (1, 1), (0, 0))) for u in head.values()])
        cv2.putText(tile, words, (2, 9), 0, .33, (255,) * 3, 1, cv2.LINE_AA)
        tiles.append(tile)
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % across) if tiles else []
    if tiles:
        cv2.imwrite(str(k.out / name), np.vstack([np.hstack(tiles[q:q + across]) for q in range(0, len(tiles), across)])[..., ::-1])


# every disc: the finished shot, the chosen file, the mend without its discs, the mend with them
page('discs.png', [(d['y'] - y0, d['x'] - x0, f"{d['x']},{d['y']} r {d['r']} {d['colour']} {d['before']:.0f}>{d['after the mend']:.0f} | shot, chosen, no disc, disc") for d in said['discs']], 16, 4, 3,
     {'shot': own[0], 'chosen': old, 'no disc': bare, 'disc': new})
# 40 of the lights that `fallen` leaves unsettled, by lot, to be read by eye
open_ = said['fell or was added, not settled by the shots']
some = [open_[q] for q in np.random.default_rng(28).permutation(len(open_))[:40]]
for part in (0, 20):
    page(f'unsettled-{part // 20 + 1}.png', [(v[1] - y0, v[0] - x0, f'{part + m + 1}: {v[0]},{v[1]} {v[2]} {v[3]:.0f}>{v[4]:.0f} | shot, chosen, mended') for m, v in enumerate(some[part:part + 20])], 14, 6, 2, {'shot': own[0], 'chosen': old, 'mended': new})
# what a mend adds: lights that stand higher by over a fifth and that the finished shot lacks
h_new = [height(new[..., c]) for c in range(3)]
rose = [(i, j, c, was, now, float(h_own[c][i, j])) for i, j, c, now, was in search(new, old)]
false = sorted((v for v in rose if v[5] < .8 * v[4] and v[5] > -1e9), key=lambda v: v[3] - v[4])
print('lights that rose by over a fifth:', len(rose), 'the finished shot lacks them at four fifths:', len(false), flush=True)
page('added.png', [(i, j, f"{x0 + j},{y0 + i} {'red green blue'.split()[c]} {was:.0f}>{now:.0f}, shot {h:.0f} | shot, chosen, mended") for i, j, c, was, now, h in false[:36]], 14, 4, 4, {'shot': own[0], 'chosen': old, 'mended': new})
json.dump({'rose': len(rose), 'not in the finished shot at four fifths': len(false), 'largest': [[x0 + j, y0 + i, 'red green blue'.split()[c], round(was, 1), round(now, 1), round(h, 1)] for i, j, c, was, now, h in false[:36]],
           'unsettled': len(open_), 'read by eye': some}, open(k.out / 'besides.json', 'w'), indent=1)
