"""Bytes a sample and plane of kept windows, read only; numbers alone"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, pathlib
for d in sys.argv[1:]:
    for f in sorted(pathlib.Path(d).glob('*/window.json'))[:12]:
        j = json.loads(f.read_text('utf-8')); r = j.get('rect'); k = len(j['frames']); size = sum(p.stat().st_size for p in f.parent.iterdir() if p.is_file())
        if k > 20: print(k, 'planes', r[2:], 'grid', j.get('grid'), round(size / 1e9, 2), 'GB', round(size / k / r[2] / r[3], 2), 'bytes a sample and plane')
