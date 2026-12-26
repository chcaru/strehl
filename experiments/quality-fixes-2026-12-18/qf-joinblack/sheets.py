"""The crops for the owner's eye: one framing, one display (his Develop file), native px above, doubled below.
    python -B sheets.py            crops/<x>-<y>.png; the plane that is sharpest there is joined by join.py beforehand into out/c<x>off and out/c<x>long
Columns: the sharp plane's four long shots without the short exposure; that plane as it is joined today; as the mend joins it; today's fold; the mend's fold; the finished picture of today (it has a glint layer and a sharpening that no fold has)."""
import pathlib

import cv2
import numpy as np

src = pathlib.Path(__file__).with_name('finish.py').read_text('utf-8').rsplit('\n\nfold(sys.argv[2])', 1)[0]
exec(src)                                                                         # finish.py's names, without its command line
PLANE = {(4500, 4720): 126, (4140, 4500): 140, (3860, 5318): 146, (4628, 5200): 117}
HALF, BOX = 48, 160


def main():
    from bench import look, stack
    S = stack('green-scarab')
    for (x, y), plane in PLANE.items():
        kept = {}
        for arm in ('off', 'long'):
            d = G / 'out' / ('c%d%s' % (x, arm))
            sites = json.loads((d / 'shots.json').read_text())['joined']['sites']
            for what in ('joined', 'base'):
                v = np.fromfile(d / ('%s-%d.f32' % (what, plane)), '<f4').reshape(12, -1, BOX // 2)
                out = np.zeros((2 * v.shape[1], 2 * v.shape[2], 3), np.float32)
                for p, (dx, dy, c) in zip(v, sites):
                    out[dy::2, dx::2, c] = p
                kept[arm, what] = np.rot90(out)
        corner = (x - BOX // 2, y - BOX // 2)
        window = [put(kept['off', 'base'], corner), put(kept['off', 'joined'], corner), put(kept['long', 'joined'], corner), put(light('scarab')), put(light('scarab-long'))]
        for k, f in enumerate(window):
            f.__name__ = 'arm%d' % k
        a = look([*window, S], at=(x, y), size=2 * HALF).arrays[0]
        a = [(np.asarray(v) / 257).round().astype(np.uint8) for v in a]
        rows = []
        for k in (1, 2):
            gap = np.full((2 * HALF * k, 4 * k, 3), 90, np.uint8)
            rows.append(np.hstack([q for v in a for q in (v.repeat(k, 0).repeat(k, 1), gap)][:-1]))
        top = np.full((2 * HALF, rows[1].shape[1], 3), 90, np.uint8)
        top[:, :rows[0].shape[1]] = rows[0]
        words = np.full((18, rows[1].shape[1], 3), 90, np.uint8)
        for k, w in enumerate(('four long shots', 'plane %d today' % plane, 'plane, mend', 'fold today', 'fold, mend', 'picture today')):
            cv2.putText(words, w, (k * (4 * HALF + 8) + 4, 13), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imwrite(str(HERE.parent / 'crops' / ('%d-%d.png' % (x, y))), np.vstack([top, words, rows[1]])[..., ::-1])
        print((x, y), 'plane', plane, 'corner', (x - HALF, y - HALF), 2 * HALF, 'px')


main()
