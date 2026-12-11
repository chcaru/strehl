"""Reviewer: the one-plane render the lane saw hang. One arm, five-minute limit, under the GPU lock.

    python -I one_plane.py <arm> <cli exe> <capture> [KEY=VALUE ...]

Environment as the lane's p6/render.py (every STREHL_* / RAYON_* removed, then the desktop's render settings), plus
STREHL_FOLD_TRACE=1, a fresh STREHL_CACHE_DIR. Samples the child's CPU time and threads every 10 s. Stops only its
own child (and that child's own children) at 300 s.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

LOCK = pathlib.Path('C:/strehl-scratch/impl/locks/gpu.lock')
ROOT = pathlib.Path('C:/strehl-scratch/impl/p6-review/one')
LIMIT = 300

arm, cli, capture = sys.argv[1], sys.argv[2], sys.argv[3]
out = ROOT / arm
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
cache = out / 'cache'
cache.mkdir()
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1',
})
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    env[k] = v
cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(out / 'master.tiff')]
while True:
    try:
        LOCK.mkdir()
        break
    except FileExistsError:
        print('gpu.lock held: %s' % ((LOCK / 'owner.txt').read_text(errors='replace').strip() if (LOCK / 'owner.txt').exists() else '?'), flush=True)
        time.sleep(30)
samples = []
try:
    (LOCK / 'owner.txt').write_text('p6-review %s %s\n' % (arm, time.strftime('%Y-%m-%d %H:%M:%S')))
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('arm %s cli %s capture %s env %s\ncmd %s\n' % (arm, cli, capture, ' '.join(sys.argv[4:]), cmd))
        log.flush()
        t0 = time.time()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        ps = psutil.Process(p.pid)
        rc = None
        while rc is None:
            try:
                rc = p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                try:
                    c = ps.cpu_times()
                    samples.append((round(time.time() - t0, 1), round(c.user + c.system, 1), ps.num_threads(),
                                    round(ps.memory_info().rss / 2**30, 2)))
                except psutil.Error:
                    pass
                if time.time() - t0 > LIMIT:
                    for ch in ps.children(recursive=True):
                        ch.kill()
                    p.kill()
                    rc = 'killed at %d s (limit)' % LIMIT
                    p.wait()
        log.write('\nexit %s after %.1f s\n' % (rc, time.time() - t0))
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
shutil.rmtree(cache, ignore_errors=True)
(out / 'samples.txt').write_text('\n'.join('t=%s s cpu=%s s threads=%s rss=%s GiB' % s for s in samples) + '\n')
print(arm, rc, flush=True)
