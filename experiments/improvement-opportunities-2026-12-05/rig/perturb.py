"""Find what drives the slow drift: switch one heat source off for ten minutes and watch the twins.

  python perturb.py lamp      twin pass, lamp off 10 min (camera stays on), lamp on, passes at 0, 2, 4, 7 min
  python perturb.py camera    twin pass, camera off 10 min (lamp stays on), camera on, passes at 0, 2, 4, 7 min

Every pass photographs twins.POSITIONS once, single shot, at the base exposure. Labels continue the
twin-pNN numbering in series.jsonl so twin-register.py picks them up.
"""
import json
import sys
import time

import twins
from rig import LOG, bench, note, settled

OFF_SECONDS = 600
AFTER_MINUTES = (0, 2, 4, 7)


def next_number():
    n = 0
    for line in LOG.open():
        label = json.loads(line).get('label', '')
        if label.startswith('twin-p'):
            n = max(n, int(label[6:].split('-')[0]))
    return n + 1


def passes(tag):
    t0 = time.time()
    for minutes in AFTER_MINUTES:
        wait = t0 + minutes * 60 - time.time()
        if wait > 0:
            time.sleep(wait)
        twins.run('twin-p%d-%s%d' % (next_number(), tag, minutes), twins.POSITIONS)


def lamp():
    twins.run('twin-p%d-prelamp' % next_number(), twins.POSITIONS)
    settled()
    bench.cmd('power', device='light', on=False)
    note({'label': 'light', 'on': False})
    time.sleep(OFF_SECONDS)
    settled()
    bench.cmd('power', device='light', on=True)
    note({'label': 'light', 'on': True})
    bench.wait(lambda a: not a['busy'] and (a['power']['light'] or {}).get('on'), 60)
    time.sleep(6)
    passes('lamp')


def camera():
    twins.run('twin-p%d-precam' % next_number(), twins.POSITIONS)
    settled()
    bench.cmd('power', device='camera', on=False)
    note({'label': 'camera', 'on': False})
    time.sleep(OFF_SECONDS)
    bench.wait(lambda a: not a['busy'], 150)
    bench.cmd('power', device='camera', on=True)
    note({'label': 'camera', 'on': True})
    time.sleep(3)
    bench.wait(lambda a: not a['busy'], 150)
    if not bench.state()['connected']:
        bench.cmd('connect')
        bench.wait(lambda a: a['connected'] and not a['busy'], 150)
    s = settled()
    note({'label': 'camera-back', 'position': s.get('position'), 'shots': s.get('shots_per_plane'),
          'exposure': s.get('exposure')})
    passes('cam')


if __name__ == '__main__':
    for what in sys.argv[1:]:
        {'lamp': lamp, 'camera': camera}[what]()
    print('done', time.time())
