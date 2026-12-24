"""Runs one command of this lane under the shared lock: ticket, oldest first, lock, memory watch, release.

    python locked.py TAG GB_TO_START COMMAND [ARGUMENTS ...]

After experiments/agent-toolbox-3/eye-and-hand/locked.py. Added: at the head of the queue with too little memory it steps
to the back within two minutes; it stops its own program after 15 minutes; it reports the peak working set, which counts
memory mapped from files."""
import os, pathlib, subprocess, sys, time
import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
WORK = pathlib.Path('G:/strehl-work/agent-develop-cyphogastra')
LANE = 'agent-develop-cyphogastra'
free_gb = lambda: psutil.virtual_memory().available / 2 ** 30


def ticket(tag):
    t = QUEUE / ('%s-%s.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE)); t.write_text('%s %s\n' % (LANE, tag)); return t


def main(tag, need, cmd):
    t, mine, head = ticket(tag), False, None
    try:
        while not mine:
            names = sorted(x.name for x in QUEUE.iterdir() if x.suffix == '.txt')
            if names and names[0] == t.name and not QUIET.exists() and not LOCK.exists():
                if free_gb() >= need:
                    try:
                        LOCK.mkdir(); mine = True; break
                    except FileExistsError: pass
                else:
                    head = head or time.time()
                    if time.time() - head > 100:
                        t.unlink(); time.sleep(1); t, head = ticket(tag), None
            time.sleep(4)
        (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, tag, time.strftime('%Y-%m-%d %H:%M:%S')))
        local = WORK / 'scratch-appdata'; local.mkdir(exist_ok=True)
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
        env.update(LOCALAPPDATA=str(local), APPDATA=str(local), STREHL_CACHE_DIR=str(local / 'cache'), RAYON_NUM_THREADS='4',
                   OMP_NUM_THREADS='4', OPENBLAS_NUM_THREADS='4', NUMBA_NUM_THREADS='4')
        t0, peak, low = time.time(), 0, 1e9
        with open(WORK / (tag + '.log'), 'w', encoding='utf-8') as log:
            log.write('cmd: %s\n' % ' '.join(cmd)); log.flush()
            p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
            q = psutil.Process(p.pid)
            while p.poll() is None:
                low = min(low, free_gb())
                try: peak = max(peak, q.memory_info().rss)
                except psutil.Error: pass
                if low < 10 or time.time() - t0 > 880:
                    p.kill(); print('stopped: memory or time')
                time.sleep(.3)
        print('%s exit %s, %.0f s, peak working set %.1f GB, lowest free %.1f GB' % (tag, p.returncode, time.time() - t0, peak / 2 ** 30, low))
        print((WORK / (tag + '.log')).read_text(encoding='utf-8', errors='replace')[-1500:])
        return p.returncode
    finally:
        if mine:
            (LOCK / 'owner.txt').unlink(missing_ok=True); LOCK.rmdir()
        t.unlink(missing_ok=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], float(sys.argv[2]), sys.argv[3:]))
