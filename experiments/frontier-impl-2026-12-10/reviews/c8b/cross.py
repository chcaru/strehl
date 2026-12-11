"""Review of c8b, question 5: the probe across heater phases, one arm against itself.
usage: python cross.py <strehl.exe> <out dir> day|night
day:   series C (rig caps): each long (3.2 s) group against phase 0's last long group, and each
       short (0.4 s ISO 800) group against phase 0's last short group; then `stillness hold`
       running (phase 1) against off (phase 0) per arm.
night: stack-1796906514061-8919 (30 x 3.2 s): each group against group 9 (the last furnace-off
       group) by --pair i,9; then `stillness hold` released = groups 10-29 (running), held = 0-8 (off).
Every command's exit code is printed."""
import json, pathlib, subprocess, sys

exe, out, which = sys.argv[1], pathlib.Path(sys.argv[2]).resolve(), sys.argv[3]
out.mkdir(parents=True, exist_ok=True)


def run(args, name):
    p = subprocess.run([exe] + [str(a) for a in args], capture_output=True, text=True)
    (out / (name + '.log')).write_text(p.stdout + p.stderr, encoding='utf-8')
    print('exit %d: %s' % (p.returncode, name), flush=True)
    return p.returncode, p.stderr


def b2(js):
    r = json.loads(js.read_text(encoding='utf-8'))['probe']
    return r['kept'][1], r['kept_err'][1], r['inconclusive']


def hold(tag, rel, held):
    js = out / ('hold-%s.json' % tag)
    rc, err = run(['stillness', 'hold', '--released', *rel, '--held', *held, '--json', js], 'hold-' + tag)
    print('  ' + err.strip().replace('\n', '\n  '))


if which == 'day':
    caps = pathlib.Path('C:/strehl-scratch/impl/rig/caps')
    c = sorted((e for e in json.loads((caps / 'captures.json').read_text(encoding='utf-8'))['captures']
                if e.get('tag') == 'C-hold'), key=lambda e: e['began_unix'])
    files = lambda e: sorted(str(p) for p in pathlib.Path(e['folder']).glob('frame-*.ARW*'))
    for arm in ('long', 'short'):
        groups = [e for e in c if e['arm'] == arm]
        ref = groups[5]  # phase 0's last
        assert ref['phase_index'] == 0
        by_phase = {}
        for i, g in enumerate(groups):
            if i == 5:
                continue
            js = out / ('%s-%02d.json' % (arm, i))
            rc, _ = run(['stillness', 'probe', '--long', *files(g), '--short', *files(ref), '--json', js], '%s-%02d' % (arm, i))
            if rc == 0:
                k, e, inc = b2(js)
                print('  %s probe %02d phase %d B2 %.4f +- %.4f%s' % (arm, i, g['phase_index'], k, e, ' inconclusive' if inc else ''))
                by_phase.setdefault(g['phase_index'], []).append(js)
        hold('day-%s-running-vs-off' % arm, by_phase[1], by_phase[0])
        hold('day-%s-running-vs-phase2' % arm, by_phase[1], by_phase[2])
else:
    stack = pathlib.Path('C:/strehl-scratch/frontier/caps/stack-1796906514061-8919')
    rel, held = [], []
    for i in range(30):
        if i == 9:
            continue
        js = out / ('night-%02d.json' % i)
        rc, _ = run(['stillness', 'probe', stack, '--pair', '%d,9' % i, '--json', js], 'night-%02d' % i)
        if rc == 0:
            k, e, inc = b2(js)
            print('  group %02d B2 %.4f +- %.4f%s' % (i, k, e, ' inconclusive' if inc else ''))
            (rel if i >= 10 else held).append(js)
    hold('night-running-vs-off', rel, held)
    hold('night-running-vs-off-settled', rel, held[3:])
