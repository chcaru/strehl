"""The aperture check on the rig (aperture lane, 2026-12-07): dense sweeps at each aperture as the direct
measurement, read by `strehl aperture-check`; the camera put back as found. Run only while holding
C:/strehl-scratch/day/locks/rig.lock.

  python rig.py found                  record the host's whole state as found (found.json; first call only)
  python rig.py direct CENTRE          one RAW a plane; 25 positions 8 apart at f/8, f/5.6, f/11 and f/8 again,
                                       each centred on CENTRE (the f/8 best focus) moved by the focus-offset
                                       table (f/5.6 +12, f/11 -2), at 1 s x the light (ISO 100)
  python rig.py check STREHL_EXE       read them: all four dense; the pass's geometry (f/5.6 and f/11 every
                                       third frame, nine 24 apart); the repeat as a same-aperture control
  python rig.py shutter ARCHIVE_TOOL EXIFTOOL   each run's first RAW: ShutterCount and shutter type
  python rig.py delete                 delete this session's sweeps (survey runs made after `found`)
  python rig.py delete-pass RECORD     delete the runs calib-pass.py's record lists (survey/test kinds only)
  python rig.py restore                everything found.json has, the plan's step and settle too

Scratch: C:/strehl-scratch/day/aperture/rig (records, found state, check JSON); captures land in
D:/StrehlCaptures as survey runs (not stacks) and are deleted by `delete`.
"""
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'night-2026-12-07' / 'rig'))
import rigx  # noqa: E402

SCRATCH = pathlib.Path('C:/strehl-scratch/day/aperture/rig')
SCRATCH.mkdir(parents=True, exist_ok=True)
rigx.SCRATCH = SCRATCH
rigx.LOG = SCRATCH / 'series.jsonl'
import stack8  # noqa: E402

stack8.FOUND = SCRATCH / 'found.json'
RECORDS = SCRATCH / 'sweeps.json'
CONNECTED = SCRATCH / 'found-connected.json'
LIGHT_SETTLED_S = 150
POSITIONS, SPACING = 25, 8
# (label, FNumber value, focus offset from f/8 in lens units, shutter seconds); f/8 first and last
ARMS = [('f8a', 800, 0, 1.0), ('f56', 560, 12, 0.5), ('f11', 1100, -2, 2.0), ('f8b', 800, 0, 1.0)]


def seconds(code):
    n, d = code >> 16, code & 0xFFFF
    return n / d if d else None


def nearest(options, want):
    return min((c for c in options if seconds(c)), key=lambda c: abs(__import__('math').log2(seconds(c) / want)))


def load():
    return json.loads(RECORDS.read_text()) if RECORDS.exists() else {'runs': []}


def direct(centre):
    assert stack8.FOUND.exists(), 'run `found` first'
    rec = load()
    rec.update({'centre': centre, 'started_unix': rec.get('started_unix') or time.time()})
    s = rigx.state()
    if not (s['power']['camera'] or {}).get('on'):
        rigx.cmd('power', device='camera', on=True)
        rigx.wait(lambda a: a.get('connected') and not a['busy'], 240)
    if not CONNECTED.exists():
        # found with the camera off: its own settings are only readable now, before anything changes them
        s = rigx.wait(lambda a: a.get('connected') and not a['busy'] and (a.get('exposure') or {}).get('f_number'), 120)
        CONNECTED.write_text(json.dumps(s, indent=1))
        rigx.note({'event': 'connected_as_found', **rigx.brief(s)})
    if rigx.state()['power']['manage_stack']:
        rigx.cmd('power_plan', enabled=False)
        rigx.wait(lambda a: not a['busy'] and not a['power']['manage_stack'], 60)
    light_was_on = bool((rigx.state()['power']['light'] or {}).get('on'))
    rigx.set_light(True)
    if not light_was_on:
        rigx.log('light switched on: waiting', LIGHT_SETTLED_S, 's')
        time.sleep(LIGHT_SETTLED_S)
    rigx.set_shots(1)
    for label, f, offset, t in ARMS:
        if any(r['label'] == label for r in rec['runs']):
            continue
        s = rigx.set_aperture(f)
        code = nearest(s['exposure']['shutter_options'], t)
        c = centre + offset
        positions = [c + SPACING * (i - (POSITIONS - 1) // 2) for i in range(POSITIONS)]
        rigx.log(label, 'f', f, 'shutter', code, seconds(code), 's at', positions[0], '..', positions[-1])
        r, s = rigx.positions_run(positions, kind='survey', shutters=[code] * POSITIONS)
        r.update({'label': label, 'f_number': f, 'shutter_code': code})
        rec['runs'].append(r)
        RECORDS.write_text(json.dumps(rec, indent=1))
        rigx.note({'event': 'sweep', 'label': label, 'folder': r['folder'], 'wall_seconds': r['wall_seconds']})
    print(json.dumps([(r['label'], r['folder'], r['wall_seconds']) for r in rec['runs']], indent=1))


def run_check(exe, args, out):
    cmd = [exe, 'aperture-check', *args, '--json', str(out)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    print(' '.join(args), '->', p.returncode, p.stderr.strip().splitlines()[-1] if p.stderr.strip() else '')
    return json.loads(out.read_text(encoding='utf-8')) if p.returncode == 0 else {'error': p.stderr[-2000:]}


def check(exe):
    rec = load()
    by = {r['label']: r['folder'] for r in rec['runs']}
    res = {}
    # 1. The direct measurement: every frame of every sweep.
    res['dense'] = run_check(exe, ['--reference', '800', '--arm', f"800={by['f8a']}", '--arm', f"560={by['f56']}",
                                   '--arm', f"1100={by['f11']}"], SCRATCH / 'check-dense.json')
    # 2. The pass's geometry: f/8's 25 against nine of each other, 24 apart.
    res['pass_geometry'] = run_check(exe, ['--reference', '800', '--arm', f"800={by['f8a']}", '--arm', f"560={by['f56']}",
                                           '--arm', f"1100={by['f11']}", '--stride', '560=3', '--stride', '1100=3'],
                                     SCRATCH / 'check-pass.json')
    # 3. Control: f/8 again, minutes later (drift and the lamp), labelled 801 so the engine keeps it apart.
    res['repeat'] = run_check(exe, ['--reference', '800', '--arm', f"800={by['f8a']}", '--arm', f"801={by['f8b']}"],
                              SCRATCH / 'check-repeat.json')
    (SCRATCH / 'check.json').write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        if 'error' in v:
            print(k, 'ERROR', v['error'][-300:])
            continue
        print(k, v['reason'], '| control', round(v['control']['fine'], 3), '| clean', v['clean'])
        for c in v['compared']:
            print('   ', c['f_number'], 'tiles', c['tiles'], 'fine %.3f +- %.3f' % (c['fine'], c['fine_error']),
                  'mid %.3f' % c['mid'], 'shift %.1f +- %.1f' % (c['focus_shift'], c['focus_shift_error']),
                  'width %.2f' % c['width_ratio'])


def shutter(archive_tool, exiftool):
    rec = load()
    out = SCRATCH / 'exif'
    out.mkdir(exist_ok=True)
    rows = []
    for r in rec['runs']:
        first = sorted(pathlib.Path(r['folder']).glob('*.ARW*'))[0]
        if first.suffix == '.straw':
            dest = out / r['label']
            dest.mkdir(exist_ok=True)
            subprocess.run([archive_tool, 'restore', str(first), '--output-dir', str(dest)], check=True, capture_output=True)
            raw = next(dest.glob('*.ARW'))
        else:
            raw = first
        p = subprocess.run([exiftool, '-j', '-ShutterCount', '-ElectronicFrontCurtainShutter', '-ShutterType',
                            '-SonyRawFileType', '-FNumber', '-ExposureTime', str(raw)], capture_output=True, text=True)
        rows.append({'label': r['label'], **json.loads(p.stdout)[0]})
    (SCRATCH / 'shutter.json').write_text(json.dumps(rows, indent=1))
    print(json.dumps(rows, indent=1))


def delete():
    rec = load()
    started = rec.get('started_unix') or json.loads(stack8.FOUND.read_text()).get('found_unix', 0)
    for r in rec['runs']:
        if pathlib.Path(r['folder']).exists():
            print('deleted', r['folder'], rigx.delete_capture(r['folder'], started - 60), 'bytes')


def delete_pass(record):
    """The runs the headless Calibrate pass left (its kept survey; proofs delete themselves)."""
    rec = json.loads(pathlib.Path(record).read_text())
    if rec.get('skipped'):
        return
    base = rigx.CAPTURES
    for name in rec.get('runs_made', []):
        if (base / name).exists():
            print('deleted', name, rigx.delete_capture(str(base / name), rec['started_unix'] - 60), 'bytes')


def restore():
    f = json.loads(stack8.FOUND.read_text())
    p = f['plan']
    s = rigx.idle()
    if s['connected'] and (s['plan']['step'], s['plan']['settle_ms']) != (p['step'], p['settle_ms']):
        rigx.cmd('settings', step=p['step'], settle_ms=p['settle_ms'], approach=p['approach'],
                 capture_timeout_s=p['capture_timeout_s'])
        rigx.idle()
    if CONNECTED.exists():
        # the camera's own aperture, exposure, shot count and lens position, read at its first connection
        c = json.loads(CONNECTED.read_text())
        f = dict(f, exposure=c['exposure'], shots_per_plane=c['shots_per_plane'], position=c['position'])
        merged = SCRATCH / 'found-restore.json'
        merged.write_text(json.dumps(f, indent=1))
        stack8.FOUND = merged
    stack8.restore()


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'found':
        stack8.found()
    elif mode == 'direct':
        direct(int(sys.argv[2]))
    elif mode == 'check':
        check(sys.argv[2])
    elif mode == 'shutter':
        shutter(sys.argv[2], sys.argv[3])
    elif mode == 'delete':
        delete()
    elif mode == 'delete-pass':
        delete_pass(sys.argv[2])
    elif mode == 'restore':
        restore()
    else:
        raise SystemExit(__doc__)
