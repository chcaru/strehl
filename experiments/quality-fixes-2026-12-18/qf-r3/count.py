"""The count of the deck for questions 1, 2 and 4: which hand counts, and which step each hand names at each card.

    python -B count.py try                                    the hands that must fail, and a true reader who slips; no key is needed
    python -B count.py count KEYS 1=ANSWERS.json 2=ANSWERS.json   KEYS holds hand-1.sealed, hand-2.sealed; with a third hand, 3=

An answer: {"1": {"A": "there", "B": "weaker", "C": "not there", "D": "cannot tell", "E": ...}, "2": ...}. Fixed before a key exists."""
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402

if __name__ == '__main__':
    memguard.limit(2.5)
import base64                                                                   # noqa: E402
import json                                                                     # noqa: E402
import pathlib                                                                  # noqa: E402
import zlib                                                                     # noqa: E402

import numpy as np                                                              # noqa: E402

STATES = ['shot 1', 'shot 2', 'bare', 'restored', 'file']
STEP = {'bare': 'the bare merge', 'restored': 'the glint layer with the restoration', 'file': "a hand's work or a fill"}
WORDS = {'there': 1., 'weaker': .5, 'not there': 0., 'cannot tell': None}
FROM = {'bare': (1, 1, 0, 0, 0), 'restored': (1, 1, 1, 0, 0), 'file': (1, 1, 1, 1, 0)}    # a speck that is gone from this state on
MADE = [('unchanging', (1,) * 5)] * 6 + [('unchanging', (0,) * 5)] * 4 + [('changing', FROM['bare'])] * 2 + [('changing', FROM['restored'])] * 3 + [('changing', FROM['file'])] * 3 + [
    ('changing', (0, 0, 1, 1, 1))] * 2 + [('changing', (0, 0, 0, 1, 1))] * 2
STILL, MOVED, EARLY, OFF = 6, 7, 1, 6                                           # the four bars of a hand
MOSTLY = {7: 7, 8: 7, 9: 8, 10: 9, 11: 9, 12: 10}                               # settled places -> how many of them one step must have

plain = lambda v: None if v is None else float(v >= .5)


def right(words, truth):
    return [plain(v) for v in words] == [float(v) for v in truth]


def counts(cards):
    """cards: [{'group', 'truth', 'same', 'words'}] with the words in the order of STATES. (whether the hand counts, the four numbers)"""
    still = sum(right(c['words'], c['truth']) for c in cards if c['group'] == 'unchanging')
    moved = sum(right(c['words'], c['truth']) for c in cards if c['group'] == 'changing')
    late = [c for c in cards if c['group'] == 'changing' and tuple(c['truth']) in (FROM['restored'], FROM['file'])]
    early = sum(right(c['words'], FROM['bare']) for c in late)
    off = sum(plain(c['words'][3]) != plain(c['words'][4]) for c in cards if c['same'])
    return still >= STILL and moved >= MOVED and early <= EARLY and off <= OFF, dict(unchanging=still, changing=moved, late_called_early=early, same_picture_other_word=off)


def step(words, came):
    """What one hand says of one thing. came: it is asked whether the thing came in; otherwise whether it was lost. (word, step or None)"""
    a, v = words[:2], words[2:]
    if None in words:
        return 'not settled: a picture that he cannot tell', None
    if came and max(a) > 0:
        return 'a shot has it', None
    if not came and min(a) == 0:
        return 'not in both shots', None
    names = STATES[2:]
    if came:
        if max(v) == 0:
            return 'in no state', None
        k = next(q for q in range(3) if v[q])                                   # the first state that has it; it must be there or weaker in all after
        if min(v[k:]) == 0:
            return 'not settled', None
        if v[k] == .5 and 1 in v[k:]:
            return f'begun by {STEP[names[k]]}, ended by {STEP[names[v.index(1)]]}', None
        return 'brought in by ' + STEP[names[k]], names[k]
    if all(q == 1 for q in v):
        return 'held in every state', None
    for k in range(3):
        if all(q == 0 for q in v[k:]) and all(q > 0 for q in v[:k]):
            if k and v[k - 1] == .5 and a == [1, 1]:
                return f'begun by {STEP[names[v.index(.5)]]}, ended by {STEP[names[k]]}', None
            return 'lost by ' + STEP[names[k]], names[k]
        if all(q == .5 for q in v[k:]) and all(q == 1 for q in v[:k]) and a == [1, 1]:
            return 'weakened by ' + STEP[names[k]], None
    return 'not settled', None


def row(steps):
    """The step that a row of settled places names: the one with more places than either other; with none or a tie, no step."""
    n = sorted(((steps.count(q), q) for q in STATES[2:]), reverse=True)
    return n[0][1] if n[0][0] > n[1][0] else None


def opened(file):
    return json.loads(zlib.decompress(base64.b85decode(pathlib.Path(file).read_bytes())))


def count(keys, *answers):
    hands = []
    for n, f in (q.split('=', 1) for q in answers):
        key, said = opened(pathlib.Path(keys) / f'hand-{n}.sealed'), json.loads(pathlib.Path(f).read_text('utf-8'))
        cards = []
        for c in key:
            words = said[str(c['card'])]
            of = {state: WORDS[words[letter]] for letter, state in c['letters'].items()}
            cards.append(c | {'words': [of[q] for q in STATES]})
        ok, told = counts(cards)
        print(f'hand {n}:', 'counts' if ok else 'DOES NOT COUNT', told, flush=True)
        for c in cards:
            if c['group'] in ('changing', 'unchanging') and not right(c['words'], c['truth']):
                print('   wrong at', c['what'], c['truth'], c['words'])
        hands.append((ok, {c['what']: c for c in cards if c['group'] == 'asked'}))
    good = [h for ok, h in hands if ok][:2]                                     # the first two that count
    if len(good) < 2:
        sys.exit('fewer than two hands that count: "not known by eye", and no step is named')
    settled, rows, none = {'lot': [], 'joined': []}, {True: [], False: []}, {'lot': 0, 'joined': 0}
    for what, c in good[0].items():
        came = c['kind'] != 'speck'
        said = [step(h[what]['words'], came) for h in good]
        same = c['agrees'] and said[0][1] is not None and said[0] == said[1]    # line 1.0b: a card whose two folds do not agree names no step
        blank = not came and all(0 in h[what]['words'][:2] for h in good)       # neither hand sees it in both shots
        word = 'no light to an eye' if blank else said[0][0] if same else 'not settled' if c['agrees'] else 'after the bare merge is not known'
        if not came:
            word += ' | alone' if c['alone'] else ' | not alone'
        if same and c['kind'] in ('patch', 'side'):
            word += ' (SEEN by two hands, no made twin)'
        print(what, c['at'], '|', word, '|', ' // '.join(q[0] for q in said), '|', [h[what]['words'] for h in good], flush=True)
        for group in settled:
            none[group] += blank and what.startswith(group)
            if same and what.startswith(group):
                settled[group].append(said[0][1])
        if same and what.startswith('lot'):
            rows[c['alone']].append(said[0][1])
    of = {g: {q: v.count(q) for q in STATES[2:]} for g, v in settled.items()}
    n = len(settled['lot'])
    apart = {row(v) for v in rows.values()} - {None}                            # the steps that the two rows name
    most = None if n < 7 or len(apart) > 1 else next((q for q, v in of['lot'].items() if v >= MOSTLY[n]), None)
    lone = sum(c['alone'] for w, c in good[0].items() if w.startswith('lot'))
    print('no light to an eye:', none['lot'], 'of the twelve,', none['joined'], 'of the four')
    for k, v in rows.items():
        print('of the twelve,', 'alone' if k else 'not alone', lone if k else 12 - lone, '| settled', len(v), {q: v.count(q) for q in STATES[2:]}, '| it names', STEP.get(row(v), 'no step'))
    if len(apart) > 1:
        print('the two rows name different steps: "mostly" is not said')
    print(f'The hands were tried on specks that stand alone. Of the twelve asked, {lone} stand alone by the same rule, fixed before the deck went out. For the others it is not shown that the hands can tell the steps apart.')
    print('the twelve by lot: settled', n, of['lot'], '|', 'not known: under 7 settled' if n < 7 else f'mostly {STEP[most]}' if most else 'mixed')
    print('the four that run into other drawing: settled', len(settled['joined']), of['joined'], '|', 'the sentence on the twelve is of free specks alone' if most and len(settled['joined']) - of['joined'][most] >= 2 else 'they do not speak against the twelve')


def tried():
    rng, N = np.random.default_rng(3), 10000
    real = [('asked', (1, 1, 0, 0, 0))] * 10 + [('asked', (1, 1, 1, 0, 0))] * 4 + [('asked', (0, 0, 1, 1, 1))] * 6
    deck = [dict(group=g, truth=v, same=v != FROM['file']) for g, v in MADE + real]
    slip = lambda v, p: [q if rng.random() > p else rng.choice([o for o in (1., .5, 0., None) if o != q]) for q in v]
    steps = {1: [FROM['bare'], FROM['restored'], FROM['file'], (1,) * 5], 0: [(0, 0, 1, 1, 1), (0, 0, 0, 1, 1), (0, 0, 0, 0, 1), (0,) * 5]}
    early = lambda v: FROM['bare'] if v in (FROM['restored'], FROM['file']) else v
    hands = {'there everywhere': lambda v: [1.] * 5, 'not there everywhere': lambda v: [0.] * 5, 'cannot tell everywhere': lambda v: [None] * 5,
             'there in the two with the most grain': lambda v: [1., 1., 0., 0., 0.], 'there in the three smooth ones': lambda v: [0., 0., 1., 1., 1.],
             'a light in the shots alone, a mark in the others alone': lambda v: [1., 1., 0., 0., 0.] if v[0] else [0., 0., 1., 1., 1.],
             'right on the shots, the step by lot': lambda v: list(steps[v[0]][rng.integers(4)]), 'each word by lot': lambda v: list(rng.choice([1., .5, 0., None], 5)),
             'every late loss called early, else a slip at 1 word in 50': lambda v: slip(early(v), .02), 'half of the late losses called early': lambda v: slip(early(v) if rng.random() < .5 else v, .02),
             **{f'a true reader who slips at {p:.1%} of the words': lambda v, p=p: slip(v, p) for p in (.025, .05, .1)}}
    for what, f in hands.items():
        n = sum(counts([c | {'words': f(c['truth'])} for c in deck])[0] for _ in range(N))
        print(f'{what}: counts {100 * n / N:.1f} in 100', flush=True)
    for words, came, want in (((1, 1, 0, 0, 0), False, 'bare'), ((1, 1, 1, 0, 0), False, 'restored'), ((1, 1, .5, 0, 0), False, None), ((1, .5, .5, 0, 0), False, 'restored'), ((1, 1, 1, .5, .5), False, None),
                              ((0, 0, 1, 1, 1), True, 'bare'), ((0, 0, 0, 1, .5), True, 'restored'), ((0, 0, .5, 1, 1), True, None), ((0, 1, 1, 1, 1), True, None), ((1, 1, 0, 1, 0), False, None), ((0, 0, .5, .5, .5), True, 'bare')):
        got = step([None if q is None else float(q) for q in words], came)
        print('   ', words, 'came in' if came else 'lost', '->', got, '' if got[1] == want else 'WRONG')


if __name__ == '__main__':
    tried() if sys.argv[1] == 'try' else count(*sys.argv[2:])
