"""Reviewer qf-review-survey: classify() and dense_run() of survey-cmd.rs, old (base f145d884d) and new
(lane head 754ed6e43), ported line for line, replayed on a survey's shot list.

    python -I replay_classify.py GRID_JSON [GRID_JSON ...]

GRID_JSON: {"positions": [...], "codes": [...]} in recording order (grid_facts.py's json line).
Prints for each: longs, singles, the old and the new cluster (count, first, last, median gap).
"""
import json
import sys
from collections import Counter

MIN_DENSE = 5


def run_within(singles, limit):
    best = (0, min(len(singles), 1))
    start = 0
    for i in range(1, len(singles) + 1):
        breaks = i == len(singles) or singles[i] - singles[i - 1] > limit
        if breaks:
            if i - start > best[1] - best[0]:
                best = (start, i)
            start = i
    return best


def dense_old(singles):
    if len(singles) < 2:
        return singles
    g = min(b - a for a, b in zip(singles, singles[1:]))
    a, b = run_within(singles, 2 * g)
    return singles[a:b]


def dense_new(singles):
    if len(singles) < 2:
        return singles
    gaps = [b - a for a, b in zip(singles, singles[1:])]
    g0 = min(gaps)
    first = run_within(singles, 2 * g0)
    if first[1] - first[0] >= MIN_DENSE:
        return singles[first[0]:first[1]]
    for g in sorted(set(gaps)):
        if g <= g0:
            continue
        a, b = run_within(singles, 2 * g)
        if b - a < MIN_DENSE:
            continue
        inner = sorted(y - x for x, y in zip(singles[a:b], singles[a + 1:b]))
        if 2 * inner[(len(inner) - 1) // 2] <= 3 * g:
            return singles[a:b]
    return singles[first[0]:first[1]]


def secs(code):
    # Sony shutter code: numerator << 16 | denominator.
    n, d = code >> 16, code & 0xFFFF
    return n / d if d else 0.0


def classify(positions, codes):
    by_focus = {}
    for p, c in zip(positions, codes):
        by_focus.setdefault(p, set()).add(c)
    pairs, singles_all = [], []
    for f in sorted(by_focus):
        cs = sorted(by_focus[f], key=lambda c: -secs(c))
        if len(cs) >= 2:
            pairs.append((f, cs[0], cs[-1]))
        else:
            singles_all.append((f, cs[0]))
    long_code = Counter(p[1] for p in pairs).most_common(1)[0][0] if pairs else Counter(codes).most_common(1)[0][0]
    longs = sorted(f for f in by_focus if long_code in by_focus[f])
    singles = [f for f, c in singles_all if c == long_code]
    return long_code, pairs, longs, singles


def describe(name, s):
    if not s:
        return f'{name}: none'
    g = sorted(b - a for a, b in zip(s, s[1:]))
    med = g[len(g) // 2] if g else 0
    return f'{name}: {len(s)} shots {s[0]}..{s[-1]} span {s[-1] - s[0]} median gap {med}' + (
        ' (cluster)' if len(s) >= MIN_DENSE else ' (no cluster: every long position)')


if __name__ == '__main__':
    for path in sys.argv[1:]:
        text = open(path, encoding='utf-8').read().strip()
        if text.startswith('json '):
            text = text[5:]
        d = json.loads(text.splitlines()[-1].replace('json ', '', 1) if not text.startswith('{') else text)
        long_code, pairs, longs, singles = classify(d['positions'], d['codes'])
        print(path)
        print(f'  long code {long_code}, pairs {len(pairs)}, longs {len(longs)}, long-only singles {len(singles)}')
        print('  old', describe('dense', dense_old(singles)))
        print('  new', describe('dense', dense_new(singles)))
