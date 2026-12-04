"""Rebuilt highlight groups' member agreement, placed by whole-frame fits against fields.

  python companion-weights.py WITHOUT_FIELDS.fusion.jsonl WITH_FIELDS.fusion.jsonl

Each `STREHL_HIGHLIGHT_REPORT` line of a frame whose highlight group was rebuilt carries
`companion_weight`: its placed members' mean robustness weight (1: every member agrees with
the others everywhere; a misplaced member is refused where it disagrees). Paired by frame (a
plane's companion is the same group in both arms), the main pass's lines only.
"""
import json
import statistics
import sys


def weights(path):
    out = {}
    for line in open(path):
        # Frames prepared at once append concurrently: a torn line is skipped.
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get('partial') or r.get('companion_weight') is None:
            continue
        out[r.get('plane', r.get('frame'))] = r['companion_weight']
    return out


a, b = weights(sys.argv[1]), weights(sys.argv[2])
both = sorted(set(a) & set(b), key=str)
d = [b[k] - a[k] for k in both]
print(f'{len(both)} frames with a rebuilt highlight group in both arms')
print(f'  whole-frame fits: median weight {statistics.median(a[k] for k in both):.4f}, '
      f'min {min(a[k] for k in both):.4f}')
print(f'  with fields     : median weight {statistics.median(b[k] for k in both):.4f}, '
      f'min {min(b[k] for k in both):.4f}')
print(f'  fields minus fits: median {statistics.median(d):+.4f}; higher with fields on '
      f'{sum(1 for x in d if x > 1e-4)}, lower on {sum(1 for x in d if x < -1e-4)}, '
      f'equal on {sum(1 for x in d if abs(x) <= 1e-4)}')
