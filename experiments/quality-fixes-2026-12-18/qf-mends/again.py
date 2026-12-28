"""The small round on the file with both changes: the newer final's light laid back in choose.AGAIN, full up to the radius and nothing of it 4 px farther, into the finished picture, so that no px beyond
moves: python -B again.py [both-3] look OUT.png | lay | files | owner

Without a name it is the first small round, eight discs on `both`, as both-2. With both-3 it is the last disc on top, choose.TOOTH on `both-2`.

look: each disc at 8 times: the newer final, the file as it was, with the disc, and below them the fine step alone, 6 times.   lay: kept as out/finished-NAME.npy.
files: the folder of that name, as both_pack.py writes both.   owner: its sheet."""
from both_check import *                                                        # noqa: F403
from choose import AGAIN, AGAIN_SHOWN, TOOTH, TOOTH_SHOWN
FADE = 4
TO = sys.argv.pop(1) if sys.argv[1:2] == ['both-3'] else 'both-2'
WAS, DISCS, SHOWN = {'both-2': ('both', AGAIN, AGAIN_SHOWN), 'both-3': ('both-2', TOOTH, TOOTH_SHOWN)}[TO]


def with_discs(old, was):
    new = np.array(was)
    for x, y, r, _why in DISCS:
        c = np.s_[y + Y - r - FADE:y + Y + r + FADE + 1, x - r - FADE:x + r + FADE + 1]
        i, j = np.ogrid[c]
        w = np.clip((r + FADE - np.hypot(i - y - Y, j - x)) / FADE, 0, 1)[..., None]
        w = w * w * (3 - 2 * w)
        new[c] = np.where(w > 0, np.rint(old[c] * w + new[c] * (1 - w)), new[c]).astype(np.uint16)
    return new


def made():
    import both_pack as P
    was, own = P.sha(G / WAS / f'{P.NAME}.tif'), P.file
    P.TO, P.file = G / TO, lambda q: own(TO if q == 'both' else q)
    P.made()
    f = P.TO / f'{P.NAME}.tif.made.json'
    record = json.loads(f.read_text('utf-8'))
    record['made of']['the first file with both changes'] = P.sha(G / 'both' / f'{P.NAME}.tif')
    if TO == 'both-3':
        record['made of']['the same with eight discs'] = was
    record['the small round, laid into the finished picture'] = {'what': 'the newer final\'s light, full up to the radius and nothing of it 4 px farther', 'discs, x, y, px, what': AGAIN + (TOOTH if TO == 'both-3' else [])}
    f.write_text(json.dumps(record, indent=1), 'utf-8')
    a, b = P.tifffile.imread(P.TO / f'{P.NAME}.tif'), P.tifffile.imread(G / WAS / f'{P.NAME}.tif')
    far = np.ones(a.shape[:2], bool)
    for x, y, r, _why in DISCS:
        i, j = np.ogrid[:a.shape[0], :a.shape[1]]
        far &= (i - y - Y) ** 2 + (j - x - X) ** 2 >= (r + FADE) ** 2
    d = (a != b).any(-1)
    i, j = np.nonzero(d)
    print('px of the two files that differ', len(i), '; beyond radius + 4', int((d & far).sum()), '; by at most', round(float(np.abs(a[i, j].astype(int) - b[i, j]).max()) / STEP, 2), 'of 255; the hash of the first', was)


if __name__ == '__main__':
    if sys.argv[1] in ('files', 'owner'):
        made() if sys.argv[1] == 'files' else __import__('both_show').owner(TO, SHOWN)
        sys.exit()
    old, was = file('newer'), file(WAS)
    new = with_discs(old, was)
    if sys.argv[1] == 'look':
        h, big, tiles = 20, 7, []
        for x, y, r, why in DISCS:
            c = np.s_[y + Y - h:y + Y + h + 1, x - h:x + h + 1]
            for fine in (False, True):
                row = []
                for a in (old, was, new):
                    v = np.asarray(a[c], np.float32) / 257
                    if fine:
                        q = (v / 255) ** 1.1
                        v = np.clip(128 + 6 * 255 * (q - S_.without(q)), 0, 255)
                    else:
                        v = v * min(2.5, 225 / float(np.percentile(np.asarray(old[c], np.float32), 98) / 257))
                    row.append(np.pad(np.uint8(np.clip(v, 0, 255)).repeat(big, 0).repeat(big, 1), ((15, 2), (1, 3), (0, 0))))
                t = np.hstack(row)
                cv2.putText(t, f'{x},{y} r {r}: newer final | the file | with the disc   {why}', (3, 11), 0, .42, (255,) * 3, 1, cv2.LINE_AA)
                tiles.append(t)
        cv2.imwrite(sys.argv[2], np.vstack([np.hstack(tiles[k:k + 2]) for k in range(0, len(tiles), 2)])[..., ::-1])
    else:
        np.save(OUT / f'finished-{TO}.npy', new)
        near, moved = np.zeros(new.shape[:2], bool), 0
        for x, y, r, why in DISCS:
            i, j = np.ogrid[:new.shape[0], :new.shape[1]]
            near |= (i - y - Y) ** 2 + (j - x) ** 2 < (r + FADE) ** 2
        d = np.zeros(near.shape, bool)
        for y in range(0, len(d), 512):
            d[y:y + 512] = (np.asarray(new[y:y + 512]) != was[y:y + 512]).any(-1)
        print('px that differ from the file', int(d.sum()), '; of them beyond radius + 4 px of a disc', int((d & ~near).sum()))
        for x, y, r, why in DISCS:
            top = lambda v: heights(v, x, y + Y).round().astype(int).tolist()
            c = np.s_[y + Y - r - FADE:y + Y + r + FADE + 1, x - r - FADE:x + r + FADE + 1]
            print(f'{x},{y} | {r} | {top(old)} | {top(was)} | {top(new)} | px {int(d[c].sum())} | {why}')
