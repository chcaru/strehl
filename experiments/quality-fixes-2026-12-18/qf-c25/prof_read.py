"""The samples by function, both programs side by side. Functions are matched by their code (fncmp.py's hash).
    python -B prof_read.py"""
import bisect, collections, json, pickle, pathlib, statistics as st, sys      # noqa: E401
sys.path.insert(0, 'C:/strehl-scratch/impl/qf-c25')
import fncmp      # noqa: E402
S = 'C:/strehl-scratch/impl/qf-c25'
EXE = {'c24': 'C:/strehl-scratch/impl/qf-c24/package/c24/strehl-cli.exe', 'unset': S + '/package/c25/strehl-cli.exe'}
ASM = {'c24': 'G:/strehl-work/qf-c25/dis/c24.asm', 'unset': 'G:/strehl-work/qf-c25/dis/c25.asm'}
pk = pathlib.Path('G:/strehl-work/qf-c25/dis/fn.pickle')
if pk.exists(): F = pickle.load(open(pk, 'rb'))      # noqa: E701
else:
    F = {a: {s: (n, h) for s, (n, h, _) in fncmp.load(EXE[a], ASM[a]).items()} for a in EXE}
    pickle.dump(F, open(pk, 'wb'))
R = {}
for a in EXE:
    starts = sorted(F[a])
    for k in (1, 2):
        d = json.load(open(f'{S}/prof/dfly-p{k}-{a}-second.json')); mods = d['modules']
        exe = [m for m in mods if m[2].lower().endswith('strehl-cli.exe')]; b0, b1 = min(m[0] for m in exe), max(m[1] for m in exe)      # noqa: E702
        c = collections.Counter()
        for x, v in d['hits'].items():
            x = int(x, 16)
            if b0 <= x < b0 + 0x2400000: c[('fn', starts[bisect.bisect_right(starts, x - b0 + 0x140000000) - 1])] += v / 1e9      # noqa: E701
            else: c[('mod', next((m[2].split('\\')[-1] for m in mods if m[0] <= x < m[1]), '?'))] += v / 1e9      # noqa: E701
        R[a, k] = c
hashes = {a: collections.Counter(h for _, h in F[a].values()) for a in F}
tab = {}
for (a, k), c in R.items():
    for (kind, x), v in c.items():
        key = x if kind == 'mod' else F[a][x][1]
        tab.setdefault(key, {}).setdefault((a, k), 0); tab[key][a, k] += v      # noqa: E702
        if kind == 'fn': tab[key].setdefault('at', {})[a] = (hex(x), F[a][x][0])      # noqa: E701
for a in EXE: print(a, 'G cycles', [round(sum(R[a, k].values()), 1) for k in (1, 2)], 'in own code', [round(sum(v for x, v in R[a, k].items() if x[0] == 'fn'), 1) for k in (1, 2)])      # noqa: E701
same = [k for k in tab if 'at' not in tab[k] or all(hashes[a][k] for a in F)]
for name, keys in (('SAME CODE', same), ('CHANGED CODE', [k for k in tab if k not in same])):
    print('\n' + name, {a: [round(sum(tab[k].get((a, r), 0) for k in keys), 1) for r in (1, 2)] for a in EXE})
    m = lambda k, a: (tab[k].get((a, 1), 0) + tab[k].get((a, 2), 0)) / 2      # noqa: E731
    for k in sorted(keys, key=lambda k: -abs(m(k, 'unset') - m(k, 'c24')) if name == 'SAME CODE' else -max(m(k, 'unset'), m(k, 'c24')))[:22]:
        print('  %+7.1f  c24 %6.1f %6.1f  c25 %6.1f %6.1f  %s' % (m(k, 'unset') - m(k, 'c24'), *(tab[k].get(z, 0) for z in (('c24', 1), ('c24', 2), ('unset', 1), ('unset', 2))), tab[k].get('at', k)))
