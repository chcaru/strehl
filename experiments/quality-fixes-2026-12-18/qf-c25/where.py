"""Later device renders: which printed times differ between candidate 24 (A) and this package (B, unset and rule).
A line is shown when every B run is above every A run, or every one below."""
import re, statistics as st, json      # noqa: E401
R = {r['tag'] for r in map(json.loads, open('C:/strehl-scratch/impl/qf-c25/timing/time25.jsonl', encoding='utf-8')) if not r['disturbed']}
def T(tag):
    d, sec = {}, ''
    for x in open(f'C:/strehl-scratch/impl/qf-c25/timing/{tag}/render.log', encoding='utf-8', errors='replace'):
        if x.startswith(('STREHL', 'cmd', 'env', 'site hits')): continue
        for m in re.finditer(r'(?<![\w.])(\d+(?:\.\d+)?) (s|ms|slot-seconds)\b(?! each)', x):
            k = re.sub(r'[\d.,]+', '#', x[:m.start()])[-80:].strip()
            d[k] = d.get(k, 0) + float(m[1]) * (.001 if m[2] == 'ms' else 1)
    return d
import sys      # noqa: E402
for s in sys.argv[1:]:
    A = [T(f'{s}-{k}-c24-second') for k in (1, 2, 3) if f'{s}-{k}-c24-second' in R]
    B = [T(f'{s}-{k}-{a}-second') for k in (1, 2, 3) for a in ('unset', 'rule') if f'{s}-{k}-{a}-second' in R]
    print(s, len(A), len(B))
    for k in sorted((k for k in A[0] if all(k in z for z in A + B)), key=lambda k: -abs(st.mean(z[k] for z in B) - st.mean(z[k] for z in A))):
        a, b = [z[k] for z in A], [z[k] for z in B]
        if (min(b) > max(a) or max(b) < min(a)) and abs(st.mean(b) - st.mean(a)) > .004:
            print('  %+.3f s  %.3f -> %.3f  %s' % (st.mean(b) - st.mean(a), st.mean(a), st.mean(b), k))
