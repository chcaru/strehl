"""Lane rig-day12, part 2 (2026-12-18): a through-focus series at five apertures, capture only.

    python d12ap.py series     the whole series (two rounds, mirrored order), each run moved off D: as it ends
    python d12ap.py manifest   manifest.json in the aperture folder: one row per RAW

Single-shot RAWs, ISO 100, exposure equalised by the shutter. 33 positions 15 units apart centred on 60,142,
ascending (the host approaches the first from below), the same list for every run. Survey-kind runs through the
host (`capture_positions`): no plan is written, no hold is asked, no desktop runs. The thermostat is only read
(every 30 s, thermostat.jsonl). A file STOP-AP in the scratch ends the series after the current run.
"""
import bisect
import json
import os
import pathlib
import shutil
import sys
import time

import d12  # noqa: E402
from d12 import nl, rigx, night, S, KEEP, CAPS, say, free_gb  # noqa: E402

CENTRE, N, STEP = 60142, 33, 15
POSITIONS = [CENTRE + STEP * (i - N // 2) for i in range(N)]
ARMS = [(560, 0.5), (630, 0.6), (710, 0.8), (800, 1.0), (1100, 2.0)]
ROUNDS = [ARMS, ARMS[::-1]]
OUT = KEEP / 'aperture'
RUNS = S / 'ap-runs.json'
LIMIT_S = 70 * 60
D_NEED_GB = 12.0 + 8.0


def series():
    hb = nl.Heart()  # noqa: F841
    tl = nl.ThermoLog(30)
    t0 = time.time()
    runs = json.loads(RUNS.read_text()) if RUNS.exists() else []
    try:
        assert d12.deadman_armed(), 'dead-man not armed'
        s = rigx.state()
        assert s['connected'] and not s['busy'], 'camera not connected and ready'
        opts = s['exposure']['shutter_options']
        fopts = None
        say('ap: positions', POSITIONS[0], '..', POSITIONS[-1], 'step', STEP, 'n', len(POSITIONS))
        # the lamp and camera warm as the passes did (about 3.5 min of lamp before the first RAW)
        rigx.set_light(True)
        while ((s['power']['camera'] or {}).get('on_for_s') or 0) < 210:
            nl.beat('ap warm')
            time.sleep(5)
            s = rigx.state()
        OUT.mkdir(parents=True, exist_ok=True)
        for r, order in enumerate(ROUNDS, 1):
            d = free_gb('D:/')
            say('ap: round', r, 'D: free %.1f GB' % d)
            if d < D_NEED_GB:
                say('ap: D: too full, stopping')
                return
            for f, t in order:
                if (S / 'STOP-AP').exists() or time.time() - t0 > LIMIT_S:
                    say('ap: stopped (STOP file or time limit)')
                    return
                if any(x['round'] == r and x['f_set'] == f for x in runs):
                    continue
                nl.beat('ap %d f%d' % (r, f))
                code = night.nearest(opts, t)
                rigx.set_light(True)
                s = rigx.set_aperture(f)
                s = rigx.set_exposure(100, code)
                s = rigx.set_shots(1)
                s = rigx.settled()
                e = s.get('exposure') or {}
                began = time.time()
                rec, s2 = rigx.positions_run(POSITIONS, kind='survey', shutters=[code] * len(POSITIONS), timeout=1800)
                src = pathlib.Path(rec['folder'])
                assert src.parent.resolve() == CAPS.resolve(), src
                dst = OUT / ('r%d-f%d-%s' % (r, f, src.name))
                files = [x for x in src.rglob('*') if x.is_file()]
                nb = (len(files), sum(x.stat().st_size for x in files))
                shutil.move(str(src), str(dst))
                files = [x for x in dst.rglob('*') if x.is_file()]
                na = (len(files), sum(x.stat().st_size for x in files))
                row = {'round': r, 'f_set': f, 'f_read': e.get('f_number'), 'shutter_s_asked': t, 'shutter_code': code,
                       'shutter_s_set': night.seconds(code), 'shutter_read': e.get('shutter'), 'iso_read': e.get('iso'),
                       'shots_read': s.get('shots_per_plane'), 'folder': dst.name, 'began_unix': began,
                       'wall_s': round(time.time() - began, 1), 'phase': s2['phase'], 'files_bytes': [nb, na],
                       'moved_equal': nb == na}
                runs.append(row)
                RUNS.write_text(json.dumps(runs, indent=1))
                say('ap: run', json.dumps(row))
        say('ap: series done in %.0f s' % (time.time() - t0))
    finally:
        tl.end()
        try:
            rigx.set_shots(4)
        except Exception as ex:  # noqa: BLE001
            say('ap: four-shot not set back', repr(ex)[:160])


def manifest():
    runs = json.loads(RUNS.read_text())
    th = [json.loads(x) for x in nl.THERMO.read_text().splitlines() if x.strip()]
    th = [x for x in th if x.get('unix_ms') and x.get('mode') is not None]
    tms = [x['unix_ms'] for x in th]
    rows, summary = [], []
    for run in runs:
        folder = OUT / run['folder']
        ev = [json.loads(x) for x in (folder / 'events.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
        rec = [json.loads(x) for x in (folder / 'transfer-receipts.jsonl').read_text(encoding='utf-8').splitlines()
               if x.strip()]
        by = {}
        for e in ev:
            o = e['data'].get('ordinal') if isinstance(e.get('data'), dict) else None
            if o is not None:
                by.setdefault(o, {})[e['event']] = e
        frames = sorted(p.name for p in folder.glob('frame-*'))
        for o in sorted(by):
            b = by[o]
            ci = (b.get('capture_intent') or {}).get('data') or {}
            props = (ci.get('camera_status') or {}).get('properties') or {}
            fc = ((b.get('focus_complete') or {}).get('data') or {}).get('response') or {}
            cb = b.get('capture_buffered') or {}
            cbd = cb.get('data') or {}
            t = cb.get('unix_ms')
            near = None
            if t and tms:
                i = bisect.bisect_left(tms, t)
                c = min((j for j in (i - 1, i) if 0 <= j < len(tms)), key=lambda j: abs(tms[j] - t))
                near = {k: th[c].get(k) for k in ('local', 'mode', 'target_c', 'state', 'indoor_c')}
                near['seconds_off'] = round((tms[c] - t) / 1000, 1)
            rows.append({'file': '%s/%s' % (run['folder'], frames[o]) if o < len(frames) else None,
                         'round': run['round'], 'f_set': run['f_set'],
                         'f_read_camera': (props.get('FNumber') or {}).get('value'),
                         'shutter_code': (cbd.get('exposure') or {}).get('shutter'),
                         'shutter_s': night.seconds((cbd.get('exposure') or {}).get('shutter') or 0),
                         'shutter_read_camera': (props.get('ShutterSpeed') or {}).get('value'),
                         'iso': (cbd.get('exposure') or {}).get('iso'),
                         'iso_read_camera': (props.get('IsoSensitivity') or {}).get('value'),
                         'position_commanded': fc.get('requested'), 'position_read': fc.get('readback'),
                         'capture_unix_ms': t, 'capture_local': time.strftime('%H:%M:%S', time.localtime(t / 1000)) if t else None,
                         'lamp_watts': (cbd.get('lamp') or {}).get('watts'), 'thermostat': near})
        summary.append({'round': run['round'], 'f_set': run['f_set'], 'raws': len(frames), 'receipts': len(rec),
                        'folder': run['folder']})
    for r in rows:
        assert r['file'] is not None
    out = {'what': 'through-focus series at five apertures, single-shot RAWs, ISO 100, exposure equalised by the '
                   'shutter; 33 positions 15 apart centred on 60,142, ascending; two rounds in mirrored order',
           'positions': POSITIONS, 'runs': runs, 'summary': summary, 'raws': rows}
    (OUT / 'manifest.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(summary, indent=1))
    print('rows', len(rows))


if __name__ == '__main__':
    {'series': series, 'manifest': manifest}[sys.argv[1]]()
