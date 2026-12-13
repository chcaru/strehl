"""Lane hold-picture: fold-free reductions (the audit's measure_stack.work, unchanged) of the groups at the pair's
twenty focus positions, in three captures.

  python ff.py [--workers N]

  H  held stack (this lane's copy of stack-1797021511920-643), all 20 groups
  F  furnace stack (this lane's copy of stack-1797021674712-643), all 20 groups
  D  the morning's dense stack (four runs, read only in the rig's folder): the 20 groups whose target is one of the
     pair's positions. Held off and settled, about 40 to 60 minutes earlier: a second held capture at the same
     positions, so a between-capture null.

The audit's common.py restores archived RAWs with the owner's installed archive tool; here common.ARCHIVE is pointed
at a copy of the rig lane's build (bin/strehl-raw-archive.exe) and AUDIT_SCRATCH at this lane's tmp. The patch is at
module level so that spawned workers run it too. Outputs: m/<tag>/<journal index>.npz and groups.json.
"""
import json
import os
import pathlib
import sys

SCR = pathlib.Path('C:/strehl-scratch/impl/hold-picture')
os.environ['AUDIT_SCRATCH'] = str(SCR / 'tmp')
AUD = pathlib.Path('C:/strehl-scratch/impl/wt/hold-picture/experiments/audit-2026-12-08/capture')
sys.path.insert(0, str(AUD))
import common  # noqa: E402

common.ARCHIVE = SCR / 'bin' / 'strehl-raw-archive.exe'
common.SCRATCH = SCR / 'tmp'
import measure_stack  # noqa: E402

RIG = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day2')
POS = list(range(59624, 60005, 20))
SOURCES = {
    'H': [SCR / 'in' / 'H'],
    'F': [SCR / 'in' / 'F'],
    'D': [RIG / n for n in ('stack-1797018102476-643', 'stack-1797018380337-643', 'stack-1797018658269-643',
                            'stack-1797018940501-643')],
}


def jobs():
    out = []
    for tag, stacks in SOURCES.items():
        for k, st in enumerate(stacks):
            d = SCR / 'm' / (tag if len(stacks) == 1 else '%s.%d' % (tag, k))
            d.mkdir(parents=True, exist_ok=True)
            G = common.groups(st)
            (d / 'groups.json').write_text(json.dumps(G, indent=0))
            for i, g in enumerate(G):
                if g['tier'] == 'base' and g['members'] == 4 and g['target'] in POS:
                    out.append((str(st), str(d), i, g))
    return out


if __name__ == '__main__':
    import multiprocessing as mp
    import time
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 4
    J = jobs()
    print('jobs', len(J), {t: sum(1 for j in J if pathlib.Path(j[1]).name.startswith(t)) for t in SOURCES}, flush=True)
    t0 = time.time()
    with mp.Pool(workers) as pool:
        for n, (gi, st, dt) in enumerate(pool.imap_unordered(measure_stack.work, J)):
            print('%d/%d group %d %s %.1f s (elapsed %.0f s)' % (n + 1, len(J), gi, st[:2000], dt, time.time() - t0),
                  flush=True)
    print('ff-done', flush=True)
