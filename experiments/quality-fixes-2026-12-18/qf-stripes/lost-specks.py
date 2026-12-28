"""Every small light of the newer picture that stands lower in the candidate, over every px that moved.   python lost-specks.py <out.png> [before | before-2 | as-if | kept]
In the way of a second reader, who found eight more than the first form of this named: that one took a mean of 3 x 3 px first and hid what is one or
two px wide. The grid is taken off. A light: a px highest within 2 px that stands LEAST steps of 255 over six of the eight places 3 px round it, and
six of the eight 4 px round it. Fell: its height over the middle of those places, the best within 1 px, is under KEPT of what it was.
`before`, `before-2`: asked of the older candidates, where it has to name what the reviews found. `as-if`: with SPECKS put back by a blend, before a finish.
`kept`: only the height of each place of SPECKS, in the newer, in the candidate, and whether a window holds its shots."""
from specks import *
LEAST, KEPT = 6., .8
KNOWN = {'before': [(2144, 5302), (2780, 5079), (3143, 2451), (4465, 4640), (4485, 3132), (3216, 4960), (2152, 5309), (2813, 4530)],
         'before-2': [(2961, 2030), (4117, 5091), (2993, 2865), (3953, 5331), (3942, 5321), (3984, 5133), (2168, 4494), (2821, 4526)]}
FILES = {'before': OLD, 'before-2': O / 'final/green-scarab-a2-no-grid-CANDIDATE-before-specks-2.tif'}
TURN = [(k * np.pi / 4, r) for r in (3, 4) for k in range(8)]


def height(a):
    """Of each px, steps of 255: over six of eight at 3 and at 4 px, whichever is less; and over their middle."""
    back = lambda r: np.clip(r, 0, 1) ** (1 / 1.1) * 255
    v = cv2.GaussianBlur(back(T.without((np.float32(a) / 65535) ** 1.1)).max(2), (0, 0), .5)
    at = np.stack([np.roll(v, (int(round(r * np.sin(t))), int(round(r * np.cos(t)))), (0, 1)) for t, r in TURN])
    sharp = v - np.maximum(np.sort(at[:8], 0)[5], np.sort(at[8:], 0)[5])
    return v, sharp, v - np.median(at, 0)


def fallen(newer, other):
    """(x, y, height in the newer, in the other), the largest loss first. Both: [y, x, 3] of 16 bits."""
    H, W = newer.shape[:2]
    moved = np.zeros((H, W), np.uint8)
    for y in range(0, H, 512):
        moved[y:y + 512] = np.abs(np.asarray(newer[y:y + 512], np.float32) - other[y:y + 512]).max(2) > 257
    n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(moved, np.ones((9, 9), np.uint8)))
    got = []
    for i in range(1, n):
        x, y, w, h = (int(q) for q in box[i, :4])
        s = np.s_[max(y - 16, 0):y + h + 16, max(x - 16, 0):x + w + 16]
        (v, sharp, p), (_, _, q) = height(newer[s]), height(other[s])
        here = (sharp >= LEAST) & (v == cv2.dilate(v, np.ones((5, 5)))) & (lab[s] == i) & (cv2.dilate(q, np.ones((3, 3))) < KEPT * p)
        got += [(int(b) + s[1].start, int(a) + s[0].start, round(float(p[a, b])), round(float(cv2.dilate(q, np.ones((3, 3)))[a, b]))) for a, b in np.argwhere(here)]
    print('px that moved by over 1 of 255:', int(moved.sum()), 'in', n - 1, 'patches')
    return sorted(got, key=lambda g: g[3] - g[2])


if __name__ == '__main__':
    how = (sys.argv[2:] + [''])[0]
    newer = T.ph.opened(FINISHED['scarab newer'][0])
    other = T.ph.opened(FILES.get(how, TIF))
    if how == 'kept':
        W = [SH.Shots(f'scarab-{k}') for k in (1, 2, 3)]
        for x, y, *_, why in SPECKS:
            s = np.s_[y - 24:y + 25, x - 24:x + 25]
            p, q = (height(a[s])[2][21:28, 21:28] for a in (newer, other))
            at = np.unravel_index(p.argmax(), p.shape)
            print(f'| {x},{y} | {p[at]:.0f} | {q[at]:.0f} | {"kept" if any(w.holds(x - 44, y + 181, 24) for w in W) else "none"} | {why} |')
        sys.exit()
    if how == 'as-if':
        other = np.array(other)
        for x, y, r, share, _ in SPECKS:
            s = np.s_[y - r - 8:y + r + 9, x - r - 8:x + r + 9]
            j, i = np.mgrid[s]
            m = hand.less(np.ones(i.shape, np.float32), i, j, [(x, y, r, share, '')])[..., None]
            other[s] = np.float32(newer[s]) + m * (np.float32(other[s]) - newer[s]) + .5
    got = fallen(newer, other)
    print(len(got), 'fell to under', KEPT, '(x, y, before, now):', got)
    if how in KNOWN:
        print('of the known', len(KNOWN[how]), 'not named:', [k for k in KNOWN[how] if not any(np.hypot(k[0] - g[0], k[1] - g[1]) < 4 for g in got)])
    tiles, on = [], light(MERGES['scarab one exposure'])
    W, shot = [SH.Shots(f'scarab-{k}') for k in (1, 2, 3)], {}
    for w in W:
        here = [g[:2] for g in got if g[:2] not in shot and w.holds(g[0] - 44, g[1] + 181, 24)]
        for (x, y), k in zip(here, w.sharp([(x - 44, y + 181) for x, y in here]) if here else []):
            if k is not None:
                shot[x, y] = np.sqrt(np.maximum(np.float32(w.cut(int(k), x - 60, y + 165, 33, 33)), 0))
    for x, y, p, q in got:
        four = [np.float32(a[y - 16:y + 17, x - 16:x + 17]) / 257 for a in (newer, other)]
        for a in (np.sqrt(np.maximum(np.float32(on.cut(x - 60, y + 165, 33, 33)), 0)), shot.get((x, y), np.zeros((33, 33, 3), np.float32))):
            four.append(a * four[0].mean((0, 1)) / np.maximum(a.mean((0, 1)), 1e-9))
        t = np.pad(np.hstack([np.uint8(np.clip(a, 0, 255)).repeat(6, 0).repeat(6, 1) for a in four]), ((18, 2), (1, 5), (0, 0)))
        cv2.putText(t, f'{x},{y}  {p} > {q}   newer | candidate | second merge | shot', (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(t)
    if tiles:
        tiles += [tiles[0] * 0] * (-len(tiles) % 2)
        cv2.imwrite(sys.argv[1], np.vstack([np.hstack(tiles[k:k + 2]) for k in range(0, len(tiles), 2)])[..., ::-1])
