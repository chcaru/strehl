"""qf-clidevelop: run a batch of command-line exports under one queue ticket and the render lock.

    python -I batch.py <jobs.json> <result.json>

jobs.json: {"name": "...", "jobs": [{"exe": "...", "args": [...], "out": "...", "env": {...}}, ...]}
Waits for its turn in the queue and for the lock, then probes (idle.ps1 must show wow=0 and idle_s of 300 or
more; at least 27 GB available). Runs the jobs one at a time with a scratch environment (no inherited STREHL_*
or RAYON_* variables beyond the job's own), stops before a job that would start after 8 minutes, and stops a job
(its own process, by pid) if available memory falls under 10 GB. Records exit codes, stderr tails, wall time,
bytes and SHA-256 of each output, the lowest available memory and the probes.
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
LANE = 'qf-clidevelop'
LIMIT_S = 8 * 60
MIN_GB, STOP_GB = 27.0, 10.0

spec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
result_path = pathlib.Path(sys.argv[2])


def stamp():
    return time.strftime('%Y-%m-%d %H:%M:%S')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1), r.stdout.strip()


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def main():
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-%s.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE))
    ticket.write_text('%s %s\n' % (LANE, spec['name']))
    print(stamp(), 'ticket', ticket.name, flush=True)
    res = {'name': spec['name'], 'ticket': ticket.name, 'jobs': []}
    held = False
    try:
        while True:
            ahead = sorted(p.name for p in QUEUE.glob('*.txt') if p.name < ticket.name)
            if QUIET.exists() or ahead:
                time.sleep(30)
                continue
            try:
                LOCK.mkdir()
            except FileExistsError:
                time.sleep(30)
                continue
            held = True
            (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, spec['name'], stamp()))
            i, w, line = idle()
            fg = free_gb()
            if w or i < 300 or fg < MIN_GB:
                print(stamp(), 'probe not clear (%s, %.1f GB); lock released, waiting' % (line, fg), flush=True)
                (LOCK / 'owner.txt').unlink(missing_ok=True)
                LOCK.rmdir()
                held = False
                time.sleep(60)
                continue
            res['probe_start'] = '%s available %.1f GB at %s' % (line, fg, stamp())
            print(stamp(), 'lock taken;', res['probe_start'], flush=True)
            break
        t0, lowest = time.time(), 1e9
        for job in spec['jobs']:
            if time.time() - t0 > LIMIT_S:
                res['jobs'].append({'out': job['out'], 'skipped': 'past 8 minutes'})
                continue
            env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
            env.update(job.get('env', {}))
            j0 = time.time()
            with open(job['out'] + '.stderr.txt', 'w', encoding='utf-8') as err, \
                    open(job['out'] + '.stdout.txt', 'w', encoding='utf-8') as out:
                p = subprocess.Popen([job['exe'], *job['args']], stdout=out, stderr=err, env=env)
                stopped = ''
                while p.poll() is None:
                    fg = free_gb()
                    lowest = min(lowest, fg)
                    if fg < STOP_GB:
                        stopped = 'available %.1f GB' % fg
                        p.kill()
                    time.sleep(0.5)
            rec = {'out': job['out'], 'exe': job['exe'], 'args': job['args'], 'env': job.get('env', {}),
                   'exit': p.returncode, 'wall_s': round(time.time() - j0, 1), 'stopped': stopped,
                   'stderr_tail': pathlib.Path(job['out'] + '.stderr.txt').read_text(encoding='utf-8',
                                                                                     errors='replace')[-600:]}
            if pathlib.Path(job['out']).exists():
                rec['bytes'] = pathlib.Path(job['out']).stat().st_size
                rec['sha256'] = sha(job['out'])
            res['jobs'].append(rec)
            print(stamp(), json.dumps({k: rec.get(k) for k in ('out', 'exit', 'wall_s', 'sha256')}), flush=True)
        res['lowest_available_gb'] = round(lowest, 1)
    finally:
        if held:
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            try:
                LOCK.rmdir()
            except OSError as e:
                print('lock not removed: %s' % e)
        ticket.unlink(missing_ok=True)
        res['probe_end'] = idle()[2]
        result_path.write_text(json.dumps(res, indent=1), encoding='utf-8')
        print(stamp(), 'done; lock and ticket released', flush=True)


if __name__ == '__main__':
    main()
