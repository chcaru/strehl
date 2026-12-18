"""Review qf-review-aperture, part 2: grain where the restoration acts, and the restoration's own design.

    python -I mgrain.py

The flat tiles of mas.py lie out of focus, where the fold averages and the restoration (which acts on the in-focus
planes) leaves them almost as they were (their temporal noise moved by under 6 % between off and on), so they cannot
show the restoration's grain. Here grain is read on the DETAIL tiles themselves, in the bands past f/8's diffraction
end (0.42 cycles/px at k 2.11): 0.40-0.45 and 0.45-0.50, where f/8 carries no scene signal and f/7.1 little
(its end is 0.47). The power there is noise plus whatever the demosaic and resampling leave; a ratio of arms at the
same tiles is like for like. Fooled UP for f/7.1 by its own small signal in 0.40-0.47 (so 0.45-0.50 is the cleaner
band), and by demosaic structure that grows with sharper input. Reported as amplitude: sqrt(sum P_X / sum P_8), each
tile's power over its own level squared.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mas  # noqa: E402

RES = mas.RES


def main():
    sel = dict(np.load(mas.MAS / 'select.npz'))
    keep = sel['det'] | sel['flat']
    di = np.nonzero(sel['det'][keep])[0]
    out = {}
    lines = []
    P = {}
    for tag in ('r1-f800-off', 'r1-f710-off', 'r1-f560-off', 'r2-f800-off', 'r2-f710-off', 'r1-f800-on', 'r1-f710-on',
                'r1-f560-on', 'r2-f800-on', 'r2-f710-on', 'r1-f710-on8'):
        P[tag] = mas.power(tag, di).sum(0)
    for a, b in (('r1-f710-off', 'r1-f800-off'), ('r2-f710-off', 'r2-f800-off'), ('r1-f560-off', 'r1-f800-off'),
                 ('r2-f800-off', 'r1-f800-off'), ('r1-f710-on', 'r1-f800-on'), ('r2-f710-on', 'r2-f800-on'),
                 ('r1-f560-on', 'r1-f800-on'), ('r2-f800-on', 'r1-f800-on'), ('r1-f710-on8', 'r1-f800-on'),
                 ('r1-f800-on', 'r1-f800-off'), ('r1-f710-on', 'r1-f710-off'), ('r1-f560-on', 'r1-f560-off'),
                 ('r1-f710-on8', 'r1-f710-off')):
        r = np.sqrt(P[a] / P[b])
        out['%s / %s' % (a, b)] = r.tolist()
        s = '%-28s 0.40-0.45 %.3f  0.45-0.50 %.3f   (0.30-0.35 %.3f, 0.35-0.40 %.3f)' % (
            '%s / %s' % (a, b), r[8], r[9], r[6], r[7])
        print(s)
        lines.append(s)
    (RES / 'mgrain.json').write_text(json.dumps(out, indent=1) + '\n')
    (RES / 'mgrain.log').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
