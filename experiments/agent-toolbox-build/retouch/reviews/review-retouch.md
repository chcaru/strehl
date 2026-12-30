# Review of `retouch`, `new_edges` and the body

By a reader who built none of it. What is judged is the split branch, `impl/tb-retouch-split`, at
c3fdfa979, which holds main. The way that a picture is made is that of 0c7489e25: since then only a message
of the gate, tests and the record changed. (VERIFIED, `git diff`) Where a figure was made at an older head,
that head is named. The second round of the outline is not part of this review and may not ride in with it.

## The verdict

**MERGE, of the split branch at c3fdfa979.** At 41975428e three small mends barred. All three are done:

1. **The finished list is gone from the message.** It names the places, cut ends first, and says how to
   look. With all but one of six edges accepted it still stops; with a place that is none it stops; nothing
   is written then. (MEASURED, `gate4.py`)
2. **The bound of the test with two turns** is the one ruled below, asked on three pairs, and the line as
   first written stands as an expected failure. (MEASURED: 61 tests, 59 hold, 2 are expected to fail)
3. **The figures of the gate** on the page are those of today, with what real skin showed. (VERIFIED)

Before the merge, and no mend of this lane: the sets that need a program, on the head that holds main.
To do next, and no bar: tests for the clauses listed under *Checks taken out one at a time*.

## The five findings that barred, tried again

| Finding | At a36024c99 | Now | |
| --- | --- | --- | --- |
| A made edge was written in silence | printed only | stops the call, nothing is written, places are asked for | MEASURED, done |
| Skin of an upper part travelled with a lower one | 401 px at a crossing; 21 of 48 root turns under the trunk with a fault seen at once | 21 px; 0 of 48 | MEASURED, done |
| Skin that fills the frame was taken for ground | 9,088 px marked *ground*, noise in them | 0 px; 9,091 marked *drawn* | MEASURED, done |
| Given light smaller than the part was smeared out | laid | refused | MEASURED, done |
| Two counts of the outline set side by side | 66 beside 0 | kept apart, the old form called red | VERIFIED, done |

`faults.py`, `gate3.py`. The smaller ones are done as well: the squeeze is told from 45 degrees on, smooth
filling is told, covered px are told, joints from the tip are told for a part of a body, and a glow of 25
steps goes to 1.7 steps on black ground.

## The hard edge, and whether the gate is a gate

**It no longer only prints.** Any *made* edge stops the call. Nothing is written until the caller names
each one. A wrong place is refused. The record keeps what was taken. (MEASURED)

**The false alarms, on made animals** (MEASURED, `gate3.py`, 120 cards, graded by eye at 3 times before
the key was opened; [the grades](probes-retouch/eye-0c7489e25.txt)). The cards came in the order of my
first read, so this read was less blind than that one.

| Move | What the eye saw | Cards | Stops | Stops if only cut ends counted |
| --- | --- | --- | --- | --- |
| Inner joints only | nothing wrong | 24 | 0 | 0 |
| From the root | nothing wrong | 41 | **26** | 8 |
| From the root | a small thing, found by looking | 46 | 43 | 33 |
| From the root | a thing seen at once | 9 | **9** | 9 |

The pictures got better and the gate got louder. Of the 48 root turns under the trunk 21 had a fault seen
at once before, and none has one now; 22 of the 33 clean ones stop. Nearly all these are the line where the
limb goes in under the trunk. Enlarged 6 times, most show a stair where the truth has a soft px, so the
gate does not lie there. It is stricter than the eye. A dozen lie at the first elbow of a limb, and those are
false. (MEASURED, `named.py`, all 54 edges looked at)

**The softer the picture, the more root turns stop** (MEASURED, `soft.py`, 24 moves each). With a picture
as sharp as 1 px, 21 on the trunk and 17 under it. Made softer by .7 px: 22 and 24. By 1.2 px: 24 and 24.
The limb was named to its hard edge in all three, so in the softer ones it is named a little too narrow.

**On real skin it is right where I looked.** (MEASURED, `real.py`, crops of finished pictures, only read)

- Covers on sound skin, 30 places by lot on each of three beetles: 83 laid, 7 refused, **3 stop**. Three
  stopped at the older head too: there one was a patch that one sees, one was slight, one was false.
- Four legs of the Cyphogastra, inner joints by 10 degrees each way: **1 of 8 stops**, with a small edge.
- The same four from the root: 4 were laid, and 4 would have left my crop and were refused. **All 4 stop.**
  I looked at three of them closely. Two hold true faults: a grey wedge of smooth light with a straight
  hard border under the thigh, and a thin straight line beside a smooth patch. That is the very thing the
  owner will not have, and it would have been written in silence before. In the third I saw nothing at the
  one place that I looked at.

**So is a gate that nearly always trips still a gate?** Between kinds of moves, yes: covers and inner
joints pass, turns from the root are stopped. Among turns from the root it tells little: it is an order to
look, every time. (DERIVED) That order is worth having, for real root turns do hold such faults. It must
not become a paste, and so the finished list goes. (ARGUED)

**A gate on cut ends only? No.** It would free 18 of the 26 false alarms and let 10 more small faults pass.
It would also be silent about covers, which have no cut end. (DERIVED from the table) The rule of the
meeting line that the author wrote down is the better road. It may wait. By today's cards it could free
18 of the 26 at the most, and not 2 of 6 as on the old ones. It must be tried as the author says there.

**The faults that pass without a word do not bar.** They were 11 of 81; today they are **3 of 55**, all
small, and none is seen at once. They are told as open. No expected failure is asked: the judge was an
eye, and a test that pins three cards of mine would hold the cards and not the call.

**Inner joints that never stop: that is right, and no hole.** All 24 were graded clean, twice.

## The bound that was raised after the count

**The line as first written is MISSED: 10 px, where under 10 was asked.** The page says so now. It is no
pass line of lines.md but the lane's own test. The rule is the same.

**15 is no better founded.** The lane's own animal and count, 19 pairs of turns (MEASURED, `twice.py`):

| | Wrong px | 10 and over | 15 and over |
| --- | --- | --- | --- |
| One turn to the place | 2 to 7, median 4 | 0 of 19 | 0 |
| Two turns to the place | 3 to 15, median 6 | 4 of 19 | 1 |
| Two turns, the mend taken out | 9 to 214, median 50 | 18 of 19 | 16 |

From -35 to +35 degrees two turns give 15, so "under 15" fails too. It holds for the one pair in the test.

**The right bound is a difference:** two turns leave under 10 px more than one turn to the same place.
The 10 was not taken from my count. It is what the lane's test of one turn allowed for a turn before any
number was seen, and here it is what the second turn may add. All 19 pairs hold it (8 at the most), and
16 of the 19 break it with the mend taken out. The pair of the test, -20 and then 35, gives 3 and 32.

**Does the miss bar? No.** A few px at a rim, which nobody sees at once. The bound of 15 barred until it was
taken out, and it is out.

## The lines, one by one

By the words of lines.md before the first run. Where a line asks for real animals and only made ones were
tried, it is **not counted**, and the page says so too.

| Line | Ruling |
| --- | --- |
| R1 | Not counted on real animals. On made ones the bones hold it. At an inner joint, through the file and by its own angle, 1.67 where 1.25 is asked (`changed.py`, a36024c99). The page says that joints are tried on the bend itself only |
| R1's twin | Held on made animals |
| R2, R3, R4 | Not counted. Held on made animals |
| R5, R6, R15 | Not counted. Nothing asks |
| R6's twin | Not counted |
| R7 | Not counted on real ones. 0 px marked off both places grown by 4. The soft rim is not named: that clause is not met |
| R8 | First and second lot missed in part (35 of 40; 3 misses where 1 was allowed), and told so. R8c met |
| R8's twin | Not counted. My 90 covers are no substitute: another lot, no shot |
| R9 | Not built, and told so |
| R10 | Held on made animals, bit for bit |
| R11 | **Not met over 15 degrees**: up to 3.5 px where 1 is allowed. An expected failure holds it. Glow of 25 steps: 1.7 left on black, 3.1 on a ground of 9 steps, where 2 are allowed |
| R12 | Cannot be judged by my count: the same total, and the half lit rim falls to another word by definition. Another animal's name is in the mark |
| R13 | Not counted on 12 parts of the Cyphogastra. Held on made ones. Px of other parts that are covered are told now |
| R14 | Met. The most memory of a move is not told |
| O1 to O6 | Not on this branch. They belong to the outline's second round |
| The bench's twin | First screen 45 lines, every name on it; "None lost."; the sets with a program are owed |

**The two readings that were left to me.** "Not known" before "I see badly here" stands: the first says
that there is no answer, the second only weakens one. The Cyphogastra as its own shot is admissible for
R8c and for nothing else, and 40 of 40 is no evidence of sight beside a real shot. The page says that.

**Tests changed after a number was seen.** The outline under a leg: the old form is still red (29 px, under
10 asked) and the new one green (0). The leg is named narrower, light counts from 50 steps, and 1 px of
slack came in: three loosenings, told openly. R1 by each bone's own angle is honest, for the line says "by
the same angle". The two turns: above.

**The test that went out of `test-help.py` is back**, and reads the proof on the page of `retouch`. No bar.

## Checks taken out one at a time

108 clauses. The lane's own `without-the-mends.py` takes 25 of them out and says that a test goes red each
time (author-run). I took out the other 83 and one of its 25, one at a time, in a copy of `scripts` at
41975428e, and ran the lane's set on each (MEASURED, `removals.py`): **33 are held, 51 stay green.** So the
set asks little of what the call refuses. Most of these guards do work: `faults.py` and `gate4.py` tried many
from outside. But whoever breaks one tomorrow sees no red. By what they guard:

- **The gate**: each edge must be named, and not only one. It works; no test says so.
- **Files**: side files are not written over; a master itself is refused; a first picture that changed
  since is refused; a file changed by hand is a first picture; the file is read again after the write.
- **Steps that build on steps**: a mask goes through the earlier steps; the shot goes along with the light,
  and through the earlier steps; marks of px that came back are off; another rule of the bones is refused.
- **What lies under**: hidden skin is mirrored; hidden px without a witness are taken back; a part or a
  lender that is wholly hidden is refused; a lender brings no px of what lies on it; `under=` for a part of
  no body; a cut in drawn skin; the ground of an upper part.
- **The light**: real skin beside the hole; a ground with its own light and grain; ground beside a part
  stays behind; three clauses of the glow; all of `light='place'`; when a pattern is one; two clauses of
  `along=`; the colours of given light.
- **Words that are refused**: another size, for a part, a shot and an edge; the joints of a lender, two
  clauses; `strength=` out of bounds; one colour; who made given light; another mark; a part that lies
  nowhere; a body with a bad name, a kept word or a strange word; two joints on one place.
- **Told or bounded**: a joint that is too tight; an arc that stays on its bone; blocks that lie off what
  was named; a chain that runs over a border of the squares.
- Two that do nothing the set could see, for a second door does the same: a move to nowhere; the first of
  the two doors of the closed places.

Seven of the 51 tried by hand (MEASURED, `unheld.py`, at c3fdfa979). Six work: a cover named on a limb that an
earlier step turned lies within 1 px of where that place went; a shot goes along with the light, at the first
step and at a second; a lender under the trunk brings 0 px of the trunk; a body with one bad name keeps no
part; a first picture that changed is refused when a step is added. **One does not hold at a second door:**
`.without` on an answer still in hand reads the first picture again and does not look whether it changed. It
then writes a picture of the new light, and the record names the old file's hash. (The effect on the record
is DERIVED.) It takes somebody who writes over the first picture in the middle of a session, so it does not
bar. The mend is one line: ask the hash in `_again` as in `_opened`.

## The bend on other shapes

MEASURED, `bends.py`, at a36024c99. At 25 degrees it stays within 1.25 times an even bend on fine skin and
on bands, at half widths of 6 to 90 px (1.02 to 1.17, rms). Over it only at the 99th hundredth where a
bone is short: up to 1.62. Skin on the inner side is squeezed: 1 px becomes .74 at 40 degrees, .58 at 60,
.29 at 90, .06 at 110. The call tells that from 45 degrees on.

## Faults that I planted and that are left

None bars. The one at `.without` stands above.

- A mask that is .01 all over is refused with a sentence that names nobody: "lies wholly under : nothing".
- Joints that lie off the picture move nothing, and no word says why.
- Joints from the tip are told only for a part of a body. The page says so.
- A limb that is lifted from over a hole in the trunk leaves 103 of 1,457 px of the hole lit.
- Smooth skin that fills a frame within 12 steps is still taken for ground. The page says so.
- Lone black dots inside the rim of a limb that was turned: 0 to 21 px (`specks.py`, a36024c99).

## What the calls write, and where

MEASURED, `faults.py places`. Four files beside each other, and nothing else. Refused: beside a master,
over a master, in a capture and two folders below one, beside the journal of a capture, in the desktop's
folder, over the first picture, over any of the three side files. A full disk leaves nothing behind.

## The split, and the housekeeping

- `cover`, `crumbs`, `outline`, their tests and the outline's folder are those of main. (VERIFIED)
- Tests by side: `retouch` 61 on this branch, two of them expected failures; help 97, of which 69 are skipped
  without a program (both MEASURED by me at c3fdfa979); outline 28, as on main (author-run). The 11 others of
  the outline belong to its second round.
- First screen 45 lines, tasks 41, columns 43. `retouch` and `new_edges` are on all three. (MEASURED)
- `asked.py taken --against origin/main` says "None lost."; `check.py .` ends with exit 0. (MEASURED)
- `test-asked.py`: 31 ran, none failed, 1 skipped. (MEASURED at c3fdfa979)
- No clock time, capture folder, home path or long dash in what the branch adds. (VERIFIED by a search)
- `edges.py` is `new_edges`, the bench's one judge of hard edges. No other lane builds a rival. It should
  go to main.

## The toolbox's own measure

The lane's workshop holds 2,805 lines of Python written by hand. In it `new_edges` is called 30 times,
`retouch` 17, `field` 5, `sheet` 4 (MEASURED by a search, at a36024c99). The first two are the calls that
were being built, so the lane leaned on the older bench 9 times. What its hand-work points to, and what so
is missing: a made animal whose every px is known; two pictures and their marks side by side at a place,
enlarged; a count of px by whose they are. (ARGUED) The page does not carry these numbers.

## My own slips

- One short text edit ran in Python without a look at the flags while the stretch stood. Told to the root.
- An empty Python call was started outside the starter; no flag stood.
- The removals were started while the last of the housekeeping still ran: two jobs for a few minutes.
- `gate.py` named its limb short, and `gate2.py` counts sharp elbows against an arc. Neither judges alone.
- `soft.py` softens the picture and not the outline that names the limb.
- I first asked for a gate on cut ends, then on every made edge. The second is what stands.

## What was not done

No run with a program: 69 tests of `test-help` were skipped for that. No window of a real stack. No sharp
shot on real skin. No fresh reader. One of the four real root turns was not looked at closely, and of the
others not every edge. R6 and the owner's own eye are still to come.
