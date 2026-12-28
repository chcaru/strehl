"""The candidate, the shots and the controls, each the newer final with other light laid in before its look:
python -B picture.py candidate | shots | far | soft | soft-shots | shots-whole | soft-shots-whole

candidate: the mends of out/mends-NAME-chosen.npz, taken through the glint layer and the restoration, inside their own mask only.
shots:     at each mend its sharp shot in the place of the mend. far: a merge of three planes, twelve planes from that shot.
soft, soft-shots: the places that were mended on purpose though the bench calls them soft, and their sharp shots.
...-whole: the same shots, through the layer over the glints and the restoration too, which the candidate went through.
Kept: out/finished-WHICH.npy, the 16 bits of the whole picture, and for the candidate the three files as the finish writes them."""
from setup import *                                                             # noqa: F403
import shutil
T, R = sys.modules['bench.through'], sys.modules['bench.shelf'].Refused
FAR = 12


def newer():
    """The newer final as `through` has it, with the answers that were given when it was finished."""
    said, S = json.loads(WORDS.read_text('utf-8')), stack(str(MIX / 'master.tiff'))
    try:
        return through('green-scarab-a2', on=S, **said)
    except R:                                                                   # it takes no word before it has asked; then it must ask after these very places
        pass
    try:
        return through('green-scarab-a2', on=S)
    except R as e:
        asks = getattr(e, 'asks', None)
        if not asks or set(asks) != set(said['let']) | set(said['take']):
            raise
    return through('green-scarab-a2', on=S, **said)


def laid(t, which, parts, keep=True):
    """The picture with these parts in it; the files of the finish are kept too, which `through` throws away."""
    was, to = T._picture, G / f'made-{which}'

    def copied(file, frame, size):
        if keep and which == 'candidate':
            shutil.copytree(file.parent, to, dirs_exist_ok=True)
        return was(file, frame, size)
    T._picture = copied
    try:
        v = t.lay(*parts, bare=which not in ('candidate', 'soft', 'far') and not which.endswith('whole'))
    finally:
        T._picture = was
    np.save(OUT / f'finished-{which}.npy', v.codes)
    print(which, v, 'marks', v.marks, flush=True)
    return v


def state(name, which='chosen'):
    """The merge with its mends, the mask, the number of the mend of each px and the rows; what choose.py holds back is out of the mask."""
    z = np.load(OUT / f'mends-{name}-{which}.npz')
    light, laid, who, rows = z['light'], z['laid'], z['who'], json.loads((OUT / f'mends-{name}-{which}.json').read_text())['rows']
    if which == 'chosen':
        from choose import CARRY, CUT, HOLD
        x0, y0 = opened(name).where(0, 0)
        for (x, y), mend in CUT.get(name, {}).items():                          # the part goes on to the end of what it mends, with its own planes
            n = next(r for r in rows if (r['x'], r['y']) == mend)
            other = np.isin(who, [r['n'] for r in rows if r['planes'] != n['planes']]) * laid
            few = np.load(OUT / 'carry.npz')[f'{x},{y}']
            h = len(few) // 2
            c = np.s_[y - y0 - h:y - y0 + h, x - x0 - h:x - x0 + h]
            more = cv2.fillPoly(np.zeros((2 * h, 2 * h), np.float32), [np.int32(CARRY[x, y]) + h], 1.)
            more = cv2.GaussianBlur(more, (0, 0), 1.5) * (1 - other[c])
            more[more < .02] = 0
            light[c] += more[..., None] * (few - light[c])
            laid[c] = np.maximum(laid[c], more)
            who[c][(more > 0) & (who[c] < 0)] = n['n']
        i, j = np.indices(laid.shape, sparse=True)
        for x, y, r in HOLD[name]:
            laid *= np.clip((np.hypot(i + y0 - y, j + x0 - x) - r) / 2 + .5, 0, 1).astype(np.float32)
        who[laid <= 0] = -1
    return light, laid, who, rows


if __name__ == '__main__':
    which, parts, t = sys.argv[1], [], newer()
    for name in WINDOWS:
        w = opened(name)
        arm = 'soft' if which.startswith('soft') else 'chosen'
        if not (OUT / f'mends-{name}-{arm}.npz').exists():
            continue
        light, m, who, rows = state(name, arm)
        if which in ('candidate', 'soft'):
            parts.append((w, finished(w, light), m))
        elif 'shots' in which:
            v = base(name)
            for k in sorted({r['shot'] for r in rows}):
                p, on = w.planes[w.numbers.index(k)], np.isin(who, [r['n'] for r in rows if r['shot'] == k])
                v[on] = p[on]
            parts.append((w, finished(w, v) if which.endswith('whole') else v, (m > 0).astype(np.float32)))
        elif which == 'far':
            v = base(name)
            for r in rows:
                k = w.numbers.index(r['shot'])
                k = k + FAR if k + FAR + 1 < len(w.numbers) else k - FAR
                a = merged(w, ONE, inside=(r['x'], r['y'], r['r']), planes=w.numbers[k - 1:k + 2], into=base(name))
                v[who == r['n']] = a.light[who == r['n']]
            parts.append((w, finished(w, v), m))
        print(name, 'ready', flush=True)
    if which == 'candidate':
        import tifffile
        own = tifffile.imread(FINAL)
        x, y = t.corner
        c = t.codes
        on = np.s_[y + Y if y + Y > 0 else 0:, X + x:X + x + c.shape[1]]
        there = own[on]
        print('the newer final\'s file', own.shape, 'picture', c.shape, 'corner', t.corner, '; px that differ from its file:', int((np.asarray(there[:c.shape[0]]) != c[:there.shape[0]]).any(-1).sum()), flush=True)
        np.save(OUT / 'finished-newer.npy', c)
    laid(t, which, parts)
