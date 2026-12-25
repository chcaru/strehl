# qf-pitfit, step 3: the form of round 4 in the engine

The page is `qf-pitdiscs/q3-spec.md` at `613da9f85` (branch `impl/qf-pitdiscs`), section "Changed in round 4". Steps 1 and 2: [qf-pitfit.md](qf-pitfit.md),
[qf-pitfit-whole.md](qf-pitfit-whole.md). The switch stays off, not cleared, not timed; the card stays refused. No number of the page is changed here.

## Plan, committed before the code

1. **A, who vouches.** `PitRead::take`: the greatest factor counts only planes whose weight is over 0 at that sample.
2. **B, the floor.** `Numbers::nobody` becomes two numbers, 1e-12 and 1/1000; `todays_share` gives the fade in the logarithm. `made` mixes already.
3. **C, the 2 px differences.** `fine_differences`: smoothed once, taken away twice, never more than is there, never against its sign.
4. **D, the noise.** The first read keeps the least and the greatest luma of a site, and what the merge's variance was there over the model's (`ulow`, `uhigh`).
   `widen` takes the model's variance at each site's own light and colour, times that. The numbers come from the `NoiseModel` the merge itself is given.
   Green has two planes in the model; its line is their mean, so that the luma's variance is half of it, as in the page.
5. **A kept window has no noise model in its list.** New windows get it there (outside their key). For the three old windows the caller names camera and ISO, and
   the engine's own profile gives the model; without either the form is refused in words. `fold.json` tells how near `u` is to 1, so a wrong name is seen.
6. **Round 3 goes out of the code.** Its folds, their hashes and its program (`strehl-s2.exe`, commit `64e516c58`) stay. A second set of rules in the engine, for a
   form that nobody will ship, would have to be kept right for nothing. The hidden check `engine-noise` goes with it: it is the form now.
   A new one, `hand-noise`, has 1.8 + 0.4 v in the model's place: the arrays were made so. `sums-64`, `placebo` and `neutral` stay.

**Lines, fixed before any fold.** Against the form of round 4 as `form4.py` makes it on the bench's own replay, in 64 bits, on all three windows: 99 % of the
values within **0.01 DN**. That script is the reviewer's, with the four changes put in by me from the page. Against the pit lane's arrays the lines are those of step 1, for
their `today` already lies 0.03 to 0.10 DN from the engine's: all values, 99 % within 0.18, 0.48 and 0.29 DN (beetle, scarab, dragonfly); of the values that the form moves,
half within 0.02 and 99 % within 1.0 DN; 1 in 10,000 over 5 DN; the mask, 99 % within 0.05. **Must fail both:** the engine's fold of round 3.
Unset: main's bytes on the three windows and on the three made stacks. A whole made render with D: its light at a window's place equals the window's, to the bit
where the window is the whole picture. The reviewers' lines are theirs; nothing is tuned to pass one.
