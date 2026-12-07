"""Poll the host's state every few seconds and log power, phase and live-view counters (read only).

  python poll.py OUT.jsonl [PERIOD_S=5]

Each line: unix, phase, busy, connected, position, camera plug watts and on_for_s, light watts, the
preview generation and age (the host's live-view pulls), shots per plane. Stops on Ctrl-C or when the
file C:/strehl-scratch/night/rig/poll.stop exists.
"""
import json
import pathlib
import sys
import time

import rigx

out = pathlib.Path(sys.argv[1])
period = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
stop = rigx.SCRATCH / 'poll.stop'
while not stop.exists():
    t = time.time()
    try:
        s = rigx.bench.state()
        rec = {'unix': round(t, 2), **{k: v for k, v in rigx.brief(s).items() if k not in ('highlight', 'message')}}
    except Exception as e:  # noqa: BLE001
        rec = {'unix': round(t, 2), 'error': repr(e)[:200]}
    with out.open('a') as f:
        f.write(json.dumps(rec) + '\n')
    time.sleep(max(0.2, period - (time.time() - t)))
