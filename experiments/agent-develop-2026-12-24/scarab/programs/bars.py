"""bars.py small|full NAME ...: Strehl's own Develop of the same master by the packaged command line. Run through locked.py.

published = the photograph's saved develop (Adaptive, exposure +0.5). The careful ones start from it: more exposure, the
lights held back, shadows, vibrance, Relief."""
import json, subprocess, sys, copy, os
from place import D
CLI = 'C:/strehl-scratch/impl/qf-c26/package/c26/strehl-cli.exe'
pub = json.load(open(D + 'published-recipe.json'))
non = dict(version=1, **{'global': {k: 0. for k in pub['global']}})


def rec(base, glints=None, **g):
    r = copy.deepcopy(base); r['global'].update(g)
    if glints is not None: r['glints'] = glints
    return r


ARMS = {
    'untouched': (non, 0),
    'published': (pub, 0),
    'plain3': (rec(non, exposure=3., highlights=-100., whites=-100.), 0),
    'plain2': (rec(non, exposure=2., highlights=-60.), 0),
    'careful1': (rec(pub, exposure=1.8, highlights=-60.), 0),
    'careful2': (rec(pub, exposure=1.8, highlights=-60., shadows=20., vibrance=20.), .6),
    'careful3': (rec(pub, exposure=2.3, highlights=-80., whites=-40., contrast=15., vibrance=25.), .6),
    'careful4': (rec(non, exposure=2.6, highlights=-80., whites=-60., contrast=20., vibrance=30.), .8),
}
if __name__ == '__main__':
    size = ['--long-edge', '1500'] if sys.argv[1] == 'small' else []
    for n in sys.argv[2:]:
        r, relief = ARMS[n]
        p = D + 'out/bar-%s.json' % n; json.dump(r, open(p, 'w'))
        out = D + 'out/bar-%s-%s.%s' % (n, sys.argv[1], 'png' if size else 'tiff')
        c = [CLI, 'develop', D + 'master.tiff', '--recipe', p, '--seed-ground-key', '--without-side-files', '--out', out] + size
        if relief: c += ['--relief', str(relief)]
        x = subprocess.run(c, capture_output=True, text=True); print(n, x.returncode, x.stderr[-300:] if x.returncode else '', flush=True)

