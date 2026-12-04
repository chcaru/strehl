"""Rule-51 arms for the 2026-12-04 round (refused highlight groups rebuilt, the exposure
ladder): each arm under the bench lock after a quiet-CPU wait, time-arm.py --keep, then
decoded-array hashes of the photograph and master (tifffile, shape|dtype|bytes), TIFFs
deleted unless the plan keeps them (--keep-tiffs for crops).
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

ROOT = Path(r'C:\strehl-scratch\ladder')
ARM = Path(__file__).resolve().parents[1] / 'timings-2026-11-29' / 'time-arm.py'
ENG = {'ref': ROOT / 'strehl-ref.exe', 'l1': ROOT / 'strehl-l1.exe', 'l2': ROOT / 'strehl-l2.exe', 'l3': ROOT / 'strehl-l3.exe', 'l4': ROOT / 'strehl-l4.exe'}
S = {'s29': 'stack-1795947971615-23060', 's28': 'stack-1795860804269-14989',
     's26': 'stack-1795713444768-14989', 'z': 'stack-1795433406862-8651'}
GATED = 'STREHL_PIXEL_SHIFT_ASSEMBLY=gated'
LOFF = 'STREHL_HIGHLIGHT_LADDER=off'
REPORT = 'STREHL_HIGHLIGHT_REPORT='
CHK = 'STREHL_REFERENCE_CHECK=1'

# (stack, engine, gpu, env, keep tiffs)
PLANS = {
    'warm': [('s28', 'ref', 'auto', [], False), ('s28', 'l1', 'auto', [], False),
             ('s29', 'ref', 'auto', [], False), ('s29', 'l1', 'auto', [], False),
             ('s26', 'ref', 'auto', [], False), ('s26', 'l1', 'auto', [], False),
             ('z', 'ref', 'auto', [], False), ('z', 'l1', 'auto', [], False)],
    'gpu': [('s28', 'ref', 'auto', [], True), ('s28', 'l1', 'auto', [], True),
            ('s28', 'l1', 'auto', [], False), ('s28', 'ref', 'auto', [], False),
            ('s28', 'l1', 'auto', [GATED], False),
            ('s29', 'ref', 'auto', [], True), ('s29', 'l1', 'auto', [], True),
            ('s29', 'l1', 'auto', [], False), ('s29', 'ref', 'auto', [], False),
            ('s26', 'ref', 'auto', [], False), ('s26', 'l1', 'auto', [], False),
            ('s26', 'l1', 'auto', [], False), ('s26', 'ref', 'auto', [], False),
            ('z', 'ref', 'auto', [], False), ('z', 'l1', 'auto', [], False)],
    'l2': [('s28', 'l2', 'auto', [CHK], False), ('s29', 'l2', 'auto', [CHK], False),
           ('s28', 'l2', 'auto', [], False), ('s28', 'ref', 'auto', [], False), ('s28', 'l2', 'auto', [], False),
           ('s29', 'l2', 'auto', [], False), ('s29', 'ref', 'auto', [], False), ('s29', 'l2', 'auto', [], False),
           ('s28', 'l2', 'off', [], False), ('s29', 'l2', 'off', [], False)],
    'l3': [('s29', 'l3', 'auto', [CHK], True), ('s28', 'l3', 'auto', [], True),
           ('s29', 'l3', 'auto', [], False), ('s28', 'l3', 'auto', [], False),
           ('s26', 'l3', 'auto', [], False), ('s29', 'l3', 'off', [], False)],
    'weights': [('s29', 'l4', 'auto', [], False), ('s29', 'l4', 'auto', ['STREHL_HIGHLIGHT_REBUILD_FIELDS=measure'], False),
                ('s28', 'l4', 'auto', [], False), ('s28', 'l4', 'auto', ['STREHL_HIGHLIGHT_REBUILD_FIELDS=measure'], False)],
    'final': [('s28', 'l4', 'auto', [], False), ('s28', 'ref', 'auto', [], False), ('s28', 'l4', 'auto', [], False),
              ('s29', 'l4', 'auto', [], False), ('s29', 'ref', 'auto', [], False), ('s29', 'l4', 'auto', [], False),
              ('s26', 'l4', 'auto', [], False), ('s26', 'ref', 'auto', [], False),
              ('z', 'l4', 'auto', [], False),
              ('s28', 'l4', 'off', [], False), ('s29', 'l4', 'off', [], False)],
    'cpu': [('s28', 'l1', 'off', [], False), ('s28', 'ref', 'off', [], False),
            ('s29', 'l1', 'off', [], False), ('s29', 'ref', 'off', [], False)],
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
            (d / 'owner').write_text('orchestrator ladder arms')
            return d
        except FileExistsError:
            time.sleep(5)


def run(plan):
    for i, (s, e, gpu, env, keep) in enumerate(PLANS[plan]):
        cache = ROOT / f'cache-{s}-{"l1" if e.startswith("l") else e}'
        tag = '+'.join(x.split('=', 1)[0].removeprefix('STREHL_').lower() + '=' + x.split('=', 1)[1]
                       for x in env) or 'default'
        label = f'{plan}-{i:02d}-{s}-{e}-{gpu}-{tag}'
        out = ROOT / 'runs' / label
        if out.exists():
            shutil.rmtree(out)
        report = out.with_suffix('.fusion.jsonl')
        d = lock()
        try:
            load = quiet()
            args = [sys.executable, '-I', str(ARM), str(ENG[e]), f'D:\\StrehlCaptures\\{S[s]}', str(out),
                    '--label', label, '--gpu', gpu, '--cache', str(cache), '--keep',
                    '--env', REPORT + str(report)]
            for x in env:
                args += ['--env', x]
            r = subprocess.run(args, capture_output=True, text=True)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        if r.returncode != 0:
            print(json.dumps(dict(label=label, error=r.stdout[-2000:] + r.stderr[-2000:])), flush=True)
            continue
        rec = json.loads(r.stdout.strip().splitlines()[-1])
        rec.update(stack=s, eng=e, quiet_wait_load=load,
                   photo_px=pixels(out / 'result.partial.tiff'), master_px=pixels(out / 'master.partial.tiff'))
        if not keep:
            for f in out.glob('*.tiff'):
                f.unlink()
        with (ROOT / 'arms.jsonl').open('a') as f:
            f.write(json.dumps(rec) + '\n')
        print(f"{label:60s} wall {rec['wall_s']:7.1f} s  before {rec['host_load_before_pct']:4.1f} %  "
              f"other {rec['host_other_mean_pct']} %  px {rec['photo_px']} {rec['master_px']}", flush=True)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        run(p)
