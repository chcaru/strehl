"""Pass line 2: the sharp single shots of the kept windows.   python shots.py a|b"""
from common import *
import types
J = sys.modules['bench.judge']
STORE = G / 'tb3-window/store3'
WINDOWS = {'scarab-1': 'scarab', 'scarab-2': '300be2a2eb35247acef07706', 'scarab-3': '0d51e8906c6fe35784abf9c0', 'beetle': 'beetle', 'dragonfly': 'dragonfly'}
WHITE = .16                                         # what the finished scarab shows as white, as the call takes it for its masters


class Shots:
    """The single shots of a window by the merge's upright px, in the master's colours."""

    def __init__(self, name):
        self.w = J._window(str(STORE / WINDOWS[name]), (6336, 9504)).wide
        self.x, self.y = self.w.where(0, 0)
        self.high, self.wide = self.w.planes[0].shape[:2]
        merge = {'beetle': 'beetle merge, chosen'}.get(name, 'scarab merge, chosen')
        S = J._photograph(pathlib.Path(MERGES[merge]))
        if name == 'dragonfly':                             # no merge of it is here: the same camera, so the scarab's colours
            self.colours = Shots('scarab-1').colours
        else:
            self.colours = J._matrix([self.w], types.SimpleNamespace(base=types.SimpleNamespace(S=S), masters=(S,)))
        self.white = WHITE if name.startswith('scarab') else None

    def holds(self, x, y, r=48):
        return self.x + r <= x < self.x + self.wide - r and self.y + r <= y < self.y + self.high - r

    def cut(self, k, x, y, wide, high):
        return np.asarray(self.w.planes[k][y - self.y:y - self.y + high, x - self.x:x - self.x + wide], np.float32) @ self.colours

    def sharp(self, places):
        return [one for one, _ in J._Shots(self.w, places, cells=False).planes]


def whole(shots, ks):
    """The mean of some planes, whole, in the master's colours, with px on the call's own cells."""
    a = sum(np.asarray(shots.w.planes[k], np.float32) for k in ks) / len(ks)
    for i in range(0, len(a), 256):
        a[i:i + 256] = a[i:i + 256] @ shots.colours
    return a


if __name__ == '__main__' and sys.argv[1] == 'a':
    m = json.loads((O / 'out/survey.json').read_text())['scarab merge, chosen']['cells']
    all_ = hit = asked = 0
    for name in ('scarab-1', 'scarab-2', 'scarab-3'):
        s = Shots(name)
        here = [c for c in m if s.holds(c['x'], c['y'])]
        if not here:
            print(name, 'holds none')
            continue
        planes = s.sharp([(c['x'], c['y']) for c in here])
        n = 0
        for c, k in zip(here, planes):
            if k is None:
                continue
            x0, y0 = c['x'] - 36, c['y'] - 36                   # cells of the cut fall on the same px
            t = stripes(s.cut(int(k), x0, y0, 72, 72), white=WHITE)
            asked += 1
            n += any(abs(q['x'] - 36) <= 8 and abs(q['y'] - 36) <= 8 for q in t.cells)
        hit += n
        print(name, 'cells of the merge here', len(here), 'striped in the sharp shot', n, flush=True)
    print('2a: striped in the shot', hit, 'of', asked, f'= {hit / max(asked, 1):.1%}')
if __name__ == '__main__' and sys.argv[1] == 'b':
    tot = {1: [0, 0], 3: [0, 0]}
    for name in WINDOWS:
        s = Shots(name)
        n = len(s.w.planes)
        for many in (1, 3):
            row = []
            for q in np.linspace(.1, .9, 5):
                k = int(q * (n - 3))
                t = stripes(whole(s, range(k, k + many)), white=s.white)
                tot[many][0] += t.count
                tot[many][1] += t.looked
                row.append((t.count, t.looked, t.chance))
            print(name, 'planes together', many, 'cells, looked at, chance:', row, flush=True)
    print('2b:', {k: f'{a} of {b} = {a / b:.4%}' for k, (a, b) in tot.items()})
