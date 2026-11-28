"""H22b: two clients send at once (as the desktop and a script did on 2026-11-28). Each trial
reads one state, then two threads post a focus command each from that same state. Counts, per
trial, how many were answered 200 and how many were carried out.

  python two-clients.py TRIALS A B
"""
import json
import pathlib
import sys
import threading
import time
import uuid

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LOG = HERE / 'host-checks.jsonl'


def post(s, target, out, i):
    body = {'id': str(uuid.uuid4()), **{k: s[k] for k in ('camera_revision', 'plan_revision', 'sequence_id')},
            'command': {'op': 'focus', 'target': target}}
    r = bench.client.post(bench.URL + '/api/command', json=body, timeout=10)
    out[i] = (r.status_code, None if r.ok else (r.json().get('error') or '')[:100])


def main(trials, a, b):
    rows = []
    for t in range(trials):
        s = bench.wait(lambda x: x['editable'] and not x['busy'], 90)
        start = s.get('position')
        targets = (a + t, b + t)
        out = [None, None]
        threads = [threading.Thread(target=post, args=(s, targets[i], out, i)) for i in range(2)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        s = bench.wait(lambda x: not x['busy'], 60)
        time.sleep(0.5)
        s = bench.wait(lambda x: not x['busy'], 60)
        landed = s.get('position')
        ok = [o[0] == 200 for o in out]
        done = [landed == targets[i] for i in range(2)]
        rows.append({'answers': [o[0] for o in out], 'errors': [o[1] for o in out], 'landed': landed,
                     'start': start, 'targets': targets, 'message': (s.get('message') or '')[:100]})
        silent = [ok[i] and not done[i] for i in range(2)]
        print(t, out, 'landed', landed, 'silent drop' if all(ok) and not any(done) else '', flush=True)
    both_200 = sum(1 for r in rows if r['answers'] == [200, 200])
    none_done = sum(1 for r in rows if r['answers'].count(200) >= 1 and r['landed'] not in r['targets'])
    rec = {'check': 'H22b two clients', 'trials': trials, 'both_answered_200': both_200,
           'a_200_command_not_carried_out': none_done, 'rows': rows[:12], 'unix': time.time()}
    with LOG.open('a') as f:
        f.write(json.dumps(rec) + '\n')
    print(json.dumps({k: rec[k] for k in ('check', 'trials', 'both_answered_200', 'a_200_command_not_carried_out')}))


main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
