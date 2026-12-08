"""Fixes lane, item 3: a first render with the device group checks verified against the CPU, and the
device memory the process holds over time (review 2026-12-07 section 3).

  python q13-verify.py <strehl.exe> <capture> <scratch-folder> [KEY=VALUE ...]

Every STREHL_* of the caller is removed; then STREHL_PIXEL_SHIFT=remosaic, a private STREHL_CACHE_DIR
under the scratch folder (emptied first: a first render, no group journal), STREHL_FOLD_TRACE=1,
STREHL_GROUP_CHECK_VERIFY=1 (every device check also made on the CPU, a difference fatal),
STREHL_GROUP_CHECK_PROFILE=1 (each check's steps; the slots' release), RAYON_NUM_THREADS=32 and
STREHL_PYRAMID_WORKERS=32, then the KEY=VALUE switches. Runs `strehl stack <capture> --merge pyramid
--srgb --out result.tiff --linear-master master.tiff`. Each console line is stamped with seconds since
the start; the strehl process's dedicated device memory (MiB, Windows' GPU Process Memory counter
through typeperf) is sampled every second.
Writes log.txt (stamped) and memory.tsv; prints the master's pixel hash, the journal line, the group
checks' last stamp, the release line, and the process's device memory at its peak, just before the
release and after it. Masters are deleted afterwards.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time

cli, capture, scratch = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
switches = [a.split('=', 1) for a in sys.argv[4:]]
scratch.mkdir(parents=True, exist_ok=True)
cache = scratch / 'cache'
shutil.rmtree(cache, ignore_errors=True)
cache.mkdir()
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1',
            'STREHL_GROUP_CHECK_VERIFY': '1', 'STREHL_GROUP_CHECK_PROFILE': '1',
            'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
env.update(dict(switches))
master, result = scratch / 'master.tiff', scratch / 'result.tiff'
cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master',
       str(master)]
t0 = time.time()
p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                     encoding='utf-8', errors='replace')
samples, done = [], threading.Event()


def sample():
    # nvidia-smi reports no per-process memory under WDDM; Windows' "GPU Process Memory" counter does
    # (dedicated bytes, summed over the process's adapters), once a second.
    # The counter's instance exists only once the process has opened the device: typeperf refuses it
    # before then, so it is started again until it runs.
    while not done.is_set():
        tp = subprocess.Popen(['typeperf', r'\GPU Process Memory(pid_%d*)\Dedicated Usage' % p.pid, '-si', '1'],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        for line in tp.stdout:
            if done.is_set():
                break
            cells = [c.strip('"') for c in line.strip().split('","')]
            if len(cells) < 2 or not cells[0][:2].isdigit():
                continue
            try:
                mib = sum(float(c) for c in cells[1:] if c) / 2**20
            except ValueError:
                continue
            samples.append((time.time() - t0, int(mib)))
        tp.kill()
        done.wait(1.0)


threading.Thread(target=sample, daemon=True).start()
lines = []
with open(scratch / 'log.txt', 'w', encoding='utf-8') as log:
    log.write('cmd: %s\nswitches: %s\n' % (' '.join(cmd), sys.argv[4:]))
    for line in p.stdout:
        stamped = '%8.2f %s' % (time.time() - t0, line.rstrip())
        lines.append(stamped)
        log.write(stamped + '\n')
code = p.wait()
done.set()
wall = time.time() - t0
with open(scratch / 'memory.tsv', 'w') as f:
    f.write('t_s\tmib\n')
    for t, m in samples:
        f.write('%.2f\t%d\n' % (t, m))
print('exit', code, 'wall %.1f s (not a timing: verify doubles every group check)' % wall)
checks = [l for l in lines if 'group check device (ms' in l]
release = [l for l in lines if 'let go' in l]
print('device group checks profiled:', len(checks))
if checks:
    print('  first at', checks[0][:8].strip(), 's, last at', checks[-1][:8].strip(), 's')
for l in release:
    print('release:', l)
for l in lines:
    if 'group journal' in l or 'group check    :' in l or 'panicked' in l:
        print(l)
peak = max(samples, key=lambda s: s[1]) if samples else (0, 0)
print('device memory peak %d MiB at %.1f s' % (peak[1], peak[0]))
if release:
    tr = float(release[0][:8])
    before = [m for t, m in samples if tr - 3.0 <= t < tr]
    after = [m for t, m in samples if tr + 0.5 <= t <= tr + 4.0]
    print('device memory just before the release %s MiB, after %s MiB' % (before[-3:], after[:3]))
if code == 0 and master.exists():
    import tifffile
    px = tifffile.imread(str(master))
    print('master pixels sha256', hashlib.sha256(px.tobytes()).hexdigest(), list(px.shape))
master.unlink(missing_ok=True)
result.unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
