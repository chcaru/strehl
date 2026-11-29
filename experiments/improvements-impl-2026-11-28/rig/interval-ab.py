"""H26 on the rig: four-shot groups at the camera's shortest pixel-shift interval against a
longer one, interleaved in blocks at one focus position, each group checked by the installed
engine's `strehl pixel-shift --json` (the check every capture's error correction uses): its
verdict, the members' local disagreement at p99 against its limit, and the largest member
residual. The RAWs are deleted after the check (a test, not a stack).

  python interval-ab.py BLOCKS PER_BLOCK [INTERVAL]

Blocks alternate shortest, INTERVAL (default 1 s), shortest, ... so slow drift of the rig
falls on both arms. Each block is one `capture_positions` burst of kind `survey` (no desktop
stacks it). Plane periods are logged as provisional (host load not controlled). The interval
is set back to shortest at the end; power, position and exposure are left as found.
"""
import json
import pathlib
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LOG = HERE / 'interval-ab.jsonl'
ENGINE = pathlib.Path(r'C:\Users\chris\AppData\Local\Programs\Strehl\strehl-cli.exe')
SHORTEST = 65535


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def set_interval(value):
    s = settled()
    if (s.get('exposure') or {}).get('pixel_shift_interval') != value:
        bench.cmd('pixel_shift_interval', interval=value, from_state=s)
    return bench.wait(lambda a: not a['busy']
                      and (a.get('exposure') or {}).get('pixel_shift_interval') == value, 60)


def burst(position, n):
    s = settled()
    seq = s['sequence_id'] + 1
    t0 = time.time()
    bench.cmd('capture_positions', positions=[position] * n, keep_power_on=True, kind='survey',
              from_state=s)
    s = bench.wait(lambda a: a['sequence_id'] == seq and a['phase'] in ('complete', 'stopped', 'fault')
                   and not a['busy'], 60 + 30 * n)
    wall = time.time() - t0
    bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 600)
    s = bench.state()
    assert s['phase'] == 'complete', (s['phase'], s.get('message'))
    rec = (s['storage'] or {}).get('receipt') or {}
    folder = pathlib.Path(rec['path'].replace(chr(92) * 2 + '?' + chr(92), '')).parent
    return folder, wall, s


def periods(folder):
    events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()
              if line.strip()]
    intents = [e['unix_ms'] / 1000.0 for e in events if e.get('event') == 'focus_intent']
    return [round(b - a, 2) for a, b in zip(intents, intents[1:])]


def check(folder):
    out = pathlib.Path(tempfile.gettempdir()) / ('interval-ab-' + folder.name + '.json')
    p = subprocess.run([str(ENGINE), 'pixel-shift', '--json', str(out), str(folder)], capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=1800)
    assert p.returncode == 0, p.stderr[-2000:]
    report = json.loads(out.read_text(encoding='utf-8'))
    out.unlink()
    groups = []
    for g in report.get('groups') or []:
        residual = max((abs(complex(r[0], r[1])) for r in g.get('residual_px') or []), default=None)
        gate = g.get('gate') or {}
        groups.append({'verdict': g.get('verdict'), 'local_px': gate.get('local_px'),
                       'limit_px': gate.get('local_tolerance_px'), 'retake': gate.get('retake'),
                       'reason': gate.get('reason'), 'residual_px': residual,
                       'offsets': g.get('offsets')})
    return groups


def summary(rows):
    local = [g['local_px'] for g in rows if g['local_px'] is not None]
    resid = [g['residual_px'] for g in rows if g['residual_px'] is not None]
    passed = sum(1 for g in rows if g['verdict'] == 'pass')
    return {'groups': len(rows), 'pass': passed, 'retake': sum(1 for g in rows if g['retake']),
            'local_median': round(statistics.median(local), 3) if local else None,
            'local_max': round(max(local), 3) if local else None,
            'residual_median': round(statistics.median(resid), 3) if resid else None,
            'residual_max': round(max(resid), 3) if resid else None}


def main(blocks, per_block, longer):
    s = settled()
    assert s['capabilities'].get('pixel_shift_interval'), 'the host predates H26'
    assert s.get('shots_per_plane') == 4, 'four-shot only'
    ex = s.get('exposure') or {}
    assert longer in (ex.get('pixel_shift_interval_options') or []), ex.get('pixel_shift_interval_options')
    position = s['position']
    before = {'interval': ex.get('pixel_shift_interval'), 'shutter': ex.get('shutter'),
              'iso': ex.get('iso'), 'position': position, 'power': s.get('power')}
    arms = {SHORTEST: [], longer: []}
    timing = {SHORTEST: [], longer: []}
    for b in range(blocks):
        arm = SHORTEST if b % 2 == 0 else longer
        set_interval(arm)
        folder, wall, _ = burst(position, per_block)
        try:
            rows = check(folder)
            per = periods(folder)
        finally:
            shutil.rmtree(folder)
        for g in rows:
            g['block'] = b
        arms[arm] += rows
        timing[arm] += per
        line = {'block': b, 'arm': arm, 'wall_s': round(wall, 1), 'periods_s': per,
                'summary': summary(rows), 'folder': folder.name}
        print(json.dumps(line), flush=True)
    set_interval(SHORTEST)
    after = settled()
    out = {'check': 'H26 pixel-shift interval A/B', 'blocks': blocks, 'per_block': per_block,
           'longer': longer, 'before': before,
           'after': {'interval': (after.get('exposure') or {}).get('pixel_shift_interval'),
                     'position': after.get('position')},
           'arms': {('shortest' if k == SHORTEST else f'{k} s'): {
               'summary': summary(v),
               'plane_period_median_s': round(statistics.median(timing[k]), 2) if timing[k] else None,
               'groups': v} for k, v in arms.items()},
           'unix': time.time()}
    with LOG.open('a') as f:
        f.write(json.dumps(out) + '\n')
    print(json.dumps({k: v['summary'] | {'period': v['plane_period_median_s']}
                      for k, v in out['arms'].items()}, indent=1))


main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1)
