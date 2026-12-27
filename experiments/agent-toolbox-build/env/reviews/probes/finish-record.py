import pathlib, sys
p = pathlib.Path(sys.argv[1]); assert p.name == 'review-env.md' and p.parent.name == 'tb-review-env', p
t = p.read_text(encoding='utf-8')
for a, b in (('**R6 (small).** The queries "set up", "how do I set up the bench" and "which versions" lead to `peek` and\n`renders`;', '**R6 (small).** The queries "set up", "how do I set up the bench" and "which versions" lead to `peek`\nand `renders`;'),
             ('With the cure out (`draw.STRIP` so large that a page is drawn whole) it fails in both,\n   on the masks,', 'With the cure out (`draw.STRIP` so large that a page is drawn whole) it fails in\n   both, on the masks,'),
             ('are not pinned, and they differ already (greenlet', 'are not pinned, and two of them differ already (greenlet')):
    assert t.count(a) == 1, a; t = t.replace(a, b)
t += '''
## Scratch, and what was refused

One clean-up of my own small files (`tmp`, `old`, `broken`, a few copies, about 4 MB) was refused by a
safety check. It was not tried again. They lie in my scratch. The fresh environment (468 MB) had been
deleted before that; `python -m venv` and the line of the page make it again. Nothing was refused in the
download.

## The two numbers

1. 156 lines in nine files beside this one, and some 40 typed at the prompt, against 0 calls of the
   bench in a program; its help was asked some 30 times. No call of the bench runs its own sets with
   scratch folders and a guard; the author, the root and I each wrote that.
2. About 40 seconds from the start file to the first result that one command repeats (`walk.py ROOT`),
   reading of the briefs before it not counted.
'''
p.write_bytes(t.encode('utf-8'))
