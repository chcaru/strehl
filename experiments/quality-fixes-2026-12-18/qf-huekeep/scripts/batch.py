"""Lane qf-huekeep: one ticket and one hold of the render lock for a batch of short exports, on the
root's word of 2026-12-19 (at most 8 minutes in total).

usage: python batch.py <job> [<job> ...]   (jobs as in exports.py)
At the start: no quiet flag, the owner away (idle_s >= 300, wow=0), 27 GB of memory available. Then
one ticket, the lock when the ticket is oldest, and the jobs in a row. Before each later job: the
owner still away, 10 GB available, no quiet flag, and the budget not spent (a job is not started
unless 150 s remain). Each job has a 180 s timeout: a hung job is killed and the lock released. The
lock and ticket are released at the end, also on any failure.
"""
import datetime
import hashlib
import os
import subprocess
import sys
import time

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from exports import EXT, LOCKS, MASTERS, S, away, probe, release, take_lock  # noqa: E402

BUDGET = 8 * 60


def mem_gb():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory'],
                       capture_output=True, text=True)
    return int(r.stdout.strip()) / 1024 / 1024


def ok_to_start(first):
    p = probe()
    m = mem_gb()
    quiet = os.path.exists(LOCKS + '/quiet.flag')
    good = (not quiet) and away(p) and m >= (27 if first else 10)
    return good, f'{p} mem_gb={m:.1f} quiet={quiet}'


def main():
    jobs = sys.argv[1:]
    while True:
        good, why = ok_to_start(True)
        if not good:
            print('waiting:', why, flush=True)
            time.sleep(60)
            continue
        ticket = take_lock()
        good, why = ok_to_start(True)
        if good:
            break
        release(ticket)
        print('conditions lost while queued, lock released:', why, flush=True)
    print('start:', why, flush=True)
    t_lock = time.time()
    print(f'lock taken {datetime.datetime.now().isoformat(timespec="seconds")}', flush=True)
    try:
        for n, job in enumerate(jobs):
            parts = job.split(':')
            arm, pic, setting = parts[:3]
            rect = parts[3].split(',') if len(parts) > 3 else []
            sfx = os.environ.get('QFK_OUT_SUFFIX', '') if arm != 'hue-light' else ''
            out_dir = f'{S}/exports/{arm}{sfx}' if not rect else f'{S}/crops/{arm}{sfx}'
            os.makedirs(out_dir, exist_ok=True)
            tagr = f'-x{rect[0]}-y{rect[1]}-{rect[2]}x{rect[3]}' if rect else ''
            out = f'{out_dir}/{pic}{tagr}-{setting}.{EXT[setting]}'
            if os.path.exists(out):
                print(f'{job}: exists, skipped', flush=True)
                continue
            if BUDGET - (time.time() - t_lock) < 150:
                print(f'budget spent before {job}; stopping', flush=True)
                break
            if n > 0:
                good, why = ok_to_start(False)
                if not good:
                    print(f'conditions lost before {job}: {why}; stopping', flush=True)
                    break
            p = probe()
            tag = os.environ.get("QFK_HEAD_TAG", "head")
            exe = f'{S}/bin/{"base" if arm == "base" else tag}-export.exe'
            env = dict(os.environ)
            env.pop('STREHL_HDR_SHOULDER', None)
            if arm in ('channel', 'hue', 'hue-lum', 'hue-light'):
                env['STREHL_HDR_SHOULDER'] = arm
            cmd = [exe, MASTERS[pic], f'{S}/recipes/{pic}.json', f'{S}/settings/{setting}.json', out] + rect
            if arm == 'pair':
                # round 3, form A: today (left) and hue-light (right) in one HDR AVIF, by the lane's
                # ignored test qfk_pair (the export's own pixel path and coder; the switch unset)
                exe = f'{S}/bin/{tag}-tests.exe'
                env.update(QFK_MASTER=MASTERS[pic], QFK_RECIPE=f'{S}/recipes/{pic}.json',
                           QFK_SETTINGS=f'{S}/settings/{setting}.json', QFK_RECT=','.join(rect),
                           QFK_LEFT='channel', QFK_RIGHT='hue-light', QFK_GAP='8', QFK_OUT=out)
                cmd = [exe, 'qf_huekeep_pair_tests::qfk_pair', '--exact', '--ignored', '--nocapture',
                       '--test-threads=1']
            t = datetime.datetime.now()
            try:
                r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=180)
                code = r.returncode
            except subprocess.TimeoutExpired:
                print(f'{job}: hung over 180 s, killed; releasing', flush=True)
                if os.path.exists(out):
                    os.remove(out)
                break
            dt = (datetime.datetime.now() - t).seconds
            h = hashlib.sha256(open(out, 'rb').read()).hexdigest() if code == 0 else '-'
            line = (f'{t.isoformat(timespec="seconds")}\t{arm}{sfx}\t{pic}{tagr}\t{setting}\texit {code}\t{dt} s\t{h}\t'
                    f'{p}\t{os.path.basename(exe)}\tbatch')
            with open(f'{S}/logs/exports-ledger.tsv', 'a') as f:
                f.write(line + '\n')
            if code != 0:
                print(r.stderr[-2000:], flush=True)
            print(line, flush=True)
    finally:
        release(ticket)
        print(f'lock released {datetime.datetime.now().isoformat(timespec="seconds")}, held '
              f'{time.time() - t_lock:.0f} s', flush=True)


if __name__ == '__main__':
    main()
