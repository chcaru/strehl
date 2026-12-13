"""Lane frame-blur: what retakes a smear verdict would have cost on the recorded stacks (DERIVED, no capture).

  python fb_retake.py <members.jsonl> [...] --tau <s threshold> --tau-a <anisotropy threshold>

A group is smeared when any member has s < tau and anisotropy < tau-a (the one-axis rule). For each stack: groups,
smeared groups, and p = the share of the stack's groups that are not smeared, taken as the chance that a retake comes
back clean (the smears are not clustered in time on the beetle; fb_cause.py). Policies:
- today's error correction: at most 2 retakes a stack (MAX_RETAKES), each retake one group of four RAWs;
- a cap of 2 retakes a group and none a stack: a smeared group is retaken once, and again if that fails;
- a cap of 2 a group and a stop after K smeared groups out of the last N (a vibrating stand is reported, not chased):
  shown for K = 3 of N = 5.
Expected values from p; RAWs are four a group.
"""
import collections
import json
import sys

args = sys.argv[1:]
tau = float(args[args.index('--tau') + 1])
ta = float(args[args.index('--tau-a') + 1])
rows = []
for p in [a for a in args if a.endswith('.jsonl')]:
    rows += [json.loads(l) for l in open(p)]
by = collections.OrderedDict()
for r in rows:
    if r.get('tier', 'base') != 'base' or r.get('s') is None or ':' in r['tag'] or r['tag'] in ('a1', 'a2'):
        continue
    by.setdefault(r['tag'], collections.OrderedDict()).setdefault((r['ordinal'], r['group']), []).append(r)
print('%-8s %6s %8s %6s | %-28s | %-30s | %-26s' % ('stack', 'groups', 'smeared', 'p', 'today: retakes / left smeared',
                                                    'cap 2 a group: retakes / left', 'stop at 3 of 5: stopped at'))
for tag, gs in by.items():
    # the plane's last group only (a retake supersedes)
    last = collections.OrderedDict()
    for (o, g), mem in gs.items():
        last[o] = mem
    sm = [any(m['s'] < tau and m['aniso'] < ta for m in mem) for mem in last.values()]
    n, k = len(sm), sum(sm)
    p = 1 - k / n
    today_r = min(2, k)
    today_left = k - today_r * p
    cap_r = k * (1 + (1 - p))
    cap_left = k * (1 - p) ** 2
    stop = '-'
    for i in range(len(sm)):
        if sum(sm[max(0, i - 4):i + 1]) >= 3:
            stop = 'plane %d of %d' % (i + 1, n)
            break
    print('%-8s %6d %8d %6.2f | %5.1f (%3.0f RAWs) / %5.1f       | %5.1f (%4.0f RAWs) / %5.1f      | %s' % (
        tag, n, k, p, today_r, 4 * today_r, today_left, cap_r, 4 * cap_r, cap_left, stop))
