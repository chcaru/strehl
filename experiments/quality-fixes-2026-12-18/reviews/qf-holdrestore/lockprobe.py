"""The program's lock across two real processes (review of qf-holdrestore, 2026-12-20).

    python -I lockprobe.py <path to heating-hold.py> <path to the lane's test_heating_hold.py> <scratch folder>

Each process loads heating-hold.py through the lane's test loader (subprocess, T6_DIR, T6_PY, HELPER, LOG,
STATE, LOCK and HERE replaced; asserted here) and replaces the two outside calls with a stand-in that reads
Heat 15 and refuses every write. A first process takes the program's Lock and keeps it; a second runs
`check` through main(), as the product would. Cases: the lock kept 4 s; kept 40 s (past the program's 30 s
wait); the holder killed after 3 s.
"""
import json
import pathlib
import subprocess
import sys
import time

sys.dont_write_bytecode = True
PROGRAM, TESTS, SCRATCH = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
FOLDER = SCRATCH / 'lockprobe'


def load():
    import importlib.util
    spec = importlib.util.spec_from_file_location('lane_tests_l', TESTS)
    tm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tm)
    FOLDER.mkdir(parents=True, exist_ok=True)
    mod = tm.load(PROGRAM, 'hh_lock', FOLDER)
    assert isinstance(mod.subprocess, tm.Guard)
    for name in ('T6_DIR', 'T6_PY', 'HELPER', 'LOG', 'STATE', 'LOCK', 'HERE'):
        assert str(getattr(mod, name)).startswith(str(FOLDER)), name
    mod.read_thermostat = lambda: (0, {'selected_mode': 1, 'target_c': 15.0})
    mod.write_heat_target = lambda c: (4, None)
    return mod


def child(role, arg):
    mod = load()
    if role == 'holder':
        with mod.Lock():
            print('locked', flush=True)
            time.sleep(float(arg))
        return 0
    sys.argv = ['heating-hold.py', arg]
    return mod.main()


def run_case(label, hold_s, kill_after=None):
    holder = subprocess.Popen([sys.executable, '-I', __file__, str(PROGRAM), str(TESTS), str(SCRATCH),
                               'holder', str(hold_s)], stdout=subprocess.PIPE, text=True)
    assert holder.stdout.readline().strip() == 'locked'
    t0 = time.monotonic()
    waiter = subprocess.Popen([sys.executable, '-I', __file__, str(PROGRAM), str(TESTS), str(SCRATCH),
                               'waiter', 'check'], stderr=subprocess.PIPE, text=True)
    if kill_after is not None:
        time.sleep(kill_after)
        holder.kill()
    err = waiter.communicate(timeout=120)[1]
    code, took = waiter.returncode, time.monotonic() - t0
    holder.kill()
    holder.wait()
    last = (err.strip().splitlines() or [''])[-1][:120]
    print('%s: check exit %s after %.1f s %s' % (label, code, took, ('(stderr: %s)' % last) if last else ''))


def main():
    mod = load()
    # A hold on: a state file whose hold left Heat 15, so a check that gets the lock reads 0 (held).
    for p in FOLDER.glob('heating-hold.*'):
        p.unlink()
    mod.write_state((1, 18.0), 15.0)
    print('state file: %s' % json.loads(mod.STATE.read_text())['hold_target_c'])
    run_case('A lock kept 4 s by another process', 4)
    run_case('B lock kept 40 s by another process', 40)
    run_case('C holder killed 3 s after taking the lock', 60, kill_after=3)


if __name__ == '__main__':
    if len(sys.argv) > 4:
        sys.exit(child(sys.argv[4], sys.argv[5]))
    main()
