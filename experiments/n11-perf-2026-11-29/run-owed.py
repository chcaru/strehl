"""Owed rule-51 arms for the N11 and fusion speed-ups (2026-11-29, idle PC).
Each arm: bench lock, wait for a quiet CPU, time-arm.py --keep, then decoded-array hashes of
the photograph and master (tifffile, shape|dtype|bytes), TIFFs deleted.
  python -I run-owed.py PLAN   (PLAN = one of the lists below, or 'all')"""
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psutil
import tifffile

ROOT = Path(r'C:\strehl-scratch\owed')
ARM = Path(r'C:\dev\blog\death-of-software\projects\strehl\experiments\timings-2026-11-29\time-arm.py')
ENG = {'ref': ROOT / 'strehl-ref.exe', 'new': ROOT / 'strehl-new.exe', 'n2': ROOT / 'strehl-n2.exe',
       'n3': ROOT / 'strehl-n3.exe', 'n4': ROOT / 'strehl-n4.exe', 'n5': ROOT / 'strehl-n5.exe'}
CHK = 'STREHL_REFERENCE_CHECK=1'
S = {'s29': 'stack-1795947971615-23060', 's28': 'stack-1795860804269-14989',
     's26': 'stack-1795713444768-14989', 'z': 'stack-1795433406862-8651'}
OFF = 'STREHL_HIGHLIGHT_FUSION=off'
REF = 'STREHL_PIXEL_SHIFT_ASSEMBLY=refused'
ONE = 'STREHL_HIGHLIGHT_WARM=one-thread'

# (stack, engine, gpu, env list, pre) ; pre 'fresh-fields' deletes the cache's N11 fields journal
PLANS = {
    's29gpu': [
        ('s29', 'ref', 'auto', [], 'warm'), ('s29', 'new', 'auto', [], 'warm'),
        ('s29', 'ref', 'auto', [], ''), ('s29', 'new', 'auto', [], ''),
        ('s29', 'new', 'auto', [], ''), ('s29', 'ref', 'auto', [], ''),
        ('s29', 'new', 'auto', [OFF], ''), ('s29', 'ref', 'auto', [OFF], ''), ('s29', 'new', 'auto', [OFF], ''),
        ('s29', 'new', 'auto', [ONE], ''), ('s29', 'new', 'auto', [ONE], ''),
        ('s29', 'new', 'auto', [REF], 'fresh-fields'), ('s29', 'ref', 'auto', [REF], ''),
        ('s29', 'new', 'auto', [REF], ''), ('s29', 'new', 'auto', [REF], ''), ('s29', 'ref', 'auto', [REF], ''),
    ],
    's29cpu': [
        ('s29', 'new', 'off', [], ''), ('s29', 'ref', 'off', [], ''), ('s29', 'new', 'off', [OFF], ''),
        ('s29', 'new', 'off', [REF], ''), ('s29', 'ref', 'off', [REF], ''),
    ],
    's28gpu': [
        ('s28', 'ref', 'auto', [], 'warm'), ('s28', 'new', 'auto', [], 'warm'),
        ('s28', 'ref', 'auto', [], ''), ('s28', 'new', 'auto', [], ''),
        ('s28', 'new', 'auto', [], ''), ('s28', 'ref', 'auto', [], ''),
        ('s28', 'new', 'auto', [OFF], ''),
        ('s28', 'new', 'auto', [REF], 'fresh-fields'), ('s28', 'ref', 'auto', [REF], ''),
        ('s28', 'new', 'auto', [REF], ''), ('s28', 'new', 'auto', [REF], ''), ('s28', 'ref', 'auto', [REF], ''),
    ],
    's28cpu': [
        ('s28', 'new', 'off', [], ''), ('s28', 'ref', 'off', [], ''),
        ('s28', 'new', 'off', [REF], ''), ('s28', 'ref', 'off', [REF], ''),
    ],
    'zero': [
        ('s26', 'new', 'auto', [], 'warm'), ('s26', 'ref', 'auto', [], 'warm'),
        ('s26', 'new', 'auto', [], ''), ('s26', 'new', 'auto', [REF], ''), ('s26', 'ref', 'auto', [], ''),
        ('z', 'new', 'auto', [], 'warm'), ('z', 'ref', 'auto', [], 'warm'),
        ('z', 'new', 'auto', [], ''), ('z', 'ref', 'auto', [], ''),
    ],
}
PLANS['n2check'] = [('s29', 'n2', 'auto', [REF, CHK], ''), ('s28', 'n2', 'off', [REF, CHK], '')]
PLANS['n2time'] = [
    ('s29', 'new', 'auto', [REF], ''), ('s29', 'n2', 'auto', [REF], ''),
    ('s29', 'n2', 'auto', [REF], ''), ('s29', 'new', 'auto', [REF], ''),
    ('s28', 'n2', 'auto', [REF], ''), ('s28', 'n2', 'auto', [], ''),
]
PLANS['slots'] = [
    ('s29', 'n3', 'auto', [REF], ''),
    ('s29', 'n3', 'auto', [REF, 'STREHL_N11_SLOTS=1'], ''),
    ('s29', 'n3', 'auto', [REF, 'STREHL_N11_SLOTS=4'], ''),
    ('s29', 'n3', 'auto', [REF, 'STREHL_N11_SLOTS=8'], ''),
    ('s29', 'n3', 'auto', [REF, 'STREHL_N11_SLOTS=16', 'STREHL_N11_POOL=one'], ''),
    ('s29', 'n3', 'auto', [REF, 'STREHL_N11_SLOTS=4', 'STREHL_N11_POOL=one'], ''),
    ('s29', 'n3', 'auto', [], ''),
]
PLANS['n4'] = [('s29', 'n4', 'auto', [REF], ''), ('s29', 'n3', 'auto', [REF], ''),
               ('s29', 'n4', 'auto', [REF], '')]
GATED = 'STREHL_PIXEL_SHIFT_ASSEMBLY=gated'
PLANS['final'] = [
    ('s29', 'n5', 'auto', [], ''), ('s29', 'n5', 'auto', [GATED], ''), ('s29', 'n5', 'auto', [], ''),
    ('s28', 'n5', 'auto', [], ''), ('s28', 'n5', 'auto', [GATED], ''), ('s28', 'n5', 'auto', [], ''),
    ('s26', 'n5', 'auto', [], ''), ('z', 'n5', 'auto', [], ''),
    ('s29', 'n5', 'auto', [], 'fresh-fields'),
    ('s29', 'n5', 'off', [], ''), ('s28', 'n5', 'off', [], ''),
]
PLANS['owed2'] = [
    ('z', 'n5', 'auto', [], ''), ('z', 'n5', 'auto', [GATED], ''), ('z', 'n5', 'auto', [], ''),
    ('s29', 'n5', 'off', [], ''), ('s29', 'n5', 'off', [GATED], ''),
    ('s28', 'n5', 'off', [], ''), ('s28', 'n5', 'off', [GATED], ''),
    ('s29', 'n5', 'off', [], ''), ('s28', 'n5', 'off', [], ''),
]
ORDER = ['s29gpu', 's28gpu', 'zero', 's29cpu', 's28cpu']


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
            (d / 'owner').write_text('orchestrator owed arms')
            return d
        except FileExistsError:
            time.sleep(5)


def run(plan):
    for i, (s, e, gpu, env, pre) in enumerate(PLANS[plan]):
        cache = ROOT / f'cache-{s}-{"new" if e.startswith("n") else e}'
        if pre == 'fresh-fields':
            for f in (cache / 'groups').glob('*.fields.jsonl'):
                f.unlink()
        tag = '+'.join(x.split('=', 1)[0].removeprefix('STREHL_').lower() + '=' + x.split('=', 1)[1] for x in env) or 'default'
        label = f'{plan}-{i:02d}-{s}-{e}-{gpu}-{tag}' + (f'-{pre}' if pre else '')
        out = ROOT / 'runs' / label
        if out.exists():
            shutil.rmtree(out)
        d = lock()
        try:
            load = quiet()
            args = [sys.executable, '-I', str(ARM), str(ENG[e]), f'D:\\StrehlCaptures\\{S[s]}', str(out),
                    '--label', label, '--gpu', gpu, '--cache', str(cache), '--keep']
            for x in env:
                args += ['--env', x]
            r = subprocess.run(args, capture_output=True, text=True)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        if r.returncode != 0:
            print(json.dumps(dict(label=label, error=r.stdout[-2000:] + r.stderr[-2000:])), flush=True)
            continue
        rec = json.loads(r.stdout.strip().splitlines()[-1])
        rec.update(stack=s, eng=e, pre=pre, quiet_wait_load=load,
                   photo_px=pixels(out / 'result.partial.tiff'), master_px=pixels(out / 'master.partial.tiff'))
        for f in out.glob('*.tiff'):
            f.unlink()
        with (ROOT / 'owed.jsonl').open('a') as f:
            f.write(json.dumps(rec) + '\n')
        print(f"{label:60s} wall {rec['wall_s']:7.1f} s  before {rec['host_load_before_pct']:4.1f} %  "
              f"other {rec['host_other_mean_pct']} %  px {rec['photo_px']} {rec['master_px']}", flush=True)


if __name__ == '__main__':
    for p in (ORDER if sys.argv[1] == 'all' else sys.argv[1:]):
        run(p)
