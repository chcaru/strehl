"""Lane rig, day 8: the replay journal's first groups and every demoted or flagged group, per arm (facts only).

    python d8look.py NAME=journal.jsonl [...]

Per row: plane, tier, group id, verdict, reason (first 90 characters), member smear scores, witness pair shift (px).
The first rows are those of plane 1 in the journal's order.
"""
import json
import sys


def line(r):
    sm = r.get('smear') or {}
    return '  plane %-3s %-9s group %-5s %-9s scores %s shift %s reason %s' % (
        r.get('plane'), r.get('tier'), r.get('group_id'), r.get('verdict'),
        [m.get('score') for m in sm.get('members') or []], r.get('witness_pair_shift_px'),
        (r.get('reason') or '')[:90].encode('ascii', 'replace').decode())


for arg in sys.argv[1:]:
    name, path = arg.split('=', 1)
    rows = [json.loads(x) for x in open(path, encoding='utf-8') if x.strip()]
    print(name, len(rows), 'rows')
    print(' plane 1:')
    for r in rows:
        if r.get('plane') == 1:
            print(line(r))
    print(' demoted, flagged or retaken:')
    for r in rows:
        if r.get('verdict') not in ('pass', 'highlight') or (r.get('smear') or {}).get('flagged') or r.get('retake'):
            print(line(r))
