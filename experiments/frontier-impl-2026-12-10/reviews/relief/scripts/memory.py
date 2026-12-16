"""Review of lane relief, point 9: peak memory of one export, Relief off and on (not a timing cell).

Runs relief-exports for one file at a time (RELIEF_ONLY) and reads the process's peak working set and peak
private bytes from Windows (psutil), polled until it exits.

  python -I memory.py <master> <recipe> <work>
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil

EXE = Path(r'C:\strehl-scratch\impl\review-relief\bin\relief-exports.exe')
master, recipe, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
work.mkdir(parents=True)
rows = []
for only in ('export.tiff', 'web-hdr.avif'):
    for strength in ('0', '1.0', '1.0', '0'):
        out = work / f'{only}-{strength}-{len(rows)}'
        env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
        env['RELIEF_ONLY'] = only
        p = subprocess.Popen([str(EXE), master, recipe, str(out), strength], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        proc = psutil.Process(p.pid)
        peak_ws = peak_priv = 0
        while p.poll() is None:
            try:
                mi = proc.memory_info()
                peak_ws, peak_priv = max(peak_ws, mi.peak_wset), max(peak_priv, mi.peak_pagefile)
            except psutil.Error:
                break
            time.sleep(0.05)
        text = p.stdout.read().decode(errors='replace')
        rows.append({'file': only, 'relief': strength, 'exit': p.returncode,
                     'peak_working_set_gb': round(peak_ws / 2**30, 2), 'peak_private_gb': round(peak_priv / 2**30, 2),
                     'stdout': text.strip()[-200:]})
        print(json.dumps(rows[-1]), flush=True)
        for f in out.iterdir():
            f.unlink()
        out.rmdir()
(work / 'memory.json').write_text(json.dumps(rows, indent=1))
