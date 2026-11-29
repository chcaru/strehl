"""Rig check of the desktop's guide frames (2026-11-29): a short stack started through a
headless test desktop's `start_capture` with `guide_frames`, managed power on, then the
outcome read from the host and the stack's folder. The test stack is deleted after.

  python desk-guide-check.py EXE

Uses ../../improvements-impl-2026-11-28/rig/desk.py (scratch LOCALAPPDATA, the owner's
capture settings copied). Prints the guide frames' stages as they change, the host's
power and camera settings at the end, and the guide folder's index.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
DESK = HERE.parents[1] / 'improvements-impl-2026-11-28' / 'rig' / 'desk.py'
sys.path.insert(0, str(HERE.parents[2] / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LO, HI, STEP = 57300, 57454, 14
LOG = HERE / 'desk-guide-check.jsonl'


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'] and not s.get('command_pending'), timeout)


def focus(t):
    s = settled()
    bench.cmd('focus', target=t, from_state=s)
    bench.wait(lambda a: not a['busy'] and a.get('position') == t, 90)


def desk(*args):
    p = subprocess.run([sys.executable, str(DESK), *args], capture_output=True, text=True)
    return p.stdout.strip()


def main(exe):
    # The plan: a short range, step 14, no highlight groups, power managed.
    s = settled()
    if not s['power'].get('manage_stack'):
        bench.cmd('power_plan', enabled=True, from_state=s)
        bench.wait(lambda a: not a['busy'] and a['power']['manage_stack'], 60)
    s = settled()
    plan = s['plan']
    bench.cmd('settings', step=STEP, settle_ms=plan['settle_ms'], approach=plan['approach'],
              capture_timeout_s=plan['capture_timeout_s'], from_state=s)
    s = settled()
    bench.cmd('highlight', highlight=None, from_state=s)
    focus(LO - plan['approach'])
    focus(LO)
    s = settled()
    bench.cmd('mark', start=True, from_state=s)
    focus(HI)
    s = settled()
    bench.cmd('mark', start=False, from_state=s)
    s = settled()
    before = {'exposure': s['exposure'], 'shots': s['shots_per_plane'], 'plan': s['plan'],
              'power': s['power']}
    print('before', json.dumps({k: before[k] for k in ('shots', 'plan')}),
          before['exposure']['iso'], before['exposure']['shutter'], before['exposure']['f_number'], flush=True)
    if exe != 'running':
        print(desk('launch', exe)[:300], flush=True)
        time.sleep(8)
    print(desk('call', 'open_capture')[:300], flush=True)
    time.sleep(12)
    print(desk('call', 'start_capture', json.dumps({'guide_frames': True, 'subject': 'guide-frame-check'}))[:600], flush=True)
    t0 = time.time()
    last = None
    seq0 = s['sequence_id']
    with LOG.open('a') as log:
        while time.time() - t0 < 1800:
            # desk.py's helpers without its command line (its main() call follows `def main`).
            raw = subprocess.run([sys.executable, '-c',
                                  'import json;p=r"%s";g={"__file__":p,"__name__":"desk"};'
                                  'exec(open(p).read().split("def main")[0],g);'
                                  'print(json.dumps(g["capture"](g["snapshot"]()).get("tools",{}).get("guide_frames")))'
                                  % DESK], capture_output=True, text=True).stdout.strip()
            try:
                g = json.loads(raw.splitlines()[-1])
            except Exception:
                g = {'error': raw[-300:]}
            h = bench.state()
            row = {'t': round(time.time() - t0, 1), 'guide': g, 'phase': h['phase'], 'seq': h['sequence_id'],
                   'camera_on': h['power']['camera']['on'], 'light_on': h['power']['light']['on'],
                   'connected': h['connected']}
            log.write(json.dumps(row) + '\n')
            key = (g.get('stage') if isinstance(g, dict) else None, h['phase'], h['sequence_id'], row['camera_on'])
            if key != last:
                print(json.dumps(row)[:500], flush=True)
                last = key
            if isinstance(g, dict) and g.get('stage') in ('done', 'failed'):
                break
            time.sleep(3)
    h = bench.state()
    print('end host', json.dumps({'phase': h['phase'], 'connected': h['connected'], 'power': {
        'camera': h['power']['camera']['on'], 'light': h['power']['light']['on'],
        'manage': h['power']['manage_stack']}, 'exposure': {k: (h.get('exposure') or {}).get(k) for k in (
            'iso', 'shutter', 'f_number')}, 'shots': h.get('shots_per_plane')}), flush=True)
    print(desk('shutdown')[:300], flush=True)
    # The stack: the newest stack folder after seq0.
    stacks = sorted(pathlib.Path('D:/StrehlCaptures').glob('stack-*'), key=lambda p: p.stat().st_mtime)
    stack = stacks[-1]
    guide = stack / 'guide' / 'guide.json'
    print('stack', stack, 'frames', len(list(stack.glob('frame-*'))), flush=True)
    if guide.exists():
        idx = json.loads(guide.read_text())
        print('guide', json.dumps([(f['file'], f['position'], f['when'], f['f_number'], f['iso'], f['shutter_s'])
                                   for f in idx['frames']]), flush=True)
    else:
        print('no guide.json', flush=True)
    return stack


if __name__ == '__main__':
    main(sys.argv[1])
