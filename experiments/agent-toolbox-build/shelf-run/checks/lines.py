"""A card that is a line of the merge: is its run the bench's own fold, or finish, with exactly these lines?

    python lines.py TREE STARTS.toml OUT       the folders of places.py for haze, glint-ring and pit-range

TREE is the checkout whose bench folds here, and BENCH_PROGRAM the Strehl that made the runs. The lines are typed below and not read off
a card, so that a card with a wrong line is seen. For each run three questions, each by the bytes: is `before` the merge without the
lines, is `after` the merge with them, and do the two differ? The last is the control: a merge that heeds no line passes the first two.
A fold gives the camera's colours, and the run stores a screen's: both sides go through the bench's one matrix for that, which is not
what is asked here.
"""
import json, os, pathlib, sys, tomllib
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
import numpy as np

HAZE, PITS = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, {'STREHL_PYRAMID_PITS': 'two-reads'}
HERE = pathlib.Path(__file__).resolve().parent
LINES = {'haze': HAZE, 'pit-range': HAZE | PITS, 'glint-ring': {'STREHL_GLINT_LAYER_RING': 'layer'}}


def main(tree, starts, out):
    sys.path.insert(0, str(pathlib.Path(tree) / 'scripts'))
    from bench import finish, fold, window
    from bench.cardrun import seen
    starts, bad = tomllib.loads(pathlib.Path(starts).read_text('utf-8')), 0
    for run in sorted(d for d in pathlib.Path(out).iterdir() if (d / 'record.json').is_file()):
        note = json.loads((run / 'record.json').read_text('utf-8'))
        tool = note['tool']
        if tool not in LINES or run.name.endswith('-twice'):
            continue
        if any(pathlib.Path(os.environ.get('QUIET') or HERE).glob('*.flag')):
            sys.exit('a quiet flag stands: stopped before ' + run.name)
        if note['ending'] != 'did it':
            print(run.name, '|', note['ending'], '|', note['told'])
            continue
        w = window(starts[run.name[len(tool) + 1:].replace('-numbers', '#')])
        merge = (lambda r: finish(w, r, filled_by=w.build[:12]).light) if tool == 'glint-ring' else \
            (lambda r: seen(w, fold(w, r, filled_by=w.build[:12]).light)[0])
        without, with_it = merge(w.recipe), merge(w.recipe | LINES[tool])
        a, b = np.load(run / 'before.npy'), np.load(run / 'after.npy')
        said = {'before is the merge without': np.array_equal(a, without), 'after is the merge with': np.array_equal(b, with_it),
                'the two differ': not np.array_equal(without, with_it)}
        bad += not all(said.values())
        print(run.name, '|', '; '.join(f'{k}: {v}' for k, v in said.items()), '|', f'{int((without != with_it).any(-1).sum())} px differ', flush=True)
    sys.exit(bool(bad))


if __name__ == '__main__':
    main(*sys.argv[1:])
