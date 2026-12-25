"""Unset is main's bytes on made stacks; what else is written; and the preview for lateral colour, which no test of the author folds."""
import sys, re; from made import *
CA = {'STREHL_FIX_CA': 'a7cr-fe100gm-2xtc'}
for made in sys.argv[1].split(','):
    for way, sw in (('recipe', {}), ('preview', CA)):
        runs = {(w, a): stack(w, made, f'{made}-{way}-{w}-{a}', sw | (PITS if a == 'form' else {}), ['--refine-ca', 'on'] if way == 'preview' else []) for w, a in (('main', 'unset'), ('s4', 'unset'), ('s4', 'form'))}
        a, b, c = runs['main', 'unset'], runs['s4', 'unset'], runs['s4', 'form']
        print(made, way, 'exits', a[0], b[0], c[0], 'peaks', a[3], b[3], c[3])
        for n in sorted(set(a[4]) | set(b[4]) | set(c[4])): print('   %-34s main %s | unset %s %s | form %s' % (n, a[4].get(n), b[4].get(n), 'EQUAL but for the name' if n in a[4] and n in b[4] and a[4][n][1] == b[4][n][1] else 'DIFFERS', c[4].get(n)))
        strip = lambda s: [re.sub(r'\d+\.\d+ ?(s|ms|GB|MB|frames/s)\b|[0-9a-f]{12}(-dirty)?', '#', x) for x in s]
        A, B, C = map(strip, (a[1], b[1], c[1])); print('   log lines only main has:', [x[:150] for x in A if x not in B][:8]); print('   only unset has:', [x[:150] for x in B if x not in A][:8]); print('   lines of the form that unset has not:'); [print('      ', x[:230]) for x in C if x not in B]
        print('   lines unset has and the form not:'); [print('      ', x[:200]) for x in B if x not in C]; print('   preview lines', sum('PREVIEW' in x for x in c[1]), 'second read lines', sum('planes once more' in x for x in c[1]), flush=True)
