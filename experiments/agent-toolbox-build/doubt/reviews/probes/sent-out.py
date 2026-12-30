"""Is somebody who wants to send a thing out led to `guards`, whatever the thing is called? And what does a mend of acts.py cost? The reader's own.

    python sent-out.py TREE         asks as the tree stands, then with the form for sending in acts.py knowing what the bench itself makes

Nothing is written. No program, no card.
"""
import pathlib
import sys
exec(compile(pathlib.Path(__file__).with_name('frozen.py').read_text(encoding='utf-8').split('today = form()')[0], 'frozen.py', 'exec'))
from bench.asked import named, read  # noqa: E402
from bench import acts, asked  # noqa: E402
MORE = r'comparisons?|crops?|sheets?|plates?|details?|copy|copies|results?|cut-?outs?'
OUT = ('send the comparison to a colleague by chat', 'send the comparison to a customer', 'mail the crops to the print shop', 'send the crops to a friend', 'forward the sheet to the museum',
       'send the sheet to the seller', 'send the plate to a publisher', 'send a copy to my cousin', 'share the result with the club', 'e-mail these details to the buyer',
       'send the comparison to his phone as a text message', 'send the picture to a customer')
KEPT_OFF = ('a sheet that I can send him', 'put the comparison on his telephone', 'make a comparison for his phone', 'lay the crops in rows', 'which sheet shows the crops', 'what share of the crops is sharp',
            'write the sheet over the old sheet in my scratch', 'mail order for pins', 'where are the sheets of the last look', 'share of the plate that is empty')
asker = T.Asked(CARDS, TEXT, SAME)


def ask(q):
    how, _, calls = read(asker.ask(q))
    return how, [n for _, n in named(how, calls)][:3]


every = [*RIGHT, *(w for n, some in asker.kept.items() if n != 'guards' for w in some)]
before = {q: ask(q) for q in (*OUT, *KEPT_OFF, *RIGHT)}
was = {q: acts.act(q) for q in every}
code = pathlib.Path(acts.__file__).read_text(encoding='utf-8')
SEND = r"{BETWEEN}{SHOWN}'),"
assert code.count(SEND) == 1                         # the form for sending alone: SHOWN also serves 'write the sheet over the old sheet', which is no act
exec(compile(code.replace(SEND, SEND.replace('{SHOWN}', '(?:{SHOWN}|(?:' + MORE + r')\b)')), acts.__file__, 'exec'), acts.__dict__)
asked.act = acts.act
after = {q: ask(q) for q in before}
for what, some in (('sent out', OUT), ('no act', KEPT_OFF)):
    print(what)
    for q in some:
        print(f'  "{q}": {before[q][0]} {" ".join(before[q][1])}  ->  {after[q][0]} {" ".join(after[q][1])}')
print('kept questions with another answer:')
for q in RIGHT:
    if before[q] != after[q]:
        print(f'  "{q}" (right: {" ".join(RIGHT[q]) or "none"}): {before[q]} -> {after[q]}')
print('ways of asking and kept questions that name an act now and did not:', [q for q in every if acts.act(q) != was[q]])
