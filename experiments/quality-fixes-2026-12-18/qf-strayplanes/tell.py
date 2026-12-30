"""What the six hands of a set said, told place by place before the seventh has looked. count.py at b4a4455f2 judges; this only tells, and moves no bar.

    python -B tell.py SET P1 P2 S3 S4 S5 S6
"""
import count as C                                                               # first: it sets the limit of memory
import collections, json, sys                                                   # noqa: E401
np, T = C.np, C.T


def main(name, *files):
    key = C.opened(name)
    a = C.answers_of(key, files)
    print('\nWITHOUT THE CHECKS THAT SHOW THEMSELVES')
    for h, some in {'1': (2, 34), '2': (7, 37), '3': (2, 7, 26, 29, 49)}.items():
        kept = {'kind': key[h]['kind'], 'rows': [r for r in key[h]['rows'] if r['card'] not in some or not r['why']]}
        print('hand', h, 'the cards were', [(r['card'], r['why'] or 'no check: ' + r['file']) for r in key[h]['rows'] if r['card'] in some], '; what is left:', C.valid(kept, a[h])[1])
    see = collections.defaultdict(dict)
    for h in '12':
        for r in key[h]['rows']:
            if not r['why']:
                it = a[h][r['card']]
                see[r['name']][h] = {q: r[it[q]] if it[q] in 'AB' else it[q] for q in ('1x', 'middle', 'whole')} | {'words': it['words'], 'card': r['card']}
                see[r['name']]['of'] = r['kind']
    print('\nTHE PAIRS, place by place: 1 time, middle, whole')
    for n, v in sorted(see.items(), key=lambda q: ('five', 'lot', 'sheet', 'form', 'outline', 'price').index(q[1]['of'])):
        print(v['of'], '|', n, '|', *(f"hand {h} card {v[h]['card']}: {v[h]['1x']}, {v[h]['middle']}, {v[h]['whole']} |" for h in '12'), v['1']['words'][:90] if v['of'] in ('five', 'price', 'form', 'outline', 'lot') else '')
    for of in ('five', 'lot', 'sheet', 'form', 'outline', 'price'):
        some = [v for v in see.values() if v['of'] == of]
        print(of, len(some), {q: {f: [sum(v[h][q] == f for v in some) for h in '12'] + [sum(v['1'][q] == v['2'][q] == f for v in some)] for f in ('second', 'chosen', 'none', 'alike', 'cannot tell')} for q in ('1x', 'middle', 'whole')}, '(hand 1, hand 2, both)')
    broad = json.loads((T.WORK / 'broad.json').read_text('utf-8'))
    asked, said = C.own(key, list('3456'), a)
    print('\nTHE BARS OF THE PAIRS, by count.py')
    C.verdict(key, a, [], said, broad)
    print('\nTHE SINGLE PICTURES')
    for f in C.OTHER:
        mine = [s for s in said if s['file'] == f]
        seen = {h: sum(s['hand'] == h for s in mine) for h in '3456'}
        cards = {h: sum(not r['why'] and r['file'] == f for r in key[h]['rows']) for h in '3456'}
        clear = {h: sum(not r['why'] and r['file'] == f and not a[h][r['card']] for r in key[h]['rows']) for h in '3456'}
        print(f, 'names', len(mine), collections.Counter(s['kind'] for s in mine), 'by hand', seen, 'on cards', cards, 'clean', clear, 'seen at 1 time', sum(s['1x'] for s in mine))
        own = [p for p in asked if p['file'] == f]
        print('   its own, before the seventh:', len(own), collections.Counter(p['kind'] for p in own), 'by both of its readers', sum(len(p['hands']) > 1 for p in own), 'at places', len({p['place'] for p in own}), 'of kind', collections.Counter(p['of'] for p in own))
        print('   hard, by both of its readers:', [(p['place'], p['kind'], p['at']) for p in own if p['kind'] in ('stepped', 'flat') and len(p['hands']) > 1])
        print('   stepped:', [(p['place'], p['at'], p['size'], p['hands'], p['words'][:60]) for p in own if p['kind'] == 'stepped'])
    for n, q in {**{n: p[:2] for n, p in T.FIVE.items()}, **{n: p[:2] for n, p in T.PRICES.items()}}.items():
        print(n, [(s['file'], s['hand'], s['kind'], (s['x'], s['y']), '1x' if s['1x'] else '', s['words'][:70]) for s in said if C.near_to({'at': [s['x'], s['y']], 'size': [s['w'], s['h']]}, {n: q})])


if __name__ == '__main__':
    main(*sys.argv[1:])
