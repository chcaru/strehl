"""Which plane is sharpest where, by the call `sharpest`, over a whole kept window; and what it says of the five things.

    python -B sharp.py one | two | three      into the lane's scratch: sharp-NAME.npz, one number for each 2 x 2 px. Some minutes for a window."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib                                                                  # noqa: E402
import numpy as np                                                              # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench                                                                    # noqa: E402

STORE = pathlib.Path('G:/strehl-work/tb3-window/store3')
WINDOWS = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}
TO = pathlib.Path('G:/strehl-work/qf-n7/sharp')
THINGS = {'blocks': ('one', 4053, 4073, 4792, 4806), 'ribs': ('one', 4101, 4115, 4582, 4597), 'streak': ('two', 2005, 2046, 2214, 2226), 'spot': ('one', 4472, 4479, 4387, 4394),
          'thread': ('one', 4571, 4590, 4635, 4655)}                            # the page's boxes, px of the finished file, both ends in
X, Y = 44, -181                                                                 # the finished file's address less the merge's

if __name__ == '__main__':
    TO.mkdir(exist_ok=True)
    name = sys.argv[1]
    if (TO / f'sharp-{name}.npz').exists():
        sys.exit('it is there already')
    w = bench.window(STORE / WINDOWS[name]).wide
    s = bench.sharpest(w)
    print(s, flush=True)
    np.savez(TO / f'sharp-{name}.npz', times=s.times['all'], fine=s.fine['all'], plane=s.plane['all'], told=s.told, corner=s.corner)
    for what, (where, x0, x1, y0, y1) in THINGS.items():
        if where != name:
            continue
        size = x1 - x0 + 1, y1 - y0 + 1
        for word, i, j in (('box', 0, 0), ('left', 0, -1), ('right', 0, 1), ('above', -1, 0), ('below', 1, 0)):
            print(what, word, s.thing(np.ones(size[::-1]), at=(x0 - X + j * size[0], y0 - Y + i * size[1])), flush=True)
