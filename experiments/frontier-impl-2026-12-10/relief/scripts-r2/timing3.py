"""Lane relief, round 2 (round 1's timing2.py with round 2's binaries), rule 51 export cells: wall time and peak memory of one export per process, three arms.

  B  = relief-exports built at the base (candidate 14's crates), no Relief
  N0 = this branch, Relief 0
  N1 = this branch, Relief 1.00
Per photograph and export (full-size 16-bit TIFF; the owner's Web preset, HDR AVIF 2546 px), the order
B N0 N1 N1 N0 B B N0 N1 (three of each, drift cancelled to first order). B against B is the A/A noise. Each run is
a fresh process; psutil reads its peak working set and peak private bytes (peak pagefile usage) every 50 ms, and
the process's own export line gives the export's seconds (development and encoding, not the master's load). The
idle line (root's idle.ps1) is taken before each cell; the run stops cleanly if idle_s < 300 or wow=1.

usage: python -I timing2.py OUT_DIR
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True)
BIN = Path(r'C:\strehl-scratch\impl\relief\bin')
BIN2 = Path(r'C:\strehl-scratch\impl\relief\r2\bin')
EXE = {'B': BIN / 'relief-exports-base.exe', 'N0': BIN2 / 'relief-exports.exe', 'N1': BIN2 / 'relief-exports.exe'}
PH = Path(r'C:\strehl-scratch\impl\relief\photos')
ORDER = ['B', 'N0', 'N1', 'N1', 'N0', 'B', 'B', 'N0', 'N1']
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                       capture_output=True, text=True)
    line = r.stdout.strip()
    fields = dict(p.split('=', 1) for p in line.split() if '=' in p)
    ok = float(fields.get('idle_s', '0').replace(',', '')) >= 300 and fields.get('wow') == '0'
    return line, ok


rows = []
meta = {'exe_sha256': {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in EXE.items()},
        'cpu_count': psutil.cpu_count(), 'idle_lines': []}
stopped = None
for tag in ('harl', 'scarab'):
    for only in ('export.tiff', 'web-hdr.avif'):
        line, ok = idle()
        meta['idle_lines'].append(f'{tag} {only}: {line}')
        print(tag, only, line, flush=True)
        if not ok:
            stopped = f'stopped before {tag} {only}: {line}'
            break
        for i, arm in enumerate(ORDER):
            d = out / f'{tag}-{only}-{i}-{arm}'
            env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
            env['RELIEF_ONLY'] = only
            strength = '1' if arm == 'N1' else '0'
            load0 = psutil.cpu_percent(interval=0.5)
            t = time.perf_counter()
            p = subprocess.Popen([str(EXE[arm]), str(PH / tag / 'master.tiff'),
                                  str(PH / tag / 'result.strehl-edits.json'), str(d), strength],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            proc = psutil.Process(p.pid)
            wset = priv = 0
            while p.poll() is None:
                try:
                    m = proc.memory_info()
                    wset, priv = max(wset, m.peak_wset), max(priv, m.peak_pagefile)
                except psutil.Error:
                    pass
                time.sleep(0.05)
            wall = time.perf_counter() - t
            stdout, stderr = p.communicate()
            line_out = [ln for ln in stdout.splitlines() if ln.startswith(only)]
            export_s = float(line_out[0].split('\t')[1].split()[0]) if line_out else None
            row = {'photo': tag, 'export': only, 'order': i, 'arm': arm, 'exit': p.returncode,
                   'export_s': export_s, 'process_wall_s': round(wall, 3),
                   'peak_working_set_gb': round(wset / 2 ** 30, 3), 'peak_private_gb': round(priv / 2 ** 30, 3),
                   'cpu_load_before': load0, 'stderr': stderr[-200:]}
            rows.append(row)
            print(json.dumps(row), flush=True)
            for f in d.iterdir():
                f.unlink()
            d.rmdir()
    if stopped:
        break
meta['stopped'] = stopped
(out / 'timing.json').write_text(json.dumps({'meta': meta, 'rows': rows}, indent=1), encoding='utf-8')
print('done', stopped)
