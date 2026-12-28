"""Pass line 4e and 4f at the kept windows: the new mix with the whole one-exposure master, against the same with the window's own fold, both through
the owner's finish by its own arithmetic. And: do the new cells lie nearer to the sharp shot?   python two-ways.py"""
from candidate import *
import shots as SH
import os
import tempfile
WORK = pathlib.Path(tempfile.mkdtemp(dir=O / 'tmp'))
os.environ['REMAKE_WORK'] = str(WORK)
FIN = pathlib.Path(bench.__file__).resolve().parents[2] / 'finishes/green-scarab-a2'
sys.path.insert(0, str(FIN))
import light as LI, finals as FI                                # noqa: E401,E402
LINE = cv2.imread(str(FIN / 'chosen/outline.png'), 0)
SIDE = 1600


def finished(v, x0, y0, x, y, s):
    """s x s px at x, y of the upright merge in codes of 255; v: SIDE x SIDE px of light whose corner is x0, y0."""
    d = pathlib.Path(tempfile.mkdtemp(dir=WORK))
    np.save(d / 'up.npy', v)
    np.save(d / 'alpha.npy', LINE[y0:y0 + v.shape[0], x0:x0 + v.shape[1]])
    LI.D = str(d).replace('\\', '/') + '/'
    return np.float32(LI.Master().window(y - y0, y - y0 + s, x - x0, x - x0 + s, FI.A)) * 255


if __name__ == '__main__':
    cells = json.loads(PLACES.read_text())
    newer, on = light(MERGES['scarab merge, newer']), light(MERGES['scarab one exposure'])
    m = area(cells)
    tiff = T._Read(TIF) if TIF.is_file() else None
    all_, fail, near, off, inside, tif, left = [], [], [], [], set(), [], np.zeros(m.shape, bool)
    for name in ('scarab-1', 'scarab-2', 'scarab-3'):
        s = SH.Shots(name)
        own = np.load(GL / f'out/both2-{name}.npy', mmap_mode='r')
        w, h = own.shape[1], own.shape[0]
        at = s.w.where(0, 0)
        print(name, 'own fold', own.shape, 'window', (s.high, s.wide), at)
        # where the fold lies: found by its light against the master's, not taken on trust
        x0, y0 = min(((x, y) for x in {at[0], at[0] + 256, 256 * ((at[0] + 256) // 256)} for y in {at[1], at[1] + 256}), key=lambda q: float(np.median(np.abs(
            np.asarray(own[256:512, 256:512], np.float32) - on.cut(q[0] + 256, q[1] + 256, 256, 256)))) if q[0] + 512 < 6336 and q[1] + 512 < 9504 else 9.)
        here = [(x, y) for x, y, _ in cells if x0 + 24 <= x < x0 + w - 24 and y0 + 24 <= y < y0 + h - 24]
        ks = s.sharp(here) if here else []
        for (x, y), k in zip(here, ks):
            if (x, y) in inside:
                continue
            inside.add((x, y))
            a, b = int(np.clip((x - SIDE // 2) // 8 * 8, 0, 6336 - SIDE)), int(np.clip((y - SIDE // 2) // 8 * 8, 0, 9504 - SIDE))
            base = np.array(newer.cut(a, b, SIDE, SIDE), np.float32)
            q = np.s_[y - 24 - b:y + 24 - b, x - 24 - a:x + 24 - a]
            part = m[y - 24:y + 24, x - 24:x + 24]
            over = {'whole': on.cut(x - 24, y - 24, 48, 48), 'own': np.asarray(own[y - 24 - y0:y + 24 - y0, x - 24 - x0:x + 24 - x0], np.float32)}
            out = {'newer': finished(base, a, b, x - 24, y - 24, 48)}
            for n, v in (*over.items(), ('brighter', over['whole'] * 1.08)):
                u = base.copy()
                u[q] += (v - u[q]) * part[..., None]
                out[n] = finished(u, a, b, x - 24, y - 24, 48)
            hit = part > .02
            all_.append(np.abs(out['whole'] - out['own']).max(2)[hit])
            fail.append(np.abs(out['brighter'] - out['own']).max(2)[hit])
            if tiff:
                tif.append(np.abs(out['whole'] - np.float32(tiff.cut(x + 44 - 24, y - 181 - 24, 48, 48)) / 257).max(2)[hit])
            if k is None:
                off.append((x, y))
                continue
            shot = s.cut(int(k), x - 24, y - 24, 48, 48)
            root = lambda v: np.sqrt(np.maximum(v, 0))
            u = {n: base[q] + (v - base[q]) * part[..., None] for n, v in over.items()}
            p = np.s_[12:36, 12:36]
            to = lambda v: float(np.sqrt(np.mean((root(v)[p] - root(shot)[p]) ** 2)))        # the shot's noise is in both, so no blur is needed
            near.append((x, y, round(to(u['whole']) / to(base[q]), 3)))
    a, f = np.concatenate(all_), np.concatenate(fail)
    say = lambda v: f'99 %: {np.quantile(v, .99):.2f}, 99.9 %: {np.quantile(v, .999):.2f}, most {v.max():.1f} of 255'
    print(f'4e: {len(inside)} of {len(cells)} cells are inside the windows, {len(cells) - len(inside)} cannot be asked; {len(a)} px: {say(a)}')
    print('    must fail, the master 8 % brighter:', say(f))
    if tif:
        print('    this arithmetic against the finished file:', say(np.concatenate(tif)))
    print(f'4f: with a sharp shot {len(near)}, without {len(off)}; no farther from it than before:', sum(q[2] <= 1 for q in near), '| farther:', [q for q in near if q[2] > 1],
          '| new over old distance, middle', np.median([q[2] for q in near]))
