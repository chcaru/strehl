"""Runs one command of this lane under the shared render lock: ticket, oldest first, lock, memory watch, release.

    python locked.py TAG GB_TO_START COMMAND [ARGUMENTS ...]

It never starts while the quiet flag exists, stops its own process under 10 GB free, and gives the program a scratch
LOCALAPPDATA with no STREHL_ setting of the shell, so nothing of the owner's is read."""
import os
import pathlib
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
WORK = pathlib.Path('G:/strehl-work/tb3-eye-and-hand')
LANE = 'tb3-eye-and-hand'


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def main(tag, need, cmd):
    ticket = QUEUE / ('%s-%s.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE))
    ticket.write_text('%s %s\n' % (LANE, tag))
    mine = False
    try:
        while not mine:
            names = sorted(t.name for t in QUEUE.iterdir())
            if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists() and free_gb() >= need:
                try:
                    LOCK.mkdir()
                    mine = True
                    break
                except FileExistsError:
                    pass
            time.sleep(10)
        (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, tag, time.strftime('%Y-%m-%d %H:%M:%S')))
        local = WORK / 'local'
        local.mkdir(parents=True, exist_ok=True)
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
        env.update(LOCALAPPDATA=str(local), APPDATA=str(local), STREHL_CACHE_DIR=str(local / 'cache'))
        t0, peak, low = time.time(), 0, 1e9
        with open(WORK / (tag + '.log'), 'w', encoding='utf-8') as log:
            log.write('cmd: %s\n' % ' '.join(cmd))
            log.flush()
            p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
            q = psutil.Process(p.pid)
            while p.poll() is None:
                low = min(low, free_gb())
                try:
                    peak = max(peak, q.memory_info().private)
                except psutil.Error:
                    pass
                if low < 10:
                    p.kill()
                    print('stopped: under 10 GB free')
                time.sleep(.5)
        print('%s exit %s, %.0f s, peak private %.1f GB, lowest free %.1f GB' % (tag, p.returncode, time.time() - t0, peak / 2 ** 30, low))
        return p.returncode
    finally:
        if mine:
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()
        ticket.unlink(missing_ok=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], float(sys.argv[2]), sys.argv[3:]))
