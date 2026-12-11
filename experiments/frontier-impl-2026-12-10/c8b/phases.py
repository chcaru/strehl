"""Lane c8b rework, step 6 on real frames: phases at the same shutter.

    python -I phases.py <strehl.exe> <scratch dir> <out dir>

Series C (`C:/strehl-scratch/impl/rig/caps`, read only): 24 probes, each a 3.2 s ISO 100 and a 0.4 s ISO 800
four-shot group; heater phases from `heater-switches.json` (rig.md section C): 0 off (furnace idle),
1 Heat (running throughout), 2 off (the fan's run-on at its start), 3 Heat (idle). The night's series
(`C:/strehl-scratch/frontier/caps/stack-1796906514061-8919`, 30 groups at 3.2 s): groups 0-9 furnace off,
10-29 running.

Readings (`strehl stillness compare`):
  day-measure     held 0, released 1, held 2 (the measure as it runs: A-B-A)
  day-all         held 0, released 1, held 2, released 3
  day-off-0-vs-2  the two heater-off phases 0 and 2 (phase 2 starts with the fan's run-on)
  day-control     the furnace not running in either: phase 2 held (its first 150 s left out), phase 3 released
  day-control-plant-full / -half: the control with a planted loss of its stated smallest size, and half
  night           held 0-9, released 10-29
Every command's exit code is printed; the readings' lines and arms go to <out>/phases.txt.
"""
import json, pathlib, subprocess, sys

exe, scratch, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
scratch.mkdir(parents=True, exist_ok=True)
out.mkdir(parents=True, exist_ok=True)
report = []


def run(args, name):
    p = subprocess.run([exe] + [str(a) for a in args], capture_output=True, text=True)
    print('exit %d: %s' % (p.returncode, name), flush=True)
    if p.returncode != 0:
        print(p.stderr)
        sys.exit(1)
    return p.stderr


def powers(folder, name, groups=None):
    js = scratch / ('pw-%s.json' % name)
    if not js.exists():
        args = ['stillness', 'powers', folder, '--json', js] + (['--groups', groups] if groups else [])
        run(args, 'powers ' + name)
    return str(js)


def compare(name, phases, settle_s=0, plant=0.0):
    spec = scratch / ('phases-%s.json' % name)
    spec.write_text(json.dumps({'settle_s': settle_s, 'phases': phases}, indent=1), encoding='utf-8')
    js = out / ('compare-%s.json' % name)
    args = ['stillness', 'compare', spec, '--json', js]
    if plant:
        args += ['--plant-loss', '%.6f' % plant]
    err = run(args, 'compare ' + name)
    report.append('# %s (settle %d s%s)\n%s' % (name, settle_s, ', planted loss %.4f' % plant if plant else '', err.strip()))
    return json.loads(js.read_text(encoding='utf-8'))


caps = pathlib.Path('C:/strehl-scratch/impl/rig/caps')
c = sorted((e for e in json.loads((caps / 'captures.json').read_text(encoding='utf-8'))['captures']
            if e.get('tag') == 'C-hold'), key=lambda e: e['began_unix'])
switches = [t for t, _ in json.loads((caps / 'heater-switches.json').read_text(encoding='utf-8'))]
# Phase starts: off 16:13:44 (the series' start), Heat, off, Heat (rig.md section C).
starts = [s for s in switches if 1796948018 <= s <= 1796949100]
assert len(starts) == 4, starts
phase = lambda t: max(i for i, s in enumerate(starts) if t >= s - 1)
by_phase = {0: [], 1: [], 2: [], 3: []}
for e in c:
    by_phase[phase(e['began_unix'])].append({'powers': powers(e['folder'], e['id'])})
print({k: len(v) for k, v in by_phase.items()})
start_ms = [int(s * 1000) for s in starts]
P = lambda kind, i: {'kind': kind, 'start_unix_ms': start_ms[i], 'sources': by_phase[i]}

compare('day-measure', [P('held', 0), P('released', 1), P('held', 2)])
compare('day-measure-settle150', [P('held', 0), P('released', 1), P('held', 2)], settle_s=150)
compare('day-all', [P('held', 0), P('released', 1), P('held', 2), P('released', 3)])
# Two heater-off phases as the root asked (0 and 2): phase 2 holds the furnace's after-effects.
compare('day-off-0-vs-2', [P('released', 0), P('held', 2)])
compare('day-off-0-vs-2-settle150', [P('released', 0), P('held', 2)], settle_s=150)
# The furnace not running in either: phase 2 (off, its first 150 s of fan run-on left out) held,
# phase 3 (Heat, idle) released.
ctl = compare('day-control', [P('held', 2), P('released', 3)], settle_s=150)
smallest = ctl['arms'][0]['smallest']
compare('day-control-plant-full', [P('held', 2), P('released', 3)], settle_s=150, plant=smallest * 1.02)
compare('day-control-plant-half', [P('held', 2), P('released', 3)], settle_s=150, plant=smallest * 0.5)

night = 'C:/strehl-scratch/frontier/caps/stack-1796906514061-8919'
compare('night', [
    {'kind': 'held', 'sources': [{'powers': powers(night, 'night-0-9', '0-9')}]},
    {'kind': 'released', 'sources': [{'powers': powers(night, 'night-10-29', '10-29')}]},
])
(out / 'phases.txt').write_text('\n\n'.join(report) + '\n', encoding='utf-8')
print('\n\n'.join(report))
