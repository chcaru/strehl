# When the search calls a first name sure: the pass lines

Lane `tb-doubt`. Written and committed before the first count. Labels: MEASURED, VERIFIED, DERIVED,
ARGUED, UNVERIFIED. The base is main `20e7ef7f4`. "Today" means the search on that base.

## Which questions may be fitted on

- **To fit on: the ways of asking in `scripts/bench/asked.txt` alone**, each asked with itself left
  out. The nine weights were fitted so, by `find/weights.py`. They are split by chance (seed 1) into two
  halves: a constant is chosen on the first half and told on the second.
- **Never to fit on: every kept question.** These are `PHRASES` of `scripts/test-help.py` (the set
  "kept") and the sets in `experiments/agent-toolbox-build/find`: `build-set`, `held-1-tasks`,
  `held-1-own`, `held-2-tasks`, `held-2-own`, `near-none`, `near-none-2`. The figure of the search
  counts `build-set` and the four `held-` sets. The floors of `test-help.py` count all eight.
- "Is there room round the animal" is of `build-set`. That set was once tuned on, by hand, in an
  earlier lane. Here it counts as held out all the same.
- The kept questions are asked under a form only after its constants stand. If more than one form is
  asked, all of them are told, with their figures.

## The lines

**A. Calls that share no word with a question do not move its chance.**
0 to 50 calls of nonsense are added one by one, with three seeds, and every kept question is asked. No
verdict and no first name changes, and no chance moves by more than 1e-6.
*Reference:* the same question with no call added. *Must fail:* today's reckoning.
*The nonsense:* words that no page, no way of asking and no question has, and that are no slip of a
known word. The reviewers' nonsense was not held to that.
*Twin, against a search that heeds no new call:* one added call that is asked for in a question's own
words takes the first place for at least nine of ten kept questions, as today or oftener.

**B. Nothing that is right today is lost.** Every kept question whose first name is right today, or
that is rightly told that nothing fits (517), stays so. Every one with a right name among three, or
rightly told (552), stays so. Question by question, not by the sum.
*Must fail:* the same search with the weight of the pairs of words at nought.
*Twin, against buying the figure with doubt:* of the questions of the figure, no fewer are sure and
right than today (158).

**C. A constant holds on ways of asking that did not choose it.** On the second half: where the search
is sure, the mean chance and the share that is right differ by less than .05, and the share is no lower
than today's by more than .005.
*Must fail:* all chances raised to the power of three and made to add up to one again.

**D. The cure is no worse where calls grow with real words.** Line A alone would like a form that is
right for nonsense and wrong for real calls. So real calls are taken away by chance, 10, 20 and 40 of
them, ten draws each, and never one that is right for the question or among its first three today. The
number of kept questions whose voice changes (sure, a guess, nothing fits) is no higher than under
today's reckoning, summed over all draws.
*Must fail:* a form that reckons as though there were ten calls.

**D2. Nor where the bench grows after the number was fixed.** Added after the first commit and before
the count, on the root's question. Line D takes calls away, and a number fixed too low does its harm
only when calls come. So ten benches of half the calls are drawn by chance, with all that is outside.
The number and the weights are fixed there, on the first half of the ways of asking. Then the other
calls are laid in, and the second half of the ways is asked. The share of right first names is no more
than half a point under that of today's reckoning, treated the same.
*Must fail:* the first form that was thought of, whose fixed number is the count of calls that day.
*Told beside it:* a bench of twice today's calls, made by parting the ways of each call in two.

**E. The tool tells the number from the words.** `python scripts/asked.py taken` says for each answer
that became sure and wrong, or lost its sureness, or was lost, whether calls and lines of nonsense in
place of the lane's do the same. Three planted lanes, against trees with today's `asked.py`:
1. a lane of nonsense calls alone, that tips a question: told as "by the number";
2. a lane whose way of asking uses a question's words and makes a wrong name sure: told as "by the
   words";
3. a lane that changes no answer: nothing is told.
*Must fail:* 1 and 2 with the control switched off, and 1 with real words in place of nonsense.
*And the two lanes of yesterday*, laid in again on the trees that they had: what the tool says is told
beside what the two reviewers said. That is a report and no line, since I have read theirs.

**F. It costs no more than the tests allow.** The bounds of `test-asked.py` stand as they are: a long
table under .6 GB and 300 s, one ten times as long under 2 GB and 900 s.

**G. A figure without a cliff.** If a figure is proposed as a line for lanes, it moves by less than a
fifth of what one question is worth in today's figure when one call of nonsense is added, on today's
reckoning, for each of ten seeds. *Must fail:* today's figure, for at least one seed. *Twin:* it falls
by at least half of what one question is worth when a kept question is truly made sure and wrong by
planted words.

## What is told and not judged

How many kept questions lie within .1 of `SURE`, `ENOUGH`, `OUTSIDE` or `EVEN_SO`, and which way each
drifts under nonsense, today and after. What each form that was thrown away did to the 517, the 552,
the sure and wrong ones, and the drift.
