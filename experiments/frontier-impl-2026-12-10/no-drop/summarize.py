"""Lane no-drop: one line per driver run and a count per cell, from runs/*.json.

    python -I summarize.py RUNS_DIR > summary.txt

A run "lost the first move" when the host's lens never moved in the watch and the pass failed "The lens did not
reach its position". "held" is the host's Heating row read `held` in the watch; "hold failed" is its failure text.
"""
import collections
import json
import pathlib
import sys

runs = sorted(pathlib.Path(sys.argv[1]).glob('*.json'))
cells = collections.defaultdict(list)
for p in runs:
    r = json.loads(p.read_text(encoding='utf-8'))
    stages = r.get('stages') or []
    errors = [s[2] for s in stages if len(s) > 2 and s[2]]
    pass_error = errors[0] if errors else None
    rows = r.get('rows') or []
    held_at = next((x['s'] for x in rows if x.get('row') == 'held'), None)
    failure = next((x['failure'] for x in rows if x.get('failure')), None)
    lost = (r.get('moves') == 0 and pass_error == 'The lens did not reach its position')
    log = r.get('desktop_log') or []
    cell = p.stem.rsplit('-', 1)[0]
    cells[cell].append(dict(lost=lost, held=held_at is not None, failure=failure))
    print('%-28s asked %5ss  held %-5s  first move %-6s  moves %3s  hold failed: %-36s  pass: %s  log lines %d'
          % (p.stem, r.get('asked_at_s'), held_at, r.get('first_move_s'), r.get('moves'), failure,
             (pass_error or r.get('stages', [[None, None]])[-1][1] if stages else None), len(log)))
print()
for cell, xs in cells.items():
    print('%-24s runs %2d  first move lost %2d  held %2d  hold failed %2d'
          % (cell, len(xs), sum(x['lost'] for x in xs), sum(x['held'] for x in xs),
             sum(bool(x['failure']) for x in xs)))
