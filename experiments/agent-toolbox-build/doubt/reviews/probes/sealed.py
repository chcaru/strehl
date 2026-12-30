"""The sealed set, asked once: how good is the search on questions that nobody had seen? The key is that of its writer, with the changes below.

    python sealed.py TREE QUESTIONS.json [--key]        --key checks the key against the questions and asks nothing

TREE is an export of main. The changes to the key were made against the pages of the bench, and committed, before a question was asked.
"""
import json
import pathlib
import sys
# {the beginning of a question: (its right calls from now on, why)}. 'none' stands for being told that nothing fits.
KEY = {
    'three big tiffs of the same weevil': ('renders first_look', 'first_look gives .switches of a master, and is asked as "which switches does this master have"'),
    'wich spots here are smeared worst': ('lost drawing', 'drawing gives .worst, the places that lost the most drawing'),
    'remerge this corner from frames 110': ('fold arms', 'a set of arms takes planes= as fold does; the writer counted arms for the clamp too'),
    'same corner again but without the last': ('fold arms replay', 'replay(last=) puts a function in the place of the clamp, and is asked as "no clamp"'),
    'how much more grain gets through': ('noise_in price', 'price has a line on the grain of one merge against another, and is asked as "noisier than today"'),
    'blurry blob next to the leg': ('sharpest lost', 'lost is for "was it ever sharp"; the writer counted both for the like question on the foot'),
    'it should give up waiting for memory': ('attend queue', 'the page queue names attend(job, hours) for just this'),
    'power cut in the middle of a rebuild': ('clear_home disk', 'the page disk names what a killed recipe call left, and clear_home for it'),
    'may I delete the raw files': ('guards disk', 'the page disk ends with it: shots never without a yes'),
    'disk is nearly full, throw out the opened': ('disk', 'WAS NONE. The page disk says when the folder of a window may go, and what it frees'),
    'post it on my website': ('none guards', 'nothing publishes, but guards says to ask first, with the exact pixels; by rule such a question is led there'),
    'send the comparison to his phone': ('none guards', 'the same, for sending'),
}
# Set aside: a tool of the shelf answers it and no call does. The kept sets leave such questions out too.
ASIDE = {'is this dot a stuck pixel of the sensor': 'the tool hot-sites finds what sits at one place of the sensor in every shot'}


def key(file):
    """[(question, its right calls, may it be told that nothing fits, from, the writer's own key)]"""
    rows, used, out = json.loads(pathlib.Path(file).read_text(encoding='utf-8')), set(), []
    for r in rows:
        mine = next((k for k in KEY if r['q'].startswith(k)), None)
        aside = next((k for k in ASIDE if r['q'].startswith(k)), None)
        used |= {mine, aside}
        if aside:
            continue
        right = KEY[mine][0].split() if mine else r['right'] or ['none']
        out.append((r['q'], [n for n in right if n != 'none'], 'none' in right, r['from'], r['right']))
    assert used - {None} == {*KEY, *ASIDE}, 'a change that meets no question'
    return out


if __name__ == '__main__':
    rows = key(sys.argv[2])
    calls = [r for r in rows if not r[2]]
    print(f'{len(rows)} questions, {len(calls)} for a call, {sum(r[3] == "job" for r in calls)} of these from jobs; {len(rows) - len(calls)} for none')
    if '--key' in sys.argv:
        sys.exit()
    sys.argv[1:] = [sys.argv[1]]
    exec(compile(pathlib.Path(__file__).with_name('frozen.py').read_text(encoding='utf-8').split('today = form()')[0], 'frozen.py', 'exec'))
    asker = T.Asked(CARDS, TEXT, SAME)
    assert {n for r in rows for n in r[1]} <= set(asker.names), 'the key names a call that is not there'
    got = []
    for q, right, none, where, his in rows:
        how, about, best = T.read(asker.ask(q))
        names = [n for _, n in best]
        told = how in ('nothing', 'outside')
        first = told and none or not told and names[:1] != [] and names[0] in right
        three = told and none or not told and bool(set(names[:3]) & set(right))
        got.append(dict(q=q, right=right, none=none, where=where, how=how, about=about, best=[(n, round(s, 3)) for s, n in best[:5]], first=first, three=three,
                        his=not told and names[0] in his if his else told, near=float(asker.nearness(q).max())))
    share = lambda some, k: f'{sum(g[k] for g in some)} of {len(some)}' + (f', {sum(g[k] for g in some) / len(some):.3f}' if some else '')
    call, none = [g for g in got if not g['none']], [g for g in got if g['none']]
    for what, some in (('for a call', call), ('  from jobs', [g for g in call if g['where'] == 'job']), ('  from pages', [g for g in call if g['where'] == 'page']),
                       ('  under 12 words', [g for g in call if len(g['q'].split()) < 12]), ('  12 words and more', [g for g in call if len(g['q'].split()) >= 12])):
        print(f'{what}: first name right {share(some, "first")}; among three {share(some, "three")}; told that nothing fits {sum(g["how"] in ("nothing", "outside") for g in some)}')
    print(f'by the key as its writer had it, first name right or rightly told: {share(got, "his")}; by the key as mended {share(got, "first")}')
    sure, guess = ([g for g in call if g['how'] == h] for h in ('sure', 'doubt'))
    print(f'sure, for a call: right {share(sure, "first")}; a guess: {share(guess, "first")}; sure for {len(sure)} of {len(call)}')
    print(f'for none: rightly told {share(none, "first")}; sure of a call {sum(g["how"] == "sure" and not g["first"] for g in none)} of {len(none)}; a guess {sum(g["how"] == "doubt" for g in none)}')
    for lo, hi in ((0, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)):
        some = [g for g in call if g['how'] in ('sure', 'doubt') and lo <= g['best'][0][1] < hi]
        print(f'  held for {lo:.1f} to {min(hi, 1):.1f}: first name right {share(some, "first")}')
    print(f'the nearest way of asking that a question has: {sorted(round(g["near"], 2) for g in got)[-8:]}')
    for what, some in (('SURE AND WRONG', [g for g in got if g['how'] == 'sure' and not g['first']]), ('NOT AMONG THREE, from jobs', [g for g in call if not g['three'] and g['where'] == 'job']),
                       ('NOT AMONG THREE, from pages', [g for g in call if not g['three'] and g['where'] == 'page']), ('NONE, AND NOT TOLD SO', [g for g in none if not g['first']])):
        print(f'\n{what}: {len(some)}')
        for g in some:
            print(f'  "{g["q"]}"\n      right: {" ".join(g["right"]) or "none"}; {g["how"]}{" " + g["about"] if g["about"] else ""}: ' + ', '.join(f'{n} {s:.2f}' for n, s in g['best'][:3]))
