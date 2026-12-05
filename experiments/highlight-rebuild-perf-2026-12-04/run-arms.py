"""Rule-51 arms for the 2026-12-04 highlight-rebuild speed-up: each arm under the bench
lock after a quiet-CPU wait, time-arm.py --keep, then decoded-array hashes of the
photograph and master (tifffile, shape|dtype|bytes); TIFFs deleted after hashing.
  python -I run-arms.py PLAN [PLAN...]"""
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psutil
import tifffile

ROOT = Path(r'C:\strehl-scratch\hlperf')
ARM = Path(__file__).resolve().parents[1] / 'timings-2026-11-29' / 'time-arm.py'
ENG = {'base': ROOT / 'strehl-base.exe', 'ref': ROOT / 'strehl-ref.exe', 'new': ROOT / 'strehl-new.exe'}
S = {'s29': 'stack-1795947971615-23060', 's28': 'stack-1795860804269-14989',
     's26': 'stack-1795713444768-14989', 'z': 'stack-1795433406862-8651'}

# (stack, engine, gpu)
PLANS = {
    'warm': [(s, e, 'auto') for s in ('s28', 's29') for e in ('base', 'ref', 'new')]
    + [(s, e, 'auto') for s in ('s26', 'z') for e in ('ref', 'new')],
    'gpu': [('s28', 'new', 'auto'), ('s28', 'ref', 'auto'), ('s28', 'new', 'auto'), ('s28', 'base', 'auto'),
            ('s29', 'new', 'auto'), ('s29', 'ref', 'auto'), ('s29', 'new', 'auto'), ('s29', 'base', 'auto'),
            ('s26', 'new', 'auto'), ('s26', 'ref', 'auto'),
            ('z', 'new', 'auto'), ('z', 'ref', 'auto')],
    'cpu': [('s28', 'new', 'off'), ('s28', 'ref', 'off'), ('s29', 'new', 'off'), ('s29', 'ref', 'off')],
}


def pixels(path):
    if not path.exists():
        return None
    a = tifffile.imread(path)
    h = hashlib.sha256(f'{a.shape}|{a.dtype}'.encode())
    h.update(a.tobytes())
    return h.hexdigest()[:16]


def quiet(limit=8.0, tries=60):
    load = None
    for _ in range(tries):
        load = psutil.cpu_percent(interval=3.0)
        if load < limit:
            break
    return load


def lock():
    d = Path(r'C:\strehl-scratch\bench.lock')
    while True:
        try:
            d.mkdir()
            (d / 'owner').write_text('orchestrator highlight-rebuild arms')
            return d
        except FileExistsError:
            time.sleep(5)


def run(plan):
    for i, (s, e, gpu) in enumerate(PLANS[plan]):
        cache = ROOT / f'cache-{s}'
        label = f'{plan}-{i:02d}-{s}-{e}-{gpu}'
        out = ROOT / 'arms' / label
        if out.exists():
            shutil.rmtree(out)
        d = lock()
        try:
            load = quiet()
            args = [sys.executable, '-I', str(ARM), str(ENG[e]), f'D:\\StrehlCaptures\\{S[s]}', str(out),
                    '--label', label, '--gpu', gpu, '--cache', str(cache), '--keep']
            r = subprocess.run(args, capture_output=True, text=True)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        if r.returncode != 0:
            print(json.dumps(dict(label=label, error=r.stdout[-2000:] + r.stderr[-2000:])), flush=True)
            continue
        rec = json.loads(r.stdout.strip().splitlines()[-1])
        rec.update(stack=s, eng=e, quiet_wait_load=load,
                   photo_px=pixels(out / 'result.partial.tiff'), master_px=pixels(out / 'master.partial.tiff'))
        for f in out.glob('*.tiff'):
            f.unlink()
        with (Path(__file__).parent / 'arms.jsonl').open('a') as f:
            f.write(json.dumps(rec) + '\n')
        print(f"{label:34s} wall {rec['wall_s']:7.1f} s  before {rec['host_load_before_pct']:4.1f} %  "
              f"other {rec['host_other_mean_pct']} %  px {rec['photo_px']} {rec['master_px']}", flush=True)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        run(p)
