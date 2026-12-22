"""Review of qf-plugretry, item (e): a bound on a call's failure taken from the logs, not from a model.

    python -I bound.py LAMPLOG.jsonl READLOG_OFF.jsonl OUT.json

The logs are session 2B's (one Switch.GetStatus every 2 s with a 1.5 s wait, from the PC). The host's six
tries, on a plug that does not answer, start 4 s apart (a 3 s wait and a 1 s pause). Each try is mapped to
the first sample at or after its time. A call fails when every one of its tries falls on a missed sample.
The script slides that pattern over every start in the logs, counts the windows where it fails, and gives
the bound the data can support with zero failures (rule of three on the effective count of independent
windows). It also gives the conditional miss rate at 4 s with an exact upper limit, the run lengths, and
the answer-time histogram near the 1.5 s cut (the tail the lane says makes 3 s less pessimistic).
"""
import json
import math
import sys
from collections import Counter


def load(path):
    return [json.loads(x) for x in open(path) if '"ok"' in x]


def beta_upper(k, n, conf=0.95):
    # Clopper-Pearson upper limit by bisection on the binomial tail.
    if n == 0:
        return 1.0
    if k == n:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        tail = sum(math.comb(n, i) * mid ** i * (1 - mid) ** (n - i) for i in range(0, k + 1))
        if tail > 1 - conf:
            lo = mid
        else:
            hi = mid
    return hi


def windows(recs, offsets):
    t = [r['unix'] for r in recs]
    miss = [not r['ok'] for r in recs]
    fails = n = 0
    for i in range(len(recs)):
        hits = []
        for off in offsets:
            j = i
            while j < len(recs) and t[j] < t[i] + off - 0.5:
                j += 1
            if j >= len(recs):
                hits = None
                break
            hits.append(miss[j])
        if hits is None:
            continue
        n += 1
        fails += all(hits)
    return n, fails


def main():
    out = {}
    tries6 = [0, 4, 8, 12, 16, 20]
    for name, path in (('lit_and_17w', sys.argv[1]), ('off', sys.argv[2])):
        recs = load(path)
        miss = [not r['ok'] for r in recs]
        span_s = recs[-1]['unix'] - recs[0]['unix']
        res = {'samples': len(recs), 'missed': sum(miss), 'span_min': round(span_s / 60, 1)}
        for k in (2, 3, 4, 5, 6):
            n, f = windows(recs, tries6[:k])
            res['%d tries' % k] = {'starts': n, 'all_missed': f}
        # A six-try window spans 20 s, ten samples: the windows overlap, so the count of independent
        # windows is about the span over 22 s (the call's length on a silent plug).
        n6, f6 = windows(recs, tries6)
        eff = span_s / 22.0
        res['six_try_bound'] = {
            'failed_windows': f6, 'effective_windows': round(eff, 1),
            'upper95_per_call_rule_of_three': round(3 / eff, 4),
            'upper95_per_call_if_every_start_independent': round(3 / n6, 5),
        }
        # Conditional miss rate 4 s (two samples) after a miss, with its exact 95 % upper limit.
        after = [miss[i + 2] for i in range(len(miss) - 2) if miss[i]]
        k4, n4 = sum(after), len(after)
        p_hat = sum(miss) / len(miss)
        res['p_miss'] = {'k': sum(miss), 'n': len(miss), 'upper95': round(beta_upper(sum(miss), len(miss)), 4)}
        res['p_miss_4s_after_miss'] = {'k': k4, 'n': n4, 'rate': round(k4 / n4, 4) if n4 else None,
                                       'upper95': round(beta_upper(k4, n4), 4)}
        # Chained with a memory of one try only (an assumption, not data): p * q4^5, at the upper limits.
        pu, qu = res['p_miss']['upper95'], res['p_miss_4s_after_miss']['upper95']
        res['chain_one_try_memory'] = {'point': p_hat * (k4 / n4) ** 5 if n4 else None,
                                       'at_upper_limits': pu * qu ** 5}
        runs, cur = [], 0
        for m in miss:
            if m:
                cur += 1
            elif cur:
                runs.append(cur)
                cur = 0
        if cur:
            runs.append(cur)
        res['run_lengths'] = dict(sorted(Counter(runs).items()))
        ms = [r['ms'] for r in recs if r['ok']]
        bins = Counter(min(int(m // 100) * 100, 3000) for m in ms)
        res['answer_ms_histogram_100ms'] = {str(k): bins[k] for k in sorted(bins)}
        res['answers_1000_to_1500_ms'] = sum(1000 <= m < 1500 for m in ms)
        res['answers_over_1500_ms'] = sum(m >= 1500 for m in ms)
        errs = Counter(str(r.get('err'))[:40] for r in recs if not r['ok'])
        res['miss_kinds'] = dict(errs)
        out[name] = res
    # Long gaps: none over 6.1 s in the logs. With zero such events in T minutes, the 95 % upper limit on
    # their rate is 3 / T. A call fails when a gap longer than its 20 s covers it.
    total_min = sum(o['span_min'] for o in out.values())
    lam = 3 / total_min
    out['long_gap_rate_upper95_per_min'] = round(lam, 4)
    for gap in (25, 30, 60):
        # A call of 22 s fails if a gap of length gap starts within (gap - 20) s before it begins.
        out['p_call_fails_if_gaps_of_%d_s_at_that_rate' % gap] = round(lam / 60 * (gap - 20), 4)
    json.dump(out, open(sys.argv[3], 'w'), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
