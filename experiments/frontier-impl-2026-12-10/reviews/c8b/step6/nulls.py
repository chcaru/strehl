"""Second review of c8b, step 6: nulls on settled frames and planted losses at the reviewer's sizes.
usage: python nulls.py <strehl.exe> <scratch with pw-*.json> <out dir>
Probes (long and short folders) are taken from captures.json by phase and probe index.
  null-A   held: phase 0 probes 0-2, released: phase 0 probes 3-5, held: phase 3 probes 3-5
           (A-B-A on frames with no furnace running and at least 7 min after one stopped)
  null-B   held: phase 0 (all), released: phase 3 probes 3-5
  plants   null-A with a planted loss of 3, 5, 8 and 12 %
"""
import json, pathlib, subprocess, sys

exe, scratch, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
caps = json.load(open(r'C:/strehl-scratch/impl/rig/caps/captures.json', encoding='utf-8'))['captures']
c = [e for e in caps if e.get('tag') == 'C-hold']


def src(phase, probes):
    return [{'powers': str(scratch / ('pw-%s.json' % e['id']))} for e in c
            if e['phase_index'] == phase and (e['probe'] // 2) in probes]


def compare(name, phases, plant=0.0):
    spec = out / ('spec-%s.json' % name)
    spec.write_text(json.dumps({'settle_s': 0, 'phases': phases}, indent=1), encoding='utf-8')
    js = out / ('compare-%s.json' % name)
    args = [exe, 'stillness', 'compare', str(spec), '--json', str(js)]
    if plant:
        args += ['--plant-loss', '%.4f' % plant]
    p = subprocess.run(args, capture_output=True, text=True)
    r = json.loads(js.read_text(encoding='utf-8'))
    arms = '; '.join('%s: B2 %.4f +- %.4f %s' % (a.get('shutter_s'), a['kept'][1], a['err'][1], a['verdict'])
                     for a in r['arms'])
    print('exit %d %-14s %s' % (p.returncode, name, arms), flush=True)


null_a = [{'kind': 'held', 'sources': src(0, {0, 1, 2})}, {'kind': 'released', 'sources': src(0, {3, 4, 5})},
          {'kind': 'held', 'sources': src(3, {3, 4, 5})}]
compare('null-A', null_a)
compare('null-B', [{'kind': 'held', 'sources': src(0, set(range(6)))},
                   {'kind': 'released', 'sources': src(3, {3, 4, 5})}])
for p in (0.03, 0.05, 0.08, 0.12):
    compare('null-A-plant-%02d' % round(p * 100), null_a, p)
