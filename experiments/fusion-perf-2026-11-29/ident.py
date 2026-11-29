"""Pixel-identity renders at idle priority (not timings): desktop-shaped render, decoded-array
hashes of the photograph and master, TIFFs deleted.
  python -I ident.py LABEL ENGINE STACK_DIR GPU(auto|off) CACHE [--limit N] [K=V ...]"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import tifffile

label, engine, src, gpu, cache = sys.argv[1:6]
rest = sys.argv[6:]
limit = None
if rest[:1] == ['--limit']:
    limit, rest = rest[1], rest[2:]
out = Path(r'C:\strehl-scratch\fusion-out\ident') / label
out.mkdir(parents=True, exist_ok=False)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_') and k.upper() != 'RAYON_NUM_THREADS'}
env.update(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD=gpu, STREHL_TEMPORAL_ENERGY='off', STREHL_PIXEL_SHIFT='remosaic',
           STREHL_CACHE_DIR=cache)
env.update(kv.split('=', 1) for kv in rest)
cmd = [engine, 'stack', src, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.partial.tiff'),
       '--linear-master', str(out / 'master.partial.tiff')]
if limit:
    cmd += ['--limit', limit]
with open(out / 'render.log', 'wb') as log:
    r = subprocess.run(cmd, env=env, cwd=out, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                       creationflags=0x40)  # IDLE_PRIORITY_CLASS
rec = dict(label=label, engine=engine, src=src, gpu=gpu, limit=limit, env=rest, exit=r.returncode)
for name in ('result.partial.tiff', 'master.partial.tiff'):
    f = out / name
    if f.exists():
        a = tifffile.imread(f)
        h = hashlib.sha256(f'{a.shape}|{a.dtype}'.encode())
        h.update(a.tobytes())
        rec[name] = h.hexdigest()[:16]
        f.unlink()
text = (out / 'render.log').read_text(encoding='utf-8', errors='replace')
rec['lines'] = [l for l in text.splitlines() if l.startswith(('highlights      : 1', 'highlights      : 2', 'reference', 'folded', 'total'))
                or 'planes fused' in l or 'bit for bit' in l or 'error' in l.lower()[:20]]
with open(Path(r'C:\strehl-scratch\fusion-out\ident.jsonl'), 'a') as f:
    f.write(json.dumps(rec) + '\n')
print(json.dumps({k: rec.get(k) for k in ('label', 'exit', 'result.partial.tiff', 'master.partial.tiff')}))
