# When the search calls a first name sure

Lane `tb-doubt`. Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. All is author-run until
somebody else has read it. The pass lines and what was seen before each writing: [lines.md](lines.md).

**In short.**

- The chance moves with the number of calls because that number stands in the weight of every word.
- Nine other ways of reckoning or of saying "sure" were tried. **None passed the lines, so the search is
  as it was.** A fixed number ends the drift under nonsense and does harm when true calls come.
- "Sure" means something: 88 of 91 right on the held-out sets, against 14 of 24 for a guess. The lead over
  the second name says no more.
- The cliff was in the judging. `asked.py taken` now holds a lane by lists of answers. For each it says how
  far the mere number of new lines moved it, and how far the lane's own words did.

## Why the chance drifts

`asked.py` uses the number of calls in two places. Both are DERIVED from the code and MEASURED here:

1. `worth`, what a word weighs: log((calls + 1) / (calls that have it + .5)) / log(2 calls + 2). With
   each new call every word that many calls have weighs more beside the rare ones.
2. `usual`, the mean share of a word over all calls.

MEASURED with 50 calls of nonsense, 582 kept questions, on main 20e7ef7f4:

| Held at a fixed number | Furthest move of a chance | Answers that turn | "is there room round the animal" |
| --- | --- | --- | --- |
| neither (today) | .122 | 25 | .501 to .583 |
| `worth` | .017 | 2 | .501 to .506 |
| `usual` | .118 | 23 | .501 to .577 |
| both | 0 | 0 | .501 to .501 |

So nearly all of it is the weight of the words.

**Who lies close.** MEASURED with `checks/drift.py -v`, 0 to 50 calls, three seeds:

| Line | Within .1 of it | Go up | Go down | Change voice or name |
| --- | --- | --- | --- | --- |
| `SURE` .5 | 59 | 28 | 31 | 10 |
| `ENOUGH` .1 | 147 | 89 | 58 | 14 |

It lists `OUTSIDE` and `EVEN_SO` too, and every question by name. In all 26 of 582 turn. The reader
found that the seeds of nonsense are one seed, so these are one draw.

## What was tried, and why none was built

Asked were ways of asking, each left out, of one half of the calls. Weights were fitted on that half.
D takes 5, 10 and 20 true calls away, 30 draws each. H cuts the bench to half its calls, sets number and
weights there, and lets the others come back, ten draws. W puts wordy endings behind each way. To be done
in time, D and H asked every second way of the half. All MEASURED with `checks/weigh.py`.

| Form | D: changed voices against today's, 5 / 10 / 20 | H: right first names, half and whole bench | H: sure and wrong at the end | W | Verdict |
| --- | --- | --- | --- | --- | --- |
| today | 1 / 1 / 1 | 464, 414 | 80 | 3,442 | |
| fixed at the count of that day | 1.17 / 1.31 / 1.68 | 464, 380 | 122 | 3,442 | fails D, H |
| fixed at 164, refitted | 1.23 / 1.43 / 1.47 | 470, 419 | 88 | 3,414 | fails D, H |
| fixed at 1000, refitted | .89 / .94 / 1.09 | 473, 424 | 82 | 3,308 | fails D, H, W |
| 1000, weights kept | .82 / .82 / 1.13 | not asked | | 3,052 | never to be carried |
| share over the calls that meet the question | 1.18 / 1.27 / 1.58 | 464, 381 | 124 | 3,442 | fails D, H |
| 1000, less by the share of calls that have it | 1.21 / 1.09 / 1.07 | 467, 414 | 80 | 3,437 | fails D, H |
| by the calls that have the commonest word | 1 / 1 / 1 | 464, 414 | 80 | 3,442 | no cure; see below |
| today, sure by the lead over the second | 1.30 / 1.20 / 1.38 | 464, 414 | 89 | | fails D, H |
| 1000, sure by the lead | .99 / .95 / 1.07 | 473, 424 | 88 | 3,308 | fails D, H, W |

Refitted forms are held in D against today's reckoning with refitted weights. In D the number
held at ten fails by far: 2.3 to 3.5 times as many changed voices.

- **The fixed number was this lane's first plan.** Held at 82 it gives today's answers to the digit. As the
  bench grows, common words fall to nothing, and it loses 34 right answers of 464 more than today's does.
- **The one form that passes H and W** counts the calls that have the commonest word. It is still under
  nonsense, for nonsense has no "the". A new call in plain English has one, and then it moves just as
  today's does. MEASURED with `checks/plain.py`: with 20 calls in plain sentences about something else the
  mean move is .0139 for both, and 7 of 340 voices change for both. The lines allow it as a mend for
  nonsense. **I did not build it.** It would pass line A and mend nothing that a lane does, and the
  control in `taken` would show less.
- **A band** in which an answer keeps what it said needs a memory. The search has none. `taken` has two
  trees, and there the band is built, as `FELL`.

## What "sure" is worth

MEASURED with `checks/means.py today`. Answers that name calls, without those led by the rule for acts:

| Asked | Sure: right | A guess: right | Parts right from wrong (AUC): chance, lead |
| --- | --- | --- | --- |
| ways of asking, left out | 2,001 of 2,416, .83 | 355 of 870, .41 | .803, .803 |
| the held-out sets | 88 of 91, .97 | 14 of 24, .58 | .865, .889 |
| the build set | 66 of 73, .90 | 16 of 30, .53 | .820, .782 |

On the ways left out the chance is what it says, to within .08 in each band. On the questions of people it
is shy: between .4 and .6, 28 of 35 are right. If as many are called sure by the lead, 154 of 164 are
right, the same as by the chance. These sets have all been read by earlier lanes, so a new sealed set is
the better judge. The search that it would ask is main's own.

## How a lane is judged from now on

`python scripts/asked.py taken` ends with 1 for

1. a question lost, as before: a right first name, or a right call among three;
2. an answer that is sure and wrong now, or is a guess and was sure and right, **where the lane's own words
   moved the chance by `FELL`, .1, or more**. A smaller step over the line is told and holds nobody.

For each it gives three chances: before; with as many new lines in words that nobody has; and now. The
first step is the number, the second the lane's own words and what it took out. Small words count as the
lane's own: a first form kept them in the control, and "around the" alone then pushed a question by .29,
told as "by the number".

A loss is excused only if nonsense loses the question too **and** the lane's words did nothing toward it.
It also names what has moved by .1 since `chances.txt` was written, and new lines that lie near a kept
question of their own call.

**The figure should hold nobody.** On today's main it is 158 of 169, .935, with 25 sure and wrong over all
582 kept questions. The floor of .82 in `test-help.py` stays, as a floor under a broken search. The rule
that a lane's figure must be at least main's own should go.

**The two lanes, asked again.** MEASURED:

| Lane | Sure and wrong, new | Before, with nonsense, now | The tool says |
| --- | --- | --- | --- |
| page pulled apart | "there's a piece of fluff on the eye, get rid of it" | .500, .500, .501 | both, a step |
| shelf cards | "is there room round the animal" | .499, .500, .501 | both, a step |

They tipped two different questions, not one. The second row agrees with the reviewer's counts by hand,
and names the phrase that left the page of `put`. The first lane also turned "how many millimetres long is
it" from sure to a guess, .580 to .486, by the number of its lines alone.

**Honest lanes.** True calls taken out by chance and laid in again, 30 lanes each, MEASURED with
`checks/honest.py`. The bar was chosen before this count:

| Calls | Lanes that lose an answer | Lanes with an answer over the line | of these by .05 or more | by .1 | by .2 |
| --- | --- | --- | --- | --- | --- |
| 1 | 10 | 15 | 6 | 4 | 4 |
| 3 | 20 | 20 | 15 | 11 | 11 |
| 5 | 28 | 26 | 19 | 14 | 11 |

Of the 178 answers lost, 141 went to a call that the lane brought. These lanes had no chance to narrow
their words, so this is the first run of a lane and not its hand-back.

## The lines

| Line | |
| --- | --- |
| A, B, C, N, V | Not asked: no new form was carried. The search is main's, so nothing is lost: 517 and 552, MEASURED |
| D | FAILED by every form |
| H | FAILED by every form but the commonest word, which ties |
| W | Met by all but the two numbers of 1000 |
| E | Met on five plants, on the search as it is. See the mutants below |
| F | FILLF |
| G | The bad input fails. **The twin is NOT MET as written:** twelve fair ways of a new kind lose two ties by a thousandth. In the 90 lanes of true calls one loss of 178 was such a tie, so no rule was made for it |

FILLM

## What is weak

- D and H ask left-out ways, written by few hands. In `weigh.py` a call that meets nothing keeps a small
  share of the sum, which `ask` does not give it. It is so for all forms alike.
- The kept questions were asked under two forms, for their movement alone, before the reader's word.
- The control is one draw of strange words. It cannot say which of a lane's words did it; the lines
  that `taken` names under it do.
- `chances.txt` is a snapshot of main 20e7ef7f4, not of the day when the weights were fitted.

## Written by hand

| What | Lines |
| --- | --- |
FILLH
