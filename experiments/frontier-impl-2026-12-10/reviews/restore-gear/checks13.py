"""Review of lane restore-gear, second pass: switch 3's two checks (gear_rules::cutoff_check, restore-gear.rs) on
every probed stack, offline, with the cutoff each render actually used (the probe's `result.cutoffs`, green) and
its source (`result.event`). A: green's own fit over the cutoff used when it is not the stack's own measurement,
flagged outside 0.90-1.10. B: count-weighted green reference S/N from the cutoff used to 0.47, flagged over 1.

  python checks13.py <probe dir> > checks13.txt
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from blend import COUNT, pooled  # noqa: E402
from tiles import C, fit_cutoff  # noqa: E402

PR = pathlib.Path(sys.argv[1])


def main():
    print('%-7s %-9s %6s %6s %6s %5s %6s %5s' % ('probe', 'state', 'used', 'G own', 'A', 'flagA', 'B', 'flagB'))
    for p in sorted(PR.glob('*.json')):
        v = json.loads(p.read_text())
        r = v.get('result')
        if not v['tiles'] or not r or not r.get('cutoffs'):
            continue
        used = r['cutoffs'][1]
        ev = r.get('event', '')
        state = ev.split()[0].replace('state=', '') if ev else '?'
        so, sr, nr = pooled(v['tiles'])
        own = fit_cutoff(sr)[0]
        a = None if state == 'measured' else own / used
        m = (C >= used) & (C < 0.47)
        b = float((COUNT[m] * sr[m]).sum() / max((COUNT[m] * np.maximum(nr[m], 0)).sum(), 1e-30)) if m.any() else None
        print('%-7s %-9s %6.3f %6.3f %6s %5s %6s %5s' % (
            p.stem, state, used, own, '%.2f' % a if a else '-', 'FLAG' if a and not 0.9 <= a <= 1.1 else '',
            '%.2f' % b if b is not None else '-', 'FLAG' if b is not None and b > 1 else ''))


if __name__ == '__main__':
    main()
