"""What others look at: python -B show.py deck | owner

deck:  the pairs for a blind reader, by the bench's own judge: the newer final and the candidate beside the shots, at places by lot in the mended parts and
       the skin round them, with twins and planted faults. The key is then moved to another folder.
owner: three of the mends at 3 times: the sharp shot, the newer final, the candidate."""
from check import *                                                             # noqa: F403
import shutil
from choose import HAIRS, SHOWN
PAIRS, KEY = G / 'blind-pairs', G / 'blind-key-do-not-open-before-reading'
FACE, SIDE, TIMES, GAP = cv2.FONT_HERSHEY_DUPLEX, 150, 3, 12
WIDE = 3 * SIDE * TIMES + 2 * GAP


def pictures():
    t, parts = newer(), []
    for name in WINDOWS:
        w = opened(name)
        light, m, _, _ = state(name)
        parts.append((w, finished(w, light), m))
    return t, laid(t, 'candidate', parts, keep=False)


def deck():
    t, c = pictures()
    m, _, _ = every_part(t.codes.shape[:2])
    W, H = t.S.size
    animal = np.zeros((H, W), np.float32)
    animal[t.corner[1]:t.corner[1] + m.shape[0], t.corner[0]:t.corner[0] + m.shape[1]] = cv2.dilate(m.astype(np.uint8), np.ones((61, 61), np.uint8))
    roots = [('the root of a hair at the flank', (int(x), int(y))) for x, y, *_ in HAIRS['two']]
    d = bench.judge(PAIRS, {'the newer final': t, 'the candidate': c}, shots=[opened(n) for n in WINDOWS], animal=animal, picked=roots,
                    many={'by lot': 14, 'largest': 8, 'flat dark': 4, 'the ground': 0, 'outside': 0})
    print(d)
    for f in sorted(PAIRS.rglob('*')):
        print(f, f.stat().st_size)


def text(page, words, x, y, size, colour):
    cv2.putText(page, words, (x, y), FACE, size, colour, 1, cv2.LINE_AA)


def sheet():
    old, new, (names, foot) = file('newer'), file('candidate'), SHOWN
    parts = []
    for name in WINDOWS:                                                        # the whole square of the shot, not only the mended part
        w, some = opened(name), [s for s in names if s[0] == name]
        if some:
            v, m = base(name), np.zeros(w.shape, np.float32)
            for _, x, y, k, _ in some:
                j, i = x - w.where(0, 0)[0], y - w.where(0, 0)[1]
                c = np.s_[i - SIDE // 2 - 8:i + SIDE // 2 + 8, j - SIDE // 2 - 8:j + SIDE // 2 + 8]
                v[c], m[c] = w.planes[w.numbers.index(k)][c], 1
            parts.append((w, finished(w, v), m))
    shot = laid(newer(), 'owner-whole', parts, keep=False).codes
    rows = []
    for _, x, y, _, title in names:
        row = np.full((SIDE * TIMES + 84, WIDE, 3), 18, np.uint8)
        text(row, title, 4, 30, .8, (235, 235, 235))
        for n, (words, a) in enumerate((('The sharp single shot', shot), ('The newer final', old), ('The candidate, mended', new))):
            at = n * (SIDE * TIMES + GAP)
            text(row, words, at + 4, 66, .72, (120, 200, 255))
            c = np.s_[y + Y - SIDE // 2:y + Y + SIDE // 2, x - SIDE // 2:x + SIDE // 2]
            row[78:78 + SIDE * TIMES, at:at + SIDE * TIMES] = (np.asarray(a[c]) // 257).astype(np.uint8)[..., ::-1].repeat(TIMES, 0).repeat(TIMES, 1)
        rows.append(row)
    head = np.full((50, WIDE, 3), 18, np.uint8)
    text(head, 'Green scarab: the skin beside three glints, mended from the sharp shots. 3 times enlarged.', 4, 34, .8, (235, 235, 235))
    low = np.full((14 + 26 * len(foot), WIDE, 3), 18, np.uint8)
    for n, words in enumerate(foot):
        text(low, words, 4, 24 + 26 * n, .58, (200, 200, 200))
    page = np.vstack([head, *rows, low])
    out = G / 'candidate' / 'for-the-owner.png'
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(cv2.imencode('.png', page)[1])
    print(out, page.shape)


if __name__ == '__main__':
    {'deck': deck, 'owner': sheet}[sys.argv[1]]()
