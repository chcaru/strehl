"""What the probes of this review share: a photograph of the author's piles in a store of its own, and an export by main's bench.

Each probe is run with the two programs named (BENCH_PROGRAM, BENCH_HISTORY), STREHL_EDIT_HISTORY=on, APART_MAIN (scripts/ of main)
and REVIEW_WORK, a folder that may be filled. A probe prints what it saw; it asserts nothing.
"""
import contextlib
import io
import itertools
import json
import os
import pathlib
import subprocess
import sys
import warnings

HERE = pathlib.Path(__file__).resolve()
APART = HERE.parents[2]
sys.path[:0] = [str(APART.parents[2] / 'scripts'), str(APART)]
import numpy as np                                                              # noqa: E402
import pages                                                                    # noqa: E402

WORK = pathlib.Path(os.environ['REVIEW_WORK'])
_many = itertools.count(1)


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()) as out, warnings.catch_warnings():
        warnings.simplefilter('ignore')
        got = f(*a, **k)
    return got, out.getvalue()


def store():
    while (to := WORK / f's{os.getpid()}-{next(_many)}').exists():
        pass
    return to


def copy(of):
    return pages.copied(of, store())


def export(of, how='the history', name='made with settings', frame=None):
    """The export of a store as it stands, by main's bench in a process of its own."""
    import tifffile
    out = store().with_suffix('.tiff')
    run = subprocess.run([sys.executable, '-B', str(APART / 'pages.py'), '--export', str(of), str(out), how, json.dumps(frame), name, 'null'],
                         capture_output=True, text=True, encoding='utf-8')
    if run.returncode:
        return run.stderr.strip().splitlines()[-1]
    return tifffile.imread(out)


def off(a, b):
    """How many pixels differ, and by how many codes at the most; or why it cannot be said."""
    if isinstance(a, str) or isinstance(b, str):
        return f'no picture: {a if isinstance(a, str) else b}'
    if a.shape != b.shape:
        return f'other sizes: {a.shape} and {b.shape}'
    return int((a != b).any(-1).sum()), int(np.abs(a.astype(np.int64) - b).max())


def tried(what, f):
    """Prints what came of it."""
    try:
        got, said = quiet(f)
        print(f'  {what}: done', '' if got is None or not isinstance(got, (str, int, tuple, list)) else got)
        return got
    except Exception as e:                          # noqa: BLE001 - whatever it is, it is what the probe asks for
        print(f'  {what}: {type(e).__name__}: {str(e)[:330]}')
        return None
