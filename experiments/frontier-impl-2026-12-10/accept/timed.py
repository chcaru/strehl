"""Part B: timed default renders, before against after, interleaved, with the host's load per run.

    python -I timed.py <out dir> <schedule file>

The schedule file has one run a line: `<name> <before|after> <capture> [KEY=VALUE ...]`. The GPU lock
(C:/strehl-scratch/impl/locks/gpu.lock) must be free at the start; it is taken once and held for the whole schedule,
then released (also on failure). Before each run: the PC's time since the last keyboard or mouse input
(GetLastInputInfo) must be at least 10 minutes and Wow.exe must not be running, else the schedule stops and says why.

Each run is render.py's environment (the desktop's defaults, a fresh STREHL_CACHE_DIR, so each run solves its
own warp map) plus STREHL_FOLD_TRACE=1, on the binaries named below. Recorded per run (`runs.jsonl`): wall time;
the fold trace's per-pass "s of fold" lines and the summary `total` lines; the host's load: system-wide busy CPU
over the run, this render's own CPU, and the other processes' CPU (busy minus the render's), the busiest other
processes by CPU seconds, and memory available at the start; idle time before the run. Outputs are deleted after
each run (the log is kept).
"""
import ctypes
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import psutil

LOCK = pathlib.Path('C:/strehl-scratch/impl/locks/gpu.lock')
BIN = {'before': 'C:/strehl-scratch/impl/accept/bin/before/strehl.exe',
       'after': 'C:/strehl-scratch/impl/accept/bin/after-final/strehl.exe',
       # Follow-up: the after tree with experiment switches, and with a fix.
       'exp': 'C:/strehl-scratch/impl/accept/bin/exp/strehl.exe',
       'fix': 'C:/strehl-scratch/impl/accept/bin/fix/strehl.exe'}
out_root, schedule = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out_root.mkdir(parents=True, exist_ok=True)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]


def idle_seconds():
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(lii)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
    return (ctypes.windll.kernel32.GetTickCount() - lii.dwTime) / 1000.0


def wow_running():
    return any((p.info['name'] or '').lower() == 'wow.exe' for p in psutil.process_iter(['name']))


def env_for(capture, out, cache, extra):
    manifest = json.loads((pathlib.Path(capture) / 'manifest.json').read_text())
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_DEPTH_MAP': 'on',
        'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1'})
    if (manifest.get('pixel_shift_shots') or 0) >= 4:
        env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                    'STREHL_RESTORE_GLINTS': 'carry'})
    for kv in extra:
        k, v = kv.split('=', 1)
        env[k] = v
    return env


def cpu_busy():
    t = psutil.cpu_times()
    return t.user + t.system + getattr(t, 'interrupt', 0) + getattr(t, 'dpc', 0)


def proc_cpu():
    out = {}
    for p in psutil.process_iter(['pid', 'name']):
        try:
            c = p.cpu_times()
            out[p.info['pid']] = (p.info['name'], c.user + c.system)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return out


if LOCK.exists():
    print('GPU lock held by someone else:', (LOCK / 'owner.txt').read_text() if (LOCK / 'owner.txt').exists() else '?')
    sys.exit(3)
LOCK.mkdir()
status = 'complete'
try:
    (LOCK / 'owner.txt').write_text('accept part B timings %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    for line in schedule.read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        name, side, capture, *extra = line.split()
        idle = idle_seconds()
        if idle < 600 or wow_running():
            status = 'stopped before %s: idle %.0f s, Wow.exe %s' % (name, idle, wow_running())
            print(status, flush=True)
            break
        out = out_root / name
        if out.exists():
            shutil.rmtree(out)
        out.mkdir()
        cache = out_root / (name + '.cache')
        if cache.exists():
            shutil.rmtree(cache)
        cache.mkdir()
        env = env_for(capture, out, cache, extra)
        cmd = [BIN[side], 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
               '--linear-master', str(out / 'master.tiff')]
        mem0 = psutil.virtual_memory().available
        busy0, procs0, t0 = cpu_busy(), proc_cpu(), time.time()
        with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
            proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
            ps = psutil.Process(proc.pid)
            child_cpu = 0.0
            while proc.poll() is None:
                try:
                    c = ps.cpu_times()
                    child_cpu = c.user + c.system
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
                time.sleep(0.5)
            rc = proc.returncode
        wall = time.time() - t0
        busy1, procs1 = cpu_busy(), proc_cpu()
        others = []
        for pid, (pname, c1) in procs1.items():
            if pid == proc.pid or pid not in procs0:
                continue
            d = c1 - procs0[pid][1]
            if d > 1.0:
                others.append((round(d, 1), pname, pid))
        others.sort(reverse=True)
        text = (out / 'log.txt').read_text(encoding='utf-8', errors='replace')
        rec = {'name': name, 'side': side, 'bin': BIN[side], 'capture': capture, 'extra': extra, 'exit': rc,
               'wall_s': round(wall, 2), 'idle_before_s': round(idle),
               'fold_trace_s': [float(x) for x in re.findall(r'^fold trace\s*: ([0-9.]+) s of fold', text, re.M)],
               'total_lines': re.findall(r'^total\s*: (.*)$', text, re.M),
               'load': {'cpus': psutil.cpu_count(), 'busy_cpu_s': round(busy1 - busy0, 1),
                        'render_cpu_s_last_seen': round(child_cpu, 1),
                        'others_cpu_s': round(busy1 - busy0 - child_cpu, 1),
                        'others_over_1s': others[:8], 'mem_available_gb_start': round(mem0 / 1e9, 1)}}
        with open(out_root / 'runs.jsonl', 'a') as f:
            f.write(json.dumps(rec) + '\n')
        print(name, side, 'exit', rc, 'wall %.1f' % wall, 'fold', rec['fold_trace_s'], 'others cpu',
              rec['load']['others_cpu_s'], flush=True)
        for p in out.glob('*.tif*'):
            p.unlink()
        shutil.rmtree(cache, ignore_errors=True)
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
    (out_root / 'status.txt').write_text(status + '\n')
print('status:', status)
