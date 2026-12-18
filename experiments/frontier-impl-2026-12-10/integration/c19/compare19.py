"""Candidate 19: summarise a live19b.sh results folder: the twelve fixture pairs, the request traces line by line against
candidate 18's, and the strip's words and DISK column.   python -I compare19.py <results folder>"""
import json
import os
import re
import sys

r = sys.argv[1]
fx = [json.loads(x) for x in open(os.path.join(r, 'shots.log'), encoding='utf-8') if x.startswith('{')]
same = sum(1 for j in fx if (j.get('compare') or {}).get('same'))
print(f'fixtures: {same} of {len(fx)} identical')


def trace(name):
    j = json.load(open(os.path.join(r, name + '.json'), encoding='utf-8'))
    return [f"{x.get('op')} {json.dumps(x.get('command'), sort_keys=True)}" for x in j.get('host_requests') or []], j


ref, refj = trace('night9-c18-on-1')
print(f'trace c18: {len(ref)} requests; readout', json.dumps(refj['plan_view']['data']['plan_view']['calibration']['readout']))
for n in ('night9-c19-c19off-1', 'night9-c19-c19off-2', 'night9-c19-on-1'):
    t, j = trace(n)
    diff = sum(1 for a, b in zip(ref, t) if a != b) + abs(len(ref) - len(t))
    print(f'trace {n}: {len(t)} requests, {diff} lines differ; readout',
          json.dumps(j['plan_view']['data']['plan_view']['calibration']['readout']))
for n in ('strip-c18-on-1', 'strip-c19-c19off-1', 'strip-c19-c19off-2', 'strip-c19-on-1'):
    j = json.load(open(os.path.join(r, n + '.json'), encoding='utf-8'))
    text = json.dumps(j.get('plan_view'))
    strip = re.findall(r'\d+ planes [^"]{0,60}?GB', text)[:1]
    disk = re.findall(r'(\d+(?:\.\d+)? GB)', text)
    print(f'strip {n}: {strip} DISK/GB figures {disk[:12]}')
