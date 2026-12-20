"""Review qf-review-huekeep: exports with my build of 28e73f716 (the lane's head).

usage: python exports.py <job> [<job> ...]; a job is arm:picture:setting[:x,y,w,h]. Arms: unset,
channel, hue, hue-lum (STREHL_HDR_SHOULDER). Each export waits for no quiet flag and the owner away
(idle_s >= 300, wow=0), takes a ticket in the shared queue and the render lock when its ticket is the
oldest, runs, releases both (also on a failure). With BATCH=1 the jobs run under one ticket and one
hold (short exports only, at most 8 minutes; the owner's return releases it). Ledger:
logs/exports-ledger.tsv.
"""
import datetime
import hashlib
import os
import re
import subprocess
import sys
import time

LANE = 'qf-review-huekeep'
S = 'C:/strehl-scratch/impl/qf-review-huekeep'
LOCKS = 'C:/strehl-scratch/impl/locks'
R = 'C:/strehl-scratch/impl/restack'
L = 'C:/Users/chris/Pictures/Strehl'
MASTERS = {
    'dragonfly': R + '/dragonfly/master.tiff',
    'green-scarab': R + '/green-scarab/master.tiff',
    'glitter-weevil': R + '/glitter-weevil/master.tiff',
    'green-gold-scarab': R + '/green-gold-scarab/master.tiff',
    'butterfly': L + '/strehl-1796662060204-26336-0/master.tiff',
    'lycorma': L + '/strehl-1795436071822-21884-0/master.tiff',
    'harlequin': L + '/strehl-1795373067952-16708-0/master.tiff',
}
EXT = {'hdr': 'avif', 'web': 'avif', 'sdr-web': 'avif', 'sdr-full': 'tiff', 'p3-full': 'tiff'}


def probe():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        'C:/strehl-scratch/impl/root/idle.ps1'], capture_output=True, text=True)
    return r.stdout.strip()


def away(p):
    m = re.search(r'idle_s=([\d,]+)', p)
    return m is not None and int(m.group(1).replace(',', '')) >= 300 and 'wow=0' in p


def wait_ready():
    while True:
        p = probe()
        if not os.path.exists(LOCKS + '/quiet.flag') and away(p):
            return p
        time.sleep(60)


def take_lock():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    ticket = f'{LOCKS}/queue/{stamp}-{LANE}.txt'
    with open(ticket, 'w') as f:
        f.write(f'{LANE} export\n')
    while True:
        names = sorted(n for n in os.listdir(LOCKS + '/queue') if n.endswith('.txt'))
        if names and names[0] == os.path.basename(ticket):
            try:
                os.mkdir(LOCKS + '/gpu.lock')
                with open(LOCKS + '/gpu.lock/owner.txt', 'w') as f:
                    f.write(LANE + '\n')
                return ticket
            except FileExistsError:
                pass
        time.sleep(30)


def release(ticket):
    try:
        owner = open(LOCKS + '/gpu.lock/owner.txt').read().strip()
        if owner == LANE:
            os.remove(LOCKS + '/gpu.lock/owner.txt')
            os.rmdir(LOCKS + '/gpu.lock')
    finally:
        if os.path.exists(ticket):
            os.remove(ticket)


def run(job, p):
    parts = job.split(':')
    arm, pic, setting = parts[:3]
    rect = parts[3].split(',') if len(parts) > 3 else []
    R2 = os.environ.get('TAG', '')
    out_dir = f'{S}/exports{R2}/{arm}' if not rect else f'{S}/crops{R2}/{arm}'
    os.makedirs(out_dir, exist_ok=True)
    tagr = f'-x{rect[0]}-y{rect[1]}-{rect[2]}x{rect[3]}' if rect else ''
    out = f'{out_dir}/{pic}{tagr}-{setting}.{EXT[setting]}'
    if os.path.exists(out):
        print(f'{job}: exists, skipped')
        return
    exe = f'{S}/bin/{os.environ.get("EXE", "head")}-export.exe'
    env = dict(os.environ)
    env.pop('STREHL_HDR_SHOULDER', None)
    if arm in ('channel', 'hue', 'hue-lum', 'hue-light'):
        env['STREHL_HDR_SHOULDER'] = arm
    t = datetime.datetime.now()
    r = subprocess.run([exe, MASTERS[pic], f'{S}/recipes/{pic}.json', f'{S}/settings/{setting}.json',
                        out] + rect, env=env, capture_output=True, text=True)
    dt = (datetime.datetime.now() - t).seconds
    h = hashlib.sha256(open(out, 'rb').read()).hexdigest() if r.returncode == 0 else '-'
    line = (f'{t.isoformat(timespec="seconds")}\t{arm}\t{pic}{tagr}\t{setting}\texit {r.returncode}\t{dt} s\t'
            f'{h}\t{p}\t{os.path.basename(exe)}')
    with open(f'{S}/logs/exports-ledger.tsv', 'a') as f:
        f.write(line + '\n')
    if r.returncode != 0:
        print(r.stderr[-2000:])
    print(line, flush=True)


def main():
    jobs = sys.argv[1:]
    if os.environ.get('BATCH') == '1':
        while jobs:
            p = wait_ready()
            ticket = take_lock()
            t0 = time.time()
            try:
                while jobs and time.time() - t0 < 420:
                    q = probe()
                    if not away(q) or os.path.exists(LOCKS + '/quiet.flag'):
                        print(f'owner back or quiet ({q}); lock released', flush=True)
                        break
                    run(jobs.pop(0), q)
            finally:
                release(ticket)
        return
    for job in jobs:
        p = wait_ready()
        ticket = take_lock()
        try:
            run(job, p)
        finally:
            release(ticket)


if __name__ == '__main__':
    main()
