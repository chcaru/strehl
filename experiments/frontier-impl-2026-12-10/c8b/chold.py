"""Lane c8b: series C of the day's rig session read as "Measure this hold" (capture item C8 step 6).

  python chold.py <strehl.exe> <scratch dir> <out dir>

1. The 24 probes of series C (`C:/strehl-scratch/impl/rig/caps/captures.json`, tag `C-hold`: per
   probe one four-shot group at 3.2 s ISO 100 then one at 0.4 s ISO 800, two folders, time order),
   each as `strehl stillness probe --long <long RAWs> --short <short RAWs> --json <scratch>/...`
   (lane c3c2's method, `c3c2/rework/runs.sh` "byhand": the first complete group of each folder;
   each folder holds exactly one group of four). Captures are read only; the JSONs go to scratch.
2. Their key figures to <out>/chold-probes.json.
3. `strehl stillness hold` for three readings (phases from `rig.md` section C and
   `heater-switches.json`): (a) released = phase 1 (Heat, furnace running), held = phase 2 (off),
   held at the phase-2 switch; (b) phase 0 (off, idle) as released against phase 1 as "held", held at
   the phase-1 switch (a check, the reverse); (c) the control: phase 3 (Heat, furnace idle) as
   released against phase 2 (off) as held, held at the phase-2 switch.
4. The runs route (`--released-runs`/`--held-runs`) on probes 0-1 against 12-13, against the JSON route
   on the same probes: the two must agree exactly.
Every command's exit code is printed and kept in <out>/chold-commands.txt.
"""
import json
import pathlib
import subprocess
import sys

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps')


def main():
    exe, scratch, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve(), pathlib.Path(sys.argv[3]).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    log = []

    def run(args, name):
        p = subprocess.run([exe] + [str(a) for a in args], capture_output=True, text=True)
        rc = p.returncode
        (scratch / (name + '.log')).write_text(p.stdout + p.stderr, encoding='utf-8')
        line = 'exit %d: strehl %s' % (rc, ' '.join(str(a) for a in args))
        for full, short in ((str(CAPS), '<caps>'), (str(CAPS).replace('/', '\\'), '<caps>'),
                            (str(scratch), '<scratch>'), (str(out), '<out>')):
            line = line.replace(full, short)
        log.append(line)
        print(line, flush=True)
        return rc, p.stderr

    caps = json.loads((CAPS / 'captures.json').read_text(encoding='utf-8'))['captures']
    c = sorted((e for e in caps if e.get('tag') == 'C-hold'), key=lambda e: e['began_unix'])
    assert len(c) == 48, len(c)
    switches = json.loads((CAPS / 'heater-switches.json').read_text(encoding='utf-8'))
    # Phase starts (ms): Heat 16:19:24, Off 16:25:07, Heat 16:30:48 (rig.md section C).
    phase_at = {1: round(switches[3][0] * 1000), 2: round(switches[4][0] * 1000), 3: round(switches[5][0] * 1000)}
    assert [switches[i][1] for i in (3, 4, 5)] == ['Heat', 'Off', 'Heat'], switches
    probes = []
    for i in range(24):
        lo, sh = c[2 * i], c[2 * i + 1]
        assert lo['arm'] == 'long' and sh['arm'] == 'short' and lo['probe'] == sh['probe'], (lo, sh)
        assert lo['phase_index'] == sh['phase_index']
        files = lambda e: sorted(str(p) for p in pathlib.Path(e['folder']).glob('frame-*.ARW*'))
        lf, sf = files(lo), files(sh)
        assert len(lf) == 4 and len(sf) == 4, (lf, sf)
        js = scratch / ('probe-%02d.json' % i)
        rc, _ = run(['stillness', 'probe', '--long', *lf, '--short', *sf, '--json', js], 'probe-%02d' % i)
        assert rc == 0, rc
        r = json.loads(js.read_text(encoding='utf-8'))
        p = r['probe']
        probes.append({
            'probe': i, 'phase': lo['phase_index'], 'heater': lo['heater_mode'], 'local': lo['local'],
            'long': lo['id'], 'short': sh['id'], 'captured_unix_ms': r['captured_unix_ms'],
            'long_iso': r['long_iso'], 'short_iso': r['short_iso'],
            'kept': p['kept'], 'kept_err': p['kept_err'], 'inconclusive': p['inconclusive'],
            'reasons': p['reasons'], 'blur_px': p['blur_px'], 'blur_px_err': p['blur_px_err'],
            'json': js.name,
        })
    (out / 'chold-probes.json').write_text(json.dumps({'source': 'strehl stillness probe on series C (lane c8b chold.py)',
                                                       'phase_at_unix_ms': phase_at, 'probes': probes}, indent=1) + '\n',
                                           encoding='utf-8')
    for q in probes:
        print('probe %02d phase %d %s  B2 %.4f +- %.4f%s' % (q['probe'], q['phase'], q['local'][11:], q['kept'][1],
                                                         q['kept_err'][1], '  inconclusive' if q['inconclusive'] else ''))
    of = lambda ph: [scratch / q['json'] for q in probes if q['phase'] == ph]
    readings = [
        ('a', 'released = phase 1 (Heat, furnace running), held = phase 2 (off)', of(1), of(2), phase_at[2]),
        ('b', 'released = phase 0 (off, idle), held = phase 1 (Heat, running): the reverse, a check', of(0), of(1), phase_at[1]),
        ('c', 'control: released = phase 3 (Heat, furnace idle), held = phase 2 (off)', of(3), of(2), phase_at[2]),
    ]
    for tag, what, rel, held, at in readings:
        js = out / ('hold-%s.json' % tag)
        rc, err = run(['stillness', 'hold', '--released', *rel, '--held', *held, '--held-at', at, '--json', js], 'hold-' + tag)
        assert rc == 0, rc
        (out / ('hold-%s.txt' % tag)).write_text('# %s\n%s' % (what, err), encoding='utf-8')
    # The runs route against the JSON route on the same four probes.
    pair = lambda q: '%s,%s' % (CAPS / q['long'], CAPS / q['short'])
    js = scratch / 'hold-runs.json'
    rc, _ = run(['stillness', 'hold', '--released-runs', pair(probes[0]), pair(probes[1]),
                 '--held-runs', pair(probes[12]), pair(probes[13]), '--held-at', phase_at[2], '--json', js], 'hold-runs')
    assert rc == 0, rc
    js2 = scratch / 'hold-json4.json'
    rc, _ = run(['stillness', 'hold', '--released', scratch / probes[0]['json'], scratch / probes[1]['json'],
                 '--held', scratch / probes[12]['json'], scratch / probes[13]['json'], '--held-at', phase_at[2],
                 '--json', js2], 'hold-json4')
    assert rc == 0, rc
    a = json.loads(js.read_text(encoding='utf-8'))
    b = json.loads(js2.read_text(encoding='utf-8'))
    same = (a['released'] == b['released'] and a['held'] == b['held'] and a['difference'] == b['difference']
            and a['verdict'] == b['verdict'])
    line = 'runs route against JSON route on probes 0, 1 / 12, 13: %s (B2 %s / %s; %s)' % (
        'identical' if same else 'DIFFERENT', a['released'], a['held'], a['verdict'])
    print(line)
    log.append(line)
    (out / 'chold-commands.txt').write_text('\n'.join(log) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
