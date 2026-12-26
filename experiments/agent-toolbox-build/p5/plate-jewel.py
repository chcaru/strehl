"""The black jewel beetle as a plate, 310 x 330 mm: an animal that the frame cuts on all four sides.

    python experiments/agent-toolbox-build/p5/plate-jewel.py a-new-file.png [a-folder-of-faces]

As plate-scarab.py. Where the animal runs out of the photograph the page draws a line in the colour of what is open, found in the
picture's own edges, and the words beside it say what the photograph cannot: they are words with source='open', not guesses.
stacks.json knows `black-jewel-beetle`, with the chosen picture "B, deep" under `theirs`.
"""
import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, 'scripts')
import numpy as np

from bench import compose, stack
from bench.laid import EMPTY
from bench.photograph import opened

_spec = importlib.util.spec_from_file_location('scarab', Path(__file__).with_name('plate-scarab.py'))
scarab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scarab)

NAMES = {'Antenna': (2080, 1210), 'Compound eye': (2230, 1830), 'Pronotum': (2600, 3000), 'Fore leg': (330, 3250),
         'Middle leg': (6130, 5330), 'Hind leg': (290, 8750), 'Suture': (3370, 6400), 'Elytron': (4700, 7000)}
DETAILS = [('Pits', (3700, 2950), 900), ('Eye and antenna', (2330, 1660), 900)]
FIGURE = (50, 18, 196, 294)                         # 6,336 x 9,504 pixels of the picture
OPEN = {'Antennae: the other joints': (106, 11), 'Legs: length, feet': (18, 170), 'Elytra: length, tips': (108, 319)}


def cut(file):
    """The parts of the picture's four edges where the animal runs out of it, as lines in its pixels."""
    a = opened(file)
    high, wide = a.shape[:2]
    out = []                                        # black skin at the edge looks like ground: gaps under 1,200 pixels are closed
    for v, line in ((a[0], lambda s: (s, 0)), (a[-1], lambda s: (s, high)), (a[:, 0], lambda s: (0, s)), (a[:, -1], lambda s: (wide, s))):
        lit = np.convolve(np.asarray(v).max(-1) > EMPTY, np.ones(41) / 41, 'same') > .3
        ends = np.flatnonzero(np.diff(np.concatenate([[0], lit, [0]]).astype(int)))
        ends = ends[[i for i in range(len(ends)) if not (0 < i < len(ends) - 1 and ends[i + i % 2] - ends[i - 1 + i % 2] < 1200)]]
        out += [[line(int(s)), line(int(e))] for s, e in ends.reshape(-1, 2) if e - s > 60]
    return out


def plate(S, name='plate', faces=None):
    with compose(S, name, page=(310, 330), faces=faces) as c:
        c.pane('beetle', 'theirs', box=FIGURE)
        for word, at in NAMES.items():
            c.pane(word, word, on='beetle', at=at, source='seen', size=12)

        def edge(g):
            for line in cut(S.entry['theirs']['file']):
                g.line(line, .5, 'amber')
        c.pane('cut', edge, on='beetle')
        for word, at in OPEN.items():
            c.pane(word, word, box=at, size=9, face='narrow', source='open')
        x, w = 254, 40
        for k, (word, at, size) in enumerate(DETAILS, 1):
            top = 23 + (k - 1) * 50
            c.pane(f'detail {k}', 'theirs', at=at, size=size, box=(x, top, w, w))
            c.pane(f'square {k}', scarab.square(k, at, size), on='beetle')
            c.pane(f'head {k}', f'{k}  {word.upper()}', box=(x, top - 5), size=9, face='narrow bold', source='seen')
        c.pane('title', 'Black jewel\nbeetle', box=(12, 16), size=27, face='italic')
        c.pane('species', 'Species, place, collector, size', box=(13, 42), size=9, face='narrow', source='open')
        c.pane('made', 'The beetle is larger than the photograph and runs out of it on all four sides. An amber line marks where. What lies '
               'beyond is not guessed here.', box=(x, 118, 44), size=9, face='narrow', source='seen')
        c.pane('cleaned', 'Dust was painted over with shell from near by and scraps were cut away, on 0.66 % of the beetle.', box=(x, 135, 44),
               size=9, face='narrow', source='record: the notes on how this picture was developed, version B-deep')
        c.pane('no scale', scarab.SIZE, box=(x, 150, 44), size=7, face='narrow', colour='dim')
        c.sources(box=(x, 157, 44))
    return c


if __name__ == '__main__':
    S = stack('black-jewel-beetle', author='plate agent')
    c = plate(S, 'the black jewel beetle', scarab.garamond(sys.argv[2])) if len(sys.argv) > 2 else plate(S)
    c.write(sys.argv[1])
    print(c.said)
