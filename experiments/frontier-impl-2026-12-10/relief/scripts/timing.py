"""Lane relief, rule 51: the export's added time and peak memory with Relief on, against off, for a full-size TIFF
and the owner's Web preset (HDR AVIF, 2546 px), on the harlequin. Arms in the order off, on, on, off; each arm a
fresh process (relief-exports, release), its peak working set read by psutil every 50 ms, host load before and
after. OWED: run only on the root's word (owner away, machine quiet; C:/strehl-scratch/impl/root/idle.ps1).

usage: python -I timing.py EXAMPLE_EXE OUT_DIR
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil

exe, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True)
SCR = Path(r'C:\strehl-scratch\impl\relief\photos\harl')
rows = []
for i, strength in enumerate(['0', '1', '1', '0']):
    for only in ('export.tiff', 'web-hdr.avif'):
        d = out / f'arm{i}-{only}'
        env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
        env['RELIEF_ONLY'] = only
        load0 = psutil.cpu_percent(interval=1.0)
        t = time.perf_counter()
        p = subprocess.Popen([str(exe), str(SCR / 'master.tiff'), str(SCR / 'result.strehl-edits.json'), str(d),
                              strength], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        proc = psutil.Process(p.pid)
        peak = 0
        while p.poll() is None:
            try:
                peak = max(peak, proc.memory_info().peak_wset)
            except psutil.Error:
                pass
            time.sleep(0.05)
        wall = time.perf_counter() - t
        stdout, stderr = p.communicate()
        load1 = psutil.cpu_percent(interval=1.0)
        row = {'arm': i, 'relief': strength, 'export': only, 'exit': p.returncode, 'process_wall_s': wall,
               'export_line': stdout.strip().splitlines()[-1] if stdout.strip() else stderr[-300:],
               'peak_working_set_gb': peak / 2 ** 30, 'cpu_load_before_after': [load0, load1]}
        rows.append(row)
        print(json.dumps(row), flush=True)
(out / 'timing.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
