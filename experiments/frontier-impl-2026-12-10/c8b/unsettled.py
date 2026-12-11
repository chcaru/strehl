"""Lane c8b, "Unsettled baseline" (the root's ruling on the night series): step 6's comparison on real frames.

    python -I unsettled.py <strehl.exe> <scratch dir> <out dir>

Readings (`strehl stillness compare`, captures read only):
  night-furnace   tonight's furnace series in its own order: held H1 (10 min), released R (5 min, furnace
                  running), held H2 (15 min) - 1 s and 1/8 s ISO 800 four-shot groups
  night-control   tonight's control in the same layout (probes 0-9 held, 10-14 "released", 15-29 held; the
                  heater off throughout)
  series-c        the afternoon's series C as the measure runs it: held 0, released 1, held 2
  frontier-night  the earlier night's series: groups 0-9 held, 10-29 released
The phases' starts are their first probe's start. Every command's exit code is printed; the lines and arms go
to <out>/unsettled.txt and compare-*.json.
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
        print(p.stderr[-3000:])
        sys.exit(1)
    return p.stderr


def powers(folder, name, groups=None):
    js = scratch / ('pw-%s.json' % name)
    if not js.exists():
        run(['stillness', 'powers', folder, '--json', js] + (['--groups', groups] if groups else []), 'powers ' + name)
    return str(js)


def compare(name, phases):
    spec = scratch / ('phases-%s.json' % name)
    spec.write_text(json.dumps({'settle_s': 0, 'phases': phases}, indent=1), encoding='utf-8')
    js = out / ('compare-%s.json' % name)
    err = run(['stillness', 'compare', spec, '--json', js], 'compare ' + name)
    report.append('# %s\n%s' % (name, err.strip()))


caps = pathlib.Path('C:/strehl-scratch/impl/rig/caps')
captures = json.loads((caps / 'captures.json').read_text(encoding='utf-8'))['captures']


def night(tag, sets):
    rows = sorted((r for r in captures if r.get('tag') == tag and r.get('session')), key=lambda r: r['began_unix'])
    phases = []
    for kind, keep in sets:
        rs = [r for r in rows if keep(r)]
        phases.append({'kind': kind, 'start_unix_ms': int(min(r['began_unix'] for r in rs) * 1000),
                       'sources': [{'powers': powers(r['folder'], r['id'])} for r in rs]})
    return phases


compare('night-furnace', night('N-furnace', [('held', lambda r: r['phase'] == 'H1'),
                                             ('released', lambda r: r['phase'] == 'R'),
                                             ('held', lambda r: r['phase'] == 'H2')]))
compare('night-control', night('N-control', [('held', lambda r: r['probe'] <= 9),
                                             ('released', lambda r: 10 <= r['probe'] <= 14),
                                             ('held', lambda r: r['probe'] >= 15)]))

# Series C, as in phases.py (heater phases from heater-switches.json).
c = sorted((e for e in captures if e.get('tag') == 'C-hold'), key=lambda e: e['began_unix'])
switches = [t for t, _ in json.loads((caps / 'heater-switches.json').read_text(encoding='utf-8'))]
starts = [s for s in switches if 1796948018 <= s <= 1796949100]
assert len(starts) == 4, starts
by = {0: [], 1: [], 2: [], 3: []}
for e in c:
    by[max(i for i, s in enumerate(starts) if e['began_unix'] >= s - 1)].append({'powers': powers(e['folder'], e['id'])})
P = lambda kind, i: {'kind': kind, 'start_unix_ms': int(starts[i] * 1000), 'sources': by[i]}
compare('series-c', [P('held', 0), P('released', 1), P('held', 2)])

f = 'C:/strehl-scratch/frontier/caps/stack-1796906514061-8919'
compare('frontier-night', [{'kind': 'held', 'sources': [{'powers': powers(f, 'night-0-9', '0-9')}]},
                           {'kind': 'released', 'sources': [{'powers': powers(f, 'night-10-29', '10-29')}]}])
(out / 'unsettled.txt').write_text('\n\n'.join(report) + '\n', encoding='utf-8')
print('\n\n'.join(report))
