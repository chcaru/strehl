"""The desktop's stack, develop and export, driven only through strehl-control.py, from the after build.

    python -I desk_stack.py <scratch dir> <capture>

A headless workspace (`launch --source <capture> --grant <capture>`), LOCALAPPDATA redirected to <dir>/local (the
desktop's engine cache is always under LOCALAPPDATA/strehl/warpmaps, by design and before this round; the owner's
folder must not be written), output and catalog in <dir>. Under the GPU lock (queue protocol): start_stack, poll
until the render ends, then a development edit (set_adjustments, exposure +0.3) and an export (JPEG). Prints what
happened, the run folder's files with sizes, and the snapshot's checks and stack-trace state.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
HERE = pathlib.Path(__file__).resolve().parent
d, capture = pathlib.Path(sys.argv[1]), sys.argv[2]
for sub in ('local', 'out', 'cat'):
    (d / sub).mkdir(parents=True, exist_ok=True)
os.environ['LOCALAPPDATA'] = str(d / 'local')
session = str(d / 'ready.json')


def ctl(*args):
    r = subprocess.run([sys.executable, '-I', str(HERE / 'ctl.py'), session] + list(args), capture_output=True,
                       text=True)
    return r.returncode, r.stdout


def get(path):
    rc, out = ctl('get', path)
    try:
        return json.loads(out)
    except ValueError:
        return {'_rc': rc, '_out': out[-500:]}


ticket = QUEUE / ('%s-accept.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('accept desktop stack\n')
try:
    while True:
        now = time.time()
        older = [t for t in QUEUE.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                 and t.name < ticket.name]
        if not older:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(10)
finally:
    ticket.unlink(missing_ok=True)
try:
    (LOCK / 'owner.txt').write_text('accept desktop stack %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    print(ctl('launch', '--source', capture, '--grant', capture, '--output-dir', str(d / 'out'),
              '--catalog', str(d / 'cat' / 'c.projects.json')))
    def busy(snap):
        b = snap.get('busy') or {}
        acts = (snap.get('activities') or {}).get('current') or []
        return any(b.values()) or bool(acts)

    end = time.time() + 180
    while time.time() < end:
        snap = get('')
        if snap.get('source_count') and not busy(snap):
            break
        time.sleep(2)
    time.sleep(5)
    print('status before', get('status'))
    print('start_stack', ctl('cmd', '{"operation":"start_stack"}'), flush=True)
    t0 = time.time()
    last = None
    while time.time() - t0 < 1800:
        snap = get('')
        st = (snap.get('status'), snap.get('stage'), snap.get('photo_ready'))
        if st != last:
            print('%6.1f s  %s' % (time.time() - t0, str(st)[:200]), flush=True)
            last = st
        if time.time() - t0 > 15 and not busy(snap):
            break
        time.sleep(3)
    time.sleep(5)
    snap = get('')
    (d / 'snapshot-after-stack.json').write_text(json.dumps(snap, indent=1))
    # ACCEPT_EXPORT=tiff: no edit, a 16-bit sRGB TIFF (for a before/after pixel comparison of the desktop's
    # own develop); otherwise an exposure edit and a JPEG at the export's defaults.
    if os.environ.get('ACCEPT_EXPORT') == 'tiff':
        export = {'operation': 'export', 'file_name': 'accept-export', 'format': 'tiff', 'color_space': 'srgb'}
    else:
        adj = dict(exposure=0.3, contrast=0, highlights=0, shadows=0, whites=0, blacks=0, vibrance=0,
                   saturation=0, temperature=0, tint=0)
        print('set_adjustments', ctl('cmd', json.dumps({'operation': 'set_adjustments', 'adjustments': adj})))
        export = {'operation': 'export', 'file_name': 'accept-export', 'format': 'jpeg'}
    time.sleep(10)
    print('export', ctl('cmd', json.dumps(export)))
    t1 = time.time()
    while time.time() - t1 < 300:
        done = [p for p in (d / 'out').rglob('accept-export*') if p.suffix in ('.jpg', '.jpeg', '.tiff', '.tif')]
        snap = get('')
        if done and not busy(snap):
            break
        time.sleep(3)
    time.sleep(5)
    snap = get('')
    (d / 'snapshot-after-export.json').write_text(json.dumps(snap, indent=1))
    print('shutdown', ctl('shutdown'))
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
for p in sorted((d / 'out').rglob('*')):
    if p.is_file():
        print('%12d  %s' % (p.stat().st_size, p.relative_to(d / 'out')))
print('local:', sorted(str(p.relative_to(d / 'local')) for p in (d / 'local').rglob('*') if p.is_file())[:30])
