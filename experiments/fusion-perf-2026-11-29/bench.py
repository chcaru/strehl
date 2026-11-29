"""Run one time-arm.py arm under the shared benchmark lock, then hash the decoded
pixel arrays of its TIFFs (file hashes differ across builds: the TIFF carries the
build stamp).

  python -I bench.py ENGINE SOURCE OUT_DIR --label L --gpu auto|off --cache DIR
         [--env K=V ...] [--keep-tiffs]
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import tifffile

LOCK = Path(r'C:\strehl-scratch\bench.lock')
TIME_ARM = Path(r'C:\strehl-scratch\wt-fusion\experiments\timings-2026-11-29\time-arm.py')


def take_lock():
    while True:
        try:
            LOCK.mkdir()
            (LOCK / 'owner.txt').write_text(f'fusion-perf agent pid {os.getpid()} {time.ctime()}\n')
            return
        except FileExistsError:
            age = time.time() - LOCK.stat().st_mtime
            if age > 20 * 60:
                print(f'stale lock ({age:.0f} s): removing', flush=True)
                for f in LOCK.glob('*'):
                    f.unlink()
                LOCK.rmdir()
                continue
            print('lock held; waiting', flush=True)
            time.sleep(15)


def drop_lock():
    for f in LOCK.glob('*'):
        f.unlink()
    LOCK.rmdir()


def pixhash(path):
    a = tifffile.imread(path)
    h = hashlib.sha256()
    h.update(f'{a.shape}|{a.dtype}'.encode())
    h.update(a.tobytes())
    return h.hexdigest(), list(a.shape), str(a.dtype)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('engine')
    p.add_argument('source')
    p.add_argument('out')
    p.add_argument('--label', required=True)
    p.add_argument('--gpu', required=True)
    p.add_argument('--cache', required=True)
    p.add_argument('--env', action='append', default=[])
    p.add_argument('--keep-tiffs', action='store_true')
    a = p.parse_args()
    cmd = [sys.executable, '-I', str(TIME_ARM), a.engine, a.source, a.out, '--label', a.label,
           '--gpu', a.gpu, '--cache', a.cache, '--keep']
    for e in a.env:
        cmd += ['--env', e]
    import psutil
    take_lock()
    peak = 0
    cpu_s = 0.0
    try:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        so = open(str(a.out) + '.arm-out', 'w+')
        se = open(str(a.out) + '.arm-err', 'w+')
        child = subprocess.Popen(cmd, stdout=so, stderr=se, text=True)
        me = psutil.Process(child.pid)
        while child.poll() is None:
            try:
                for c in me.children(recursive=True):
                    if c.name().lower().startswith('strehl'):
                        peak = max(peak, c.memory_info().peak_wset)
                        t = c.cpu_times()
                        cpu_s = t.user + t.system
            except psutil.Error:
                pass
            time.sleep(0.5)
        child.wait()
        so.seek(0)
        se.seek(0)
        out, err = so.read(), se.read()
        so.close()
        se.close()
    finally:
        drop_lock()
    sys.stderr.write(err)
    assert child.returncode == 0, child.returncode
    rec = json.loads(out.strip().splitlines()[-1])
    rec['peak_wset_gb'] = round(peak / 1e9, 2)
    rec['cpu_s_last_seen'] = round(cpu_s, 1)
    out = Path(a.out)
    for name in ('result.partial.tiff', 'master.partial.tiff'):
        f = out / name
        if f.exists():
            rec[name + '.pixels'] = pixhash(f)
            if not a.keep_tiffs:
                f.unlink()
    log = (out / 'render.log').read_text(encoding='utf-8', errors='replace').splitlines()
    rec['trace'] = [l for l in log if l.startswith('fold trace') or l.startswith('                  ')
                    or l.startswith('folded') or l.startswith('total') or l.startswith('highlights      : 1')
                    or l.startswith('highlights      : 2') or 'planes fused' in l]
    del rec['stage_lines']
    with (Path(__file__).parent.parent / 'bench.jsonl').open('a') as f:
        f.write(json.dumps(rec) + '\n')
    print(json.dumps({k: rec[k] for k in ('label', 'wall_s', 'host_other_mean_pct', 'peak_wset_gb', 'cpu_s_last_seen')}
                     | {k: v[0][:16] for k, v in rec.items() if k.endswith('.pixels')}))
    print('\n'.join(rec['trace']))


if __name__ == '__main__':
    main()
