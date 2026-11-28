"""W3/H18 on the rig: a calibration stopped in its survey stops the host's survey and sets
four-shot again. Run with the test desktop launched (desk.py launch).

  python stop-test.py
"""
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LOG = HERE / 'host-checks.jsonl'


def desk(*args):
    p = subprocess.run(['python', str(HERE / 'desk.py'), *args], capture_output=True, text=True)
    return p.stdout


def calib():
    out = desk('snap')
    try:
        return json.loads(out)
    except Exception:
        return {}


before = bench.state()
print('before', before['shots_per_plane'], before['phase'], flush=True)
print(desk('call', 'calibrate')[:200], flush=True)
t0 = time.time()
# Wait for the survey to be on the host and a few frames in.
while True:
    s = bench.state()
    c = calib()
    stage = (c.get('pass') or {}).get('stage')
    if stage == 'survey' and s['phase'] == 'capturing' and (s.get('completed') or 0) >= 4:
        break
    assert time.time() - t0 < 600, (stage, s['phase'])
    time.sleep(2)
survey_seq = s['sequence_id']
taken_at_stop = s.get('completed')
total = s.get('total')
print('stopping at', taken_at_stop, 'of', total, flush=True)
t_stop = time.time()
print(desk('call', 'stop_calibration')[:200], flush=True)
# The host's survey ends within a group, then four-shot is set again.
s = bench.wait(lambda a: a['sequence_id'] == survey_seq and a['phase'] in ('stopped', 'complete') and not a['busy'], 120)
host_ended = time.time() - t_stop
taken_at_end = s.get('completed')
s = bench.wait(lambda a: a['shots_per_plane'] == 4 and not a['busy'], 120)
four_back = time.time() - t_stop
c = calib()
rec = {'check': 'W3/H18 stop in survey', 'survey_total': total, 'taken_at_stop': taken_at_stop,
       'taken_when_host_ended': taken_at_end, 'host_phase': None, 'host_ended_after_s': round(host_ended, 1),
       'four_shot_back_after_s': round(four_back, 1), 'shots_now': s['shots_per_plane'],
       'pass_stage': (c.get('pass') or {}).get('stage'), 'pass_error': (c.get('pass') or {}).get('error'),
       'calibration_stage': c.get('stage'), 'unix': time.time()}
rec['host_phase'] = bench.state()['phase']
with LOG.open('a') as f:
    f.write(json.dumps(rec) + '\n')
print(json.dumps(rec))
