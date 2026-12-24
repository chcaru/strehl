"""Table of results/night.jsonl:  python -B nsum.py"""
import collections, json, statistics as S      # noqa: E401
R = [json.loads(x) for x in open(__file__.replace('nsum.py', 'results/night.jsonl'))]
good = [r for r in R if r['exit'] == 0 and not r['stopped'] and r['equal'] is not False]
print('rows', len(R), 'clean', len(good), 'inputs unchanged', all(r['input_unchanged'] in (None, True) for r in good))
D = collections.defaultdict(list)
for r in good: D[r['part'], r['what'], r['arm']].append(r)      # noqa: E701
base = {}
for k, v in sorted(D.items()):
    w = [r['wall_s'] for r in v]; c = [r['user_s'] + r['kernel_s'] for r in v]; m = S.mean(w); base[k] = m      # noqa: E702
    b = base.get((k[0], k[1], 'c24')); p = base.get((k[0], k[1], 'c26')) if k[2] == 'c26-plate' else None      # noqa: E702
    print(f'{k[0]:7}{k[1]:5}{k[2]:10} n {len(w)} mean {m:7.2f} median {S.median(w):7.2f} range {min(w):.2f} to {max(w):.2f}',
          f'se {S.stdev(w) / len(w) ** .5:.2f}' if len(w) > 1 else '', f'against c24 {100 * (m / b - 1):+.1f} %' if b and k[2] != 'c24' else '',
          f'against c26 {100 * (m / p - 1):+.1f} %' if p else '', '| cpu s', [round(x) for x in c], 'clock', [round(S.mean(r['clock_pct_of_base'])) if r['clock_pct_of_base'] else None for r in v],
          'ws', max(r['peak_ws_gb'] for r in v), 'private', max(r['peak_private_gb'] for r in v), 'others', [r['others_cpu_pct_of_a_core'] for r in v], 'sha', sorted({r['sha'][:12] for r in v}))
