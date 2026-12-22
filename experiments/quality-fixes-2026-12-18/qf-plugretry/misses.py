"""Stage zero of qf-plugretry: how the lamp plug's unanswered reads are distributed.

    python -I misses.py LAMPLOG.jsonl READLOG_OFF.jsonl OUT.json

A sample is one Switch.GetStatus every 2 s with a 1.5 s wait (session 2B's logger). For each log and each
lamp state: the miss rate, the runs of consecutive misses (count by length, the longest, its span from the
first missed sample to the next answer), the error kinds, the latency tail of the answers, and the
conditional miss rate at lags of 1..8 samples after a miss. Then, for candidate retry schedules, the
empirical fraction of start times at which every try of the schedule falls on a missed sample (tries are
mapped to the nearest later sample), and a geometric model of the run length fitted to the runs.
"""
import json
import sys
from collections import Counter


def load(path):
    rows = [json.loads(x) for x in open(path)]
    return [r for r in rows if 'ok' in r]


def state(r):
    if not r['ok']:
        return None
    if not r['on']:
        return 'off'
    return 'lit' if r['w'] > 100 else 'lit17'


def runs_of(recs):
    out, cur = [], None
    for i, r in enumerate(recs):
        if not r['ok']:
            if cur is None:
                cur = {'i': i, 'n': 0, 'errs': Counter()}
            cur['n'] += 1
            cur['errs'][str(r['err'])[:60]] += 1
        elif cur is not None:
            cur['span_s'] = round(r['unix'] - recs[cur['i']]['unix'], 2)
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def segment_label(recs):
    # label each sample by the state of the nearest answered sample before it (misses carry the last state)
    labels, last = [], None
    for r in recs:
        s = state(r)
        if s is not None:
            last = s
        labels.append(last or 'off')
    return labels


def main():
    lit_log, off_log, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    res = {}
    for name, path in (('lamplog', lit_log), ('readlog_off', off_log)):
        recs = load(path)
        labels = segment_label(recs)
        groups = {}
        for lab in sorted(set(labels)):
            idx = [i for i, l in enumerate(labels) if l == lab]
            sub = [recs[i] for i in idx]
            miss = [not r['ok'] for r in sub]
            runs = runs_of(sub)
            lengths = Counter(r['n'] for r in runs)
            ms = sorted(r['ms'] for r in sub if r['ok'])
            cond = {}
            for lag in range(1, 9):
                pairs = [(miss[i], miss[i + lag]) for i in range(len(miss) - lag)]
                after = [b for a, b in pairs if a]
                cond[lag] = round(sum(after) / len(after), 4) if after else None
            errs = Counter()
            for r in runs:
                errs.update(r['errs'])
            groups[lab] = {
                'samples': len(sub), 'missed': sum(miss), 'rate': round(sum(miss) / len(sub), 4),
                'runs': len(runs), 'run_lengths': dict(sorted(lengths.items())),
                'longest_run': max((r['n'] for r in runs), default=0),
                'longest_span_s': max((r.get('span_s', 0) for r in runs), default=0),
                'p_miss_after_miss_by_lag': cond,
                'answer_ms': {'median': ms[len(ms) // 2], 'p95': ms[int(len(ms) * 0.95)], 'max': ms[-1],
                              'over_1000': sum(m > 1000 for m in ms), 'over_1250': sum(m > 1250 for m in ms)},
                'errors': dict(errs.most_common()),
            }
        res[name] = groups
        # the whole log, labels ignored: runs and the empirical failure of retry schedules
        miss = [not r['ok'] for r in recs]
        t = [r['unix'] for r in recs]
        res[name]['all'] = {'samples': len(recs), 'missed': sum(miss),
                            'run_lengths': dict(sorted(Counter(r['n'] for r in runs_of(recs)).items()))}
        sched = {}
        for label, offsets in (('1 try', [0]), ('2 tries, 0 4 s', [0, 4]), ('3 tries, 0 4 9 s', [0, 4, 9]),
                               ('4 tries, 0 4 9 16 s', [0, 4, 9, 16])):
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
            sched[label] = {'starts': n, 'all_missed': fails}
        res[name]['schedules'] = sched
    # geometric model of the run length (in samples), pooled over both logs and every state
    all_runs = []
    for path in (lit_log, off_log):
        all_runs += [r['n'] for r in runs_of(load(path))]
    total = sum(all_runs)
    q = (total - len(all_runs)) / total  # MLE of the continuation probability of a geometric run length
    res['geometric'] = {'runs': len(all_runs), 'missed_samples': total, 'q_continue': round(q, 4),
                        'p_run_at_least': {k: q ** (k - 1) for k in (2, 3, 4, 5, 6, 7, 8, 9)}}
    open(out_path, 'w').write(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
