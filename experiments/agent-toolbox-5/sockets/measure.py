"""measure.py <name> <window folder> <rounds> <arm> [<arm> ...]
Runs `strehl window` on a kept window, the arms one after the other, the whole row <rounds> times, under the
shared lock. An arm is  label=program[,option,option...]  with options of `strehl window` (no spaces).
Prints and appends one line a run: wall seconds, the engine's own seconds, the load, and the SHA-256 of
the merged light (the first twelve figures)."""
import hashlib, json, os, pathlib, shutil, statistics, subprocess, sys, time
import psutil
LANE = 'tb5-sockets'; G = pathlib.Path('G:/strehl-work/tb5-sockets'); LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
free = lambda: psutil.virtual_memory().available / 2**30


def acquire(tag):
    ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
    ticket.write_text(f'{LANE} {tag}\n')
    try:
        while True:
            names = sorted(t.name for t in QUEUE.iterdir())
            if names and names[0] == ticket.name and not LOCK.exists() and not QUIET.exists() and free() >= 27:
                tmp = LOCKS / f'.{LANE}-{os.getpid()}'; tmp.mkdir(exist_ok=True)
                (tmp / 'owner.txt').write_text('%s %s pid %d %s\n' % (LANE, tag, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                try:
                    tmp.rename(LOCK); return ticket
                except OSError:
                    shutil.rmtree(tmp, ignore_errors=True)
            time.sleep(1)
    except BaseException:
        ticket.unlink(missing_ok=True); raise


def release(ticket):
    if (LOCK / 'owner.txt').exists() and f'pid {os.getpid()} ' in (LOCK / 'owner.txt').read_text():
        (LOCK / 'owner.txt').unlink(); LOCK.rmdir()
    ticket.unlink(missing_ok=True)


def fold(program, window, options, out):
    shutil.rmtree(out, ignore_errors=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env |= dict(LOCALAPPDATA=str(G / 'local'), STREHL_CACHE_DIR=str(G / 'cache-fold'), TEMP=str(G / 'temp'), TMP=str(G / 'temp'))
    head = json.loads((window / 'window.json').read_text())
    cmd = [str(G / 'bin' / program), 'window', str(window), '--out', str(out), '--filled-by', head['build'][:12], *options]
    psutil.cpu_percent(None); t = time.perf_counter()
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=800)
    wall = time.perf_counter() - t; load = psutil.cpu_percent(None)
    if p.returncode:
        return dict(exit=p.returncode, wall=round(wall, 2), load=load, said=p.stderr.strip()[-600:])
    doc = json.loads((out / 'fold.json').read_text())
    lights = {f.stem[6:]: hashlib.sha256(f.read_bytes()).hexdigest()[:12] for f in sorted(out.glob('light-*.f32'))}
    r = dict(exit=0, wall=round(wall, 2), load=load, light=lights)
    for on in lights:
        r['fold_' + on] = round(doc[on]['seconds'], 3); r['reading_' + on] = round(doc[on]['seconds_reading'], 3)
    for k in ('vote_seconds', 'seconds_in_all'):
        if doc.get(k): r[k] = round(doc[k], 3)
    for p in doc.get('patches', []):
        r.setdefault('patches', []).append({k: p.get(k) for k in ('file', 'bytes', 'replaces', 'seconds_to_load')})
    r['planes'] = doc['frames']
    return r


if __name__ == '__main__':
    name, window, rounds, arms = sys.argv[1], pathlib.Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
    log = pathlib.Path(__file__).parent / 'numbers' / f'{name}.jsonl'; log.parent.mkdir(exist_ok=True)
    ticket = acquire(name); start = time.time(); rows = []
    try:
        for r in range(rounds):
            for arm in arms:
                assert time.time() - start < 840, 'fifteen minutes a job'
                assert free() > 10, 'memory'
                label, spec = arm.split('=', 1); program, *options = spec.split(',')
                row = dict(arm=label, round=r + 1, window=window.name, program=program, options=[pathlib.Path(o).name if '/' in o else o for o in options],
                           at=time.strftime('%Y-%m-%d %H:%M:%S')) | fold(program, window, options, G / 'out' / f'{name}-{label}')
                rows.append(row); print(json.dumps(row), flush=True)
                with open(log, 'a', newline='\n') as f: f.write(json.dumps(row) + '\n')
    finally:
        release(ticket)
    for label in dict.fromkeys(r['arm'] for r in rows):
        mine = [r for r in rows if r['arm'] == label and not r['exit']]
        if mine:
            w = [r['wall'] for r in mine]; ids = {json.dumps(r['light']) for r in mine}
            print(f'{label:14} wall {statistics.median(w):6.2f} ({min(w):.2f} to {max(w):.2f})', *ids)
