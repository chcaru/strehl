"""The two areas of timing 8 on the dragonfly, both Keep: a lasso with 256 points, the most a polygon may hold, along the wings' outline
with a hand's unevenness; and one brush stroke with 1024 points, the most a stroke may hold, back and forth over both wings.
  python areas8.py      writes rec/new/dfly-lasso256.* and dfly-stroke.*; always the same numbers"""
import json, math, pathlib
R = pathlib.Path('C:/strehl-scratch/impl/qf-keyarea/rec/new')
e = json.load(open(R / 'dfly-black.strehl-edits.json')); wings = e['regions'][0]['shape']['points']; W, H = 9504, 6336
def along(points, n, closed):
    p = [(x * W, y * H) for x, y in points] + ([(points[0][0] * W, points[0][1] * H)] if closed else [])
    d = [math.dist(a, b) for a, b in zip(p, p[1:])]; total, out = sum(d), []
    for k in range(n):
        t = total * k / (n if closed else n - 1); i = 0
        while i < len(d) - 1 and t > d[i]: t -= d[i]; i += 1
        f = min(t / d[i], 1); out.append((p[i][0] + f * (p[i + 1][0] - p[i][0]), p[i][1] + f * (p[i + 1][1] - p[i][1])))
    return out
lasso = [(x + 40 * math.sin(k * 1.7), y + 40 * math.cos(k * 2.3)) for k, (x, y) in enumerate(along(wings, 256, True))]
rows = [(.30, .20), (.95, .20), (.95, .30), (.25, .30), (.25, .40), (.95, .40), (.95, .50), (.40, .50), (.40, .60), (.95, .60), (.95, .70), (.25, .70), (.25, .80), (.70, .80), (.70, .88), (.25, .88)]
stroke = [(x, y + 60 * math.sin(k * .21)) for k, (x, y) in enumerate(along(rows, 1024, False))]
unit = lambda p: [[round(min(max(x / W, 0), 1), 6), round(min(max(y / H, 0), 1), 6)] for x, y in p]
for name, shape in (('lasso256', dict(kind='polygon', points=unit(lasso))), ('stroke', dict(kind='stroke', points=unit(stroke), radius=[300 / W, 300 / H]))):
    q = dict(e, regions=[dict(e['regions'][0], id='region-1', name=name, shape=shape)])
    (R / f'dfly-{name}.strehl-edits.json').write_text(json.dumps(q, indent=1)); (R / f'dfly-{name}.strehl-key-areas.json').write_text(json.dumps(dict(format=1, areas=[dict(region='region-1', choice='keep')]), indent=1))
    print(name, len(shape['points']), 'points')
