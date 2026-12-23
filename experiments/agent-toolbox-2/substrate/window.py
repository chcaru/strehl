"""Probe: an agent's own code beside the engine, with no copy and no call for each question.

    python -B window.py <folder for a 1 GB scratch file>

One process holds an array in named shared memory. Another opens it (a) to read and (b) copy-on-write: it may
write anywhere, the holder's memory never changes, and the difference between the two views is the edit.
Asked: how long to open, to read a place, to see what was edited, and what a call through a pipe costs instead.
The write set is found by comparing pages, and is held against the pages really written. The PC is shared, so
times are for orientation.
"""
import json
import mmap
import subprocess
import sys
import time

import numpy as np

N = 1 << 28                      # 256 M values, 1 GB
W = 16384
NAME = 'strehl-tb2-window-probe'
CHILD = r'''
import mmap, sys, time, json
import numpy as np
t = time.perf_counter()
ro = np.frombuffer(mmap.mmap(-1, %d * 4, tagname=%r, access=mmap.ACCESS_READ), np.float32).reshape(-1, %d)
cw = np.frombuffer(mmap.mmap(-1, %d * 4, tagname=%r, access=mmap.ACCESS_COPY), np.float32).reshape(-1, %d)
o = {'open_both_ms': 1e3 * (time.perf_counter() - t)}
t = time.perf_counter()
for i in range(10000):
    v = ro[(i * 7919) %% ro.shape[0], (i * 104729) %% ro.shape[1]]
o['read_one_value_us'] = 1e6 * (time.perf_counter() - t) / 10000
t = time.perf_counter(); s = float(ro[3000:4024, 5000:6024].mean()); o['mean_of_1024_square_ms'] = 1e3 * (time.perf_counter() - t)
t = time.perf_counter(); cw[7000:7512, 9000:9512] *= 1.25; o['edit_512_square_ms'] = 1e3 * (time.perf_counter() - t)
t = time.perf_counter()
a, b = ro.reshape(-1, 1024).view(np.uint64), cw.reshape(-1, 1024).view(np.uint64)
pages = np.flatnonzero((a != b).any(1)); o['find_the_edit_in_1_GB_ms'] = 1e3 * (time.perf_counter() - t)
want = np.unique((np.arange(7000, 7512)[:, None] * %d + np.arange(9000, 9512)[None]) // 1024)
o['pages_found'], o['pages_written'] = len(pages), len(want)
o['same_pages'] = bool(np.array_equal(pages, want))
o['holder_unchanged_as_seen_by_child'] = float(ro[7100, 9100])
o['edited_value'] = float(cw[7100, 9100])
print(json.dumps(o), flush=True)
for line in sys.stdin:           # a question by pipe, for comparison
    y, x = map(int, line.split()); print(float(ro[y, x]), flush=True)
''' % (N, NAME, W, N, NAME, W, W)

m = mmap.mmap(-1, N * 4, tagname=NAME)
a = np.frombuffer(m, np.float32).reshape(-1, W)
a[:] = np.arange(W, dtype=np.float32)[None] + 1
p = subprocess.Popen([sys.executable, '-B', '-c', CHILD], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
o = json.loads(p.stdout.readline())
t = time.perf_counter()
for i in range(2000):
    p.stdin.write('%d %d\n' % (i, i)); p.stdin.flush(); p.stdout.readline()
o['one_question_by_pipe_us'] = 1e6 * (time.perf_counter() - t) / 2000
p.stdin.close(); p.wait()
o['holder_value_after'] = float(a[7100, 9100])
print(json.dumps(o, indent=1))
assert o['same_pages'] and o['holder_value_after'] == o['holder_unchanged_as_seen_by_child'] != o['edited_value']
del a
