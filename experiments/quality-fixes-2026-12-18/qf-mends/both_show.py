"""What others look at of the file with both changes: python -B both_show.py deck | shots | owner

deck:  pairs for a blind reader by the bench's own judge, the newer final against the new file beside the shots, also where the grid was; the key goes to another folder.
shots: for the owner's four places the whole square of the sharp shot, through the layer over the glints, the restoration and the finish (the card).
owner: the sheet, four places at 3 times: the sharp shot, the newer final, the new file."""
from both_check import *                                                        # noqa: F403
from choose import BOTH_SHOWN
from show import GAP, SIDE, TIMES, WIDE, text
import shutil
PAIRS, KEY = G / 'both-blind-pairs', G / 'both-blind-key-do-not-open-before-reading'
MEET = [(4420, 4849), (3662, 2594)]


def as_through(t, which):
    """A finished picture of 16 bits as `through` would give it, for `judge` takes no array beside one."""
    T_ = type(t)
    np.save(t._folder / f'laid-{which}.npy', file(which))
    return T_(t.finish, t.S, t._folder, f'laid-{which}.npy', ['the merge without the grid and the mends'], 0, ['for this photograph only', 'not timed', 'not cleared'])


def grid_places():
    """The middle of each place of the grid change that lies in a window, by how much the two pictures part there."""
    old, new = file('newer'), file('both')
    grid, _, _, _ = touched()
    n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(grid.astype(np.uint8), np.ones((9, 9), np.uint8)))
    ws, out = [opened(k) for k in WINDOWS], []
    for x, y, w, h, _ in box[1:]:
        u, v = int(x + w // 2), int(y + h // 2 - Y)
        if any(held_by(q, u, v, 70) for q in ws) and all(np.hypot(u - a, v - b) > 90 for a, b in MEET):
            d = np.abs(np.asarray(old[y:y + h, x:x + w], np.float32) - new[y:y + h, x:x + w]).mean() / STEP
            out.append((round(float(d), 1), (u, v)))
    return sorted(out, reverse=True)


def deck():
    t = newer()
    c = as_through(t, 'both')
    some = grid_places()
    print('places of the grid in the windows', len(some), some)
    _, m, _, _ = touched()
    W, H = t.S.size
    animal = np.zeros((H, W), np.uint8)
    animal[t.corner[1]:t.corner[1] + m.shape[0], t.corner[0]:t.corner[0] + m.shape[1]] = cv2.dilate(m.astype(np.uint8), np.ones((61, 61), np.uint8))
    d = bench.judge(PAIRS, {'the newer final': t, 'the new file': c}, shots=[opened(n) for n in WINDOWS], animal=animal,
                    picked=[('where the grid was', p) for _, p in some[:9]] + [('where both changes meet', p) for p in MEET], many={'by lot': 10, 'largest': 6, 'flat dark': 2, 'the ground': 0, 'outside': 0})
    print(d)
    KEY.mkdir()
    for f in PAIRS.rglob('key*'):
        shutil.move(str(f), str(KEY / f.name))
    for f in sorted(PAIRS.rglob('*')):
        print(f, f.stat().st_size)


def shots():
    parts = []
    for name in WINDOWS:                                                        # the whole square of the shot, not only the changed part
        w, some = opened(name), [s for s in BOTH_SHOWN[0] if s[0] == name]
        if some:
            v, m = base(name), np.zeros(w.shape, np.float32)
            for _, x, y, k, _ in some:
                j, i = x - w.where(0, 0)[0], y - w.where(0, 0)[1]
                c = np.s_[i - SIDE // 2 - 8:i + SIDE // 2 + 8, j - SIDE // 2 - 8:j + SIDE // 2 + 8]
                v[c], m[c] = w.planes[w.numbers.index(k)][c], 1
            parts.append((w, finished(w, v), m))
    laid(newer(), 'both-owner-whole', parts, keep=False)


def owner(which='both', shown=BOTH_SHOWN):
    old, new, shot, (names, foot) = file('newer'), file(which), file('both-owner-whole'), shown
    rows = []
    for _, x, y, _, title in names:
        row = np.full((SIDE * TIMES + 84, WIDE, 3), 18, np.uint8)
        text(row, title, 4, 30, .8, (235, 235, 235))
        for n, (words, a) in enumerate((('The sharp single shot', shot), ('The newer final', old), ('No grid and mended', new))):
            at = n * (SIDE * TIMES + GAP)
            text(row, words, at + 4, 66, .72, (120, 200, 255))
            c = np.s_[y + Y - SIDE // 2:y + Y + SIDE // 2, x - SIDE // 2:x + SIDE // 2]
            row[78:78 + SIDE * TIMES, at:at + SIDE * TIMES] = (np.asarray(a[c]) // 257).astype(np.uint8)[..., ::-1].repeat(TIMES, 0).repeat(TIMES, 1)
        rows.append(row)
    head = np.full((50, WIDE, 3), 18, np.uint8)
    text(head, 'Green scarab, no grid and mended: four of its places. 3 times enlarged.', 4, 34, .8, (235, 235, 235))
    low = np.full((14 + 26 * len(foot), WIDE, 3), 18, np.uint8)
    for n, words in enumerate(foot):
        text(low, words, 4, 24 + 26 * n, .58, (200, 200, 200))
    out = G / which / 'for-the-owner.png'
    out.write_bytes(cv2.imencode('.png', np.vstack([head, *rows, low]))[1])
    print(out)


if __name__ == '__main__':
    {'deck': deck, 'shots': shots, 'owner': owner}[sys.argv[1]]()
