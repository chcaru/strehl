"""Lane rig-night4, Part 3: a series of short blocks at one focus position, each scored before the next.

    python n4series.py PREFIX N_GROUPS UNTIL_HHMM [POSITION]

Each round: lamp on; live-view recorder 20 s; N_GROUPS four-shot groups (f/8, ISO 100, 1 s); the block moved to
caps\\night4; thermostat read; scored with n4score.py against night 3's still stack (n1) and block A. A final
recorder after the last block. One JSON line per round in <scratch>/series-PREFIX.jsonl and on stdout.
"""
import json
import subprocess
import sys
import time

import nl
from nl import fr, rigx

prefix, n, until = sys.argv[1], int(sys.argv[2]), sys.argv[3]
pos = int(sys.argv[4]) if len(sys.argv) > 4 else 62739
REFS = __import__('os').environ.get('N4_REFS', 'stack-1797077710177-12054 stack-1797158883293-33580').split()
SCR = nl.SCR
REC = 'C:/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts/stillness_recorder.py'
OUT = SCR / ('series-%s.jsonl' % prefix)
nl.night.night_start()


def recorder(name):
    nl.beat('rec ' + name)
    d = SCR / 'live' / name
    d.mkdir(parents=True, exist_ok=True)
    out = d / 'result.json'
    r = subprocess.run([sys.executable, REC, 'live', '--url', (SCR / 'url.txt').read_text().strip(), '--key-file',
                        str(SCR / 'key.txt'), '--seconds', '20', '--save', str(d), '--out', str(out)],
                       capture_output=True, text=True, timeout=180)
    try:
        j = json.loads(out.read_text())
    except (OSError, ValueError):
        return dict(exit=r.returncode, err=(r.stderr or r.stdout)[-200:])
    return {k: j[k] for k in j if k not in ('registered', 'spans', 'spectrum', 'series')}


hh, mm = int(until[:2]), int(until[2:])
lt = time.localtime()
end = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))
i = 0
while time.time() < end:
    i += 1
    tag = '%s%d' % (prefix, i)
    rigx.settled()
    rigx.set_light(True)
    if rigx.state().get('position') != pos:
        rigx.cmd('focus', target=pos)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == pos, 300)
    rec = recorder(tag + '-before')
    nl.beat('series ' + tag)
    t1 = time.time()
    fr.repeat(tag, pos, 800, 100, n, [1.0], shots=4, lamp=True, what='night4 %s: %d groups at %d' % (tag, n, pos))
    t2 = time.time()
    fr.move(tag)
    nl.complete_rows(tag)
    folder = [x for x in nl.capture_rows() if x['tag'] == tag][-1]['folder']
    th = nl.tread('series ' + tag)
    nl.beat('score ' + tag)
    sc = subprocess.run([sys.executable, 'n4score.py', 'block', tag, folder] + REFS, capture_output=True, text=True)
    try:
        score = json.loads(sc.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        score = dict(err=sc.stderr[-300:])
    line = dict(tag=tag, folder=folder, start=time.strftime('%H:%M:%S', time.localtime(t1)),
                end=time.strftime('%H:%M:%S', time.localtime(t2)), thermostat=[th['mode'], th['target_c'], th['state']],
                recorder_before=rec, score=score)
    with OUT.open('a') as f:
        f.write(json.dumps(line) + '\n')
    print(tag, line['start'], ' '.join('%s med %s share %s' % (r[-14:], score.get(r, {}).get('median'), score.get(r, {}).get('share_smeared')) for r in REFS),
          'ingroup', score.get('ingroup_share_under_0.978'), 'rec', rec.get('verdict', rec.get('error')), flush=True)
final = recorder('%s-final' % prefix)
with OUT.open('a') as f:
    f.write(json.dumps(dict(final_recorder=final)) + '\n')
print('final recorder', final.get('verdict', final.get('error')), flush=True)
