"""Fail-safe for the rig night: run once by a one-time scheduled task (07:30). Acts only if the rig lane
did not finish (C:/strehl-scratch/sw/locks/rig.lock still exists): lamp off, camera off through the
host, the thermostat back to the mode recorded before the night, all logged to series.jsonl; then
leaves a note beside the lock. The lane deletes the task when it finishes normally.
"""
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import night  # noqa: E402
import rigx  # noqa: E402

if not night.LOCK.exists():
    sys.exit(0)
rigx.note({'event': 'watchdog', 'acting': True})
errors = []
try:
    night.safe()
except Exception as e:  # noqa: BLE001
    errors.append('safe: ' + repr(e))
try:
    if night.HEATER_FOUND.exists():
        night.heater('restore')
except Exception as e:  # noqa: BLE001
    errors.append('heater: ' + repr(e))
(night.LOCK.parent / 'rig-watchdog.txt').write_text(time.strftime('%Y-%m-%d %H:%M:%S') + ' watchdog acted; errors: '
                                                     + json.dumps(errors) + '\n')
rigx.note({'event': 'watchdog', 'done': True, 'errors': errors})
