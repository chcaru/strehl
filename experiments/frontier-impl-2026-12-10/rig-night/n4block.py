"""Lane rig-night4, Part 3: one block = live-view recorder 20 s, N four-shot groups at one focus position (f/8, ISO 100,
1 s, lamp on), live-view recorder 20 s again; the block's folder moved to caps\\night4.

    python n4block.py TAG N [POSITION] [--no-rec]

Prints one JSON line: tag, folder, times, the two recorder verdicts.
"""
import json
import subprocess
import sys
import time

import nl
from nl import fr, rigx

tag, n = sys.argv[1], int(sys.argv[2])
pos = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 62739
rec = '--no-rec' not in sys.argv
SCR = nl.SCR
REC = 'C:/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts/stillness_recorder.py'
nl.night.night_start()


def recorder(when):
    if not rec:
        return None
    nl.beat('rec ' + when)
    d = SCR / 'live' / ('%s-%s' % (tag, when))
    d.mkdir(parents=True, exist_ok=True)
    out = d / 'result.json'
    url = (SCR / 'url.txt').read_text().strip()
    r = subprocess.run([sys.executable, REC, 'live', '--url', url, '--key-file', str(SCR / 'key.txt'), '--seconds', '20',
                        '--save', str(d), '--out', str(out)], capture_output=True, text=True, timeout=180)
    try:
        j = json.loads(out.read_text())
    except (OSError, ValueError):
        return dict(exit=r.returncode, err=(r.stderr or r.stdout)[-300:])
    keys = ('verdict', 'frames', 'rms_principal_px', 'principal_deg', 'p2p_x_px', 'p2p_y_px', 'drift_px_min', 'left_out')
    return dict(exit=r.returncode, **{k: j.get(k) for k in keys if k in j}, raw_keys=sorted(j.keys())[:30])


t0 = time.time()
rigx.settled()
if rigx.state().get('position') != pos:
    rigx.cmd('focus', target=pos)
    rigx.wait(lambda q: not q['busy'] and q.get('position') == pos, 300)
before = recorder('before')
nl.beat('block ' + tag)
t1 = time.time()
row = fr.repeat(tag, pos, 800, 100, n, [1.0], shots=4, lamp=True, what='night4 block %s: %d groups at %d, f/8 ISO 100 1 s' % (tag, n, pos))
t2 = time.time()
fr.move(tag)
nl.complete_rows(tag)
folder = [x for x in nl.capture_rows() if x['tag'] == tag][-1]['folder']
after = recorder('after')
th = nl.tread('block ' + tag)
print(json.dumps(dict(tag=tag, folder=folder, start=time.strftime('%H:%M:%S', time.localtime(t1)),
                      end=time.strftime('%H:%M:%S', time.localtime(t2)), seconds=round(t2 - t1),
                      thermostat=[th['mode'], th['target_c'], th['state']], before=before, after=after)))
