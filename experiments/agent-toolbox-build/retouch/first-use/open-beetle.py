"""The black jewel beetle's final made again from its kept files, first unchanged and then without the third fill, a fibre. No fold, no render, no engine. For this photograph only.

    python -B open-beetle.py SCRATCH
    python -B open-beetle.py SCRATCH look 2     W, for the tries, as open-scarab.py makes it. Not before the lines have the reader's word

`through` of the bench over the run that qf-mends2 kept: the last row of the finish alone. Line 0 first, against the final's TIFF. If a px differs, it ends there.
Written: control.npy, open.npy, hole.npy, place.npz, told.json, as open-scarab.py writes them."""
import json
import os
import pathlib
import sys

import cv2
import numpy as np

HERE, TO = pathlib.Path(__file__).resolve().parent, pathlib.Path(sys.argv[1]).resolve()
LANE, FINAL = pathlib.Path('G:/strehl-work/qf-mends2/store'), pathlib.Path('G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff')
NAME, MASTER, FIBRE = 'black-jewel-beetle-b-deep', 'G:/strehl-work/qf-pitcard/whole/beetle-unset/master.tiff', (4490, 3240)
BOX = 3890, 2816, 1200, 1030
(TO / 'store').mkdir(parents=True, exist_ok=True)
os.environ.update(BENCH_STORE=str(TO / 'store'), BENCH_HOME=str(TO / 'store'))
sys.path[:0] = [str(HERE), str(HERE.parents[3] / 'scripts')]
import tifffile                                                                 # noqa: E402
import opening                                                                  # noqa: E402
from bench import stack, through                                                # noqa: E402

opening.kept_run(LANE, TO / 'store')
f = sys.modules['bench.remake'].Finish(NAME)
assert any((TO / 'store/through').glob(f'{f.name}-*-{f.text[:8]}*')), 'the kept run is of other rows: all rows would run anew'
S = stack(MASTER)
t = through(NAME, on=S)
merge = np.rot90(tifffile.memmap(MASTER, mode='r'), S.turn)
if sys.argv[2:3] == ['look']:
    opening.look(lambda v: v.run([])[0], 'beetle', t, merge, BOX[:2], TO, int(sys.argv[3]))
    sys.exit()
control, _ = t.run([])
np.save(TO / 'control.npy', control)
told = {'line 0': opening.line_0(control, {'tiff': tifffile.memmap(FINAL, mode='r')}, TO)}
open_, whole = opening.opened(t, merge, FIBRE, TO / 'opened')
new, _ = open_.run([])
np.save(TO / 'open.npy', new)
which = cv2.connectedComponents(np.uint8(cv2.imread(str(HERE.parents[3] / 'finishes' / NAME / 'chosen/filled.png'), cv2.IMREAD_GRAYSCALE) > 0), connectivity=8)[1]
x, y = FIBRE
H = which == np.bincount(which[y - 20:y + 20, x - 20:x + 20][which[y - 20:y + 20, x - 20:x + 20] > 0]).argmax()       # the hole as it was typed
np.save(TO / 'hole.npy', H)
told['F'] = opening.place_and_reach(new, control, H, 7)                          # the soft edge of that row: 1 px and a blur of 1.5
(TO / 'told.json').write_text(json.dumps(told, indent=1), 'utf-8')
shots = {}
for name in ('one', 'two'):                                                      # each place its own sharpest plane, through the same finish with nothing held, by the lane qf-mends2
    shots[name] = np.zeros_like(control)
    shots[name][2816:4896, 3328:5408] = np.load(LANE.parent / f'edges-whole-2/rim-shot-{name}.npy', mmap_mode='r')
opening.place(TO / 'place.npz', BOX, final=control, open=new, hole=H, busy=np.load(t._folder / 'held.npy', mmap_mode='r'), **shots)
