"""Question 6: export times, and the late frame. Only on the root's word "plate timings, go" (the root's quiet flag is up then, and
these runs are excepted from it), and only while the owner is away.   python q6.py"""
import importlib.util
import statistics

from q2 import plate_of, side
from rv import *  # noqa: F403

SIZE = (9504, 6336)
FIX = ['--artist', 'x', '--copyright', 'x', '--date-time', '2026-01-01T00:00:00']


@contextlib.contextmanager
def slot(what):
    """The lock for the whole slot, taken past the quiet flag on the root's word."""
    while True:
        try:
            LOCK.mkdir()
            break
        except FileExistsError:
            time.sleep(2)
    (LOCK / 'owner.txt').write_text('qf-review-plate %s (root\'s word) pid %d %s\n' % (what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
    try:
        yield
    finally:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()


def away():
    o = subprocess.run(['pwsh', '-NoProfile', '-File', 'C:/strehl-scratch/impl/root/idle.ps1'], capture_output=True, text=True).stdout.strip()
    m = re.search(r'idle_s=([\d,.]+) wow=(\d+)', o)
    ok = bool(m) and float(m[1].replace(',', '')) >= 300 and m[2] == '0'
    return ok, 'idle: %s cpu_load=%s' % ('yes' if ok else 'no', re.search(r'cpu_load=(\S+)', o)[1] if 'cpu_load' in o else '?')


def exports():
    base = json.loads((LIB / GOLD / 'result.strehl-edits.json').read_text(encoding='utf-8'))
    m = LIB / GOLD / 'master.tiff'
    arms = {'candidate 24, no plate': (OCLI, None), 'new, no plate': (NCLI, None),
            'new, quarter turn, the photograph\'s own size': (NCLI, plate_of(SIZE, (4752, 3168), (6336, 9504), 90)),
            'new, 0.7 degrees, 6762 x 10143': (NCLI, plate_of(SIZE, (4616.123, 3220.507), (6762, 10143), 0.7))}
    res = {a: {} for a in arms}
    ok, res['before'] = away()
    if not ok:
        raise SystemExit('the owner is here: nothing was timed')
    for preset, ext, rounds in (('Print', 'tif', 5), ('Web', 'avif', 2), ('HDR', 'avif', 1)):
        for r in range(rounds):
            for a in (list(arms) if r % 2 == 0 else list(arms)[::-1]):
                exe, pl = arms[a]
                d = side('q6/' + re.sub(r'\W+', '-', a), base, pl)
                f = develop(exe, [m, '--recipe', d / 'result.strehl-edits.json', *(['--side-files'] if exe == NCLI else []), *PRE, preset, *FIX], d / ('o.' + ext))
                res[a].setdefault(preset, []).append(develop.last['s'])
                res[a][preset + ' peak GB'] = develop.last['peak_gb']
                f.unlink()
    ok, res['after'] = away()
    res['counts'] = ok
    for a in arms:
        for p in ('Print', 'Web', 'HDR'):
            res[a][p + ' median s'] = round(statistics.median(res[a][p]), 1)
    keep('export times', res)


def ready():
    """Everything the smoothness runs need, copied before the slot."""
    S = W / 'smooth'
    if not (S / 'capture.json').exists():
        shutil.rmtree(S, ignore_errors=True)
        S.mkdir()
        for n in (GOLD, WEEVIL):
            copy_run(n, S / 'src')
        catalog(S / 'cat', S / 'src', S / 'exports')
        shutil.copyfile(S / 'cat' / 'capture.json', S / 'capture.json')
    return S


def late():
    """The author's harness and script: the private build (same source, prints what blocks)."""
    WT = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-plate')
    S = ready()
    spec = importlib.util.spec_from_file_location('smoothness', WT / 'scripts/check-smoothness.py')
    H = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(H)
    real, CAP = subprocess.run, S / 'capture.json'

    def with_capture(cmd, *a, **k):
        if isinstance(cmd, list) and 'screenshot' in cmd:
            cmd = cmd + ['--capture-settings', str(CAP)]
        return real(cmd, *a, **k)
    H.subprocess = type('P', (), dict(vars(subprocess), run=staticmethod(with_capture)))
    for k in [k for k in os.environ if k.upper().startswith(('STREHL_', 'RAYON_'))]:
        del os.environ[k]
    os.environ['LOCALAPPDATA'] = str(W / 'local')
    timed = W / 'timed' / 'strehl-ui.exe'
    out = {}
    ok, out['before'] = away()
    if not ok:
        raise SystemExit('the owner is here: nothing was timed')
    for name, photo, exe in [('gold-warm', GOLD, timed), ('gold-1', GOLD, timed), ('gold-plain', GOLD, NUI), ('gold-2', GOLD, timed), ('gold-3', GOLD, timed),
                             ('weevil-1', WEEVIL, timed), ('weevil-2', WEEVIL, timed)]:
        try:
            rc = H.main(['run', '--exe', str(exe), '--out', str(S / name), '--run', str(S / 'src' / photo), '--catalog', str(S / 'cat' / 'c.projects.json'), '--route', 'develop',
                         '--crop-tool', 'open', '--script', 'C:/strehl-scratch/impl/qf-plate/proof/turn-script.json'])
        except SystemExit as e:
            rc = str(e)
        say('smooth', name, rc)
        out[name] = rc
    ok, out['after'] = away()
    out['counts'] = ok
    keep('late frame', out)


if __name__ == '__main__':
    if sys.argv[1:] == ['ready']:
        print(ready())
    else:
        with slot('timings'):
            late()
            exports()
