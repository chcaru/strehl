"""Review of lane expose-long: capture time of each stack from its own journal (events.jsonl), read in place.

  python journal_time.py <capture folder> ...

Per stack: wall from 'created' to 'finished'; from the first focus_intent to the last capture_buffered; per group
(capture_intent -> capture_buffered, keyed by tier); the shutter per group (from the exposure's shutter code); and the
time between groups (capture_buffered -> next capture_intent, which holds the focus move when it is not overlapped).
Sony shutter codes: high 16 bits numerator, low 16 bits denominator.
"""
import collections
import json
import pathlib
import statistics
import sys


def shutter_s(code):
    return (code >> 16) / (code & 0xFFFF)


for d in sys.argv[1:]:
    d = pathlib.Path(d)
    ev = [json.loads(l) for l in open(d / 'events.jsonl', encoding='utf-8')]
    t = {}
    for e in ev:
        t.setdefault(e['event'], []).append(e)
    created = t['created'][0]['unix_ms']
    finished = t['finished'][0]['unix_ms'] if 'finished' in t else None
    first_focus = t['focus_intent'][0]['unix_ms']
    last_buf = t['capture_buffered'][-1]['unix_ms']
    intents = {}
    groups = collections.defaultdict(list)
    shutters = collections.Counter()
    for e in ev:
        if e['event'] == 'capture_intent':
            intents[(e['data']['ordinal'], e['data'].get('tier'), e['data']['exposure']['shutter'])] = e['unix_ms']
        if e['event'] == 'capture_buffered':
            k = (e['data']['ordinal'], e['data'].get('tier'), e['data']['exposure']['shutter'])
            groups[k[1]].append((e['unix_ms'] - intents[k]) / 1000)
            shutters[(k[1], shutter_s(k[2]), e['data']['response'].get('pixel_shift_shots'))] += 1
    gaps = []
    bufs = [e['unix_ms'] for e in ev if e['event'] == 'capture_buffered']
    ints = [e['unix_ms'] for e in ev if e['event'] == 'capture_intent']
    for b in bufs:
        nxt = [i for i in ints if i > b]
        if nxt:
            gaps.append((nxt[0] - b) / 1000)
    print(d.name)
    print('  created -> finished %.1f s; first focus -> last group %.1f s; groups %d' % (
        (finished - created) / 1000 if finished else float('nan'), (last_buf - first_focus) / 1000,
        len(t['capture_buffered'])))
    for k, v in sorted(shutters.items(), key=str):
        print('  tier %s shutter %.4g s shots %s: %d groups' % (k[0], k[1], k[2], v))
    for tier, v in groups.items():
        print('  tier %s group time: mean %.2f median %.2f min %.2f max %.2f s, sum %.1f s' % (
            tier, statistics.mean(v), statistics.median(v), min(v), max(v), sum(v)))
    if gaps:
        print('  between groups: mean %.2f median %.2f max %.2f s, sum %.1f s' % (
            statistics.mean(gaps), statistics.median(gaps), max(gaps), sum(gaps)))
    retakes = [e for e in ev if 'retake' in e['event']]
    if retakes:
        print('  retake events:', len(retakes))
