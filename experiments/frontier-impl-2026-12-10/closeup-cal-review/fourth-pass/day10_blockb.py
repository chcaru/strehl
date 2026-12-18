"""Review of lane closeup-cal, fourth pass: rig day 10's block B re-measured from the kept stacks' records (READ ONLY:
manifest, events.jsonl, transfer-receipts.jsonl of each folder under CAPS) and the rig lane's logs (RESULTS). Writes
nothing but stdout.

    python -I day10_blockb.py CAPS RESULTS
"""
import datetime
import json
import os
import sys

caps, results = sys.argv[1], sys.argv[2]


def local(ms):
    return datetime.datetime.fromtimestamp(ms / 1000).strftime('%H:%M:%S')


for name in sorted(os.listdir(caps)):
    d = os.path.join(caps, name)
    if not name.startswith('stack-'):
        continue
    ev = [json.loads(x) for x in open(os.path.join(d, 'events.jsonl'), encoding='utf-8') if x.strip()]
    rec = [json.loads(x) for x in open(os.path.join(d, 'transfer-receipts.jsonl'), encoding='utf-8') if x.strip()]
    rec = sorted((r for r in rec if str(r.get('logical_name', '')).endswith('.ARW') and r.get('ok')),
                 key=lambda r: r['logical_name'])
    jr = []
    for e in ev:
        if e.get('event') == 'capture_buffered':
            dd = e['data']
            for f in dd['response']['camera_reply'].get('files') or []:
                jr.append((dd['exposure'].get('shutter'), f['bytes']))
    paired = len(jr) == len(rec) and all(r['bytes'] == j[1] for r, j in zip(rec, jr))
    by = {}
    for r, j in zip(rec, jr):
        by.setdefault(j[0], []).append(r['storage_bytes'])
    total = sum(r['storage_bytes'] for r in rec)
    print('==', name, 'RAWs', len(rec), 'paired', paired, 'stored %.3f GB' % (total / 1e9))
    for sh, v in sorted(by.items(), key=lambda kv: -(kv[0] >> 16) / (kv[0] & 0xFFFF)):
        print('   shutter %s/%s: %d RAWs, mean %.2f MB (%.2f to %.2f)' % (sh >> 16, sh & 0xFFFF, len(v),
              sum(v) / len(v) / 1e6, min(v) / 1e6, max(v) / 1e6))
    for e in ev:
        k = e.get('event')
        if k and k.startswith('hold') or k in ('finished', 'holds_settled'):
            data = json.dumps(e.get('data'))[:260]
            print('   %s %s %s' % (local(e['unix_ms']) if e.get('unix_ms') else '?', k, data))
    planes = [e['data'].get('ordinal') for e in ev if e.get('event') == 'focus_complete']
    print('   focus_complete events', len(planes))
print('== thermostat around 13:55')
for line in open(os.path.join(results, 'thermostat.jsonl'), encoding='utf-8'):
    if '13:5' in line or '13:56' in line:
        print('  ', line.strip()[:220])
print('== d3log 13:54 to 13:57, and hold lines')
for line in open(os.path.join(results, 'd3log.txt'), encoding='utf-8', errors='replace'):
    if line[:5] in ('13:55', '13:56') or (line.startswith('12:25') and 'HOLD' in line):
        print('  ', line.strip()[:230])
