"""Lane rig, session 2 (on-rig acceptance): small steps by script. STREHL_RIG_SCR must point at the session's
scratch (C:/strehl-scratch/impl/rig-night2/s2).

    python s2.py frame TAG           camera on and connected (heater untouched), lamp left as it is, one single RAW
                                     where the lens stands (1/8 s ISO 100 f/8), kept and moved; prints the receipt
    python s2.py camera-off          lamp off and camera off through the host (night.safe)
    python s2.py up                  camera on and connected, managed power off (heater untouched)
    python s2.py restore-host        night.restore (the settings found: step, error correction, managed power, subject,
                                     ROI, highlight, exposure, shots, lens) and print the rows
    python s2.py state               brief host state plus holds
"""
import json
import sys

import nl
from nl import fr, night, rigx

if __name__ == '__main__':
    op = sys.argv[1]
    nl.beat('s2 ' + op)
    night.night_start()
    if op == 'up':
        s = nl.day.up()
        print(json.dumps(rigx.brief(s)))
    elif op == 'frame':
        tag = sys.argv[2]
        s = nl.day.up()
        pos = s['position']
        code = fr.code_for(0.125)
        lamp = bool((rigx.state()['power']['light'] or {}).get('on'))
        row = nl.day.run(tag, [pos], 800, 100, [code], 1, 'delivery check: one single RAW where the lens stands',
                         lamp=lamp)
        fr.move(tag)
        nl.complete_rows(tag)
        r = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
        st = rigx.state()['storage']
        print(json.dumps({'folder': r['folder'], 'frames': r.get('frames_on_disk'), 'receipt_ok': (st.get('receipt') or {}).get('ok'),
                          'durable': (st.get('receipt') or {}).get('durable'), 'message': st.get('message')}))
    elif op == 'camera-off':
        s = night.safe()
        print(json.dumps(rigx.brief(s)))
    elif op == 'restore-host':
        night.restore()
    elif op == 'adopt':
        # adopt FOLDER TAG WHAT: a stack the product took for this session: a row in captures.json, then moved
        import pathlib
        import time
        folder, tag, what = sys.argv[2], sys.argv[3], sys.argv[4]
        man = json.loads((pathlib.Path(folder) / 'manifest.json').read_text())
        assert man['started_unix_ms'] / 1000 >= night.night_start() - 60, 'not this session'
        rec = {'folder': folder, 'positions': None, 'shutters': None, 'shots': 4, 'began_unix': man['started_unix_ms'] / 1000,
               'wall_seconds': None, 'state': rigx.brief(rigx.state())}
        fr.register(tag, rec, what, capture_kind=man.get('capture_kind'), adopted_local=time.strftime('%H:%M:%S'))
        fr.move(tag)
        nl.complete_rows(tag)
        r = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
        print(json.dumps({'folder': r['folder'], 'frames': r['frames_on_disk'], 'gb': r['stored_gb']}))
    elif op == 'state':
        s = rigx.state()
        b = rigx.brief(s)
        print(json.dumps({k: b[k] for k in ('phase', 'connected', 'busy', 'position', 'shots', 'iso', 'shutter', 'f', 'ec',
                                             'start', 'end', 'step', 'camera_on', 'light_on', 'light_w', 'manage', 'message', 'sequence_id')}))
        h = s.get('holds')
        print('holds', json.dumps(h)[:3000] if h is not None else None)
    else:
        raise SystemExit(__doc__)
