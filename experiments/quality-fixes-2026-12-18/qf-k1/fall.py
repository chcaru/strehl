"""Part 4: why does the sum of one colour fall under every plane? Lines: pass-lines-4.md. For this photograph only.

    python -B fall.py made         step 0 on the made stack: it must pass, and two spoilt copies must fail
    python -B fall.py mustfail     step 0, first: the engine's own sum without the haze rule, held against the kept one. One fold
    python -B fall.py step0        step 0: `replay` against the kept folds. Two folds, its own

The guard of memory is set by the launcher: 2.5 GB, and 8 GB for `made` and `step0` alone."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
import os                                                                       # noqa: E402
memguard.limit(float(os.environ.get('K1_GUARD', '2.5')))
import hashlib                                                                  # noqa: E402
import json                                                                     # noqa: E402
import pathlib                                                                  # noqa: E402
import time                                                                     # noqa: E402
sys.dont_write_bytecode = True
MINE, LOCKS = pathlib.Path('G:/strehl-work/qf-k1'), pathlib.Path(r'C:\strehl-scratch\impl\locks')
PROGRAM = 'G:/strehl-work/help-run/bin/strehl-main-9deea64dc.exe'
os.environ.update(BENCH_STORE=str(MINE / 'store'), BENCH_HOME=str(MINE / 'store'), BENCH_LANE='qf-k1', BENCH_LOCKS=str(LOCKS), BENCH_PROGRAM=PROGRAM,
                  STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2',
                  LOCALAPPDATA=str(MINE / 'local'), APPDATA=str(MINE / 'local'), TEMP=str(MINE / 'tmp'), TMP=str(MINE / 'tmp'))


def no_flag():
    if list(LOCKS.glob('*.flag')):
        sys.exit('a flag stands: nothing was started')


no_flag()
import numpy as np                                                              # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
OUT = MINE / 'p4'
WINDOW = 'G:/strehl-work/qf-mends2/store-clean/14889b9a5701f28257c2f7ca'
ARM, SUM = 'G:/strehl-work/qf-strayplanes/d1/arm-1.npz', MINE / 'p1/sum-1.npz'
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
AT, SIDE, RIM = (3328, 2816), 2080, 256
SPOTS = {'row 1': (5274, 3954), 'the second spot': (3981, 3614)}
DISC, MIDDLE, SPOILT, LINE = 25, 8, 10., .1                                     # px, px, DN of green, DN


def light(f):
    with np.load(f) as z:
        return np.asarray(z['light'], np.float32)


def disc(at, corner, shape, r):
    i, j = np.ogrid[:shape[0], :shape[1]]
    return np.hypot(i - (at[1] - corner[1]), j - (at[0] - corner[0])) <= r


def opened():
    """The kept window but for the 256 px at each edge, where the kept folds lie."""
    from bench import window
    w = window(WINDOW).wide
    x, y, a, b = w._rect
    w._place = [x + RIM, y + RIM, a - 2 * RIM, b - 2 * RIM]
    assert tuple(w.where(0, 0)) == AT and w.shape == (SIDE, SIDE), (w.where(0, 0), w.shape)
    return w


def held(what, need):
    from bench import render
    no_flag()
    return render.held('qf-k1 ' + what, need=need)


def apart(total, kept, corner, spots):
    """How far a sum lies off the kept one: the greatest in the disc of each spot, and the middle of green in its middle."""
    out = {}
    for n, at in spots.items():
        d = np.abs(total - kept)
        out[n] = float(d[disc(at, corner, total.shape[:2], DISC)].max()), float(np.median(d[disc(at, corner, total.shape[:2], MIDDLE)][:, 1]))
    return out


def judged(a, kept_light, kept_sum, spots):
    """The three bars, for a merge that `replay` gave; by its own line it has accepted itself, or it would have refused."""
    m, w = a._m, a._w
    i, j = (p - q for p, q in zip(w.where(0, 0)[::-1], m.w.where(0, 0)[::-1]))
    s = np.s_[i:i + w.shape[0], j:j + w.shape[1]]
    unlike = [int((np.asarray(e[s]) != k).sum()) for e, k in zip(m.engine, (kept_light, kept_sum))]
    off = apart(a.total, kept_sum, w.where(0, 0), spots)
    print('bar 1, its own line: the light within', a.off, 'the sum within', a.off_total, 'DN (99 in 100, the most)')
    print('bar 2, its folds against the kept ones: values that differ, light and sum', unlike, 'of', kept_sum.size)
    print('bar 3, the sum in the discs of 25 px, the most and the middle of green, DN', {k: tuple(round(q, 4) for q in v) for k, v in off.items()})
    good = [a.off[0] <= .02 and a.off[1] <= .5 and a.off_total[0] <= .02 and a.off_total[1] <= .5, unlike == [0, 0], all(v[0] <= LINE for v in off.values())]
    return good


def made():
    import bench
    m = bench.made_stack()
    x, y = m.places['pit']
    with held('made stack', 20):
        w = bench.window(m.stack, at=(x, y), size=200, store=m.store)
        one, two = (np.asarray(bench.fold(w, HAZE, on='processor', without=p).light, np.float32) for p in (None, 'clamp'))
        bare = np.asarray(bench.fold(w, {}, on='processor', without='clamp').light, np.float32)
        a = bench.replay(w, HAZE, on='processor')
    spots = {'pit': (x, y)}
    print('THE MADE STACK', w.shape, 'planes', len(w.numbers))
    print('as it is, must pass', judged(a, one, two, spots))
    near = two.copy()
    c = disc((x, y), w.where(0, 0), two.shape[:2], 3)
    near[c] += .2
    print('.2 DN laid on the kept sum in the pit, must fail bars 2 and 3', judged(a, one, near, spots))
    print('without the haze rule: off the kept sum', apart(bare, two, w.where(0, 0), spots), '(told: the made stack need not hold a haze)')


def mustfail():
    import bench
    f = OUT / 'sum-no-haze.npz'
    assert not f.exists(), 'that fold stands'
    w = opened()
    with held('part 4, no haze rule', 14):
        t = time.time()
        a = bench.fold(w, {}, on='processor', without='clamp', filled_by=w.build)
        t = time.time() - t
    np.savez(f, light=np.asarray(a.light, np.float32))
    told = {'seconds': round(t, 1), 'program': hashlib.sha256(pathlib.Path(PROGRAM).read_bytes()).hexdigest(), 'recipe': a.about.get('recipe'), 'said': str(a)}
    print(json.dumps(told, indent=1))
    off = apart(np.asarray(a.light), light(SUM), AT, SPOTS)
    print('the sum without the haze rule against the kept one: the most in 25 px, the middle of green in 8 px, DN', {k: tuple(round(q, 1) for q in v) for k, v in off.items()})
    print('MUST FAIL:', 'it fails, as it must: go on' if all(v[1] > SPOILT and v[0] > LINE for v in off.values()) else 'IT DOES NOT FAIL: STOP')


def step0():
    import bench
    assert (OUT / 'sum-no-haze.npz').exists(), 'the check that must fail comes first'
    w = opened()
    with held('part 4, replay', 20):
        t = time.time()
        a = bench.replay(w, HAZE, on='processor', filled_by=w.build)
        t = time.time() - t
    print('replay took', round(t), 's; program', hashlib.sha256(pathlib.Path(PROGRAM).read_bytes()).hexdigest()[:16])
    good = judged(a, light(ARM), light(SUM), SPOTS)
    print('the same bars for the sum without the haze rule in the place of the kept one, must fail', all(v[0] <= LINE for v in apart(a.total, light(OUT / 'sum-no-haze.npz'), AT, SPOTS).values()))
    print('STEP 0:', 'MET' if all(good) else 'MISSED: STOP', good)


def peak():
    import ctypes
    import ctypes.wintypes as wt

    class Counters(ctypes.Structure):
        _fields_ = [('cb', wt.DWORD), ('faults', wt.DWORD)] + [(n, ctypes.c_size_t) for n in ('peak_set', 'set', 'a', 'b', 'c', 'd', 'commit', 'peak_commit')]
    c = Counters()
    c.cb = ctypes.sizeof(c)
    k = ctypes.WinDLL('kernel32')
    k.GetCurrentProcess.restype = wt.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]
    k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb)
    print('peak of this process, committed', round(c.peak_commit / 2 ** 30, 2), 'GB')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    {'made': made, 'mustfail': mustfail, 'step0': step0}[sys.argv[1]]()
    peak()
