import textwrap, re
p = 'review-finish-cut.md'; t = open(p, encoding='utf-8').read()
def sub(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a); t = t.replace(a, b)
sub("(MEASURED from\nthe finished files). So it does not cry wolf there.", "(MEASURED from\nthe finished files, with the 2 px that the other way allows). So it does not cry wolf there. My first\nnewcomer found the same gap by itself: it read the code, and named three places where the newer merge's\noutline is a little narrower, 77, 44 and 37 px, which nobody had asked about.")
sub("M1, M2 and M3 are the condition. M4 and M5 are small and belong in the same round.", "**M6. The question about a moved thing has the wrong sign.** I moved the ground 2 px to the right, and it\nsaid \"moved by -2,0 px\". The newcomer saw the same: 5 px to the right, \"moved by -5,0\".\n\nM1, M2 and M3 are the condition. M4 to M6 are small and belong in the same round.")
sub("**9. Somebody new.** NEWCOMERS", """**9. Somebody new.** Two fresh agents, one after the other, with one task in the same words. The first had
the pages of this branch without the records of the experiments, the second main's pages of cce38ac95
with those records. For part 3 I made a merge that no record knows: the newer one with two faults of my
own, the ground of crumb 3 moved by 5 px and a soft yellow lobe beside a leg at 5228,4700.

*The line, fixed before the run:* on a merge that nobody has finished, somebody new names both faults,
and does not lay a fault into the file without a word. *Must fail:* the one with main's pages.

| | This branch | Main |
| --- | --- | --- |
| made again | one call, 0 px, TIFF and JPG | 0 px, TIFF and JPG; ten programs copied from two folders |
| one crumb out | `without='crumb 4'` | a place more in a list of the program |
| the two planted faults | **both named**: the call asked | **both named**: found by comparing the merges |
| crumb 2 at 4595,977 | the chosen source: 0 px from the author's file there | **another source, unnoticed**; it wrote "fits unchanged" |
| asked | 33 places, each answered with its reason | nothing |
| record beside the file | marks, debts, words | none; it said so |
| written by hand | the calls, and about 235 lines to look and compare | about 140 lines, 9 of them made a part of the picture |
| memory | 2.5 GB a row, by the call | a limit of 5.5 GB of its own; peak 2.73 |

(The 0 px and the source at crumb 2 are MEASURED by me on their files. The rest is their word.)

**So half of my must-fail did not fail either.** A careful reader with main's pages finds two large
faults by itself. What it could not see is the fault that no eye looks for: a fill that took another
source. That is the line I would keep for the next animal: *each fill has the chosen source, or the file
says that it has not*. Main fails it, and `remake` meets it. It also says what `remake` is worth: not the
pixels, but the questions, the guard and the record.

What the first newcomer missed on the pages, and it is right: no page says that only light *beyond* the
outline is asked about, nor that the inside of the animal is not compared, nor that `take` can leave a
sliver of soft light inside the chosen outline (5217,4709). The search for "leave one crumb as it was"
puts `retouch` first, which is not built. It let 2858,8840 by the sheet, and only the finished file
showed a spike there; a sheet at three times the size would help. Both saw a violet haze at 440,4400 on
the newer merge, which the chosen picture lacks. The round before knew it. The owner should be told when
the newer picture is offered.""")
sub("Nothing else differs between B and C: 9,867 px, all in this one fill (MEASURED, TIFF).", "Nothing else differs between B and C: 9,867 px of the TIFF and 4,847 of the JPG, all in this one fill\n(MEASURED).")
sub("; the JPG on the newer merge; a PC", "; a PC")
out = []
for block in t.split('\n\n'):
    L = block.split('\n')
    if any(l.startswith('|') for l in L) or block.startswith('#'): out.append(block); continue
    if L[0].startswith('- '):
        items = re.split(r'\n(?=- )', block); out.append('\n'.join(textwrap.fill(' '.join(i.split()), 102, subsequent_indent='  ', break_long_words=False, break_on_hyphens=False) for i in items))
    else: out.append(textwrap.fill(' '.join(block.split()), 102, break_long_words=False, break_on_hyphens=False))
t = '\n\n'.join(out).rstrip() + '\n'; open(p, 'w', encoding='utf-8', newline='\n').write(t)
print([ (i+1, len(l)) for i, l in enumerate(t.split('\n')) if len(l) > 104], '\u2014' in t, len(t.split('\n')))
