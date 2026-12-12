"""Lane frame-blur, round 6: the check's time per plane, switch off / on before the cut / on after, on one replay.

Waits until no quiet flag, no Wow.exe, CPU under 15 % three times in a row; then replays n3 through `strehl follow`
(default worker threads, as the desktop runs it): off (the new build, switch unset), on with round 5's build, on
with this round's build; then the new build on one core (RAYON_NUM_THREADS=1) for the measure's CPU time. CPU load is
sampled before and after each replay. Per plane: the journal's `seconds` (the whole check) and `smear_seconds`.
"""
import json
import pathlib
import subprocess
import sys
import time

S = pathlib.Path('C:/strehl-scratch/impl/frame-blur')
REPLAY = 'C:/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts/r5_replay.py'
CAP = 'n3=C:/strehl-scratch/impl/rig/caps/night3/stack-1797078967033-12054'


def load():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "(Get-Counter '\\Processor(_Total)\\% Processor Time' -SampleInterval 2 -MaxSamples 3)"
                        ".CounterSamples | ForEach-Object { [math]::Round($_.CookedValue,1) }"],
                       capture_output=True, text=True)
    return [float(x) for x in r.stdout.split()]


def quiet():
    flag = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag').exists()
    wow = 'Wow.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe', '/NH'], capture_output=True,
                                      text=True).stdout
    lv = load()
    print(time.strftime('%H:%M:%S'), 'load', lv, 'wow', wow, 'flag', flag, flush=True)
    return (not flag) and (not wow) and lv and max(lv) < 15, lv


t0 = time.time()
while True:
    ok, lv = quiet()
    if ok:
        break
    if time.time() - t0 > float(sys.argv[1] if len(sys.argv) > 1 else 3000):
        sys.exit(3)
    time.sleep(20)
res = {}
for name, exe, mode, extra in (('on-after', 'strehl-after.exe', 'on', []), ('on-before', 'strehl-before.exe', 'on', []),
                               ('off', 'strehl-after.exe', 'off', []),
                               ('off-1core', 'strehl-after.exe', 'off', ['--threads', '1'])):
    before = load()
    out = S / 'timing6' / name
    subprocess.run([sys.executable, REPLAY, str(S / 'bin' / exe), str(out), mode, CAP] + extra, capture_output=True,
                   text=True)
    after = load()
    lines = [json.loads(l) for l in open(out / 'n3' / 'journal.jsonl')]
    sec = sorted(l['seconds'] for l in lines if 'seconds' in l)
    sm = sorted(l['smear_seconds'] for l in lines if 'smear_seconds' in l)
    q = lambda v, p: v[min(len(v) - 1, int(p * (len(v) - 1)))] if v else None
    res[name] = dict(load_before=before, load_after=after, planes=len(lines), check_median_s=q(sec, 0.5),
                     check_p90_s=q(sec, 0.9), check_max_s=sec[-1], smear_median_ms=q(sm, 0.5) and 1000 * q(sm, 0.5),
                     smear_p90_ms=q(sm, 0.9) and 1000 * q(sm, 0.9))
    print(name, json.dumps(res[name]), flush=True)
(S / 'timing6-run2.json').write_text(json.dumps(res, indent=1))
