"""qf-lightwarn, powerwords: the capture view's frame cost before and after, on an idle machine (owed until run).

    python -I pw-timing.py <before ui-tests.exe> <after ui-tests.exe> <out dir>

The two release test builds take turns (before, after, after, before, before, after) through the crate's own
benchmarks: `capture_flight_feed_sweeps` and `capture_station_pointer_sweeps` (CPU paint and tessellation, ms a
frame). Waits outside the queue for 300 s without input, then queues for the lock; stops when input returns.
"""
import importlib.util
import os
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location('R', HERE / 'run-lw.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

exes = {'before': pathlib.Path(sys.argv[1]), 'after': pathlib.Path(sys.argv[2])}
out = pathlib.Path(sys.argv[3])
out.mkdir(parents=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['LOCALAPPDATA'] = str(out / 'local')
(out / 'local').mkdir()
(out / 'builds.txt').write_text('\n'.join('%s %s' % (k, R.sha(v)) for k, v in exes.items()) + '\n')


def away():
    i, w, line = R.idle()
    return i >= 300 and w == 0, line


deadline = time.time() + float(os.environ.get('PW_WAIT_H', '2')) * 3600
done = False
while not done and time.time() < deadline:
    ok, line = away()
    if not ok or R.QUIET.exists():
        time.sleep(20)
        continue
    ticket = R.acquire('pw-timing')
    try:
        rows = [line]
        for n, which in enumerate(('before', 'after', 'after', 'before', 'before', 'after')):
            ok, line = away()
            if not ok:
                break
            r = subprocess.run([str(exes[which]), '--ignored', '--nocapture', '--test-threads', '1',
                                'capture_flight_feed_sweeps', 'capture_station_pointer_sweeps'],
                               capture_output=True, text=True, env=env, timeout=300,
                               cwd=HERE.parents[2] / 'crates' / 'strehl-ui')
            rows += ['== %d %s exit %d %s' % (n, which, r.returncode, line)] + \
                [x for x in r.stdout.splitlines() if 'ms_per_frame' in x]
        else:
            done = True
        (out / 'timing.txt').write_text('\n'.join(rows) + ('\nCOMPLETE\n' if done else '\nINCOMPLETE\n'))
    finally:
        R.release(ticket)
print('complete' if done else 'not run: the machine was in use')
