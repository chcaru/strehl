"""This lane's setting for the scripts of the lane `qf-lostdrawing`, which measure; they run as they are.
    python -B mine.py folds <subject> <arm> ...           new folds with this lane's program, on the card where the form allows it
    python -B mine.py <script of that lane> <arguments>   its measure, over this lane's arrays
Set LOSTDRAWING to that lane's folder of scripts and PITCARD to this lane's working folder. Its arrays are copied, never written.
Arms new here, beside those of its common.py: '<arm> on the processor'."""
import inspect
import os
import pathlib
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(6)
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[v] = '4'
MINE, THEIRS = pathlib.Path(os.environ['PITCARD']), pathlib.Path(os.environ['LOSTDRAWING'])
os.environ['BENCH_PROGRAM'] = str(MINE / 'bin' / os.environ.get('PITPROGRAM', 'strehl.exe'))
sys.path.insert(0, str(THEIRS))
import common                                                                   # noqa: E402
os.environ.update(BENCH_STORE=str(MINE / 'store'), BENCH_HOME=str(MINE / 'home'), BENCH_LANE='qf-pitcard', LOCALAPPDATA=str(MINE / 'local'),
                  TEMP=str(MINE / 'tmp'), TMP=str(MINE / 'tmp'))
common.G = MINE
if os.environ.get('PITKEPT'):                                                    # other kept windows, by the names of their folders there
    common.KEPT = pathlib.Path(os.environ['PITKEPT'])
exec(inspect.getsource(common.held).replace('qf-lostdrawing', 'qf-pitcard'), common.__dict__)   # the lock in this lane's name
import numpy as np                                                              # noqa: E402
import folds                                                                    # noqa: E402

ON = ' on the processor'


def bring(name, whats=('today', 'haze', 'haze from 1', 'no clamp', 'pits', 'finished today', 'finished haze', 'finished pits', 'finished haze from 1', 'low')):
    """That lane's arrays, copied once; its own `pits` is kept as `reviewed`."""
    import shutil
    from_, to = pathlib.Path('G:/strehl-work/qf-lostdrawing/out') / name, folds.folder(name)
    for f in ('squares.npz', 'places.json', *(folds.slug(w) + '.npy' for w in whats)):
        t = to / f.replace('pits', 'reviewed')
        if (from_ / f).exists() and not t.exists():
            shutil.copy2(from_ / f, t)


def make(name, what):
    on = 'processor' if what.endswith(ON) else 'card'
    w, f, arm = folds.inner(name), folds.folder(name), what.removesuffix(ON)
    if name not in folds.LEVEL:                                                 # no numbers for a finish: the merge alone
        np.save(f / (folds.slug(what) + '.npy'), common.bench.fold(w, common.ARMS[arm], on=on, filled_by=w.build).light)
        print(name, what, 'folded', flush=True)
        return
    a = common.bench.finish(w, common.ARMS[arm], on=on, measured=folds.numbers(name), camera='ILCE-7CR:100', filled_by=w.build)
    np.save(f / (folds.slug(what) + '.npy'), a.merge)
    np.save(f / (folds.slug('finished ' + what) + '.npy'), a.light)
    print(name, what, 'done', flush=True)


if __name__ == '__main__':
    script, name, *rest = sys.argv[1:]
    if script == 'folds':
        names = name.split('+')
        for name in names:
            bring(name)
        owed = [(name, what) for name in names for what in rest if not (folds.folder(name) / (folds.slug(what) + '.npy')).exists()]
        with common.held('folds of ' + ', '.join(names)) if owed else common.contextlib.nullcontext():
            for name, what in owed:
                try:
                    make(name, what)
                except Exception as why:                                        # the next arm still runs
                    print(name, what, 'FAILED', str(why)[-900:], flush=True)
    else:
        import runpy
        sys.argv = [script + '.py', name, *rest]
        runpy.run_path(str((THEIRS if (THEIRS / (script + '.py')).exists() else pathlib.Path(__file__).parent) / (script + '.py')), run_name='__main__')
