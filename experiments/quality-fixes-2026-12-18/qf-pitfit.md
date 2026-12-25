# qf-pitfit: the pit floors' cure in the engine, behind a switch that is off

2026-12-25. The form is Q3 of `qf-pitdiscs.md`, sections 11 and 12, reviewed in `reviews/qf-pitdiscs.md`, "Round 3". Its exact arithmetic is
`qf-pitdiscs/q3-spec.md` (called the page here). This lane builds it and changes no number of it. Labels as in `AGENTS.md`.

## 1. The plan, written before any code

**The switch.** `STREHL_PYRAMID_PITS`, recipe word `pits`: `off` (as unset), `two-reads`, and `two-reads-64`, the same with sums of 64 bits, for the check only.

**Which fold first: the processor's.** The card is where `strehl window` folds unless told otherwise, so this needs reasons.

1. The processor already folds a window twice: `--winner` under the haze rule reads every plane again and works out the weight that the finish gave it
   (`pyramid-window.rs`). The second read needs just that weight.
2. The processor's fold is the one that the card's is held against. The form goes there first, then the card is made equal to it.
3. Two parts of the form still move. One Rust file changes in a minute; a shader and its made stacks do not.
4. Against it: a whole stack is folded on the card only on this PC. So this prototype gives no whole picture. Section "What the card needs" says what is missing.

**Where the two reads go.** In `strehl window` only.

- First read: today's fold, not touched: `BandWorker`, halves, chunks, the thresholds of the whole render, `finish_plan`.
- Between: a new `PitRead` (`crates/strehl-core/src/pyramid-pit-floors.rs`) takes from the finished merge what the page's section 2 lists. The first read's sums may then go.
- Second read: the same kept planes in the same order. A plane gives its own evidence and weight again, by the functions of the first read, then its factor, then its sums at 2, 4, 8 and 16 px.
- Finish: the page's sections 4 to 6, then the same clamp. The window's file holds that light in place of today's.

**What is kept between the reads.** DERIVED. A size is 12 channels; with all sizes under it 4/3 of that; f32. A site is a sample of the merge's grid, 2 x 2 px.

| Kept | Numbers a site | Window of 800 px, 1296 x 1296 sites | Whole picture, 4752 x 3168 sites |
| --- | --- | --- | --- |
| today's merged levels, all sizes | 16 | 0.11 GB | 0.96 GB |
| the mean of all planes, all sizes | 16 | 0.11 | 0.96 |
| the darkest and the brightest plane | 24 | 0.16 | 1.44 |
| the gate's choice, the greatest evidence, today's green by size | 1.8 | 0.01 | 0.11 |
| **left by the first read** | **57.8** | **0.39** | **3.5** |
| the second read's own sums, 32 bits | 19.9 | 0.13 | 1.2 |
| **held during the second read** | **77.7** | **0.52** | **4.7** |

None of it grows with the number of planes, so 166 planes hold what 20 hold: it is no volume of aligned frames. Today's first read holds about 140 numbers a site,
8.5 GB for two half stacks with the haze rule (70 each). So the second read is not the peak if the first read's sums are let go before it. Two reads can be had on this PC.

**What a whole picture reads.** Every shot once more, decoded and laid in its place once more. No other pass is new.

**32 bits.** The replay summed in 64. A weight times its factor runs over more powers of ten than an f32 holds. So each place keeps one power of two, the greatest plane's so far, and its sums
are over it; a greater plane shifts them by a whole power of two, which is exact. `two-reads-64` tells what the 32 bits cost.

**Unset.** Nothing is asked, made or read: `Kept::fold` ends as today where the switch is off. No existing line of the fold changes, only the module and its use are new.

**The haze switches it stands on.** It needs `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast` with its own two contrasts and its finest size as they stand. Anything else is refused in words:
no haze rule, `relative`, `..._CONTRAST` and `..._FINEST=1` were never tried with the form. It also refuses what takes a part away that it needs: no clamp, no averaging gate, no site lift, a stack that is not of twelve planes.

**Who else must refuse.** `strehl window --on card` and `--on both`; `strehl stack` before it reads a shot; session fusion. In words, with what to do. None ignores it.

**The numbers, and the two parts that still move,** are at the head of the new file: `struct Numbers`, and two small functions beside it, `todays_share` (the floor of 1/1000) and
`fine_differences` (the 2 px site differences).

**Tests.** Unset is today, to the bit. With every number set so that it lets all planes in and acts everywhere, the second read gives today's levels again. A made pit is mended, a made hair stays, black ground stays.
32 bits against 64.

## 2. The line for the engine against the replay, fixed before any window was folded with the form

The replay's arrays are the pit lane's (`G:\strehl-work\qf-pitdiscs\ref`). Its `today` stands 0.060, 0.159 and 0.095 DN from the engine's at 99 % of the values (beetle, scarab, dragonfly), and
its own Q1 made in two ways differs by 0.23 and 0.50 DN at 99 % of the values that the form moves, by 38 DN at the farthest. Q3 cannot be held closer. So, 300 px and more inside the cut edges (684 on the dragonfly):

- **A.** All values: 99 % within three times the replay's own distance at `today`: 0.18, 0.48, 0.29 DN.
- **B.** Values that the form moves by over 0.5 DN: half within 0.02 DN, 99 % within 1.0 DN.
- **C.** At most 1 value in 10,000 over 5 DN off.
- **D.** The mask: 99 % within 0.05, its mean within 0.002.

If one fails, the same form is built on the bench's own replay, which is the engine's to 0.001 DN, before anything is said of the engine. No number of the form is moved to pass.
Inputs that must fail: today's picture, the placebo, and Q1, the form's nearest relative, where its array is still there.
