# When the search calls a first name sure: the pass lines

Lane `tb-doubt`. Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. The base is main
`20e7ef7f4`. "Today" means the search on that base.

**Third writing.** The first is 21cefa7db, before any count. The second, 395370b95, added a line on a
bench that grows, before its count. This one takes in the words of a reader, `reviews/lines-read.md`.
What had been seen by then is told under "What was seen before this writing".

Held at today's number of names the search is today's search. A, B, C and F are then met by
construction and are no evidence for the cure. D, H and V are.

## Which questions may be fitted on

- **To fit on: the ways of asking in `scripts/bench/asked.txt` alone**, each asked with itself left
  out. They are split by chance (seed 2) into two halves of calls. All ways of one call lie in the same
  half.
- **Never to fit on: every kept question.** These are `PHRASES` of `scripts/test-help.py` (the set
  "kept") and the sets in `experiments/agent-toolbox-build/find`: `build-set`, `held-1-tasks`,
  `held-1-own`, `held-2-tasks`, `held-2-own`, `near-none`, `near-none-2`. The figure of the search
  counts `build-set` and the four `held-` sets. No kept question counts as held out: the sets have been
  read, and one was tuned on, by earlier lanes. They can say that nothing got worse, and no more.
- **The choice is made by D and H alone, on the first half.** One form is carried to the second half
  and to the kept questions, once. If it fails there, the record says so. A second form is told as a
  second look, and is judged on the reader's new set.

## The forms that are compared, with every value

| Form | Worth of a word and its usual share | Weights | The voice |
| --- | --- | --- | --- |
| today | by the number of calls there are | as they are | chance of .5 |
| 82 | as though there were 82 calls | as they are | chance of .5 |
| 164 | as though there were 164 | fitted on the first half | chance of .5 |
| 1000 | as though there were 1000 | fitted on the first half | chance of .5 |
| 1000, weights kept | as though there were 1000 | as they are | chance of .5 |
| sharing | worth at 82, share over the calls that have a word of the question | as they are | chance of .5 |
| today, lead | as today | as they are | first name over second |
| 1000, lead | as though there were 1000 | fitted on the first half | first name over second |

The lead that is asked for is set on the first half, so that as many answers are sure as by the chance
of .5. A band round the line, in which an answer keeps what it said before, is no form of the search:
the search does not know what it said before. It can live in `taken`, which holds two trees.

Of forms that pass D and H the one with the fewest changed voices in D is taken. If none passes, the
form that is best in H is weighed as a mend for nonsense alone.

## The lines

**A. Calls that share no word with a question do not move its chance.** 0 to 50 calls of nonsense are
added, and every kept question is asked. No verdict and no first name changes, and no chance moves by
more than 1e-6. The nonsense has three shapes: a dozen ways of four words; one way of twelve words;
thirty ways of two words. Seeds are no repetition. No page, no way and no question has its words, and
none is a slip of a known word. *Must fail:* today's reckoning.
*Twin:* the added call has twelve ways that hold the question's words that count, and none is the
question. It takes the first place for at least nine of ten, and for no fewer than under today's
reckoning. It is asked of every fifth kept question.

**B. Nothing that is right today is lost.** Every kept question whose first name is right today, or
that is rightly told that nothing fits (517), stays so. Every one with a right name among three, or
rightly told (552), stays so. Question by question. No question becomes sure and wrong, by name, over
all 582 (today 25, 11 of them in the figure). *Must fail:* the search without the weight of the pairs of
words; and a search that is sure of all that it names.
*Twin:* of the questions of the figure, no fewer are sure and right than today (158).

**C. No harm on the second half.** Where the search is sure, the mean chance and the share that is
right differ by less than .05, and the share is no lower than today's by more than .005. *Must fail:*
all chances raised to the power of three and made to add up to one again.

**D. Growth by real calls, looked at backward.** Real calls are taken away by chance: 5, 10 and 20 of
the 74, thirty draws each, the same draws for every form. Asked are ways of the first half, each left
out, whose right call and whose first three names, under every form, are all there still. Told for each
size: another voice, another first name, new sure and wrong, right first name lost. A form is a cure
for growth only if it changes the voice at most nine tenths as often as today's, in more draws fewer
than more, and neither of the last two is higher. If not, the record says: this mends nonsense, and
does nothing for real growth. *Must fail:* the number held at ten; and today's reckoning against
itself, which is a tie and no cure.

**H. The bench grows.** The bench is cut to half its calls by chance, ten draws. The number and the
weights are set there, on its own ways of the first half. "82" becomes the number of names that day;
"today" is fitted there as well. Then the calls come back, ten at a time, until all are there. At each
step the form loses no more right first names, and has no more sure and wrong ones, than today's
reckoning. No word is worth less than nothing. *Must fail:* the number held at half, with a whole
bench. *And the last two lanes:* the page pulled apart and the shelf lane are laid in again under the
new form, the number fixed before them. Told: the chance of "is there room round the animal" at each
step.

**N. Who changes the number.** For a number that is a count of calls: it is the count at which the
weights were fitted, `weights.py` prints both on one line, nobody types it, and a test fails when the
bench has a tenth more or fewer. For a number far above any count: nobody changes it. `weights.py` fits
at the number that `asked.py` has. A test fails when the bench passes a quarter of it, and another when
the first names of the ways of asking differ for more than one in fifty between that number and twice
it. *Must fail:* a bench of 251 names; and the number 82, held against 164.

**E. The tool tells the number from the words.** `taken` names each answer that became sure and wrong,
lost its sureness or was lost, with the chance before and after, the push of the lane's words and the
push of nonsense in their place, and the line that did it. Lines taken out are put back in the control.
The number excuses only where the lane's own push is nought or the other way. Five plants: a lane of
nonsense calls alone, that tips a question; a lane whose way makes a wrong name sure; a lane that
changes no answer; a lane that does both; a lane that only takes words out of a page. Each on a tree
with the new `asked.py` too, where the number must push nothing. *Must fail:* a tool that says "by the
number" whenever nonsense crosses the line as well.

**F. It costs no more than the tests allow.** The bounds of `test-asked.py` stand as they are. *Must
fail:* a table of all ways by all words.

**G. What holds a lane is a list and not a share.** No right answer lost, no new answer sure and wrong
over all kept questions, no sure and right one turned into a guess. Each is named with its line, and the
check ends with 1. A share may be printed and holds nobody. *Must fail:* a lane that makes one question
sure and wrong, and adds ten ways near other kept questions so that the share rises. *Twin:* a lane
with twelve fair ways for a new call passes. A new way that lies as near as `CLOSE` to a kept question
is told as such, whichever call it is for.
**An exception that this lane proposes, and the reader has not read:** an answer that only stepped over
the line of .5, its chance moved by less than .05, is told and does not end the check with 1. Else the
cliff would stand in the tool. How many lanes would be held for a mere step, with and without it, is
counted by laying in real calls by chance.

**V. The voice means something.** The reader writes a new set of at least 120 questions, 90 of them for
a call, without looking at `asked.txt`. It is asked once, after the form is frozen. Where the search is
sure, at least .90 are right. Where it guesses, the share is lower by at least .20. It is sure for at
least half of the 90, and for at most one in ten of those that no call answers. Today's search is asked
the same set, and the form is not below it by more than two questions. *Must fail:* a voice given by
lot, as often sure as today; a search that is sure of all; one that is never sure.

## What was seen before this writing

- Today's search on every kept question: its chances, its figure, and its drift under nonsense.
- **The kept questions under two new forms, "82" and "sharing", for their movement under nonsense
  alone** (`cause.py`, the furthest move and how many turned). How many they get right was not counted.
  This was done before the reader's word on the lines, and should not have been.
- The ways of asking, in two halves by way and not by call, under 20 to 4000 as the number, and a bench
  of half the calls grown to the whole. Both halves were printed. So the second half here is not unseen
  either, and V is the only judge that nobody has touched.
