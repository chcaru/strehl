"""Lane step0-analysis: the capture facts of a night 9 stack from its journal (read only).

    python -I facts.py <capture dir>

Prints: planes, focus range and step, groups by tier and shutter, RAWs and bytes on disk, the first capture intent,
the last buffered group, minutes of capture, seconds per plane, the hold events, and the subject_left_out event.
"""
import collections
import json
import pathlib
import sys
import time

f = pathlib.Path(sys.argv[1])
m = json.loads((f / 'manifest.json').read_text(encoding='utf-8'))
ev = [json.loads(line) for line in open(f / 'events.jsonl', encoding='utf-8')]
fp = m['focus_positions']
print('folder', f.name, 'kind', m.get('capture_kind'), 'shots', m.get('pixel_shift_shots'))
print('planes %d, focus %d to %d, step %s' % (len(fp), fp[0], fp[-1], m['plan'].get('step')))


def t(ms):
    return time.strftime('%H:%M:%S', time.localtime(ms / 1000))


for e in ev:
    if e['event'] in ('subject_left_out', 'hold_applied', 'holds_settled', 'camera_warm_up', 'program', 'hold_kept',
                      'holds', 'finished', 'camera_power'):
        print(t(e['unix_ms']), e['event'], json.dumps(e['data'])[:700])
buf = [e for e in ev if e['event'] == 'capture_buffered']
intent = [e for e in ev if e['event'] == 'capture_intent']
c = collections.Counter((e['data'].get('tier'), e['data'].get('exposure', {}).get('shutter')) for e in buf)
print('groups by tier and shutter code:', dict(c))
files = list(f.glob('*.straw'))
print('RAWs %d, %.2f GB on disk (decimal)' % (len(files), sum(p.stat().st_size for p in files) / 1e9))
t0, t1 = intent[0]['unix_ms'], buf[-1]['unix_ms']
print('first capture intent %s, last group buffered %s: %.1f min, %.1f s a plane' % (
    t(t0), t(t1), (t1 - t0) / 60000, (t1 - t0) / 1000 / len(fp)))
print('journal from %s to %s' % (t(ev[0]['unix_ms']), t(ev[-1]['unix_ms'])))
