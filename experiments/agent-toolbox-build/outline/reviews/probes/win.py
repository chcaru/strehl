import json, glob, hashlib
R = {n: json.load(open(f'line1-{n}-master.json')) for n in ('scarab', 'beetle')}
seen = {}
for f in glob.glob('G:/strehl-work/*/store*/*/window.json') + glob.glob('G:/strehl-work/*/*/store*/*/window.json') + glob.glob('G:/strehl-work/*/*/*/window.json'):
    try: d = json.load(open(f))
    except Exception: continue
    x, y, w, h = d['rect']; key = (hashlib.md5(json.dumps(d['stack'], sort_keys=True, default=str).encode()).hexdigest()[:6], tuple(d['rect']))
    if key in seen: continue
    seen[key] = f; X, Y = 2 * y, 9504 - 2 * (x + w); c = {n: sum(X + 45 < r['x'] < X + 2*h - 45 and Y + 45 < r['y'] < Y + 2*w - 45 for r in v) for n, v in R.items()}
    print(f[16:], key[0], 'map', str(d.get('map_sha256'))[:6], 'planes', len(d['planes']) if hasattr(d['planes'], '__len__') else d['planes'], 'upright', X, Y, 2*h, 2*w, c)
