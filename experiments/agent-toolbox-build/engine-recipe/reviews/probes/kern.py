"""The bound of the mended engine, worked out here in numpy, held against every real restoration in the kept records: python -B kern.py"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2)
import json, pathlib, hashlib, numpy as np
seen = {}
for root in ('tb3-window', 'tb-build-m1/store', 'tb-engine-recipe', 'qf-scarabglints', 'tb-masters', 'tb-review-masters', 'help-run', 'qf-pitcard', 'tb-review-masters'):
    for p in pathlib.Path('G:/strehl-work', root).rglob('*finish.json'):
        try: r = json.loads(p.read_text('utf-8'))
        except Exception: continue
        k = r.get('restoration'); k = k.get('Kernels') if isinstance(k, dict) else None
        if not k: continue
        h = hashlib.sha256(json.dumps(k).encode()).hexdigest()[:8]
        if h in seen: seen[h][0] += 1; continue
        row = []
        for q in k:
            t = np.array(q['taps'], np.float32).astype(float); s = 2 * q['radius'] + 1; g = np.zeros((128, 128)); g[:s, :s] = t.reshape(s, s)
            row.append((q['radius'], abs(t.sum() - 1), np.abs(t - t[::-1]).max(), np.abs(np.fft.fft2(g)).max()))
        seen[h] = [1, root, row]
for h, (n, root, row) in seen.items():
    ok = all(4 <= a <= 32 and b <= 1e-4 and c <= 1e-5 and d <= 10 for a, b, c, d in row)
    print(h, 'records', n, root, 'PASSES' if ok else 'REFUSED', ' '.join(f'r{a} sum off {b:.0e} sides {c:.0e} lift {d:.2f}' for a, b, c, d in row))
