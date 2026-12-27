# Whole renders: four calls

Lane `tb-masters`, ledger row `agent-toolbox-masters-2026-12-27`. Labels: MEASURED, VERIFIED (read in
the code), DERIVED, ARGUED, UNVERIFIED. Python only: no code of the engine is changed, and no whole
render was made. All of it is author-run: no independent reader has looked at it yet.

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
  being written as rows in another lane: build the call on those. ARGUED.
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
px on two windows of three. In black ground nothing is seen: a square of 300 px there passed as right.

**What it rests on.** Two restorations of one stack: more were not at hand. The line for the filter, a
fifth, stands between .08 and .35 and was set after both were seen. UNVERIFIED on another animal.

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

`python scripts/test-bench-masters.py`: 52 tests, no engine. Each asks made pictures, where the truth is
known.

    python removals.py          each check taken out of a copy, one at a time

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

test-bench 27; test-bench-arms 78 (1 skipped); test-bench-compose 67 (3 skipped); test-bench-finish 14
(2 skipped); test-bench-gaps 75 (4 skipped); test-bench-guards 64; test-bench-judge 61 (2 skipped);
test-bench-lost 19; test-bench-m1 43 (21 skipped); test-bench-masters 52; test-bench-measure 27;
test-bench-p1 69 (35 skipped); test-bench-remake 27; test-bench-replay 18 (18 skipped); test-bench-rule
9 (9 skipped); test-bench-whole 56; help Pages 27; shelf 66; studies 55 (1 skipped). The checks of the
shelf, the finishes and the studies: sound. MEASURED.

The set of the arms failed at first, and by my doing: four more pages that speak of arms had pushed
`noise_in` out of the answer to "is the arm noisier than today". Its page names the question now, and
the set passes. Each page that is added can do this to another; the sets see only the questions that
they ask.

## The first screen

It has 45 lines, as before. No line was taken from anywhere: the last line of "More pages" had room for
"for whole renders, first_look, lies_on, mix, pieces".

The search leads to the four from 16 of 16 plain sentences. I wrote both, so that says little.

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
