# Whole renders: four calls

Lane `tb-masters`, ledger row `agent-toolbox-masters-2026-12-27`. Labels: MEASURED, VERIFIED (read in
the code), DERIVED, ARGUED, UNVERIFIED. Python only: no code of the engine is changed, and no whole
render was made. One independent reader has read the first form. It was not to be merged as it stood:
what it found, and what was done, stands in "After the review". What was done there is author-run.

## What was wanting

Three agents wrote the same work on whole renders by hand on one day: [the glint
mix](../../quality-fixes-2026-12-18/qf-scarabglints.md) (25 items, G below), [its
review](../../quality-fixes-2026-12-18/reviews/qf-scarabglints.md) (8 items, R) and [the kept
recipe](../../agent-toolbox-6/kept-recipe/README.md) (7 items, K).

| Call | One line of use | What it replaces |
| --- | --- | --- |
| `first_look` | `print(first_look(new, old, asked={...}))` | G9, G14 in part; R's list 1 to 3 |
| `lies_on` | `print(lies_on(master, w))` | G3, G14, G15, G19; R1 |
| `mix` | `k = mix(skin, new, rule, out)` | G1, G9, G18; R's list 8 in part |
| `pieces` | `p = pieces(k, {'skin': a, 'the mix': k.file}, out)` | G12, R5; parts of G20, R7 |

`mix` is the lane's own mixer (`mix-whole.py`, `gate.py`, `hand.py`) for any two renders of one stack.

## What was left out, and why

- **A window or a shot through a kept finish** (G11, R3, R4, K1). Three agents wrote it, so it is wanted
  most of what is left. This tree has one finish, and its programs know one beetle: its own cut, its own
  outline, its own masks. A call that takes "a finish" would be a call for that one. A second finish is
  being written as rows in another lane. **This call is to be built next, on that second finish.** The
  reader agrees that leaving it out is right today. It names what it takes: each step of a finish says
  how far it reaches; the numbers of the whole picture are kept with the finish; and a single shot is
  first brought to the master's light. ARGUED.
- **The mask's rule** (G2, G4, K2). Each picture's own. `mix` takes it as a function.
- **The step ring by ring, the net, the search for violet px and dulled scales** (G6, G8, G21, G22, R6,
  R8). Measures of one fault each; `seam` and `price` are the places for them.
- **Two finished files against each other** (G23, K5), **a stand-in master** (G13, R2), **the settle of
  a kept recipe** (K3 to K7), and what needs the engine (G16, G17).

## Does a render lie on a fold?

Each whole render measures the lens on its own merge and designs its own restoration. So two sound
renders of one stack part a little everywhere, and by its size that is no different from a switch that
is missing.

    python lie3.py          the call's own measures, on folds that were kept: the table
    python lie1.py ; python filt.py          the search before it

MEASURED on three kept windows of the green scarab, with two whole renders and finished folds that were
kept:

| The render against the fold | 99 % of px off glints | One filter carries | On the way, least block |
| --- | --- | --- | --- |
| right, the window's restoration | .00003 to .00007 | not asked | 1.00, .98 |
| right, another restoration | .00035 to .00053 | 35 to 43 % | 1.01, .98 |
| one faint switch missing | .00057 to .00087 | 3 and 7 %, one not asked | -.01, -.06 |
| another merge | .011 to .017 | not asked | .00, -.09 |
| moved by 0.1 px | .006 | not asked | reads .117 to .119 px |

So the size says nothing between rows 2 and 3, and two other things do. **The way**: how far the render
lies on the way from the fold without a switch to the fold with it, for the place and for its block of
120 px that lies least far. **The filter**: whether one small filter, the same everywhere, carries the
fold over to the render. It is fitted on every second cell and asked on the others.

Without folds given the call makes them itself: one with all switches of the record and one more without
each. Run so on the card, `card.py`, three renders at three windows:

- Today's render and the pit cure: "the same" at 3 of 3 each. The new render: "restored another way" at
  3 of 3.
- The controls (moved by 0.1 px, and each fold without a switch) failed at all nine, as they must. All
  nine were asked again on the last code, with the same answers.
- A switch that does nothing at a place is named, and nothing is said of it. `STREHL_SITE_HITS` acts
  before the merge: no window shows it, and that is said too.

**How small a wrong part is seen.** `small-part.py`: squares laid into the new render at four places by
lot on each window. Of another merge: 12 of 12 at 300 px, 11 at 120, 7 at 60. Of the merge that lacks
one faint switch: 12 of 12, 8 and 1. MEASURED. The lane's own line, on 99 % of the px, was blind to 300
px on two windows of three. In black ground a square of another merge of 300 px passed as right at two
windows, for the two merges hardly part there. A lift of .0005 of white is seen there.

**What it rests on.** Its lines were set on two restorations of one stack. The reader asked it of 14
more, below. UNVERIFIED on another animal: every line was set on the green scarab.

## The mix against the lane's

`real.py`: the lane's two renders and its last mask, laid by `mix`. 938,487 px touched, as in the lane's
record. The two mixes part by at most .019 of white, because the mask came back in 8 bits. MEASURED. The
two renders lie .011 px apart at the most at 12 places by lot; the lane found the same order. A first
form of the check on light was wrong and refused this pair: it held the middle of the one against the
middle of the other (.935), and a cure that takes a haze off dark places moves that. It goes px by px
now (.9995).

`mix` refuses what is not sound whatever reason is given. For a shift, other light, other shots, another
placing or too few places a reason goes on and marks the mix TRIAL.

## Tests

`python scripts/test-bench-masters.py`: 52 tests in the first form, 99 now, no engine. Each asks made
pictures, where the truth is known.

    python removals.py          each check taken out of a copy, in turn; fits the first form alone
    python each-check.py run    what took its place, below

155 checks were taken out, and a test fails for each. MEASURED, in two steps: a whole run saw 152, a
test was written for the other 3, and those were run again. The passes before, over 147 checks, had
missed 19, and tests were written for them. I chose the 155 (gates, refusals, bounds and the words that
hang on them), and they are not every line, so the count says less than it seems.

Faults of mine that came out of the tests: a master that does not lie on its side could not be mixed at
all, and a refusal left a half-written master behind, for an open map of the file held it. Reading the
code again gave one more: with three pictures and more a wide piece ran off the sheet, and its last tile
was cut.

## Every set, once

No engine in any of them: what needs one is skipped.

With today's main in, on the last words: bench 27; bench-arms 78 (1 skipped); bench-compose 67 (3);
bench-env 18; bench-finish 15 (2); bench-gaps 75 (4); bench-given 6; bench-guards 64; bench-judge 61 (2);
bench-lost 19; bench-m1 43 (21); bench-masters 99; bench-measure 27; bench-p1 69 (35); bench-remake 40;
bench-replay 18 (18); bench-rule 9 (9); bench-whole 81; help Pages 27; shelf 66; studies 55 (1). The
checks of the shelf, the finishes and the studies: sound. MEASURED.

Two of these failed one test each in that run, on a PC where others worked:
`test_a_second_thread_waits_its_turn` (p1) and `test_who_leaves_without_having_run_hands_no_sign_on`
(whole). Both ask how jobs wait for each other, which nothing here touches. Alone each passed, three
times of three. The whole p1 set passed when it ran again; the whole set of whole jobs was not run
again. The set of the history, with its kept program and no engine: 71 (33 skipped).

In the second round two sets failed at first, the pinned Python's and the pages', both for the first
screen: see below. They pass, whole, on the last words.

In the first round the set of the arms failed, and by my doing: four more pages that speak of arms had
pushed `noise_in` out of the answer to "is the arm noisier than today". Its page names the question now,
and the set passes. Each page that is added can do this to another; the sets see only the questions that
they ask.

## After the review

One independent reader, with probes of its own. What it found that stands, all MEASURED by it:

- Three renders at three windows: 9 of 9 right against their own record, and 18 of 18 refused when each
  was held against the folds of the two others.
- A move of .02 px and more is refused at all three windows. So are a turn of .005 degrees and a veil of
  .0002.
- 14 right restorations that the call had not seen: 13 passed, and one was called "darker", a false
  alarm. The same 14 with a switch missing: all refused.
- `mix`, given the lane's own rule and places, writes the file of the lane's reviewed trial, hash for
  hash, with 1.24 GB of its own memory at the most.
- **Its weak spot:** squares of 60 px that lack the one exposure are seen in 7 of 24, and in 20 of 24 at
  120 px.

Four things barred the merge. Each has a test that failed before the cure:

| What was wrong | Now | The test |
| --- | --- | --- |
| `lies_on` asked brightness in green alone | each colour is asked | `test_each_colour_is_asked...` |
| `mix` took any share in `held=` | 0 to 1, or refused | `test_what_cannot_be_mixed...` |
| `pieces(animal=)` took 1 of 255 for animal | over half, as its page says | `test_the_animal_is...` |
| the page of `lies_on` was silent on what passes | four sentences | `test_the_page_of_lies_on...` |

**The line for a colour.** `colour.py`: of sound renders red and blue part from green by up to .35 % of
the fold's (each colour has its own restoration: ARGUED). So the line of green, .2 %, would refuse good
renders. It is .6 %. `colour2.py`, on the folds that the reader kept: red or blue off by 1, 2 or 3 %, up
or down, two renders, three windows: 72 of 72 refused. Of the reader's 23 sound cases the same 22 pass
as before. A tint of half a per cent can pass. MEASURED.

**The animal.** `animal.py`, with the outline of this repository: the lane's trial mask covers 2.494 %
of the animal, read as the file is or as true and false. On the mask that my newcomer left, 18 of 1,740
pieces lie on the edge either way. The first form gave 16 and a smaller share. MEASURED.

Also done: what is kept without `BENCH_STORE` still goes to the temporary files, and the bench says so
once, when it first keeps something. All ten questions of the reader lead to the right call now, and 7
did: I wrote the words after I knew them, so that says little. Five loose sentences are mended. A back
that is a bare array stands in the record, with "nobody said why". A mask of 0 and 1 in 8 bits is
refused, for it reads as 1 of 255.

**How many checks, and how many are held.** The 155 above were my choice, and the reader took 23 of its
own: 12 were seen. So nothing is chosen now. `each-check.py` finds every `if` of the four files and
makes it always true and always false, and moves each number at the top or in a comparison by a tenth to
each side.

526 changes, and a test sees 514 of them. MEASURED on the final code, in parts: what a run missed was
asked again after a test was written for it, and what it had seen was not asked again. Of the reader's
own 23, 22 were seen, and the last one is since its test was mended. The reader ran them again: 23 of 23.

The 12 that no test sees:

- Five change nothing that comes out: a sum with a zero in it, a strip that is written again with the
  same bytes, a turn that is set to what it is, a picture made smaller by 1, and a middle of nothing.
- Two move the foot of the tone curve by less than one step of grey.
- Five are how a sheet looks: its height, the gap between tiles, and which px of a tile that is shown
  smaller has the edge.

What such a count can not say: whether a line is the right one. The lines of `lies_on` rest on one
animal.

## The first screen

It has 45 lines on a PC where nothing is set yet, which is its longest form, and 43 with the settings
on. After main was merged it had 46 there: main's words on Python and the names of these four together
made one line too many, and the set of the pinned Python saw it. The line comes from shorter words in
the paragraph "More pages", such as "arms (switches)".

Then `attend` came with main, and it had 46 again. No word is cut for that: the paragraph is set 110
letters wide and not 104, and other lines of the screen are as wide. 45 lines with nothing set, 43 with
the settings. MEASURED.

## Finding the four

**How the search matches.** It drops small words (is, my, one), takes endings off, and compares whole
words. It knows no synonyms. A word counts for more the fewer pages have it. One in "Asked as", "When"
or the first sentence counts four times one elsewhere on the page. A whole phrase of "Asked as", typed
as it stands there, adds a half. It shows at most five names, and none with less than half of the best
one's score. Where no page shares two words with the question, it says that nothing fits. So a page can hold a word of the question and still be pushed out by others.

The reader asked ten new questions, written before it read the words again: 4 of 10 led to a right call.
MEASURED by it. Why the other six failed, MEASURED on the words of that day:

| Asked | Wanted | What the page shared |
| --- | --- | --- |
| is this render finished or did it break halfway | `first_look` | "render", as 22 pages do |
| are there broken pixels in the big file | `first_look` | "file", as 40 pages do; it says "px" |
| I have a tiff from last week and no notes | `first_look` | "no", and "notes", which it cuts to "not" |
| is the whole picture the same as my small trial | `lies_on` | "whole"; three more, in its small print |
| how many separate spots did I change | `pieces` | "many", in its small print |
| show me everything I altered, one by one | `pieces` | "show", in its small print |

"Break", "halfway", "separate" and "altered" stood on no page at all. Those words are on the pages now,
and all twenty questions of the reader lead to a right call. `test_the_readers_twenty_questions...`
holds that.

**That is no proof of a better search.** Before I touched the words this time I wrote ten more questions,
as somebody might ask who knows none of our words. 2 of 10 led to a right call before, and the same 2 of
10 after. MEASURED. Found: "where did this image come from", "walk me through each area that is
different". Not found: "the big merge crashed last night, is what it left usable", "there are holes of
nothing in the output", "my test at one spot looked right, does the final one agree", "did it ignore my
setting", "is the full size result a hair to the left", "two good halves, how do I join them", "swap the
shiny parts for those of another version", "my selection grabbed things it should not have". I left them
so, for the next who mends the search to try. Words mended for one question help that question. What will still fail is a question that tells what
happened in everyday words and names none of the things on the page (render, master, mask, fold, window),
or only things that many pages name. Whoever fails so finds the four by the first screen, under "for
whole renders". A search that knows synonyms would be another piece of work.

My own 16 of 16 plain sentences of the first round say little: I wrote both sides.

## The first use on another animal

By the reader, not by me. The black jewel beetle's newest whole merge, `ddae31f69ef8`, was made by a
program of which no file is left (`3b821beb8b27`, built from a changed tree). The reader held it against
the one kept window of its stack, 800 x 800 px or 1.06 % of the picture, folded by main's kept program
(`5ab563decc18`). All MEASURED by it, with `s4-jewel.py` and `s6-jewel2.py` of its own:

| The render | On the folds of | Said | 99 % within, of 65535 | The greatest |
| --- | --- | --- | --- | --- |
| the newest | its own switches | holds, "the same" | 21 | 404, beside a glint |
| the chosen one, `2880e8cc6074` | its own switches | holds, "the same" | 13 | 270, beside a glint |
| the newest | the chosen one's | refused, "another merge" | | |
| the chosen one | the newest's | refused, "another merge" | | |

The pit cure in two reads, the haze switch with its finest band, and the ring of the glint layer are in
the newest one's light, each to 1.000 of its way. A fold that lacked one was refused, and so was a move of
.1 px. A tint of 1 % in red or blue was refused, 4 of 4. So the lines held on a second animal, at one
place.

What it does not prove, as the reader says:

- that a render by main's program will have the same bytes;
- that the steps before the kept planes are the same there: decoding, the placing, the filling of glints
  from the short shots, the hits of single sites. An older build had done those for this window;
- that the lens will be measured to the same numbers. The window held none of the whole picture, and the
  reader gave it numbers that another lane had rebuilt;
- that the other 99 % of the picture agrees. The depth map was not asked, and the records name no
  placement map to compare.

`STREHL_SITE_HITS` acts before the merge, and the call cannot see it. Only a whole render by main's
program, held against this master, says whether the picture is the same.

## The newcomer's try

One fresh agent had the repository and one task: three renders `skin`, `a` and `b`; which of the two
others is what it says, then the glints of that one over `skin`, with small parts of the mask given
back. It was told of no call. I had made `a`: its record was that of the new render, its light that of
the pit cure, drawn a little stronger.

It found that `a` is `skin`'s merge restored another way, and trusted `b` at three places. It made the
master, gave 1,339 of 3,079 parts back with a reason in the record, and looked at the ten largest. By
its own count: 77 lines by hand, and nine calls; its scripts have 105 lines in all. That is the right
answer. MEASURED on one agent.

What misled it, and what was done:

| What it met | Done |
| --- | --- |
| With `folds=`, `a` got "the merge that its record names". False | it speaks of the first fold |
| `first_look` said "nothing speaks against it" of `a` too | it says that the light was not asked |
| "Another merge" did not say which | it says how to ask that; naming it stays the reader's work |
| `lies_on` was refused a camera where the window tells its own noise | left out there |
| A ramp over the light gave an edge of 1.5 px beside bright glints | on the page of `mix` |
| Parts under a half stay in the mix, and `pieces` counts no piece there | on its page: `line=1/255` |
| `seam` wants sensor steps, and a master has 1.0 for white | the factor is on its page |

A second newcomer has not tried the mended pages.

## Written by hand, for want of a call

- Finding the place of a kept window in a master, and cutting it: now inside `lies_on`. 12 lines.
- Judging a kept finished fold from another lane's array: `folds=` takes it, and before that, 20 lines.
- A made master with a chosen fault: `laid` in `small.py` for a finished place; for a whole one, 10
  lines.
- Taking checks out one at a time: 189 lines. The arms lane wrote the same. A shared one would serve
  every build.
- Another photograph's numbers for `measured=`: the kept beetle and dragonfly have none, so that trial
  was not made.
