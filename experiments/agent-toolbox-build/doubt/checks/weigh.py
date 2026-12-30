"""The forms side by side, on the ways of asking alone: lines D, H and W. No kept question is read.

    python weigh.py D [DRAWS]           real calls taken away, 5, 10 and 20
    python weigh.py H [DRAWS]           half a bench, its number and weights set there, and the calls come back ten at a time
    python weigh.py W                   three wordy endings behind each way
    python weigh.py half2 FORM          line C for one form, on the second half
"""
import sys

import numpy as np

import refit as R
from common import A, cards
from forms import form

base, (asked, says) = cards(), A.ways()
SAME = (A.HERE / 'same-words.txt').read_text(encoding='utf-8')
CALLS = [n for n, *_ in base]
NOW = np.array([A.WEIGHTS[s] for s in A.SIGNS])
of_call = dict(zip(asked, np.random.default_rng(2).permutation(np.arange(len(asked)) % 2)))       # each call, and each block of what is outside, in one half
ways = [(way, n) for n, some in asked.items() for way in some]
half = np.array([of_call[n] for _, n in ways])

#        what reckons, its number, fitted or as they are, the voice
FORMS = {'today': ('today', 0, 'kept', 'chance'), '82': ('both', 82, 'kept', 'chance'), '164': ('both', 164, 'fitted', 'chance'),
         '1000': ('both', 1000, 'fitted', 'chance'), '1000, weights kept': ('both', 1000, 'kept', 'chance'), 'sharing': ('sharing', 82, 'kept', 'chance'),
         'today, refitted': ('today', 0, 'fitted', 'chance'), 'spoken': ('spoken', 0, 'kept', 'chance'), '1000 and most': ('most', 1000, 'fitted', 'chance'),
         'today, lead': ('today', 0, 'kept', 'lead'), '1000, lead': ('both', 1000, 'fitted', 'lead')}
BAD = {'10': ('both', 10, 'kept', 'chance')}


def search(kind, number, some):
    names = {n for n, *_ in some}
    blocks = {n: w for n, w in asked.items() if n in names or n in says}
    text = '\n'.join(line for n, w in blocks.items() for line in (f'[{n}]', *([f'say: {says[n]}'] if n in says else []), *w))
    return form(kind, number or 82).Asked(some, text, SAME)


def signs(asker, which):
    same = {}
    for k, (_, way) in enumerate(asker.ways):
        same.setdefault(way, []).append(k)
    return np.stack([asker.held(ways[k][0], same.get(ways[k][0], ())) for k in which]).astype(np.float32)


def answers(asker, held, w):
    """(the names of the best three, the chance of the first, its lead, is it told that nothing fits)"""
    p = R.chances(held.astype(float), w)
    calls, out = np.where(asker.inside, p, -1), p[:, ~asker.inside].sum(1)
    order = np.argsort(-calls, 1)[:, :3]
    best, second = (calls[np.arange(len(p)), order[:, k]] for k in (0, 1))
    return np.array(asker.names)[order], best, best / np.maximum(second, 1e-9), (out > best) & (out >= A.OUTSIDE) | (best < A.ENOUGH)


def voice(got, by, lead):
    names, best, over, none = got
    return np.where(none, 'none', np.where(best >= A.SURE if by == 'chance' else over >= lead, 'sure', 'doubt'))


def right(got, which):
    whose = np.array([ways[k][1] for k in which])
    outside = np.array([n in says for n in whose])
    return np.where(outside, got[3], (got[0][:, 0] == whose) & ~got[3]), ~outside


def ready(forms, whole, which):
    """{form: (weights, the lead that is asked for)}, both set on `which` ways and the calls of `whole`; and what each says there."""
    cache, out, said = {}, {}, {}
    where = {n: k for k, n in enumerate(search('today', 0, whole).names)}
    for name, (kind, number, weights, by) in forms.items():
        if (kind, number) not in cache:
            asker = search(kind, number, whole)
            cache[kind, number] = asker, signs(asker, which)
        asker, held = cache[kind, number]
        place = {n: k for k, n in enumerate(asker.names)}
        w = NOW if weights == 'kept' else R.fit(held.astype(float), np.array([place[ways[k][1]] for k in which]))
        got = answers(asker, held, w)
        many = ((got[1] >= A.SURE) & ~got[3]).sum()
        lead = np.sort(np.where(got[3], 0, got[2]))[::-1][many - 1]
        out[name], said[name] = (w, lead), got
    return out, said


def line_d(draws):
    forms = FORMS | BAD
    one = np.flatnonzero(half == 0)
    kept, full = ready(forms, base, one)                            # fitted on all of the first half
    for name, (w, lead) in kept.items():
        v, (r, call) = voice(full[name], forms[name][3], lead), right(full[name], one)
        s = (v == 'sure')
        print(f'{name:20} lead {lead:.2f}; right first or told {r.sum()} of {len(r)}; sure {s.sum()}, right {(r & s & call).sum()} = {(r & s & call).sum() / s.sum():.3f}', flush=True)
    sums, one, full = {}, one[::2], {n: tuple(x[::2] for x in got) for n, got in full.items()}      # and every second way is asked, to be done in time
    for size in (5, 10, 20):
        for seed in range(draws):
            gone = set(np.random.default_rng([size, seed]).permutation(CALLS)[:size])
            some = [c for c in base if c[0] not in gone]
            there = np.array([ways[k][1] not in gone and not any(gone & set(full[f][0][j]) for f in FORMS) for j, k in enumerate(one)])
            which, cache = one[there], {}
            for name, (kind, number, _, by) in forms.items():
                if (kind, number) not in cache:
                    asker = search(kind, number, some)
                    cache[kind, number] = asker, signs(asker, which)
                w, lead = kept[name]
                was, now = tuple(x[there] for x in full[name]), answers(*cache[kind, number], w)
                v, u, (a, call), (b, _) = voice(was, by, lead), voice(now, by, lead), right(was, which), right(now, which)
                sums.setdefault((name, size), []).append((len(which), (v != u).sum(), (was[0][:, 0] != now[0][:, 0]).sum(), ((u == 'sure') & ~b & ~((v == 'sure') & ~a)).sum(), (a & ~b).sum(),
                                                          ((v == 'sure') & a & (u != 'sure') & b & call).sum(), (abs(now[1] - was[1]) < .05)[(v != u)].sum(), np.abs(now[1] - was[1]).mean()))
        print(f'\n{size} of {len(CALLS)} calls taken, {draws} draws, {np.mean([r[0] for r in sums["today", size]]):.0f} of {len(one)} ways asked in each; a refitted form is held against today, refitted')
        print('  form                  voice (draws fewer/more)  first name  new sure and wrong  right lost  sure right to a guess  voice by a step under .05  mean move')
        for name in forms:
            r, ref = np.array(sums[name, size]), np.array(sums['today, refitted' if forms[name][2] == 'fitted' and name != 'today, refitted' else 'today', size])
            print(f'  {name:20} {r[:, 1].sum():6.0f} ({(r[:, 1] < ref[:, 1]).sum()}/{(r[:, 1] > ref[:, 1]).sum()}) {r[:, 1].sum() / ref[:, 1].sum():.2f}  {r[:, 2].sum():6.0f}  {r[:, 3].sum():6.0f}  {r[:, 4].sum():6.0f}  {r[:, 5].sum():6.0f}  {r[:, 6].sum():6.0f}  {r[:, 7].mean():.4f}', flush=True)


def line_h(draws):
    sums = {}
    for seed in range(draws):
        order = list(np.random.default_rng([99, seed]).permutation(CALLS))
        few = set(order[:len(order) // 2])
        whole, count = [c for c in base if c[0] in few], len(few) + len(says)
        forms = {n: (kind, count if number == 82 else number, 'fitted', by) for n, (kind, number, _, by) in FORMS.items() if n not in ('1000, weights kept', 'today, refitted')}
        forms['82, never fitted'] = ('both', count, 'kept', 'chance')
        own = np.array([k for k in np.flatnonzero(half == 0) if ways[k][1] in few or ways[k][1] in says])
        kept, _ = ready(forms, whole, own)
        ask = own[::2]
        for step, many in enumerate((len(few), *range(len(few) + 10, len(order), 10), len(order))):
            some, cache = [c for c in base if c[0] in set(order[:many])], {}
            for name, (kind, number, _, by) in forms.items():
                if (kind, number) not in cache:
                    asker = search(kind, number, some)
                    cache[kind, number] = asker, signs(asker, ask)
                asker, held = cache[kind, number]
                w, lead = kept[name]
                got = answers(asker, held, w)
                (r, _), s = right(got, ask), voice(got, by, lead) == 'sure'
                sums.setdefault((name, step), []).append((r.sum(), (s & ~r).sum(), s.sum(), (asker.worth[asker.spelt] < 0).sum(), (asker.worth[asker.spelt] <= 0).sum(), len(ask), many))
        print('draw', seed, flush=True)
    steps = max(s for _, s in sums) + 1
    print('\nform: at each step, right first or told / sure and wrong / sure; words at nought or under')
    for name in dict.fromkeys(n for n, _ in sums):
        rows = [np.array(sums[name, s], float) for s in range(steps)]
        ref = [np.array(sums['today', s], float) for s in range(steps)]
        print(f'{name:20} ' + ' | '.join(f'{r[:, 0].mean():.1f} {r[:, 1].mean():.1f} {r[:, 2].mean():.1f}; {r[:, 4].mean():.0f}' for r in rows))
        if name != 'today':
            print(' ' * 20, 'lost since the start against today, draws better/worse: ' + ' | '.join(
                f'{((r[:, 0] - rows[0][:, 0]) - (t[:, 0] - ref[0][:, 0])).mean():+.1f} ({(r[:, 0] > t[:, 0]).sum()}/{(r[:, 0] < t[:, 0]).sum()})' for r, t in zip(rows, ref)))


ENDINGS = ('', ' in this picture', ' and show me which one it is', ' and what does the whole picture look like from there')


def line_w():
    one, cache = np.flatnonzero(half == 0), {}
    kept, _ = ready(FORMS, base, one)
    print('right first names by ending: none, then ' + ' |'.join(ENDINGS[1:]) + ' | the last three together')
    for name, (kind, number, _, by) in FORMS.items():
        if by == 'lead':
            continue
        if (kind, number) not in cache:
            asker, same = search(kind, number, base), {}
            for k, (_, way) in enumerate(asker.ways):
                same.setdefault(way, []).append(k)
            cache[kind, number] = asker, [np.stack([asker.held(ways[k][0] + more, same[ways[k][0]]) for k in one]).astype(np.float32) for more in ENDINGS]
        asker, some = cache[kind, number]
        got = [right(answers(asker, held, kept[name][0]), one) for held in some]
        hits = [int((r & call).sum()) for r, call in got]
        print(f'{name:20} ' + ' '.join(f'{h:5}' for h in hits) + f'  {sum(hits[1:])};  picture is worth {asker.worth[asker.known["pictur" if "pictur" in asker.known else "picture"]]:.2f}', flush=True)


def second(name):
    one, two = (np.flatnonzero(half == h) for h in (0, 1))
    forms = {'today': FORMS['today'], name: FORMS[name]}
    kept, _ = ready(forms, base, one)
    for n, (kind, number, _, by) in forms.items():
        asker = search(kind, number, base)
        held = signs(asker, two)
        for power in (1, 3):
            got = answers(asker, held, kept[n][0] * power)
            (r, call), s = right(got, two), voice(got, by, kept[n][1]) == 'sure'
            print(f'{n}{", cubed" if power > 1 else ""}: right first or told {r.sum()} of {len(r)}; sure {s.sum()}, right {(r & s).sum() / s.sum():.4f}, held for {got[1][s].mean():.4f}')


if __name__ == '__main__':
    what = sys.argv[1]
    line_w() if what == 'W' else line_d(int((sys.argv[2:] + [30])[0])) if what == 'D' else line_h(int((sys.argv[2:] + [10])[0])) if what == 'H' else second(sys.argv[2])
