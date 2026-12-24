"""One heavy command under the shared lock, in turn, with a memory watch.
python locked.py <log> [KEY=VALUE ...] -- <command ...>"""
import ctypes, datetime, os, pathlib, subprocess, sys, time
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks'); LANE = 'tb3-plate-and-motion'
i = sys.argv.index('--'); log = sys.argv[1]; extra = dict(a.split('=', 1) for a in sys.argv[2:i]); cmd = sys.argv[i+1:]
class M(ctypes.Structure):
    _fields_ = [('l', ctypes.c_ulong), ('p', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in 'abcdefg']
def free():
    m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.b / 2**30
NEED = float(extra.pop('NEED_GB', 27))
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env |= {'LOCALAPPDATA': r'C:\strehl-scratch\impl\tb3-plate-and-motion\local', **extra}
now = lambda: datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
ticket = LOCKS / 'queue' / f'{now()}-{LANE}-{os.getpid()}.txt'; ticket.write_text(' '.join(cmd))
lock, held, low, rc = LOCKS / 'gpu.lock', False, 1e9, -1
try:
    while True:
        first = min((t.name for t in (LOCKS / 'queue').glob('*.txt')), default=ticket.name)
        if first == ticket.name and not (LOCKS / 'quiet.flag').exists() and free() > NEED:
            try: lock.mkdir(); held = True; break
            except FileExistsError: pass
        time.sleep(4)
    (lock / 'owner.txt').write_text(f'{LANE} pid {os.getpid()} {datetime.datetime.now():%Y-%m-%d %H:%M:%S}')
    t = time.time()
    with open(log, 'w', encoding='utf-8') as f:
        f.write('cmd: ' + ' '.join(cmd) + '\nenv: ' + ' '.join(f'{k}={v}' for k, v in extra.items()) + '\n'); f.flush()
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, env=env, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        while p.poll() is None:
            low = min(low, free())
            if low < 10: p.kill(); print('stopped: memory under 10 GB')
            time.sleep(1)
        rc = p.returncode
finally:
    if held:
        (lock / 'owner.txt').unlink(missing_ok=True); lock.rmdir()
    ticket.unlink(missing_ok=True)
print('exit', rc, 'seconds %.0f' % (time.time() - t), 'lowest free GB %.1f' % low); sys.exit(rc)
