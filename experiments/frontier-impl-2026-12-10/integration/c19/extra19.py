"""Candidate 19, part 2, the owed runs (under the root's quiet flag): attribution of the sweep's CPU and the ladder's
frame cost, a third develop memory run, and capround2's sixth run.

  python -I extra19.py <out> --flag-is-mine CELL=ARM,ARM,... [CELL=...]
      cells: sweep, ladder, devmem, capround2
      arms:  B (candidate 18's package2), on (candidate 19's package, defaults), off (all three switches off),
             q-off (STREHL_REQUEST_QUEUE=off only), cw-off (STREHL_CAP_WORDS=off only),
             hl-off (STREHL_HOLD_LEAVING=off only)

sweep: candidate 18's sweep cell (the stand-in's wide subject, headless; CPU per sweep position, positions, wall,
  requests the stand-in received, peak memory). ladder: candidate 18's ladder cell (the Depth step, registry8, 20 s
  of redraws; update, frame cost, interval p50/p95/p99, peak memory). devmem: candidate 18's develop harness run
  (the harlequin), peak working set and private. capround2: smooth19.py's cell.
Each run checks the quiet rule before and after (smooth19.quiet_now); the idle probe before and after each cell is
written into the cell's summary; a cell that ends with idle_s under 60 or wow 1 is incomplete and nothing more
runs (the root's rule). Every run writes its own summary; host load before and after each run is kept with it.
"""
import importlib.util
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('s19', os.path.join(HERE, 'smooth19.py'))
s19 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s19)
s18 = s19.s18
SWITCHES = s19.SWITCHES
ARMS = {
    'B': (s19.EXE['B'], {}),
    'on': (s19.EXE['N'], {}),
    'off': (s19.EXE['N'], {k: 'off' for k in SWITCHES}),
    'q-off': (s19.EXE['N'], {'STREHL_REQUEST_QUEUE': 'off'}),
    'cw-off': (s19.EXE['N'], {'STREHL_CAP_WORDS': 'off'}),
    'hl-off': (s19.EXE['N'], {'STREHL_HOLD_LEAVING': 'off'}),
}


def use_arm(arm):
    """The arm's build, and its switches both in this process's environment (the develop harness inherits it)
    and in the test desktops' environment (smooth18's env_for, patched)."""
    exe, extra = ARMS[arm]
    s18.EXE = {'X': exe}
    for k in list(os.environ):
        if k.upper().startswith('STREHL_'):
            del os.environ[k]
    os.environ.update(extra)

    def env_for(base, switches_off=False, for_launcher=False):
        env = s19.env_for(base, switches_off=False, for_launcher=for_launcher)
        env.update(extra)
        return env
    s18.env_for = env_for
    return exe


def owner_back(line):
    m = re.search(r'idle_s=([\d,]+) wow=(\d+)', line)
    return not m or int(m.group(1).replace(',', '')) < 60 or m.group(2) != '0'


def main():
    args = sys.argv[1:]
    out = os.path.abspath(args.pop(0))
    if '--flag-is-mine' in args:
        s19.FLAG_IS_MINE = True
        args.remove('--flag-is-mine')
    plan = [(a.split('=')[0], a.split('=')[1].split(',')) for a in args]
    os.makedirs(out, exist_ok=True)
    catalog = os.path.join(out, 'smooth-catalog.json')
    shutil.copyfile(os.path.join(os.environ['LOCALAPPDATA'], 'Strehl', 'projects.json'), catalog)
    for cell, order in plan:
        before = s18.idle()[0]
        summary = {'cell': cell, 'order': order, 'runs': {}, 'complete': False}
        os.makedirs(os.path.join(out, cell), exist_ok=True)
        owner_reg = s19.owner_registry(os.path.join(out, 'owner-journals')) if cell == 'capround2' else None
        for n, arm in enumerate(order):
            why = s19.quiet_now()
            if why:
                summary['stopped'] = f'run {n} not started: {why}'
                break
            d = os.path.join(out, cell, f'{n:02d}-{arm}')
            log = os.path.join(out, f'{cell}-{n:02d}-{arm}.log')
            exe = use_arm(arm)
            load_before = s18.idle()[0]
            peak = s18.Peak(exe)
            try:
                if cell == 'sweep':
                    rc, res = s18.run_sweep('X', d, log)
                    if res.get('positions'):
                        reqs = sum((res.get('host_requests_by_op') or {}).values())
                        res['requests_sent'] = reqs
                        res['cpu_ms_per_request'] = round(1000 * res['cpu_s'] / reqs, 2) if reqs else None
                elif cell == 'ladder':
                    rc, s = s18.run_ladder('X', d, log)
                    res = {'exit': rc, 'summary': s}
                elif cell == 'devmem':
                    rc, _ = s18.run_harness('develop', 'X', d, catalog, log)
                    res = {'exit': rc}
                else:
                    s19.EXE['N'] = exe
                    res = s19.run_capround2('N', d, owner_reg)
            except Exception as e:  # noqa: BLE001
                res = {'error': repr(e)[:400]}
            res['arm'] = arm
            res['memory'] = peak.result()
            res['host_load'] = {'before': load_before, 'after': s18.idle()[0]}
            why = s19.quiet_now()
            print(cell, n, arm, json.dumps(res)[:600], flush=True)
            if why:
                if os.path.exists(d):
                    os.rename(d, d + '-discarded')
                summary['stopped'] = f'run {n} discarded: {why}'
                break
            summary['runs'][f'{n:02d}-{arm}'] = res
            s19.write(os.path.join(out, cell, 'summary.json'), summary)
        summary['complete'] = len(summary['runs']) == len(order)
        after = s18.idle()[0]
        summary['idle_probe'] = {'before': before, 'after': after, 'owner_back': owner_back(after)}
        if summary['idle_probe']['owner_back']:
            summary['complete'] = False
            summary['incomplete'] = f'the owner came to the PC during the cell: {after}'
        s19.write(os.path.join(out, cell, 'summary.json'), summary)
        print(cell, 'probe', json.dumps(summary['idle_probe']), 'complete', summary['complete'], flush=True)
        if summary['idle_probe']['owner_back'] or not summary['complete']:
            print('STOPPED', flush=True)
            return 1
    print('DONE', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
