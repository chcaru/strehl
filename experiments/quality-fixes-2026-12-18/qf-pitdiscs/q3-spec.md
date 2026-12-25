# Q3: the exact arithmetic, as of round 4

For whoever writes it in Rust and in a shader. Taken from the code that made the reviewed arrays: `round-3/scripts/forms.py` (arm `Y3`), `fin.py`, and `scripts/cure.py`. Round 4's arrays: `round-4/scripts/q3.py` and `end.py`. Where prose elsewhere differs, this page is right.
MEASURED on replays; no engine holds it. 2026-12-25. Round 4's changes are in the text below and are **not yet reviewed**.

## Changed in round 4

Four places. No new read; the first read leaves two more planes. No other number moved. The arrays of the reviewed form (`-q3.npy`) stay beside the new ones (`-q3-r4.npy`), so either can be built and checked.

| Where | As reviewed | Round 4 |
| --- | --- | --- |
| A. Step 3, `best` | `max(f)` over all planes, also those with w = 0 | `max(f)` over the planes with `w > 0` at that sample; none: `best = 0` |
| B. Step 3, nobody let in | `best < 1/1000`: `new = level`, a hard yes or no | `t = clip(ln(best / 1e-12) / ln(1e-3 / 1e-12), 0, 1)`, `best = 0`: `t = 0`; `new = level + t * (new' - level)`, all 12 channels |
| C. Step 6, the 2 px site differences | `g = L[0][D] - mean[0][D]`, `_smooth` four times, `L[0][D] -= g` | `x = L[0][D] - mean[0][D]`; `g = _smooth(x)`, **once**; where `g * x > 0`: `L[0][D] -= sign(x) * min(2 * abs(g), abs(x))`; elsewhere nothing |
| D. Steps 4 and 5, the noise | `s(v)^2 = 1.8 + 0.4 * max(v, 0)`, one for all | `s_low^2 = N(c, low) * ulow`, `s_high^2 = N(c, high) * uhigh`, below |

**D in full.** In the first read, at each sample of size 0, for each plane q with its luma `l = (G1 + G2) / 2` and its luma variance `V` (the very value the merge is given for that plane there): where `l < least`: `least = l`, `ulow = V / N_luma(l)`; where `l > most`: `most = l`, `uhigh = V / N_luma(l)`. Two planes more, no more light than that is kept.
`N(c, v)` = `NoiseModel::variance(plane of the site's colour, v)` = `gain * max(v, 0) + (read_noise_e * gain)^2`; `N_luma(l)` = `green_luma_sigma(l)^2`, the same model. `out(x)` = greatest over the 12 sites of `max((low - x) / sqrt(N(c, low) * ulow), (x - high) / sqrt(N(c, high) * uhigh))`, in step 4 and in step 5.
So 1.8 stands for `(read_noise_e * gain)^2` and 0.4 for `gain`, in DN; `u` is 1 where the light is of one plain exposure and what the fusion cost elsewhere. No number fitted by hand is left in the mask.
The new arrays were made with `N(c, v) = 1.8 + 0.4 max(v, 0)` for every colour and `N_luma = N / 2`, V from the kept window: the camera's own model to 1 %. **To check against them, put these two numbers in; to ship, the model.**
The factor is that of the plane with the least (most) **luma**, for all twelve sites, though a site's own least light may lie in another plane: two planes in the place of 24. ARGUED to be near enough; the plainer `s^2 = 2 V` for all twelve sites was tried too and passes the same lines (torn rims 4.01 % against 3.93).

**C in words:** the smooth part of the differences is still taken away, twice over, but never more than is there, and never where it has the other sign. The old rule laid the smooth part of a glint's rim onto the skin beside it: that was the new weave.
The review's own mend (`L[0][D] = mean[0][D]` near glints) was tried and is **not** taken: it draws hairs beside and over glints ragged.

## 1. Names and what they are

Names in `code` are those of `scripts/bench/replay.py`. Everything lies on the merge's grid (one site plane sample for 2 x 2 px). Size `k` = 0 .. 7 is 2, 4, 8, 16, 32, 64, 128 px and the rest; Q3 changes sizes 0 to 3.

- `lifted(p)`: a plane's 12 site planes with a colour's four sites as their mean and three differences. Channels 0, 4, 5 are the **means** (red, green, blue); the other nine are the **differences**, called D here.
- `gaussian`, `differences`, `expand`, `reduce`, `_smooth`, `collapse`, `unlifted`: the engine's own, edges repeated. `_smooth` is the 1 4 6 4 1 blur without a step.
- `up(a, j, k)`: `expand` from size j to size k, one size at a time, then `max(a, 0)`, once, at the end.
- `w[k][q]`: plane q's weight at size k **as today's merge uses it**, the haze rule's share included (that rule acts from size 2 on; sizes 0 and 1 have none).
- `held[k][q]`: the evidence that the haze rule holds under `relative-contrast`, k = 2 and up. `most[k]` = max(greatest over planes, 1/16).
- `chosen[k]`: the averaging gate, 1 chooses, 0 averages all. `low`, `high`: the least and the greatest of each site over the planes.

**Q3 needs `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`.** Without it there is no `held`: refuse. Other haze switches were never tried with it.

## 2. What the first read must leave

| What | Shape | For |
| --- | --- | --- |
| `level[k]`, today's merged levels, k 0 to 7 | 12 channels a size | steps 5, 6 |
| `mean[k]`, the plain mean of all planes' lifted levels, k 0 to 7 | 12 channels a size | steps 3, 6 |
| `chosen[k]`, k 0 to 3; `most[k]`, k 2 to 4 | 1 a size | steps 1, 3, 4 |
| `low`, `high`; `sum0` = `unlifted(collapse(level))`, today's sum BEFORE the clamp | 12 | steps 1, 4, 5 |
| `ulow`, `uhigh` (round 4) | 1 | steps 4, 5 |
| `now[j]` = `gaussian(lifted(clamp(sum0, low, high))[4])[j]`, j 1 to 5 | 1 a size | step 2 |

`now` is the green mean of today's **clamped** merge, before glint layer and restoration. Nothing here grows with the number of planes. The second read works out each plane's `w` and `held` again.

## 3. The second read: a factor a plane, a sample, a size (k = 0 to 3)

No size waits for another, so all four are summed in one read.

**Step 1, the key.** `f = product over (j, h) of min(1, max(0, up(held[j][q] / most[j], j, k)) / h) ^ 16`, with

| k | (j, h) |
| --- | --- |
| 0 (2 px) | (2, 0.7) |
| 1 (4 px) | (2, 0.7), (3, 0.25) |
| 2 (8 px) | (3, 0.5) |
| 3 (16 px) | (4, 0.5) |

For k = 2, 3 the key is one size larger than k. The quotient is taken at size j, then brought to k. `most[j]` is over **all** planes of the stack.

**Step 2, the light.** `own[j]` = `gaussian(lifted(p)[4])[j]`, the plane's own green mean. For j = k+1 and k+2 (never over 5):
`a = ln((max(own[j], 0) + 20) / (max(now[j], 0) + 20))`, at size j; `d_j = (max(a - 0.5, 0) / 0.1)^2` if a > 0, else `(a / 100)^2`; `d = sum of up(d_j, j, k)`.
The branch for a <= 0 is as good as 0 (0.0025 at most in practice); a builder may write 0 there: ARGUED, not tried.
**The excuse, only at k = 0 and 1:** `dk = -ln((max(own[k], 0) + 20) / (expand(max(now[k+1], 0)) + 20))`, at size k; `d = d * (1 - clip(dk / 0.3, 0, 1))`. So a plane darker than the picture by 0.3 in the logarithm (26 %) or more is not suspected.
`f = f * exp(-min(d, 60))`.

**Step 3, the sum.** Over all planes: `num = sum(w * f * differences_k(lifted(p)))`, 12 channels; `den = sum(w * f)`; `best = max(f)`, over the planes with `w > 0` at that sample (a plane that adds nothing cannot vouch for a place).

- `den > 0`: `new' = mean[k] + chosen[k] * (num / den - mean[k])`. The averaging gate is today's, not worked out anew. `den = 0`: `new' = mean[k]`.
- `t = clip(ln(best / 1e-12) / ln(1e9), 0, 1)`, a value a sample (`best = 0`: t = 0); `new[k] = level[k] + t * (new' - level[k])`, all 12 channels. So from 1/1000 up the form stands whole, and under 1e-12 today's level stays.

**32 bits are enough for the sums**, with `w` scaled so that its greatest at a sample is 1 (as `bench.replay` does). Round 4 on the scarab, 32 against 64 bits: 99 % 0.0005, where it moves 99 % 0.0010, 1 in 100000 0.017, farthest 0.09; px over 0.5 DN 0 of 3607200. The builder found the same in the engine. The keys to the 16th power and `t` need `best` down to 1e-12 only: inside a 32-bit float.

## 4. Where it acts (after the read, once for the picture, on the grid of size 0)

**Step 4.** `out(x)` = greatest over the 12 sites of `max((low - x) / sqrt(N(c, low) * ulow), (x - high) / sqrt(N(c, high) * uhigh))`, N and u as in "Changed in round 4", D: how far a sum lies out of the planes' range, in noise spreads.

1. `m = clip((out(sum0) - 6) / 6, 0, 1)`; the greatest within 4 samples each way (a square of 9 x 9; beyond the edge nothing counts); `_smooth` twice.
2. `t = clip(ln(most[2] / 2) / ln 4, 0, 1)`: 0 at evidence 2 and under, 1 from 8 on. `m = m * up(t, 2, 0)`. No plane has evidence: t = 0, today stays. This keeps the ground.

**Step 5, "today stays".** Mix (step 6) with this `m` and take the sum `sum1` before the clamp. `x = clip((out(sum1) / max(out(sum0), 2) - 0.5) / 0.5, 0, 1) * clip((out(sum1) - 2) / 2, 0, 1)`; `m = m * (1 - _smooth(x))`. Once, not repeated. Then step 6 again, for good.

**Step 6, the mix.** `mk = m` at size 0, `reduce(mk)` for each next size. For k = 0 to 3: `L[k] = level[k] + mk * (new[k] - level[k])`; `L[k] = level[k]` from 4 on. Then **the nine differences D, over the whole picture, m or no m**:
for k = 1 to 7 `L[k][D] = mean[k][D]`; for k = 0 `x = L[0][D] - mean[0][D]`, `g = _smooth(x)`, `take = sign(x) * min(2 * abs(g), abs(x))` where `g * x > 0`, else 0, and `L[0][D] = L[0][D] - take`.
`picture = clamp(unlifted(collapse(L)), low, high)`. The clamp, the glint layer and all later steps stay as they are.

**So Q3 is not today's merge where m = 0.** Step 6 moves the differences everywhere. The ground lines hold with it; "switch unset" must of course skip all of it.

## 5. Every number and where it comes from

"Pass" in the rows below was measured on Q1. **For round 4 the thirteen neighbours, and four of its own (taken away 1.5 or 3 times; fade from 1e-9 or 1e-16), were run on Q3 itself, all lines, on all windows:** every one gives the same verdict as the form at every line, but one: taken away 3 times, new weave stands on 2 of the dragonfly's 135 glints (1.5 %, over the line of 1 %). Tables: `round-4/tables/`.

| Number | Source |
| --- | --- |
| evidence 2 (step 4.2) | the averaging gate's own `GATE` |
| to 8 | **held by no line**: 2.8, 4, 8, 16 all pass everywhere; 7 was not run, and lies between (ARGUED). Chosen from the middle: of the beetle's flat blocks 2.8 mends 0.84, 8 mends 0.81, 16 mends 0.72; the lower end lets more of the ground's edge move (0.034 DN against 0.006). A wrong 8 will not show in the lines, only against the arrays |
| range 6 to 12 spreads | tried 3 to 6 (fails hairs, ground), 4 to 8, 6 to 12, 8 to 16 |
| keys 0.7; 0.25; 0.5, power 16 | tuned on the beetle's pits and nine made hairs; 0.6/0.2 and 0.8/0.3 pass too |
| allowance 0.5, width 0.1, 20 DN | tuned there; for Q1 (0.3) 0.2, 0.4, width 0.15, 10 and 40 DN pass. for Q3 0.4 and 0.6 |
| excuse 0.3, only 2 and 4 px | made hairs need it; at 8 px and up it lets a glint's dark ring in |
| ~~1.8 + 0.4 v~~ | round 1's fit by hand to one camera at one gain. **Replaced by the engine's own model**, D above |
| 1e-12 to 1/1000 | bare numbers, no unit, chosen by eye at 2910,3446 (dragonfly) and 3960,3608 (beetle). One key alone falls to 1/1000 at 0.65 of its h, one size of light at a = 0.76 |
| 0.5 to 1, 2 to 4 spreads (step 5) | fitted to the scarab's torn rims; 0.35 to 0.7 and 0.7 to 1.4 pass too |
| once `_smooth`, taken away twice | round 4: least new weave on beetle and scarab of seven tried (once or twice smoothed; 1 to 6 times), hairs kept |

## 6. Reference arrays and the edges

`G:\strehl-work\qf-pitdiscs\ref\`: `<window>-today.npy`, `<window>-q3.npy` (upright, [row, column, red green blue], DN, little-endian float32), `<window>-q3-mask.npy` (the last `m`, as the window's file lies). The scripts work in `G:\strehl-work\qf-pitdiscs\r2\py`.

| Window | Shape | Upper left x, y | today, SHA-256 of the values | Q3 | Made by |
| --- | --- | --- | --- | --- | --- |
| beetle | 2592 x 2592 x 3 | 3072, 2560 | `1c7b25ff2e5a2d04` | `6bd6580ef476e57c` | `bash make-ref.sh beetle 131` |
| scarab | 2004 x 1800 x 3 | 3584, 3916 | `4c3292364c25cfe3` | `347ce4691f899075` | `bash make-ref.sh scarab 182` |
| dragonfly | 4344 x 2478 x 3 | 1536, 1576 | `f0602cb0b36c2868` | `60407a631bbc120f` | `bash make-ref.sh dragonfly 151` |

The reviewer made the beetle's and the scarab's arrays again from the first read on: equal. `make-ref.sh` (`round-4/scripts/`) puts the same steps in a row; run as one command on the scarab it gives the same three hashes.

**Round 4's form**, same place, same layout, `<window>-q3-r4.npy` and `<window>-q3-r4-mask.npy`:

| Window | Q3 of round 4, SHA-256 of the values | Mask | Made by |
| --- | --- | --- | --- |
| beetle | `f4dbac1f79abf8a4` | `55a2594776d8d25a` | `bash make-ref4.sh beetle 131` |
| scarab | `a3a5e3aaf54e4591` | `8c88c7fd62544746` | `bash make-ref4.sh scarab 182` |
| dragonfly | `7a9d33aaeead67c0` | `6f808a5636ac037c` | `bash make-ref4.sh dragonfly 151` |

Whole hashes, of values and of files, and the rectangle: `list.json` beside them. The windows are those of `G:\strehl-work\tb3-window\store3\`.
`today` is my replay, not the engine's fold: 99 % of its values lie within 0.060, 0.159 and 0.095 DN of it, the farthest 1.5 (beetle, scarab, dragonfly). So do not ask more of Q3 than that. My Q1 against Q1 built on `bench.replay`: 0.07 and 0.25 DN at 99 %, 0.23 and 0.50 where the form acts, single values up to 38 DN.
A window repeats its cut edge, a whole picture does not: compare 300 px or more inside (684 on the dragonfly, cut on all four sides).

## 7. What stays open after round 4

Nothing here is planned to move. What the form does **not** do, so that nobody looks for it in the build:

1. **Thin hairs beside a glint:** two made hairs of six (2 px wide, 3 and 6 px off) keep 0.71 and 0.64 of today's contrast, a third 0.89. The line of 0.9 fails, as it did for the reviewed form.
2. **Two flat places of the scarab stay:** 4484,5320 (the range rule holds today's value: today's sum lies inside the planes' range) and 3950,3940 (no rule holds it; the form acts and is softer there than today, 0.69 of the sharp plane's grain for 0.80). 4500,4720 is mended in part.
3. **New weave** on 10 of the beetle's 257 glints (3.9 %, reviewed form 24.5 %), 30 to 55 px each. The line of 1 % holds on the scarab (1 of 672) and the dragonfly (1 of 135).
4. **The step beside a flat patch** (dragonfly, 2910,3446) is softer and shorter, not gone; the beetle's brown patch at 3960,3608 is half as large.
5. **Foreign light on the dragonfly** lies over today's by the count, as before.
