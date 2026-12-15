import json, math, pathlib, sys
d = pathlib.Path(sys.argv[1])
half = math.sqrt(2 * math.log(1 / 0.3))
k = math.sqrt((5 / (2 * half)) ** 2 - 1)
for name in ('2293b', '650', '23913', '8651'):
    j = json.loads((d / (name + '.json')).read_text())
    es = sorted(t['energy_sigma'] for t in j['tile_fits'])
    w = j['width']
    p10 = es[int(0.1 * len(es))]
    run = math.floor(p10 / k)
    step = min(int(0.6 * w), run)
    fr = [math.floor(2 * half * math.sqrt((e / step) ** 2 + 1)) for e in es]
    print('%s n %d W3 %.1f p10 %.1f (min %.1f) fallback W/sqrt2 %.1f; run cap %d, 0.6W %d -> step %d; frames per tile at step: min %d, under 5: %d of %d; fallback cap %d' % (
        name, len(es), w, p10, es[0], w / math.sqrt(2), run, int(0.6 * w), step, min(fr), sum(f < 5 for f in fr), len(fr), math.floor(w / math.sqrt(2) / k)))
