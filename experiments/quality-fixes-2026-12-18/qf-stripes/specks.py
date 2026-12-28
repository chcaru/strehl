"""The three specks that a reader named: in which picture, merge and shot they are.   python specks.py <out.png> [more]
How high a speck stands: the highest 3 x 3 px within 3 px, less the middle of the ring 5 to 8 px round it. Finished: steps of 255. Merges and shots: % of the root of light there."""
from candidate import *
import shots as SH
THREE = ((2144, 5302), (2780, 5079), (3142, 2450))
if sys.argv[2:] == ['more']:                                    # what lost-specks.py found after them
    THREE = ((2152, 5309), (2813, 4530), (3216, 4960), (4465, 4640), (4485, 3132))
OLD = O / 'final/green-scarab-a2-no-grid-CANDIDATE-before-specks.tif'
i, j = np.mgrid[-16:17, -16:17]
d = np.hypot(i, j)


def high(a, share):
    v = cv2.blur(np.float32(a).max(2) if a.ndim == 3 else np.float32(a), (3, 3))
    ring = float(np.median(v[(d > 5) & (d < 8)]))
    top = float(v[d <= 3].max())
    return 100 * (top - ring) / max(ring, 1e-6) if share else top - ring


if __name__ == '__main__':
    done = {'newer': FINISHED['scarab newer'][0], 'chosen': FINISHED['scarab chosen'][0], **({'before': OLD} if OLD.is_file() else {}), 'candidate': TIF}
    row = {p: [] for p in THREE}
    say = {p: [] for p in THREE}
    root = lambda v: np.sqrt(np.maximum(np.float32(v), 0))
    for name, file in done.items():
        r = light(file)
        for x, y in THREE:
            a = np.float32(r.cut(x - 16, y - 16, 33, 33)) / 257
            say[x, y].append(f'{name} {high(a, 0):.0f}')
            row[x, y].append((name, a))
        del r
    for name in ('scarab merge, newer', 'scarab one exposure', 'scarab merge, chosen'):
        r = light(MERGES[name])
        for x, y in THREE:
            a = root(r.cut(x - 44 - 16, y + 181 - 16, 33, 33))
            say[x, y].append(f'{name} {high(a, 1):.0f} %')
            row[x, y].append((name.replace('scarab ', ''), a / np.quantile(a, .97) * 235))
        del r
    for w in ('scarab-1', 'scarab-2', 'scarab-3'):
        s = SH.Shots(w)
        here = [p for p in THREE if s.holds(p[0] - 44, p[1] + 181, 24)]
        for (x, y), k in zip(here, s.sharp([(x - 44, y + 181) for x, y in here]) if here else []):
            if k is None:
                continue
            each = [(high(root(s.cut(q, x - 44 - 16, y + 181 - 16, 33, 33)), 1), q) for q in range(max(int(k) - 12, 0), min(int(k) + 13, len(s.w.planes)))]
            say[x, y].append(f'{w} plane {k}: {dict((q, round(v)) for v, q in each)}')
            q = max(each)[1]
            for n, t in ((f'sharp shot', int(k)), ('shot, highest', q)):
                a = root(s.cut(t, x - 44 - 16, y + 181 - 16, 33, 33))
                row[x, y].append((n, a / np.quantile(a, .97) * 235))
    rows, shown = [], {'newer': 'newer picture', 'before': 'candidate before', 'candidate': 'candidate now', 'shot, highest': 'one sharp shot'}
    for p in THREE:
        print(p, '|', ' | '.join(say[p]))
        row[p] = [(shown[n], a) for n, a in row[p] if n in shown]
        tiles = [np.pad(cv2.resize(np.uint8(np.clip(a, 0, 255)), None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST), ((18, 2), (1, 1), (0, 0))) for _, a in row[p]]
        for t, (n, _) in zip(tiles, row[p]):
            cv2.putText(t, n, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
        rows.append(np.hstack(tiles))
    wide = max(r.shape[1] for r in rows)
    cv2.imwrite(sys.argv[1], np.vstack([np.pad(r, ((0, 0), (0, wide - r.shape[1]), (0, 0))) for r in rows])[..., ::-1])
