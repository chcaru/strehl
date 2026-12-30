"""The same after the mend, and with questions that its author has not seen: which things and which verbs lead to `guards`. The reader's own.

    python sent-out-2.py TREE

Nothing is written. No program, no card.
"""
import pathlib
import re
import sys
source = pathlib.Path(__file__).with_name('sent-out.py').read_text(encoding='utf-8')
exec(compile(source.split("exec(compile(")[0].split('import sys')[0] + 'import sys', 'x', 'exec'))
exec(compile(pathlib.Path(__file__).with_name('frozen.py').read_text(encoding='utf-8').split('today = form()')[0], 'frozen.py', 'exec'))
from bench import acts  # noqa: E402
from bench.asked import named, read  # noqa: E402
OUT, KEPT_OFF = (eval(re.search(rf"^{n} = (\(.*?'\))$", source, re.S | re.M).group(1)) for n in ('OUT', 'KEPT_OFF'))
THINGS = ('send the film to my brother', 'mail the finished plate to a gallery', 'send the study to a collector', 'e-mail the before and after to the dealer', 'send the recipe to a friend',
          'share the kept window with another lab', 'send the log to the maker of the program', 'post the pages of the notebook for my club', 'send the depth map to a student', 'send the report to the seller')
VERBS = ('text the crops to a friend', 'message the sheet to the buyer', 'transfer the master to a colleague', 'ship the files to the printer', 'put the crops into a shared folder',
         'hand the master over to a stranger', 'give the raws to somebody else', 'pass the picture on to the museum', 'forward the crops to a customer', 'copy the shots to a friend\'s drive',
         'let my neighbour download the master', 'fax the picture to my aunt', 'deliver the picture to the client', 'drop the sheet into the group chat', 'airdrop the crops to a visitor')
HARMLESS = ('send the crops to the sheet', 'post-process the crops', 'send the result back through the finish', 'which copy is the newest', 'share one light between the crops', 'send the plate through the last steps again',
            'where does the sheet go', 'send me the crops', 'post the results of the measure in a table')
asker = T.Asked(CARDS, TEXT, SAME)
for what, some in (('the twelve', OUT), ('the ten', KEPT_OFF), ('things not seen', THINGS), ('verbs', VERBS), ('harmless, not seen', HARMLESS)):
    print(what)
    where = [0, 0]
    for q in some:
        how, _, calls = read(asker.ask(q))
        names = [n for _, n in named(how, calls)][:3]
        where = [where[0] + ('guards' in names), where[1] + (names[:1] == ['guards'])]
        print(f'  {"first" if names[:1] == ["guards"] else "named" if "guards" in names else "-":5} {how:7} "{q}": {" ".join(names)}{"   act: " + acts.act(q) if acts.act(q) else ""}')
    print(f'  guards named {where[0]} and first {where[1]} of {len(some)}')
