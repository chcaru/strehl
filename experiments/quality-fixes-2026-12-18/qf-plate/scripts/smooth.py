"""Smoothness of the Crop tool: main's code of the day against this build, alternating, one input script, offscreen.
Started only on the root's written word of 2026-12-23, which also excepts these runs from the quiet flag."""
import importlib.util
import os
import shutil
import subprocess
import sys
import threading

from common import *  # noqa: F403
import lock as L
import psutil

PROBE = 'C:/strehl-scratch/impl/root/idle.ps1'
S = W / 'smooth'
WT = pathlib.Path('C:/strehl-scratch/impl/wt/qf-plate')
ARMS = {'today': (pathlib.Path('C:/strehl-scratch/impl/qf-plate/bin/today/strehl-ui.exe'), ['--clear-to-ground']),
        'new': (REL / 'strehl-ui.exe', ['--crop-tool', 'open'])}
ORDER = ['today', 'new', 'new', 'today', 'today', 'new', 'new', 'today']


def probe():
    o = subprocess.run(['pwsh', '-NoProfile', '-File', PROBE], capture_output=True, text=True).stdout.strip()
    say('probe', o)
    m = re.search(r'idle_s=([\d,.]+) wow=(\d+)', o)
    return o, float(m[1].replace(',', '')) >= 300 and m[2] == '0'


def gpu():
    r = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu,memory.used', '--format=csv,noheader'], capture_output=True, text=True)
    return r.stdout.strip()


spec = importlib.util.spec_from_file_location('smoothness', WT / 'scripts/check-smoothness.py')
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)
real = subprocess.run
CAP = S / 'capture.json'


def with_capture(cmd, *a, **k):      # the harness has no --capture-settings: give the desktop the dead end
    if isinstance(cmd, list) and 'screenshot' in cmd:
        cmd = cmd + ['--capture-settings', str(CAP)]
    return real(cmd, *a, **k)


H.subprocess = type('P', (), dict(vars(subprocess), run=staticmethod(with_capture)))
for k in [k for k in os.environ if k.upper().startswith(('STREHL_', 'RAYON_'))]:
    del os.environ[k]
shutil.rmtree(S, ignore_errors=True)
S.mkdir()
src = S / 'src'
for n in ('green-gold-scarab', 'glitter-weevil'):
    d = src / RUN[n]
    d.mkdir(parents=True)
    for p in (W / 'runs-a' / RUN[n]).iterdir():
        if p.is_file() and 'plate' not in p.name:
            shutil.copyfile(p, d / p.name)
    shutil.copyfile(LIB / RUN[n] / 'result.strehl-edits.json', d / 'result.strehl-edits.json')
cat = catalog(S / 'cat', src, S / 'exports')
shutil.copyfile(S / 'cat' / 'capture.json', CAP)
rows = []
while L.LOCK.exists() or L.waiting():
    time.sleep(3)
L.LOCK.mkdir()
(L.LOCK / 'owner.txt').write_text('qf-plate smoothness (root\'s written word) pid %d %s\n' % (os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
try:
    before, ok = probe()
    if not ok:
        raise SystemExit('the owner is here: nothing was started')
    for photo in ('glitter-weevil', 'green-gold-scarab'):
        for i, arm in enumerate(['today', 'new'] + ORDER):      # the first two warm the caches and are not counted
            exe, extra = ARMS[arm]
            name = '%s-%s-%s' % (photo, 'warm' if i < 2 else i - 2, arm)
            idle = psutil.cpu_percent(1.0)
            g = gpu()
            psutil.cpu_percent(None)
            t = time.time()
            try:
                rc = H.main(['run', '--exe', str(exe), '--out', str(S / name), '--run', str(src / RUN[photo]), '--catalog', str(cat),
                             '--route', 'develop', *extra, '--script', str(W / 'turn-script.json')])
            except SystemExit as e:
                rc = str(e)
            rows.append({'name': name, 'photo': photo, 'arm': arm, 'warm': i < 2, 'exit': rc, 'cpu before %': idle, 'gpu before': g,
                         'cpu during %': psutil.cpu_percent(None), 'seconds': round(time.time() - t, 1)})
            say('smooth', rows[-1])
            if i == 1 and any(r['exit'] not in (0,) for r in rows):
                raise SystemExit('a warm-up run failed; stopped')
    after, ok2 = probe()
    (S / 'rows.json').write_text(json.dumps({'before': before, 'after': after, 'counts': ok and ok2, 'rows': rows}, indent=1))
finally:
    (L.LOCK / 'owner.txt').unlink(missing_ok=True)
    L.LOCK.rmdir()
say('smooth end')
