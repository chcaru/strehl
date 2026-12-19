"""Lane qf-survey, check of the review's rig-day-12 fix: the survey reader's cluster finder (`classify` and
`dense_run`, survey-cmd.rs) ported, run on kept survey journals (read only), with the run limit before the
fix (2 g) and after (2 g + 2).

    python -I day12_runs.py RUN_FOLDER [...]

Shots: one per capture_buffered event, its focus the ordinal's focus_intent target, its shutter the event's
commanded exposure (as `tagged_files`). Prints the long-only positions' gaps, the runs at the closest gap,
and the dense set each rule takes.
"""
import json
import sys
from collections import Counter
from pathlib import Path

MIN_DENSE = 5


def shots(run):
    focus, out = {}, []
    for line in (Path(run) / 'events.jsonl').read_text(encoding='utf-8').splitlines():
        e = json.loads(line)
        d = e.get('data') or {}
        if e['event'] == 'focus_intent':
            focus[d['ordinal']] = d['target']
        elif e['event'] in ('capture_buffered', 'capture_complete') and 'ordinal' in d:
            out.append((len(out), focus.get(d['ordinal']), (d.get('exposure') or {}).get('shutter')))
    return out


def classify(sh):
    last = {}
    for order, f, s in sh:
        last[(f, s)] = order
    by_focus = {}
    for (f, s) in last:
        by_focus.setdefault(f, []).append(s)
    pairs = sorted(f for f, v in by_focus.items() if len(v) >= 2)
    long_code = Counter(s for (f, s) in last if f in pairs and s == max(by_focus[f], key=lambda c: (c >> 16) / (c & 0xFFFF))).most_common(1)[0][0]
    singles = sorted(f for f, v in by_focus.items() if len(v) == 1 and v[0] == long_code)
    longs = sorted(f for (f, s) in last if s == long_code)
    return singles, longs, pairs


def dense_run(singles, slack, grow=False):
    if len(singles) < 2:
        return singles
    gaps = [b - a for a, b in zip(singles, singles[1:])]
    min_gap = min(gaps)

    def run_within(limit):
        best, start = (0, 1), 0
        for i in range(1, len(singles) + 1):
            if i == len(singles) or singles[i] - singles[i - 1] > limit:
                if i - start > best[1] - best[0]:
                    best = (start, i)
                start = i
        return best

    def grown(a, b):
        while grow and b - a >= 2:
            inner = sorted(y - x for x, y in zip(singles[a:b], singles[a + 1:b]))
            limit = 2 * inner[(len(inner) - 1) // 2] + slack
            a0, b0 = a, b
            while a > 0 and singles[a] - singles[a - 1] <= limit:
                a -= 1
            while b < len(singles) and singles[b] - singles[b - 1] <= limit:
                b += 1
            if (a, b) == (a0, b0):
                break
        return singles[a:b]

    a, b = run_within(2 * min_gap + slack)
    if b - a >= MIN_DENSE:
        return grown(a, b)
    for g in sorted(set(gaps)):
        if g <= min_gap:
            continue
        a, b = run_within(2 * g + slack)
        if b - a < MIN_DENSE:
            continue
        inner = sorted(y - x for x, y in zip(singles[a:b], singles[a + 1:b]))
        if 2 * inner[(len(inner) - 1) // 2] <= 3 * g:
            return grown(a, b)
    a, b = run_within(2 * min_gap + slack)
    return singles[a:b]


for run in sys.argv[1:]:
    sh = shots(run)
    singles, longs, pairs = classify(sh)
    man = json.loads((Path(run) / 'manifest.json').read_text(encoding='utf-8'))
    pos = man['focus_positions']
    print(f'== {run}')
    print(f'   shots {len(sh)}, positions {len(pos)}, long-only {len(singles)}, longs {len(longs)}, pairs {len(pairs)}')
    g = [b - a for a, b in zip(singles, singles[1:])]
    print(f'   long-only gaps (most common): {Counter(g).most_common(8)}')
    for slack, grow in ((0, False), (2, False), (2, True)):
        d = dense_run(singles, slack, grow)
        dg = Counter(b - a for a, b in zip(d, d[1:]))
        print(f'   limit 2g+{slack}{" grown" if grow else ""}: dense {len(d)} shots {d[:1]}..{d[-1:]} gaps {sorted(dg.items())}')
