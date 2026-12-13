"""Lane frame-blur, round 10: rule 51 for the report, from the checker replays (`r5_replay.py`).

  python r10_timing.py <replays out dir> <tag>...

Per replay tag (its `journal.jsonl` and the `replays.txt` line r5_replay.py wrote): planes, wall seconds, the
median and p90 per-plane check time (`seconds`, the whole check of a plane: decode, four-shot check, alignment pairs,
survey, and the smear measure when on) and the median smear measure (`smear_seconds`). Then per stack the on-minus-
off difference of the per-plane medians, against the measure's own median.
"""
import json
import pathlib
import re
import sys

out = pathlib.Path(sys.argv[1])
rows = {}
walls = {}
for line in (out / 'replays.txt').read_text(encoding='utf-8').splitlines():
    m = re.match(r'(\S+) (on|off) exit (\d+) .* wall (\d+) s', line)
    if m:
        walls[m.group(1)] = (m.group(2), int(m.group(3)), int(m.group(4)))


def q(v, f):
    v = sorted(v)
    return v[min(len(v) - 1, int(f * len(v)))] if v else float('nan')


print('%-12s %-4s %6s %6s %10s %10s %12s' % ('tag', 'mode', 'planes', 'wall s', 'check med', 'check p90',
                                             'smear med'))
for tag in sys.argv[2:]:
    j = [json.loads(l) for l in (out / tag / 'journal.jsonl').open() if l.strip()]
    planes = [v for v in j if 'plane' in v and v.get('tier', 'base') == 'base']
    secs = [v['seconds'] for v in planes if isinstance(v.get('seconds'), (int, float))]
    sm = [v['smear_seconds'] for v in planes if isinstance(v.get('smear_seconds'), (int, float))]
    mode, code, wall = walls.get(tag, ('?', -1, -1))
    rows[tag] = (mode, q(secs, 0.5), q(sm, 0.5))
    print('%-12s %-4s %6d %6d %10.3f %10.3f %12s' % (tag, mode, len(planes), wall, q(secs, 0.5), q(secs, 0.9),
                                                     '%.4f' % q(sm, 0.5) if sm else '-'))
stacks = sorted({t.rsplit('-', 2)[0] for t in sys.argv[2:]})
for s in stacks:
    on = [r[1] for t, r in rows.items() if t.startswith(s + '-') and r[0] == 'on']
    off = [r[1] for t, r in rows.items() if t.startswith(s + '-') and r[0] == 'off']
    sm = [r[2] for t, r in rows.items() if t.startswith(s + '-') and r[0] == 'on']
    if on and off:
        print('%s: per-plane check median, on %s against off %s: difference %.3f s; the measure itself %.4f s' % (
            s, ['%.3f' % x for x in on], ['%.3f' % x for x in off], sum(on) / len(on) - sum(off) / len(off),
            sum(sm) / len(sm)))
