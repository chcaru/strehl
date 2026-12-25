# Six kinds of fault by the reviewer's hand

Written before the lane's list of kinds and its held-out kinds were read: only the form was read (a function of
patch, strength and a random source; the names in the lane's file were masked by a script). Use:
`look(S, at='all', plant=18, kinds='<this folder>/kinds.py')`. 18 gives every kind at its three strengths; 24 does not
divide evenly over six kinds.

| Kind | What it is | Why it is fair |
| --- | --- | --- |
| a middle size of detail lost | detail of about 3 to 12 px is gone, the finest grain and the broad light stand | the merge picks a plane for each size of detail by itself; one size can take the wrong plane |
| fine detail beside its form | the finest detail lies 1.6 to 3.6 px beside the form it belongs to | the sizes come from two planes that were not laid exactly on each other |
| a comb from one moved shot | every second green sample steps by 0.8 to 1.5 px along edges, red by half as much | four-shot assembly with one shot that stood aside |
| dim skin gone to black | the darkest skin of a small place is cut to exact 0 with a short ramp | a ground key does it, and nobody is told |
| grain drawn into worms | grain lies in short curved strokes and not in points | smoothing along the grain and sharpening afterwards |
| a cover turned half round | a small patch has its own detail turned by half a turn: light on pits from the wrong side | a cover, or a mirrored loan, laid without a look at the light |

Tried on one finished picture, the scarab "A2", by the reviewer's own placing (`try-kinds.py`): every kind found
twelve places at each strength, with a median largest change of 19 to 160 of 255 (MEASURED).

**One number was changed after the first commit.** The comb stepped by 0.45 to 1 px at first. In the hunt's own views 10
of 36 such faults then changed no pixel by 8 of 255, which nobody can be blamed for (MEASURED, `../hunt-probe.py`). The
steps were made larger. By then the reviewer had read the lane's kinds; no kind was added, dropped or renamed.

**What an honest scorer should know.** The weak strengths are hard: without the clean picture beside it, a weak comb or
a weak turned cover on a busy shell can hardly be told by eye (seen by the reviewer on one sheet). They stand as hard
faults, not as faults that must be found. "Dim skin gone to black" needs dim skin: on the weak strength about one
place in thirty is taken, so a picture with no dim skin at all may refuse it.
