"""Every small round light of the newer picture that the candidate loses, at all mended places and not only where somebody looked.   python lost-specks.py <out.png> [before]
A speck: the grid taken off, the highest 3 x 3 px within 4 px, 12 steps of 255 or more over five of eight places 5 px round it. Lost: under six tenths as high.
With `before` it asks the candidate of before, where it has to name the three that the review found."""
from specks import *


def spots(a):
    """How high each px stands over the fifth of eight places 5 px round it, in steps of 255."""
    v = cv2.blur(T.without(a).max(2), (3, 3))
    round_ = [np.roll(v, (int(round(5 * np.sin(k * np.pi / 4))), int(round(5 * np.cos(k * np.pi / 4)))), (0, 1)) for k in range(8)]
    return v - np.partition(np.stack(round_), 4, 0)[4], v        # three sides of the eight may touch a neighbour


if __name__ == '__main__':
    newer, cured, got = light(FINISHED['scarab newer'][0]), light(OLD if sys.argv[2:] == ['before'] else TIF), []
    for x, y, _ in json.loads(PLACES.read_text()):
        x, y, n = x + 44, y - 181, 32
        a, b = (np.float32(r.cut(x - n, y - n, 2 * n, 2 * n)) / 257 for r in (newer, cured))
        (p, v), (q, _) = spots(a), spots(b)
        part = np.zeros(p.shape, bool)                          # 12 px round the cell and the soft edge, what is held by hand too
        part[12:-12, 12:-12] = True
        for j, i in np.argwhere((p >= 12) & (v == cv2.dilate(v, np.ones((7, 7)))) & part):
            near = float(q[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2].max())
            if near < .6 * p[j, i] and not any(abs(x - n + i - g[0]) < 4 and abs(y - n + j - g[1]) < 4 for g in got):
                got.append((x - n + int(i), y - n + int(j), round(float(p[j, i])), round(near)))
    print(len(got), 'lost (x, y, before, now):', got)
    tiles = []
    for x, y, *_ in got:
        two = [cv2.resize(np.uint8(np.float32(r.cut(x - 16, y - 16, 33, 33)) / 257), None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST) for r in (newer, cured)]
        t = np.pad(np.hstack(two), ((18, 2), (1, 5), (0, 0)))
        cv2.putText(t, f'{x},{y}  newer | candidate', (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(t)
    if tiles:
        tiles += [tiles[0] * 0] * (-len(tiles) % 4)
        cv2.imwrite(sys.argv[1], np.vstack([np.hstack(tiles[k:k + 4]) for k in range(0, len(tiles), 4)])[..., ::-1])
