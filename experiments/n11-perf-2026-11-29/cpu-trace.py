"""Run one desktop-shaped render and record total CPU % every 0.5 s plus the render log's
stage lines with their arrival times, to see whether the main pass saturates the CPU.
  python -I cpu-trace.py ENGINE STACK OUT CACHE [K=V ...]"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil

engine, stack, out, cache = sys.argv[1:5]
extra = sys.argv[5:]
out = Path(out)
out.mkdir(parents=True, exist_ok=False)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env.update(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD='auto', STREHL_TEMPORAL_ENERGY='off', STREHL_FOLD_TRACE='1',
           STREHL_CACHE_DIR=cache, STREHL_PIXEL_SHIFT='remosaic')
env.update(kv.split('=', 1) for kv in extra)
cmd = [engine, 'stack', stack, '--merge', 'pyramid', '--srgb', '--out', str(out / 'r.tiff'),
       '--linear-master', str(out / 'm.tiff')]
t0 = time.perf_counter()
p = subprocess.Popen(cmd, env=env, cwd=out, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     stdin=subprocess.DEVNULL, text=True, encoding='utf-8', errors='replace')
events = []


def read():
    log = open(out / 'render.log', 'w', encoding='utf-8')
    for line in p.stdout:
        log.write(f'{time.perf_counter() - t0:8.2f} {line}')
        if line.startswith(('folded', 'total', 'reference tiles', 'STREHL_UI_PROGRESS event=stage')):
            events.append((round(time.perf_counter() - t0, 1), line.strip()[:100]))


th = threading.Thread(target=read)
th.start()
samples = []
psutil.cpu_percent(interval=None)
proc = psutil.Process(p.pid)
cpu_s = []
while p.poll() is None:
    samples.append((round(time.perf_counter() - t0, 1), psutil.cpu_percent(interval=0.5)))
    try:
        c = proc.cpu_times()
        cpu_s.append((round(time.perf_counter() - t0, 1), round(c.user + c.system, 1)))
    except psutil.Error:
        pass
print('process cpu seconds by time:', cpu_s[::10], 'last', cpu_s[-1:])
th.join()
for f in out.glob('*.tiff'):
    f.unlink()
json.dump(dict(samples=samples, events=events), open(out / 'trace.json', 'w'))
for t, e in events:
    print(t, e)
# CPU by 5 s window
for k in range(0, int(samples[-1][0]) + 1, 5):
    w = [c for t, c in samples if k <= t < k + 5]
    if w:
        print(f'{k:4d}-{k + 5:<4d} cpu {sum(w) / len(w):5.1f} %')
