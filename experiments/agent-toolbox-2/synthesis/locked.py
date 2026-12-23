"""One heavy command under the shared render lock, in turn: python locked.py <log> <command> [arguments ...]"""
import datetime, os, pathlib, subprocess, sys, time
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LANE = 'tb2-synthesis'
log, cmd = sys.argv[1], sys.argv[2:]
now = lambda: datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
ticket = LOCKS / 'queue' / f'{now()}-{LANE}-{os.getpid()}.txt'
ticket.write_text(' '.join(cmd))
lock, held = LOCKS / 'gpu.lock', False
try:
    while True:
        first = min((t.name for t in (LOCKS / 'queue').glob('*.txt')), default=ticket.name)
        if first == ticket.name and not (LOCKS / 'quiet.flag').exists():
            try:
                lock.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(5)
    (lock / 'owner.txt').write_text(f'{LANE} pid {os.getpid()} {datetime.datetime.now():%Y-%m-%d %H:%M:%S}')
    with open(log, 'w', encoding='utf-8') as f:
        rc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS).returncode
finally:
    if held:
        (lock / 'owner.txt').unlink(missing_ok=True)
        lock.rmdir()
    ticket.unlink(missing_ok=True)
print('exit', rc)
sys.exit(rc)
