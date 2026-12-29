"""One picture with both changes, the mends of this lane laid into the merge without the grid of qf-stripes: python -B both.py ground | grid | light | lay | lay-over

ground: the kept finish over the merge without the grid, with the answers of the newer final; it must be the candidate without the grid px for px.
light:  the mends through the glint layer and the restoration, on the card, kept in out/light-NAME.npz.   
grid:   the other way round: the px of that merge laid over the newer final's kept light, so that its wide level of light and its outline stay the newer final's;
        less the discs of choose.GIVE_WAY, but with one word more behind it (grid plain).
lay:    the mends over `grid`, in one go: the new file.   lay-over: the mends over `ground`, for the comparison."""
from picture import *                                                           # noqa: F403
import tifffile
NOGRID = pathlib.Path('G:/strehl-work/finals-2026-12-27/green-scarab-CANDIDATE-no-grid')
NOGRID_TIF = NOGRID / 'green-scarab-a2-no-grid-CANDIDATE.tif'


def ground():
    """The candidate without the grid as `through` has it. It asks first; the words of the newer final answer the same places."""
    said, S = json.loads(WORDS.read_text('utf-8')), stack(str(NOGRID / 'merge/master.tiff'))
    file = G / 'both-asks.json'
    if not file.exists():
        try:
            return through('green-scarab-a2', on=S)
        except R as e:
            asks = getattr(e, 'asks', None)
            if not asks or set(asks) - set(said['let']) - set(said['take']):
                raise
            file.write_text(json.dumps(sorted(asks)))
            print('asked', len(asks), 'of', len(said['let']) + len(said['take']), 'and each has its answer from before', flush=True)
    asks = json.loads(file.read_text())
    return through('green-scarab-a2', on=S, **{k: {q: v for q, v in d.items() if q in asks} for k, d in said.items()})


def of_the_file(tif, shape):
    """A finished file in the frame of `through`: without the 44 columns at each side and without the rows beyond the photograph."""
    return tifffile.imread(tif)[:shape[0], X:X + shape[1]]


def cells_of_it(give_way=True):
    """The px of the merge without the grid that differ from the newer merge by a bit, as parts for `Through.run`: one box for each place."""
    a, b = (np.rot90(tifffile.memmap(f, mode='r'), 1) for f in (MIX / 'master.tiff', NOGRID / 'merge/master.tiff'))
    m = np.zeros(a.shape[:2], np.uint8)
    for y in range(0, len(a), 512):
        m[y:y + 512] = (np.asarray(a[y:y + 512]).view(np.uint32) != np.asarray(b[y:y + 512]).view(np.uint32)).any(-1)
    from choose import GIVE_WAY
    n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(m, np.ones((9, 9), np.uint8)))
    for x, y, w, h, _ in box[1:]:
        c = np.s_[y:y + h, x:x + w]
        some, (i, j) = m[c].astype(np.float32), np.ogrid[c]
        for p, q, r, _why in GIVE_WAY * give_way:
            some *= np.clip((np.hypot(i - q, j - p) - r) / 2 + .5, 0, 1).astype(np.float32)
        yield int(y), int(x), np.array(b[c], np.float32), some


def run(t, which, parts):
    """`lay` takes light of a window alone, and 17 of the grid's cells lie in none: so its own next step is called here."""
    codes, kept = t.run(parts)
    np.save(OUT / f'finished-{which}.npy', codes)
    print(which, 'parts', len(parts), '; px that kept the light of the finish', kept, flush=True)
    return codes


if __name__ == '__main__':
    if sys.argv[1] == 'ground':
        t = ground()
        c = t.codes
        f = of_the_file(NOGRID_TIF, c.shape)
        print(t, '| px that differ from the candidate without the grid:', int((f != c).any(-1).sum()), 'of', c.shape[0] * c.shape[1], flush=True)
        np.save(OUT / 'finished-nogrid.npy', c)
    if sys.argv[1] == 'grid':
        parts = list(cells_of_it(give_way=len(sys.argv) < 3))
        print('px laid', int(sum(p[3].sum() for p in parts)), 'in', len(parts), 'places')
        run(newer(), 'grid' if len(sys.argv) < 3 else 'grid-plain', parts)
    if sys.argv[1] == 'light':
        for name in sys.argv[2:] or WINDOWS:
            w = opened(name)
            light, m, _, _ = state(name)
            a = finished(w, light)
            np.savez(OUT / f'light-{name}.npz', light=a.light, laid=m, at=w.where(0, 0), marks=a.marks)
            print(name, 'kept', a.marks, flush=True)
    if sys.argv[1].startswith('lay'):
        parts = [] if sys.argv[1] == 'lay-over' else list(cells_of_it())
        for name in WINDOWS:
            z = np.load(OUT / f'light-{name}.npz')
            parts.append((int(z['at'][1]), int(z['at'][0]), z['light'], z['laid']))
        run(*((ground(), 'over') if sys.argv[1] == 'lay-over' else (newer(), 'both-before-disc')), parts)
