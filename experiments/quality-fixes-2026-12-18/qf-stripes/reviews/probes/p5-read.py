import json, math
R = 'G:/strehl-work/qf-review-stripes/'; k, a = json.load(open(R + 'out/key.json')), json.load(open(R + 'answers.json'))
tail = lambda h, n: sum(math.comb(n, i) for i in range(h, n + 1)) / 2 ** n
for s in ('half', 'full', 'three'):
    for kind in ('worst', 'lot', 'plant', 'sham'):
        q = [(n, v) for n, v in k.items() if v['size'] == s and v['kind'] == kind]; r = [a[n]['grid'] == v['grid'] for n, v in q]; su = [a[n]['grid'] == v['grid'] for n, v in q if a[n]['sure']]
        print(f"{s:6}{kind:6} right {sum(r)} of {len(r)} (a coin: 1 in {1 / tail(sum(r), len(r)):.0f}); sure {len(su)}, right {sum(su)}", 'sure at', [(n, v['x'], v['y'], v['strength'], v['cells']) for n, v in q if a[n]['sure']] if s == 'full' else '')
    q = [a[n]['grid'] == v['grid'] for n, v in k.items() if v['size'] == s and v['kind'] in ('worst', 'lot')]; print('   together', sum(q), 'of', len(q), f'a coin 1 in {1 / tail(sum(q), len(q)):.0f}; answers A:', sum(a[n]['grid'] == 'A' for n, v in k.items() if v['size'] == s), 'key A:', sum(v['grid'] == 'A' for n, v in k.items() if v['size'] == s))
