"""(b) The price table of the glint-net lane for one window, by the bench's own call:   python -B price.py <store of kept windows> <folder of its folds>
The lane's cure needs a switch that main's program does not have, so its own two folds are read. They were made by the lane's program."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
from bench import Window, price                                                        # noqa: E402

LANE = {'b': 'glints 290; tops 0, 0; wider rims 0, 0; newly lost 0; ground 0.00; new light 0, dark 0; alike 0.850 to 0.855; worse 24, better 66'}
kept, folds = map(Path, sys.argv[1:3])
w = Window(kept / 'scarab', store=kept, turn=1).wide                                   # nothing is written: no merge is asked
today, whole = (np.load(folds / f'b-{n}-new.npy') for n in ('today', 'today+whole'))
p = price(w, today, {'the glint-net cure': whole})
print(p)
print('\nThe lane:', LANE['b'])
print('As the lane counted, up to the cut edge:', p['the glint-net cure'].alike(inside=False))
print()
print(p['the glint-net cure'])
