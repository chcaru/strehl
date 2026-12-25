# qf-pitfit: the pit floors' cure in the engine, behind a switch that is off

2026-12-25. The form is Q3 of `qf-pitdiscs.md`, sections 11 and 12, reviewed in `reviews/qf-pitdiscs.md`, "Round 3". Its exact arithmetic is
`qf-pitdiscs/q3-spec.md` (called the page here). This lane builds it and changes no number of it. Labels as in `AGENTS.md`.

## 1. The plan, written before any code (in full at commit 68bc044fc; shortened here)

**The switch.** `STREHL_PYRAMID_PITS`, recipe word `pits`: `off` (as unset) and `two-reads`. (Changed while building: sums of 64 bits and the placebo are no values of it, but a hidden check of `strehl window`, `--pits-check sums-64` or `placebo`.)

**Which fold first: the processor's.** It already reads a window twice for `--winner` and works out there the very weight that the form needs; the card's fold is the one that is held against it; and two parts of the
form still move, which a shader makes slow. Against it: a whole stack is folded on the card only on this PC, so this prototype gives no whole picture.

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

**32 bits.** The replay summed in 64. A weight times its factor runs over more powers of ten than an f32 holds. So each place keeps one power of two, the greatest plane's so far, and its sums
are over it; a greater plane shifts them by a whole power of two, which is exact. The check `sums-64` tells what the 32 bits cost.

**The haze switches it stands on.** It needs `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast` with its own two contrasts and its finest size as they stand. Anything else is refused in words:
no haze rule, `relative`, `..._CONTRAST` and `..._FINEST=1` were never tried with the form. It also refuses what takes a part away that it needs: no clamp, no averaging gate, no site lift, a stack that is not of twelve planes.

## 2. The line for the engine against the replay, fixed before any window was folded with the form

The replay's arrays are the pit lane's (`G:\strehl-work\qf-pitdiscs\ref`). Its `today` stands 0.060, 0.159 and 0.095 DN from the engine's at 99 % of the values (beetle, scarab, dragonfly), and
its own Q1 made in two ways differs by 0.23 and 0.50 DN at 99 % of the values that the form moves, by 38 DN at the farthest. Q3 cannot be held closer. So, 300 px and more inside the cut edges (684 on the dragonfly):

- **A.** All values: 99 % within three times the replay's own distance at `today`: 0.18, 0.48, 0.29 DN.
- **B.** Values that the form moves by over 0.5 DN: half within 0.02 DN, 99 % within 1.0 DN.
- **C.** At most 1 value in 10,000 over 5 DN off.
- **D.** The mask: 99 % within 0.05, its mean within 0.002.

If one fails, the same form is built on the bench's own replay, which is the engine's to 0.001 DN, before anything is said of the engine. No number of the form is moved to pass.
Inputs that must fail: today's picture, the placebo, and Q1, the form's nearest relative, where its array is still there.

## 3. What was built

| Where | What |
| --- | --- |
| `crates/strehl-core/src/pyramid-pit-floors.rs` | the second read, `PitRead`: `refusal`, `new` (what the first read leaves), `add` (a plane), `finish` (the page's sections 4 to 6). Every number is in `Numbers::REVIEWED`; the two parts that may still move are the two small functions beside it, `todays_share` and `fine_differences` |
| `pyramid-pit-floors-tests.rs` | nine tests on a made stack of 24 planes |
| `crates/strehl-cli/src/merge_cmd/window.rs` | `Kept::read_again`, `pits_preflight` (this window cannot), `pits_only_here` (only a window can). A fold tells in `fold.json` where the form acts, what it held, and writes its mask, `pits-processor.f32` |
| `switches.toml`, `shelf/`, `scripts/check-defaults.py` | the register's entry: off, not cleared, not timed, five things owed |

**Refused in words, each tried with the final program (exit 1):** the card and both folds; no haze rule, or `--without haze`; `--winner`; a value that is not known; the hidden check without the switch;
`strehl stack`, before it looks at its folder. The merge's own preflight refuses too, so any other program that folds a stack is stopped there. Session fusion's line stands behind the feature `multi-stack`, which no normal build has: it compiles there and was not run.

## 4. The checks

MEASURED on the processor with the locked release build, unless marked. Programs: `folds.py`, `bytes.py`, `sums.py`, `against.py`. All windows are copies of the three kept ones, filled by another build (`--filled-by`).

**Unset is main, byte for byte.** Three windows, four settings (no switch at all, `relative`, `relative-contrast`, `relative-contrast` with the new switch written `off`), card and processor: 24 of 24 lights equal to the program of main (`aef2186f003fdcbc`; mine `25cfcc7c51b01804`). The form's light differs from today's, so the check can fail.

**The engine's tests.** `cargo test --locked -p strehl-core`: 1221 passed, none failed. `-p strehl-cli --lib`: 824 passed, 13 failed, the 13 known on main (2 `gatefloor`, 5 `joint_pupil_bridge`, 6 `noise_pupil_bridge`). The shelf's 64 tests pass; driver and engine agree on all 161 switches. Clippy names nothing in the lines of this lane; the crate has older findings.
On the made stack: a pit's floor holds 0.60 of its grain at a likeness of 0.89 today, 0.86 and 0.95 with the form, 1.85 and 0.23 with the placebo; a hair 1460.7 DN and 1460.5; black ground -2.450 and -2.450.

**The engine against the replay: PASS on all three.** The line is section 2.

| | Beetle | Scarab | Dragonfly |
| --- | --- | --- | --- |
| today, 99 % within, DN | 0.030 | 0.075 | 0.095 |
| A, the form, 99 % within, DN (line 0.18, 0.48, 0.29) | 0.033 | 0.095 | 0.124 |
| B, where it moves the light: half, 99 % within, DN (0.02, 1.0) | 0.0001, 0.075 | 0.0099, 0.121 | 0.0007, 0.202 |
| C, over 5 DN off, in 10,000 (1); farthest | 0.00; 11.4 DN | 0.03; 13.5 | 0.01; 5.3 |
| D, mask, 99 % within (0.05); mean off | 0.0002; 0.00000 | 0.0010; 0.00001 | 0.0006; 0.00001 |
| the same A for today's picture and for Q1, which must fail | 169, 2.9 | 994, 166 | 515, 25 |

**32 bits against 64.** 99.9 % of the values lie within 0.004 DN on every window; the farthest 0.08, 0.25 and 0.53 DN on lights of 100,000 DN and more. 32 bits are enough.

**The reviewer's lines on the engine's own folds** (`judge.sh`, `lines.sh`; its scripts and the pit lane's, unchanged but for their folder's name, and `twelve.py` shows the placebo in place of Q1; the picks of sharp planes are theirs, made from the planes alone). In brackets the replay's figure.

| Line | Engine | |
| --- | --- | --- |
| 1 foreign light, scarab, at most 0.542 / 0.631 % | 0.398 / 0.484 (0.398 / 0.485) | PASS |
| 1 on the dragonfly, at most 0.960 / 1.044 | 1.050 / 1.155 (1.049 / 1.154) | **FAIL**, as the replay |
| 2 the beetle's two pits, strength / likeness | 0.99/0.97, 0.96/0.98 (the same) | PASS |
| 3 least of nine made hairs over today, 0.9 | 0.94 (0.94) | PASS |
| 4 comb, scarab, today 3.32 % | 1.16 (1.16) | PASS |
| 5 ground, worst ring, 0.1 DN: beetle, scarab | 0.012, 0.001 (the same) | PASS |
| 6 noise in the darkest tenth, 1.10 and 1.50: beetle, scarab | 0.892, 1.02; 0.908, 1.08 (the same) | PASS, see below |
| clumps, at most today's plus 0.1: beetle, scarab, dragonfly | 1.959 for 1.989 today, 0.043 for 0.104, 0.312 for 0.264 (replay 1.959, 0.043, 0.311) | PASS |

Line 6 is half the engine's: the place comes from the engine's mask, the noise itself from the reviewer's replay of drawn noise, since no fold of the engine takes noise with the weights held.

**The reviewer's condition 2 is not met, as expected:** new weave on 140 of the scarab's 672 glints (replay 141; its bound is 1 %), 63 of 257 on the beetle, 12 of 135 on the dragonfly. That is the 2 px part that the pit lane is trying. Of its made hairs beside glints
two that today holds fall to 0.66 and 0.67 of today, three others gain (0.49 to 0.94, 0.47 to 0.92, 0.31 to 0.93).

## 5. Step S3's sentence, part by part

**The placebo** is the review's: every plane is let in by the evidence and the light of the plane 24 further on. It is fair because all else stays: the same weights, numbers, mask and rules, and it acts on as much (0.40 of the beetle for 0.41). It lacks only the link between a plane and its own light.
It fails lines 1 (17.3 %), 3 (0.35), 5 (0.68 DN) and pit 1 (2.55 at a likeness of 0.05).

| Part | Result |
| --- | --- |
| at the twelve places the pits keep more grain than today | **Nine of twelve do, three stay as they are.** Mended by figures is one: flat 4190,5240 goes from 0.38/0.33 to 0.91/0.91, but 3950,3940 only from 0.49/0.74 to 0.55/0.84. 4290,4640 (0.96, 0.95), the ghost 4866,4974 and 4500,4720 (0.19) stay. The beetle's two pits: PASS |
| the placebo does not | PASS: likeness falls at eleven of the twelve; where its strength rises (4371,4937: 0.93) the likeness is -0.45 |
| no hair or spark of the refused floor's list is lost | **PASS on the four that a window holds** (`floorlist.py`): wing patch 94 1.00, wing spark 47 1.00, mark 127 0.99, mark 91 1.04 of today's light. The other eight lie on two subjects of which no window is kept: NOT CHECKED. Besides: of 269 thin things that today holds on the scarab two lose over a tenth, none half; of 17 on the beetle none |
| pits made with the two beetles' own numbers keep what they have today | PASS (`madepits.py`): five floors beside made glints rise from 0.12 to 0.69 in strength to 0.68 to 0.97; five under made haze and all ten without a pit stay to 0.01 |
| the black ground is not lifted | PASS, line 5 |
| the empty rule gives the same bytes | PASS, section 4 |
| an eye that is not told no longer finds the floors flat | **FAIL on the scarab, PASS on the beetle.** 30 single crops in an order by lot, sharp plane, today and the form of ten places; answers written before the key. Flat: no sharp plane, 9 of 10 today, 5 of 10 with the form. Both beetle pits, 4190,5240 and 4276,4444 are mended; 3950,3940, 4484,5320, 4371,4937, 4290,4640 and 4500,4720 still have a flat part. I knew the places from the reviews, so the test is blind to the arm only, and it is at crops, not at a whole picture |

So the engine does what the replay did, no more: the form is a cure for the beetle's pits and a part cure for the scarab's.

## 6. What it costs

- **Kept between the reads and through the second (MEASURED, `held_bytes`):** 0.52 GB for the beetle's window of 800 px, 0.28 for the scarab's, 0.83 for the dragonfly's: 330 bytes a site, no more with more planes. DERIVED for a whole picture: **4.6 GB**.
- **Peak of the whole program (MEASURED, processor alone):** beetle 3.87 GB for 2.97 today, dragonfly 6.18 for 4.56. The window keeps the first read's sums alive, which is why both add up. DERIVED for a whole picture: 8 to 9 GB more than today
  if that stays so; no more than the first read's own peak if its 8.5 GB of sums go first, as the plan says. A whole render must do the latter.
- **Reads:** two for one: every shot is read, decoded and placed once more.
- **Time, AN ESTIMATE and no timing:** the second read's arithmetic took 10 to 24 s for 131 planes of the beetle's window on a PC that did other work (load 60 to 90 %). By sites and planes that is 2 to 5 minutes for 166 whole planes on the processor, and the second reading of the shots on top.
  On the card I expect about as much again as today's fold takes (ARGUED).

## 7. What the card needs

Not built. In the order in which I would build it (DERIVED from `strehl-gpu`):

1. **After the first read,** today's levels, the means, the hull and the greatest held evidence stay on the device in one buffer of 58 numbers a site, then the first read's two accumulators go. The levels are what `resolve` in `fold.wgsl` writes before `expand_add_v` adds them up.
2. **One new kernel a level for the factor:** the plane's held evidence is `rel_add`'s own, its kept share `rel_resolve`'s; new are the misfit against today's green at five sizes and the bringing up of the keys.
3. **Sums at four sizes** with a power of two a place. WGSL has no 64 bits here; section 4 shows that 32 do, if shifts stay exact (`ldexp` by whole steps).
4. **The finish on the host.** The rules that bound the form run once a picture and need no speed at first: read the four sums back, use `PitRead::finish` as it stands. That keeps the two parts that may move in one file.
5. **A second pass over the shots** in `strehl stack`: decode, place, exposure groups and glint patches as in the first, then the region repair and the restoration told which light they stand on. This is the large part, and the reason why a whole picture waits.
6. Card against processor to the bit on made stacks and the three windows, as for the haze rule.

## 8. What is owed, and a weakness

- **Step 2, the whole picture, and the answers to the independent review: [qf-pitfit-whole.md](qf-pitfit-whole.md).** **Step 3, round 4 of the form in the engine: [qf-pitfit-round-4.md](qf-pitfit-round-4.md).** Until the root has rendered one: a whole picture, so also S3 "at full size", the owner's look and any timing. A window that nothing was tuned on, of the scarab; windows of the two subjects of the refused floor's list.
- The two parts still tried in replay (2 px near glints; a floor that fades). They change `fine_differences` and `todays_share` and nothing else, unless they need a map of glints, which the second read does not have today.
- **The noise numbers of the mask, 1.8 + 0.4 v, are fitted by hand to one camera at one gain.** `AGENTS.md` asks for one injected model. For one photograph's recipe that is a marked choice; a form for all must take the engine's own. Step 2 has it as a hidden check.
- Not built as written: nothing. The page's case of a light under black (a at or under 0) is written as 0, as the page allows; no window tells the two apart.
- The crops for the owner: `qf-pitfit/crops/`, two of the beetle, four of the scarab: the sharp plane, today, the form, native above and doubled below. 4137,4517 and 4500,4720 are there because the form does not mend them.
