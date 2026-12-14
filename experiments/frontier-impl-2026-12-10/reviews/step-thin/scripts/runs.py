import json, math, pathlib, sys
d = pathlib.Path(sys.argv[1])
half = math.sqrt(2 * math.log(1 / 0.3))
for name in ('2293b', '650', '23913', '8651'):
    j = json.loads((d / (name + '.json')).read_text())
    es = sorted(t['energy_sigma'] for t in j['tile_fits'])
    w3 = j['width']
    rings = [r[1] for r in j['rings'] if 0.18 <= r[0] < 0.26]
    nar = min(rings)
    lane = int(0.559 * nar)
    out = []
    for step in (lane, int(0.6 * w3), int(0.7 * w3)):
        def run(s):
            sm = math.sqrt((s / step) ** 2 + 1)
            return math.floor(2 * half * sm)
        out.append('step %d: frames above 30%% worst tile %d, median %d' % (step, run(es[0]), run(es[len(es) // 2])))
    print(name, 'W3 %.1f narrowest ring %.1f; tile energy sigma min %.1f median %.1f (x W3: %.2f, %.2f); model energy sigma %.1f; ' % (
        w3, nar, es[0], es[len(es) // 2], es[0] / w3, es[len(es) // 2] / w3, nar / math.sqrt(2)) + '; '.join(out))
