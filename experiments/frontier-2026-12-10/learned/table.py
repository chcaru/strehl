"""Markdown tables from score2.py results.

  python table.py <results.json> [--strata dark mid bright body ground mismatch] [--true]
"""
import json
import sys

args = sys.argv[1:]
path = args[0]
strata = ['dark', 'mid', 'bright', 'body', 'ground']
if '--strata' in args:
    i = args.index('--strata')
    strata = [a for a in args[i + 1:] if not a.startswith('--')]
want_true = '--true' in args
r = json.load(open(path))
f3 = lambda v: ' / '.join('%.3f' % x for x in v)
f2 = lambda v: ' / '.join('%.2f' % x for x in v)
print('| stratum (share of test pixels) | one half\'s noise, rms contrast %% B1 / B2 / B3 | estimator | signal kept | risk (1 = input) | moved | colour R G B%s |' % (' | TRUE risk' if want_true else ''))
print('| --- | --- | --- | --- | --- | --- | ---%s |' % (' | ---' if want_true else ''))
for s in strata:
    if s not in r['strata']:
        continue
    o = r['strata'][s]
    head = '%s (%.1f %%)' % (s, 100 * o['pixels_share'])
    noise = f2([100 * v for v in o['noise_rms_contrast']])
    print('| %s | %s | best linear filter, one per block (oracle) | | %s | | |%s' % (head, noise, f3(o['wiener_block']), ' |' if want_true else ''))
    for e, v in o['est'].items():
        print('| | | %s | %s | %s | %s | %s |%s' % (e, f3(v['kept']), f3(v['risk']), f3(v['moved']), ' '.join('%.4f' % c for c in v['colour']),
                                                     (' %s |' % f3(v['true_risk'])) if want_true and 'true_risk' in v else (' |' if want_true else '')))
