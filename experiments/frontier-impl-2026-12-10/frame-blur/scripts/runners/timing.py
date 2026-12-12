"""Lane frame-blur, round 5: the smear measure's cost per plane, single-threaded, on a quiet machine.

Waits (up to --wait seconds) until: no quiet.flag, no Wow.exe, and the machine's CPU load under 15 % in three samples
in a row; then replays n3 through `strehl follow` with STREHL_FOLLOW_SMEAR=on and RAYON_NUM_THREADS=1 (so the
per-plane `smear_seconds` is one core's time), sampling the CPU load before and after. Exit 3 when it gave up waiting.
"""
import json
import pathlib
import subprocess
import sys
import time

WAIT = float(sys.argv[1]) if len(sys.argv) > 1 else 540
OUT = pathlib.Path('C:/strehl-scratch/impl/frame-blur/timing')


def load():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "(Get-Counter '\\Processor(_Total)\\% Processor Time' -SampleInterval 2 -MaxSamples 3)"
                        ".CounterSamples | ForEach-Object { [math]::Round($_.CookedValue,1) }"],
                       capture_output=True, text=True)
    return [float(x) for x in r.stdout.split()]


def wow():
    return 'Wow.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe', '/NH'], capture_output=True,
                                       text=True).stdout


t0 = time.time()
while True:
    flag = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag').exists()
    lv = load()
    w = wow()
    print(time.strftime('%H:%M:%S'), 'load', lv, 'wow', w, 'quiet.flag', flag, flush=True)
    if not flag and not w and lv and max(lv) < 15:
        break
    if time.time() - t0 > WAIT:
        sys.exit(3)
    time.sleep(20)
before = lv
procs = subprocess.run(['tasklist', '/NH'], capture_output=True, text=True).stdout
heavy = [l.split()[0] for l in procs.splitlines() if l and l.split()[0].lower() in
         ('cargo.exe', 'rustc.exe', 'strehl.exe', 'strehl-t.exe', 'strehl-m.exe', 'clippy-driver.exe')]
r = subprocess.run([sys.executable, 'C:/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/'
                    'scripts/r5_replay.py', 'C:/strehl-scratch/impl/frame-blur/bin/strehl-r5.exe', str(OUT), 'on',
                    'n3=C:/strehl-scratch/impl/rig/caps/night3/stack-1797078967033-12054', '--threads', '1'],
                   capture_output=True, text=True)
after = load()
lines = [json.loads(l) for l in open(OUT / 'n3' / 'journal.jsonl')]
sm = sorted(l['smear_seconds'] for l in lines if 'smear_seconds' in l)
ck = sorted(l['seconds'] for l in lines if 'seconds' in l and 'smear_seconds' in l)
res = dict(load_before=before, load_after=after, heavy_processes_at_start=heavy, replay=r.stdout.strip(),
           smear_seconds=sm, median_ms=1000 * sm[len(sm) // 2], p90_ms=1000 * sm[int(0.9 * (len(sm) - 1))],
           min_ms=1000 * sm[0], max_ms=1000 * sm[-1], check_seconds_median=ck[len(ck) // 2],
           share_of_check=sm[len(sm) // 2] / ck[len(ck) // 2])
(OUT / 'timing.json').write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != 'smear_seconds'}, indent=1))
