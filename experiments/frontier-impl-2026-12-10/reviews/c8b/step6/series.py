"""Second review of c8b, step 6: series C's detail group by group against time, with the
thermostat's furnace state. B2 cross power summed over the tiles clear in every group of the arm
(the same rule as `stillness compare`: not clipped, B1 SNR above the comparison's floor).
usage: python series.py <scratch with pw-*.json> <thermostat.jsonl>"""
import json, os, statistics, sys

scratch, therm = sys.argv[1], sys.argv[2]
caps = json.load(open(r'C:/strehl-scratch/impl/rig/caps/captures.json', encoding='utf-8'))['captures']
c = {e['id']: e for e in caps if e.get('tag') == 'C-hold'}
groups = []
for f in os.listdir(scratch):
    if f.startswith('pw-stack-'):
        sid = f[3:-5]
        if sid in c:
            g = json.load(open(os.path.join(scratch, f), encoding='utf-8'))[0]
            groups.append((c[sid], g))
reads = [json.loads(l) for l in open(therm, encoding='utf-8')]
SNR_MIN = float(os.environ.get('SNR_MIN', '4'))
for arm in ('long', 'short'):
    gs = sorted([(e, g) for e, g in groups if e['arm'] == arm], key=lambda x: x[1]['captured_unix_ms'])
    n = min(len(g['cross']) for _, g in gs)
    tiles = [t for t in range(n) if all(not g['clipped'][t] and g['snr_b1'][t] > SNR_MIN for _, g in gs)]
    v = [sum(g['cross'][t][1] for t in tiles) for _, g in gs]
    ref = statistics.mean(x for (e, _), x in zip(gs, v) if e['phase_index'] == 0)
    print(f'# arm {arm}: {len(gs)} groups, {len(tiles)} tiles, B2 relative to phase 0 mean')
    t0 = gs[0][1]['captured_unix_ms']
    for (e, g), x in zip(gs, v):
        t = g['captured_unix_ms']
        # The latest thermostat read at or before the shot.
        r = [q for q in reads if q['unix_ms'] <= t and 'state' in q]
        st = r[-1]['state'] if r else None
        print(f"  {(t - t0) / 1000:7.0f} s  phase {e['phase_index']} ({e['phase']:>3})  furnace state {st}  B2 {x / ref:.3f}")
    for p in range(4):
        xs = [x / ref for (e, _), x in zip(gs, v) if e['phase_index'] == p]
        print(f'  phase {p}: mean {statistics.mean(xs):.3f}  sd {statistics.stdev(xs):.3f}  first half {statistics.mean(xs[:3]):.3f}  second half {statistics.mean(xs[3:]):.3f}')
