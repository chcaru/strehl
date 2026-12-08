"""Restore the controller's plan on the rig after the 2026-12-08 install (pi-deploy lane, root's request).

  python rig.py

Camera plug on through the host (it wakes and connects the camera; no exposure), `restore.py rig`,
check against found.json, then the camera off through the host (standby, then the plug), lamp left
as found. A watcher logs every distinct phase and message to rig-series.jsonl while it runs and stops
the run if the host enters a capturing, scanning or test phase. Prints no keys.
"""
import json
import pathlib
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402
import restore  # noqa: E402

LOG = HERE / 'rig-series.jsonl'
SHOOTING = ('capturing', 'scanning', 'paused', 'surveying', 'testing', 'test_shot')
stop = threading.Event()
seen = []


def brief(s):
    pw = s.get('power') or {}
    return {'phase': s.get('phase'), 'connected': s.get('connected'), 'busy': s.get('busy'),
            'message': s.get('message'), 'position': s.get('position'),
            'lens_restored': s.get('lens_restored'), 'camera_on': (pw.get('camera') or {}).get('on'),
            'light_on': (pw.get('light') or {}).get('on'), 'manage': pw.get('manage_stack'),
            'usb': s.get('usb_speed_mbps'), 'completed': s.get('completed'),
            'storage_state': (s.get('storage') or {}).get('state'),
            'captured_frames': (s.get('storage') or {}).get('captured_frames')}


def note(event, s):
    rec = {'local': time.strftime('%Y-%m-%d %H:%M:%S'), 'event': event, **brief(s)}
    with LOG.open('a', encoding='utf8') as f:
        f.write(json.dumps(rec) + '\n')
    print(json.dumps(rec), flush=True)


def watch():
    last = None
    while not stop.is_set():
        try:
            s = bench.state()
        except Exception:  # noqa: BLE001
            time.sleep(0.3)
            continue
        key = (s.get('phase'), s.get('message'), s.get('connected'))
        if key != last:
            note('watch', s)
            seen.append(s.get('phase'))
            last = key
        time.sleep(0.3)


def idle(timeout=120):
    return bench.wait(lambda a: not a['busy'], timeout)


def main():
    s = idle()
    assert not s['connected'] and not s['power']['camera']['on'] and not s['power']['light']['on'], brief(s)
    note('found', s)
    t = threading.Thread(target=watch, daemon=True)
    t.start()
    try:
        bench.cmd('power', from_state=s, device='camera', on=True)
        s = bench.wait(lambda a: not a['busy'] and a['connected'], 180)
        note('connected', s)
        assert not any(p in SHOOTING for p in seen), seen
        restore.rig()
        s = idle()
        note('restored', s)
        assert not any(p in SHOOTING for p in seen), seen
    finally:
        s = idle()
        if s['connected'] or s['power']['camera']['on']:
            bench.cmd('power', from_state=s, device='camera', on=False)
            s = bench.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 180)
        if (s['power']['light'] or {}).get('on'):
            bench.cmd('power', from_state=s, device='light', on=False)
            s = bench.wait(lambda a: not a['busy'] and not (a['power']['light'] or {}).get('on'), 60)
        time.sleep(1.0)
        stop.set()
        t.join(5)
        note('final', s)
    print('phases seen', sorted(set(seen)))
    restore.check()


if __name__ == '__main__':
    main()
