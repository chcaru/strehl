"""Broad light over the WHOLE dragonfly: does the haze rule put it farther from a single shot, or nearer? Two kept masters, the rule off and on, against a scan of single shots that an older lane read from the raws.
Beside the six lines, after them, judging none (the reader's terms: reviews/lines-read.md, eighth section, C). Nothing is folded.

Run: python -B whole.py <master without> <master with> <folder of the scan> <depth map of the masters> <folder of the kept window> <its count file> <cost.py's reading of it> <fold without> <fold with>

THE TERMS, and my readings, FIXED BEFORE THE RUN. The scan has every second plane at half size and keeps for each point the winning shot alone. Blocks of 16 x 16 half px; light blurred by 4 half px; the masters halved
by the mean of 2 x 2 and brought to the camera's colours. Off: a block's light over the scan's less 1, the colour that is most off. Farther or nearer: by 10 points or more; and by 1 L* or more of luminance through the
display that dragonfly.py fixes. The scan's light is `refc6`, which picks by contrast as the rule does; a block is asked where `ref6`, which picks by energy, agrees with it in green within 5 in 100 and the middle plane
of `idx` and of `cidx` are 3 apart or less. Asked too: 10 steps of light or more, so that the empty ground does not count (mine). Split by the masters' own depth map: its plane scanned, or not; if the shares of
"farther" part by more than a quarter of the greater, only the scanned ones count.
IT STOPS unless: the scan and the master without the rule lie within .1 half px, and a planted .1 is seen (.07 or more); one master twice gives none farther and none nearer; light times 1.2 puts over half farther; the disc
at 2451,2035 is found as farther: one of the 3 x 3 blocks round it (mine). The other two discs are told. And inside the kept window, against the full count with all planes (blocks whose four cells are asked and in place,
their mean light against the mean of their sharp shots): of the blocks that it calls farther the scan calls 7 in 10 farther, and of those that the scan calls farther it confirms 7 in 10; nearer the same. The full count is that of two folds of the window by one program (folds.py), not of the masters (ninth section, C). Under 30 such
blocks it is told, and the scan's share is then called unproved."""
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import dragonfly
import measure as m

BLOCK, PIN, FAR, LEAST, AGREE, APART = 16, 15872., .1, 10., .05, 3
DISCS = (2451, 2035), (6772, 1247), (7819, 1412)


def halved(master, back, turn):
    """A whole master at half size, in the camera's colours, upright: read by strips."""
    from bench import photograph as ph
    a = ph.opened(pathlib.Path(master))
    out = np.empty((a.shape[0] // 2, a.shape[1] // 2, 3), np.float32)
    for y in range(0, a.shape[0], 512):
        out[y // 2:(y + 512) // 2] = cv2.resize(np.float32(np.asarray(a[y:y + 512])) @ back, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    return np.ascontiguousarray(np.rot90(out, turn))


def bright(light, to):
    """L* of luminance in the display of dragonfly.py."""
    y = np.clip((light @ to) @ np.float32([.2126, .7152, .0722]) * 2 ** dragonfly.STOPS, 0, 1)
    return np.where(y > (6 / 29) ** 3, 116 * np.cbrt(np.maximum(y, 1e-9)) - 16, 903.3 * y)


def main(without, with_rule, scan, depth, folder, count, read, fold_without, fold_with):
    import tifffile
    import cost
    from bench import Window
    w, scan = Window(folder).wide, pathlib.Path(scan)
    to = dragonfly.crops(w, (without, with_rule))[1]
    back, turn = np.linalg.inv(to).astype(np.float32), w.turn
    up = lambda v: np.ascontiguousarray(np.rot90(v, turn))
    half = [halved(f, back, turn) for f in (without, with_rule)]
    shot = up(np.load(scan / 'refc6.npy').transpose(1, 2, 0)) * np.float32(PIN)
    ok = (shot[..., 1] > 50) & (shot[..., 1] < 3000)
    by = np.median(half[0][ok][::50] / np.maximum(shot[ok][::50], 1), 0)
    print('the master without the rule over the scan, red green blue, at the median:', by.round(3).tolist(), '; that is taken out')
    shot *= np.float32(by)
    other = up(np.load(scan / 'ref6.npy')) * np.float32(PIN * by[1])
    (x0, y0), (h, wide) = w.where(0, 0), w.shape
    oy, ox = y0 // 2 % BLOCK, x0 // 2 % BLOCK                                   # so that blocks fall on the window's cells
    blocks = lambda v: m.cells(v[oy:, ox:], BLOCK)
    middle = lambda v: (lambda q, a, b: np.median(q[:a * BLOCK, :b * BLOCK].reshape(a, BLOCK, b, BLOCK).transpose(0, 2, 1, 3).reshape(a, b, -1), 2))(v[oy:, ox:], (v.shape[0] - oy) // BLOCK, (v.shape[1] - ox) // BLOCK)

    print('\nFIRST')
    bent = lambda v: (lambda q: m.blur(q, .7) - m.blur(q, 1.4))(np.log2(np.maximum(v[..., 1], 0) + 8))
    a = bent(half[0])
    pushed = cv2.warpAffine(shot, np.float32([[1, 0, .1], [0, 1, 0]]), shot.shape[1::-1], flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    lit = blocks(half[0][..., 1])
    use = cv2.resize(np.float32(lit), (shot.shape[1] // 256, shot.shape[0] // 256), interpolation=cv2.INTER_AREA).ravel() > 50
    got = [np.median(dragonfly.moved(a, bent(v))[use], 0) for v in (shot, pushed)]
    seen, stop = got[1][0] - got[0][0], []
    print(f'   the scan against the master, x and y: {got[0].round(3).tolist()} half px over {use.sum()} squares; a planted .1 reads {seen:.3f}')
    stop += ['the placement'] if np.abs(got[0]).max() > .1 or seen < .07 else []
    del pushed, a

    soft = [blocks(m.blur(v, 4.)) for v in half]
    its = blocks(m.blur(shot, 4.))
    two = blocks(m.blur(other, 4.))
    plane = [middle(up(np.load(scan / n))) for n in ('idx.npy', 'cidx.npy')]
    level = cv2.resize(tifffile.imread(depth, key=0).astype(np.float32), None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    own = middle(up(level))
    enough, agree = its[..., 1] >= LEAST, np.abs(two / np.maximum(its[..., 1], 1e-3) - 1) <= AGREE
    close = np.abs(plane[0] - plane[1]) <= APART
    asked = enough & agree & close
    off = lambda v: np.abs(v / np.maximum(its, 1e-3) - 1).max(2)
    e = [off(v) for v in soft]
    farther = e[1] - e[0]
    print(f'   TOLD, STOPPING NOTHING: broad light of master and scan apart, any colour, at 50, 90, 99 of 100 blocks asked: without the rule {(100 * np.percentile(e[0][asked], (50, 90, 99))).round(1).tolist()} in 100, with it {(100 * np.percentile(e[1][asked], (50, 90, 99))).round(1).tolist()}; part of it is what the merge without the rule gets wrong')
    twice, more = off(soft[1]) - off(soft[1]), off(soft[0] * 1.2) - e[0]
    print(f'   one master twice: farther {(twice[asked] >= FAR).sum()}, nearer {(twice[asked] <= -FAR).sum()}; light times 1.2: farther {(more[asked] >= FAR).mean():.1%}')
    stop += ['light times 1.2'] if (more[asked] >= FAR).mean() <= .5 else []
    for n, (x, y) in enumerate(DISCS):
        i, j = ((half[0].shape[0] * 2 - 1 - x, y) if turn == 1 else (y, x))     # lying to upright
        i, j = (i // 2 - oy) // BLOCK, (j // 2 - ox) // BLOCK
        near = np.s_[i - 1:i + 2, j - 1:j + 2]
        found = int((asked & (farther >= FAR))[near].sum())
        print(f'   disc {x},{y}: green without {soft[0][i, j, 1]:.0f}, with {soft[1][i, j, 1]:.0f}, scan {its[i, j, 1]:.0f}, by energy {two[i, j]:.0f} steps; planes {plane[0][i, j]:.0f} and {plane[1][i, j]:.0f}; asked {bool(asked[i, j])}, blocks asked round it {int(asked[near].sum())} of 9, farther {found}, and {int((farther >= FAR)[near].sum())} if all were asked')
        if n == 0 and not found:
            stop.append('the disc at 2451,2035')

    d, cut = cost.given(count, read, cost.CUT), cost.folds(w, (fold_without, fold_with))
    good = m.cells(np.float32(d['place'] & d['asked'] & d['inner']), 2) > .99
    full_shot = m.cells(d['broad'], 2)
    full = [np.abs(m.cells(m.cells(m.blur(v, 8.)), 2) / np.maximum(full_shot, 1e-3) - 1).max(2) for v in cut]
    a = np.s_[(y0 // 2 - oy) // BLOCK:, (x0 // 2 - ox) // BLOCK:]
    part = np.s_[:good.shape[0], :good.shape[1]]
    both = good & asked[a][part]
    f, s = full[1] - full[0], farther[a][part]
    print(f'   inside the window: {both.sum()} blocks asked by both counts, of {good.sum()} in the full one')
    proved = True
    for name, p, q in (('farther', (f >= FAR) & both, (s >= FAR) & both), ('nearer', (f <= -FAR) & both, (s <= -FAR) & both)):
        n, k, c = int(p.sum()), int(q.sum()), int((p & q).sum())
        print(f'      {name}: the full count {n}, the scan {k}, both {c}: found {c / max(n, 1):.0%}, confirmed {c / max(k, 1):.0%}' + ('; UNDER 30: unproved' if min(n, k) < 30 else ''))
        if min(n, k) < 30:
            proved = False
        elif c < .7 * n or c < .7 * k:
            stop.append(f'{name}, 7 in 10 inside the window')
    print('   ' + ('STOP: ' + '; '.join(stop) if stop else 'all hold' + ('' if proved else ', but the share is UNPROVED')))

    print('\nLEFT OUT, of the blocks with 10 steps or more')
    for name, p in (('asked', asked), ('the two judges part', enough & ~agree), ('agree, but of planes far apart', enough & agree & ~close)):
        n = max(int(p.sum()), 1)
        print(f'   {name}: {p.sum()} of {enough.sum()}; green of the merge over the scan, median: without {np.median((soft[0] / its)[..., 1][p]):.3f}, with {np.median((soft[1] / its)[..., 1][p]):.3f}; farther {(farther[p] >= FAR).sum() / n:.2%}, nearer {(farther[p] <= -FAR).sum() / n:.2%}')
    if stop:
        print('\nNo share is told: it stopped.')
        return
    scanned = np.isin(np.rint(own), np.load(scan / 'planes.npy'))
    share = {name: (farther[asked & p] >= FAR).mean() for name, p in (('scanned', scanned), ('not', ~scanned))}
    top = max(share.values())
    only = top > 0 and (top - min(share.values())) / top > .25
    print(f'\nTHE SHARES. Farther where the plane was scanned {share["scanned"]:.2%}, where it was not {share["not"]:.2%}: ' + ('they part, only the scanned ones count' if only else 'all count'))
    base = asked & scanned if only else asked
    l = [bright(v, to) for v in (*soft, its)]
    d0, d1 = np.abs(l[0] - l[2]), np.abs(l[1] - l[2])
    for name, far, near in (('by 10 points', farther >= FAR, farther <= -FAR), ('by 1 L*', d1 - d0 >= 1, d0 - d1 >= 1)):
        print(f'   {name}: {base.sum()} blocks; farther {(base & far).sum()} ({(base & far).sum() / base.sum():.2%}), nearer {(base & near).sum()} ({(base & near).sum() / base.sum():.2%})')
        for word, p in (('farther', base & far), ('nearer', base & near)):
            n, _, stat, mid = cv2.connectedComponentsWithStats(np.uint8(p), connectivity=8)
            size = stat[1:, 4]
            if n > 1:
                big = [(2 * int(mid[q + 1][0] * BLOCK + ox + 8), 2 * int(mid[q + 1][1] * BLOCK + oy + 8), int(size[q])) for q in np.argsort(-size)[:5]]
                print(f'      {word}: {n - 1} places, of one block {(size == 1).sum()}, five and more {(size > 4).sum()}; the largest, upright x, y and blocks: {big}')
    print(f'   1 L* or more off: without the rule {(base & (d0 >= 1)).sum() / base.sum():.1%}, with it {(base & (d1 >= 1)).sum() / base.sum():.1%}')


if __name__ == '__main__':
    main(*sys.argv[1:])
