"""(a) The headline figures of the scarab's lane, by the bench's own call:   python -B strength.py <store of kept windows> <folder of whole renders>
Each row: finest, fine, middle and judge's size at the middle cell, with the rims that the lane's first table had in it; in brackets without them."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
from bench import Window, drawing                                                       # noqa: E402

LANE = {'scarab-1': (.87, .92, .94, .93), 'scarab-2': (.84, .91, .95, .93), 'scarab-3': (.85, .92, .96, .93),
        'beetle': (1.21, 1.11, 1.05, 1.09), 'dragonfly': (1.05, 1.05, 1.04, 1.04)}
FOLDER = {'scarab-1': 'scarab', 'scarab-2': '300be2a2eb35247acef07706', 'scarab-3': '0d51e8906c6fe35784abf9c0'}
kept, whole = map(Path, sys.argv[1:3])
for name, lane in LANE.items():
    w = Window(kept / FOLDER.get(name, name), store=kept, turn=1).wide                   # nothing is written: no merge is asked
    d = drawing(w, {'master': whole / f'{name.split("-")[0]}-unset' / 'master.tiff'}, sizes=True)
    mine = [v and v[0] for v in d.with_rims['master'].values()]
    print(name, ' '.join('withheld' if m is None else f'{m:.3f} ({k:.3f}; {m - t:+.3f})' for m, k, t in zip(mine, d.middle['master'].values(), lane)), flush=True)
    if name == 'scarab-3':
        print(d)
