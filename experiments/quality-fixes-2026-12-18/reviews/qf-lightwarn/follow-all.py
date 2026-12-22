"""Review of qf-lightwarn: the lane's checker (this review's build of 222f5b67b) on whole captures, read only.

    python -I follow-all.py <strehl.exe> <work dir> <capture> [<capture> ...]

`strehl follow` on each capture (below-normal priority, its own STREHL_CACHE_DIR and LOCALAPPDATA in <work>), the
journal kept as <work>/<capture>.journal.jsonl, its light line, peak memory and wall time in <work>/follow.jsonl.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir()) if p.is_file()]


def main():
    exe, work = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
    work.mkdir(parents=True, exist_ok=True)
    start = time.time()
    for cap in map(pathlib.Path, sys.argv[3:]):
        if time.time() - start > 500:  # the lock is given back within 15 minutes; run again for the rest
            print('more to do')
            break
        keep = work / (cap.name + '.journal.jsonl')
        if keep.exists():
            continue
        before, cache = listing(cap), work / ('cache-' + cap.name)
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
        env.update({'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(work / 'local')})
        t, peak = time.time(), 0
        with open(work / (cap.name + '.log'), 'w') as f:
            p = subprocess.Popen([exe, 'follow', str(cap), '--interval-ms', '200', '--idle-timeout-s', '120'], env=env,
                                 stdout=f, stderr=subprocess.STDOUT, creationflags=0x00004000)
            q = psutil.Process(p.pid)
            while p.poll() is None:
                try:
                    peak = max(peak, q.memory_info().private)
                except psutil.Error:
                    pass
                time.sleep(0.5)
        text = (work / (cap.name + '.log')).read_text(errors='replace').splitlines()
        js = sorted((cache / 'follow').glob('*.jsonl'))
        if js and p.returncode == 0:
            shutil.copyfile(js[0], keep)
        shutil.rmtree(cache, ignore_errors=True)
        rec = {'capture': cap.name, 'exit': p.returncode, 'wall_s': round(time.time() - t, 1),
               'peak_gb': round(peak / 2 ** 30, 2), 'unchanged': before == listing(cap),
               'light': [x for x in text if x.startswith('light ')][-1:]}
        with open(work / 'follow.jsonl', 'a') as f:
            f.write(json.dumps(rec) + '\n')
        print(json.dumps(rec), flush=True)
        assert rec['unchanged']


if __name__ == '__main__':
    main()
