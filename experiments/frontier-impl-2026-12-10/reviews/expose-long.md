# Review: lane expose-long (3.2 s at step 20 against 1 s at step 9)

Reviewer's worktree `C:\strehl-scratch\impl\wt\review-expose`, branch `impl/review-expose`, from the lane's head
89b2e77dd (base e460c0ab6). The lane changed no product code, so there is no switch, diff or byte check to review:
this is a review of its measurements and conclusions. Scripts, logs and crops are in
[expose-long/](expose-long/) (`scripts/`, `results/`, `pictures/`). Scratch was
`C:\strehl-scratch\impl\review-expose\` (at most 5.5 GB), deleted at the end.

## Verdict

**The answer stands, with limits.** On this pair, today's build, 3.2 s at step 20 is no softer than 1 s at step 9
and carries about 0.70 of its noise power at equal capture time. Three of the lane's statements are corrected below:
the detail gain is 0.99 to 1.01, not 1.02 to 1.05; the glint loss does not show in the picture the desktop renders;
and with the rungs the long arm needs, the noise gain at truly equal time is about 0.82 to 0.88, not 0.70.

**The sentence for the owner.** "On the scarab, changing from 1 s at step 9 to 3.2 s at step 20 keeps the same
detail and takes away about 30 % of the grain's power (about 16 % of its visible amplitude) for the same capture
time. It costs about 30 green photosites a frame that clip in the glints. The desktop's picture shows those cores
white either way; the true colour is gone only if you pull the highlights down later. Rungs on every second plane
would keep the colour for about 16 % more capture time, and then the saving shrinks to 12 to 18 % of the grain's
power (6 to 9 % of its amplitude). From a 2 s base it is hardly worth it."

## Findings, in order of weight

1. **Detail is level, not better** (lane: 1.02 to 1.05; reviewer: 0.99 to 1.01). With the restoration off on both
   arms B7 reads 1.002 / 0.995 / 0.991 of the 1 s pair (bands B1 / B2 / B3); as installed 1.011 / 1.003 / 1.009.
   The installed figure is higher only because the restoration lifts B7's texture 1 to 3 % more than the 1 s stacks'
   in every channel (same capture, on over off). The lane's own `-nr` row (1.003 / 1.005) says the same. "No longer
   softer" stands; "more detail" is not shown. MEASURED.
2. **The old third is explained, now shown and not only told.** The same captures rendered on today's binary with
   `STREHL_PIXEL_SHIFT_OFFSETS=witness` (the gate before 2026-12-12), restoration off: B6 folds 7 groups as one
   shot and B5 10 (lane pair's counts exactly), and their noise power rises 1.7 to 2.3 times; B7 hardly moves
   (1.01 to 1.03). B7 over B6 under the old gate reads **0.32 / 0.37** (bands B2 / B3), the 0.32 to 0.36 of
   `pair.md`. Two of these masters are byte-identical to the restoration-off masters `pair.md` cites from an older
   build (B6 `c1c660e7`, B5 `22ce54cb`). MEASURED / VERIFIED.
3. **The glint loss is in the data, not in the desktop's picture.** In the glint window, the linear masters show the
   lane's loss: B7's brightest green is capped at 0.40 in 1 s units against 0.91, and its 20 brightest green sites
   are grey (green over red 1.00 against 2.09). But the product's own display rendering (`--srgb`, what the desktop
   shows) puts the cores at the top code in both arms alike: 2 249 against 2 255 pixels white in all three channels,
   3 669 against 3 700 with any channel at the top. The lane's glint crop is shown eight times darker than normal
   display, which is where the difference appears. MEASURED.
4. **Rungs recover the colour, shown on a 2 s stack, not on a 3.2 s one.** No 3.2 s stack with rungs exists for this
   pair. The same session's 2 s, step 20 stack with a 0.2 s rung on every second plane (`stack-1796949550043-8919`,
   "D") rendered with and without its rungs: without, the cores are grey (green over red 0.99); with, green again
   (2.83), as at 1 s. The display rendering is again white in both (1 737 against 1 787 pixels). The fusion used 19
   of its planes at zero shift (`STREHL_HIGHLIGHT_SHIFT=fallback`) and 7 shifts failed the structure test. MEASURED.
5. **Equal time with rungs.** From the journals: a 1 s group takes 7.02 s, a 3.2 s group 15.69 s, a 0.2 s rung group
   4.44 s plus about 0.2 s more between groups (the 2 s product stacks). B5 and B6 took 230.2 and 230.6 s, B7 239.1 s
   (1.04 times). Eight rungs on B7 would add about 37 s (+16 %; the lane said 15 %). At truly equal time the noise
   ratio becomes about 0.82 to 0.85 (the 1 s arm given the same 277 s) or 0.84 to 0.88 (the long arm cut to 231 s,
   about 12 planes, a step near 25). If the owner's ladder stays on for both arms, as his settings have it, the 1 s
   arm pays 16 rungs and the long arm only 8: the ratio then falls to about 0.63. DERIVED from MEASURED times.
6. **The owner's install renders these stacks exactly as the seeded scratch.** B6 and B7 rendered with a copy of the
   owner's store and choices (7 fits, B7 pinned to 0.464 from night 3) give the `-d` bytes. The 56490 fits in his
   store are not screened and `nearest_screened` ignores them. Limit: B5, B6 and B1 are not pinned; a screened fit
   recorded later between 56270 and 56360 would move them and not B7. VERIFIED (hashes; code read).
7. **The render's report describes a red and blue restoration that the masters do not show.** The `-d` reports
   design red to 0.28 at 0.3 cycles/px on the 3.2 s stacks against 0.40 on the 1 s stacks (blue 0.39 against 0.41);
   the lane's "same lift within 1 %" did not mention this. Measured on texture, the delivered red and blue lifts
   differ by 1 to 3 %, in the long arm's favour. Either the report line is not what is applied (colour carry is
   one candidate) or it applies somewhere this instrument does not look. Not a picture problem on this pair; a
   reporting question for the restoration's owner. MEASURED (both readings) / UNVERIFIED (why).
8. **Movement.** On this pair the long arm shows no one-axis smear against the 1 s pair: detail along y over along x
   0.994 / 0.997 (B2 / B3), where a [1 2 1] blur along y reads 0.863 / 0.663 and the 1 s pair against itself
   1.004 / 1.011. The furnace had been off 20 to 28 minutes for session 2 (the record's heater log). The long
   groups' members wander a little more between shots (0.24 to 0.30 / 0.17 to 0.19 photosite rms against 0.22 to
   0.24 / 0.13 to 0.16 at 1 s), which the gate absorbs (3 and 7 rebuilt of 15). "No more than the short one" holds
   on a quiet stand here; under the furnace it rests on `capture.md`'s probes (0.89 at 1 s, 0.91 at 3.2 s) and on
   the beetle, not on this pair. On a quiet stand those probes keep 0.987 at 1 s and 0.982 at 3.2 s: the long frame
   loses 0.5 % more, not nothing. MEASURED (this pair) / ARGUED (furnace).
9. **Hygiene.** The lane deleted its masters before review, against its brief ("keep every frame you measure until
   the review has re-measured it", rule 55). Every master was rebuilt here byte for byte, so nothing was lost; the
   rule was still broken. Its `measure.json` step exited 1 and the record rests on the log printed before the
   failure. Its "dark texture" crop is not dark (a lit, defocused green area at gain 4) and its glint crop is at an
   eighth of normal display: both are fine as technical records and misleading as owner pictures without that
   label.

## 1. Rebuilt masters

Binary: the packaged candidate 7 CLI, copied to scratch. `strehl-cli.exe` SHA-256
`a25a492891da8aee08861d8a84d606359cd70828ad2a6f986f0621771f04d2ed`, `--version` "strehl 0.1.0-alpha.6
(desktop-fcd97557e3ccd700)", exit 0. No build. `git diff --stat ad23627cc e460c0ab6 -- crates` touches only
`crates/strehl-ui/README.md`, so the lane's binary and this one run the same code.

Renders: `scripts/render.py` (the lane's, with the scratch path, the queue ticket and two seeds added), the desktop's
four-shot environment, a fresh private cache per render, GPU lock and queue, 35 GB free memory checked first,
below-normal priority. `sh scripts/queue.sh B6-d B7-d B5-d B6-nr B7-nr B5-nr B6-wnr B7-wnr B5-wnr B7-o B6-o` and
`sh scripts/queue2.sh`, 14 renders, every exit 0, every capture listing unchanged (`results/renders.txt`,
`queue1.log`, `queue2.log`). Wall 17 to 47 s with other lanes interleaved; not timings.

| Render | What | Master SHA-256 (first 8) | Against the lane's |
| --- | --- | --- | --- |
| B6-d, B7-d, B5-d | seeded with the lane's store | `08dde7c0`, `58876af3`, `0be77f7a` | equal |
| B6-nr, B7-nr, B5-nr | restoration off | `045c6841`, `d707fdb5`, `7bda0bb1` | equal |
| B6-d2 | B6-d again (repeat; display result kept) | `08dde7c0` | equal |
| B7-o, B6-o | seeded with a copy of the owner's store and choices (copied about 12:45 today) | `58876af3`, `08dde7c0` | equal to `-d` |
| B6-wnr, B5-wnr, B7-wnr | old gate (`witness`), restoration off | `c1c660e7`, `22ce54cb`, `6ce78e72` | B6 and B5 equal `pair.md`'s older `-nr` masters |
| D-f, D-fo | stack D (2 s, step 20, 0.2 s rungs), fresh cache, fusion on / off | `e9f0e0f9`, `adcf26d7` | new |

VERIFIED. The lane's hashes are reproducible from its scripts and its seed, as its record says.

Restoration, from each render's own report (`results/lines.txt`): every `-d` and `-o` render of B5, B6 and B7 reads
"cutoffs R/G/B 0.414/0.464/0.534: STORED fit of stack-1796903300319-8919 (focus 56270, this stack 56360 ...)" with
blend transfer 1. D measured its own (0.407 / 0.456 / 0.525). VERIFIED.

## 2. Noise, measured another way

**The estimator.** Not the lane's repeat-difference or capture-level residual. On noise-dominated tiles, each
render's own power in a band, per channel, at matched tone (divided by its exposure scale against B6: 3.170 /
3.174 / 3.190 for B7), over the mean of the two 1 s renders of the same kind. No registration enters. A tile is
noise-dominated when the 1 s pair's shared (cross) power is under 5 % of its noise in B2 and in B3: 467 of 658
subject tiles, 234 of them the darker half (`scripts/measure.py select`, chosen on B5-nr and B6-nr before any ratio).
Matched transfer: the restoration-off renders; and on these tiles the restoration changes nothing (`-d` over `-nr`
1.000 in every band and channel), so the installed renders are at matched transfer too.

**Controls, run first** (`python measure.py report ...`, exit 0, `results/measure.log`):

| Control | Must read | Reads (B1 / B2 / B3) | Verdict |
| --- | --- | --- | --- |
| Flat-ROI null, B6-nr over B5-nr | 1 | 0.991 / 0.982 / 0.972 | within 3 %. MEASURED |
| Own power over half the repeat difference, flat tiles | 1 | 0.928 / 0.990 / 0.984 | noise-dominated in B2, B3; B1 holds 7 % signal |
| The same on textured tiles (failing input) | far over 1 | 146 / 108 / 22 | fails as it must. MEASURED |
| White noise plant on B6-nr | 1.120 / 1.469 / 1.908 | 1.121 / 1.468 / 1.904 | pass |
| [1 2 1] blur plant (the estimator reads a softer transfer as less noise) | `|H|^2` 0.77 / 0.33 / 0.05 | 0.81 / 0.38 / 0.06 | fooled as expected, so transfer must match |
| A second estimator, MAD of a 4-neighbour residual | 1 on the null | **0.80 to 0.84** | **fails its null: discarded** (float16 steps and pixel-scale structure dominate it) |
| float16 copies against the float32 master (`scripts/f16check.py`, exit 0) | 1 | raw up to 1.025 (green, B3); corrected 0.9998 to 1.0006 | the rounding's power is taken off in every reading |

**The pair** (flat tiles; dark tiles within 0.005):

| Reading | B1 | B2 | B3 |
| --- | --- | --- | --- |
| B7 over (B5, B6), restoration off | 0.752 | **0.706** | **0.677** |
| B7 over (B5, B6), as installed | 0.753 | 0.706 | 0.677 |
| per channel, installed, R / G / B | 0.69 / 0.77 / 0.77 | 0.70 / 0.71 / 0.71 | 0.68 / 0.68 / 0.67 |
| Light per capture second, DERIVED from the journals | 0.699 at equal time; 0.667 in the times actually spent | | |
| Old gate: B7 over B6, both `witness` | 0.437 | **0.323** | **0.369** |
| Old gate on the 1 s side alone: B6-wnr over B6-nr | 1.78 | 2.25 | 1.93 |

So the lane's 0.69 to 0.79 (capture level) and 0.72 to 0.75 (arm level) are confirmed, at the lower end: 0.68 to
0.71 in B2 and B3 with a null of 0.97 to 0.98, which allows 0.68 to 0.73. B1 reads 0.75, where 7 % of the power is
still signal. The ratio is the light's share and nothing more. MEASURED.

## 3. Detail

Capture level, against the 1 s pair of the same kind, on the 35 tiles whose shared power is over 10 times their
noise in B2; each tile registered by sub-pixel phase correlation before the cross power.

| B7 against (B5, B6) | B1 | B2 | B3 |
| --- | --- | --- | --- |
| restoration off | 1.002 [1.000, 1.004] | 0.995 [0.992, 0.998] | 0.991 [0.985, 1.007] |
| as installed | 1.011 [1.006, 1.015] | 1.003 [0.996, 1.009] | 1.009 [0.991, 1.015] |
| restoration's lift on B7 over its lift on the 1 s stacks, R / G / B (`scripts/lift.py`) | 1.03 / 1.01 / 1.02 | 1.01 / 1.01 / 1.02 | 1.03 / 1.03 / 1.03 |

At matched transfer (off) the arms are level within 1 %. At matched noise: the restoration adds no noise on flat
tiles and the arms' detail is level, so the long arm's detail over noise is about 1 / 0.70 = 1.4 times in B2 and B3
(DERIVED). The lane's 1.02 to 1.05 used 32 to 66 tiles of lane pair's classes and included the B2 / B1 replicate,
which this review did not render; the difference from 1.00 to 1.01 is within both nulls. MEASURED (here) / not
reproduced (the lane's +2 to +5 %).

## 4. Capture time (`scripts/journal_time.py`, exit 0, `results/journal-time.log`)

| Stack | First focus to last group | Groups | Group time |
| --- | --- | --- | --- |
| B5, B6 (1 s, step 9) | 230.2 s, 230.6 s | 32 | 7.02 s |
| B7, B2 (3.2 s, step 20) | 239.1 s, 239.3 s | 15 | 15.69 s |
| B1 (1 s, slowed) | 328.6 s | 32 | 6.96 to 14.07 s |
| D, product (2 s, step 20, 0.2 s rung every second plane) | 716.4 s | 52 + 26 | 11.10 s; rung 4.44 s |

Rung cost on B7's plan: 8 rung groups, about 37 s (+16 %). What is left of the gain at equal time is in finding 5.
The lane's 0.89 from a 2 s base agrees with the duty cycles (8 / 11.10 against 12.8 / 15.69: 0.88). DERIVED.

## 5. Glints

`scripts/glint_stats.py` and `scripts/crops.py` (exit 0, `results/glint-stats.log`). The window is the lane's
(`3-glints`), centre (1217, 6335) on B6's grid.

| Render | Linear green peak (1 s units) | Green over red, 20 brightest green sites | Display: all three channels at the top code | Any channel at the top |
| --- | --- | --- | --- | --- |
| B6-d (1 s) | 0.91 | 2.09 | 2 249 | 3 669 |
| B7-d (3.2 s) | 0.40 | 1.00 | 2 255 | 3 700 |
| D-fo (2 s, rungs not fused) | 0.57 | 0.99 | 1 737 | 2 893 |
| D-f (2 s, rungs fused) | 0.62 | 2.83 | 1 787 | 2 941 |

The lane's clip count (about 30 green sites a frame at 3.2 s) agrees with the rig record's own reading of the same
captures (`rig.md`, "under one site in a million clips"); not re-counted here. A capture that would show the rungs
at 3.2 s: section 7.

## 6. Movement

Section "Findings", item 8 (`scripts/balance.py`, exit 0, `results/balance.log`). The pair says nothing about a
running furnace: session 1 began 13 to 15 minutes after the furnace was last seen running, session 2 at least 20.

## 7. What one subject and one night do not cover, and the capture that would settle it

Not covered: a matte subject where the 1 s stack has 8 or more usable tiles and measures its own cutoff while the
3.2 s stack does not (the asymmetric case the lane names); a store whose nearest screened fit moves one arm and not
the other (finding 6); red or brown subjects, where red detail counts more; any base other than 1 s held by hand;
the furnace; a 3.2 s stack with its rungs (the glint colour at 3.2 s, and the rung's real time).

**Tonight on the beetle** (matte; furnace off at least 15 minutes, heater held, lamp settled, f/8, ISO 100,
four-shot, one slab, back to back): (1) 1 s, step 9, no ladder; (2) 3.2 s, step 20, 0.2 s rung on every second
plane; (3) 1 s, step 9 again; (4) 3.2 s, step 20 with the same rungs again. Render each with the owner's store copy
and fresh; read each restoration line (own fit or stored), the journals' times, the glint colour with rungs fused and
not, and noise and detail as in this review. The scarab's glint question is settled only by the same pair on the
scarab with rungs.

## 8. The crops

Lane's crops: the same region (origins within 1 to 2 px of the affine placement), one display transform, native
384 px, exposure divided per channel by the median scale over lit tiles: fair. Not the product's display, and the
labels mislead (finding 9). For the owner, this review adds the product's own display rendering, native, both arms
side by side, 1 s on the left:

- `expose-long/pictures/glints-display.png`: the glinting band. Both cores white; hard to tell apart.
- `expose-long/pictures/texture-display.png`: the head's scale dots. Alike.
- `expose-long/pictures/dark-display.png`: the defocused right half. Grain is hardly visible in either at normal
  display on this subject.
- `expose-long/pictures/glints-linear.png` (the lane's transform at gain 0.125): B6, B7, D without rungs, D with
  rungs. The grey cores of B7 and D without rungs, and the colour back with rungs. D's depth span differs, so only
  its two panels compare with each other.
- `expose-long/pictures/glints-display-ladder.png`: D without and with rungs in the product's display. Alike.

Fit to show the owner: the three display crops and `glints-linear.png` with its label. The lane's `3-glints.png`
alone is not.

## Labels

| Claim | Lane's label | Reviewer's label |
| --- | --- | --- |
| Masters reproducible from scripts and recorded hashes | VERIFIED | VERIFIED (6 of the lane's 15 hashes rebuilt equal; 3 repeats; 2 of `pair.md`'s) |
| All five stacks restored on the same stored fit; the owner's install does the same | MEASURED / ARGUED | VERIFIED (render reports; owner's store copy gives equal bytes) |
| Detail 1.02 to 1.05 of the 1 s arm | MEASURED | not reproduced: 0.99 to 1.01 (MEASURED); "not softer" stands |
| Noise power 0.69 to 0.79 | MEASURED | MEASURED: 0.68 to 0.71 (B2, B3), the light's share |
| The old 0.32 to 0.36 came from one-shot folding at 1 s | ARGUED | MEASURED (old gate re-rendered: 0.32 / 0.37) |
| About 30 green sites a frame clip at 3.2 s | MEASURED | not re-measured; agrees with `rig.md` |
| Glint cores capped and pale | ARGUED from crops | MEASURED in the data; not visible in the desktop's display |
| A rung every second plane costs about 15 % | DERIVED | DERIVED from MEASURED rung groups: 16 % |
| Gain at equal time with rungs | not given | DERIVED: 0.82 to 0.88 |
| Rungs recover the glints | ARGUED | MEASURED at 2 s (colour back); not shown at 3.2 s |
| From a 2 s base about 0.89 | DERIVED | DERIVED: 0.88 |
| Movement: no more loss at 3.2 s | ARGUED | MEASURED on this quiet pair (no one-axis loss); ARGUED under the furnace |
| Far tiles keep 0.98 | MEASURED | not re-measured |

## Scratch, processes, queue

Scratch `C:\strehl-scratch\impl\review-expose\` (masters as float16 copies, tile extracts, display results, at most
5.5 GB) was deleted at the end with one `Remove-Item -LiteralPath`; float16 masters were deleted once their tiles
were extracted, so the extracts, not the masters, were what was measured. Every render went through the GPU lock and
queue; none ran during `quiet.flag`. No process of this review is left. No timings, no rig, no desktop.

## Follow-up (the root's two questions): the planner change f0b5a15cf and tonight's list

Read, not merged or built: `git diff 89b2e77dd f0b5a15cf -- crates`, record section 10, `results/test-mutant.log`.

**Off.** `refresh_exposure_rule` returns at its first line when `plan.exposure` is off, so the rule never runs and
plans and journals cannot change. With the switch on and no body-first ceiling in the survey, no candidate is past
the full exposure and the choice is as before (the lane's test). VERIFIED by reading.

**When it lengthens.** Only at the survey's ISO, past 1.02 times the full exposure, up to the survey's body-first
ceiling and the stillness cap, with the step from the measured width, and only if the capture at that step stays
within 1.02 times today's (today paying its rungs on every second plane). **Its tests can fail**: the lane's
mutant (past-full candidates removed) fails at the first assertion, exit 101. The cases are synthetic surveys; no
real survey with a ceiling and a measured width exists.

**The rung policy is the weak point.** A past-full candidate pays a covering rung plus the survey's shorter rungs
on every plane, against today's every second plane. The reason given is DERIVED (a rung one step from focus keeps
0.90 of the finest band at the clipped sites), never measured, and it applies only to the clipped sites. On the
scarab those are about 30 green sites a frame, white in the desktop's display either way, and the every-plane
price (in the lane's own test, 3 of 3 longer bases refused for time) throws away a measured 0.70 in noise power
to protect them. **Failing case:** a subject whose clipping is sparse glints (the scarab): the rule keeps 1 s.
The policy this review would defend: rungs every second plane by default (colour recovery shown on stack D at
that rate, cost measured at 16 %); none when the survey shows clipping only in isolated cores; every plane only
where the clipped share of the body is large enough to see at native scale, and only once a measurement shows
every second plane losing detail there. What would choose: the same base and step shot with rungs on every plane
and on every second plane, both rendered fused and not, read at native scale on the clipped body regions.

**Tonight's list (section 9a).** It covers the matte subject, the equal-time pair with rung time counted (A
against C), repeats for the null and stillness per capture. It does not test the rung policy: no pair differs only
in rung frequency, and D2 (no rungs) adds nothing a fusion-off render of D1's own frames cannot give. **Change:**
replace D2 with D3, 5 s, step 20, the same 8 planes, 1.6 s rung on every second plane (about 3.7 minutes, total
about 45). Render every capture with a copy of the owner's store and with a fresh cache, and record each
restoration line (own or stored fit), so the matte-subject asymmetry is read, not assumed. Keep the drop order,
with D3 after C2.

## Night 5: review of the lane's section 11 (lane head 822b20052)

Read in place: the lane's 20 kept masters and logs (`C:\strehl-scratch\impl\expose-long\n5\out\`), its assembled
arms, the night's capture journals (`caps\night5\`, read only) and `rig-night5.md` (impl/rig-day2). Binary: the
installed candidate 10 CLI, a scratch copy, SHA-256 `8cb96750786e...`, equal to the package; "strehl 0.1.0-alpha.6
(desktop-4d02a6766be6b4b2)". Store: a copy of the owner's store and choices (SHA-256 `e5fb8436...` and `c67b6a05...`,
unchanged since night 3). Three GPU renders under the lock and the 35 GB floor, every exit 0, arm listings unchanged
(`scripts/queue-n5.sh`, `results/night5/renders.txt`): A2 and B2 as installed, display result kept, and B2 restored
at A2's own fitted cutoff (`STREHL_OPTICAL_RESTORE_CUTOFF=0.421,0.472,0.543`, "n5-B2c"). Scripts
`scripts/n5_measure.py`, `n5_hat_within.py`, `n5_flatcheck.py`, `n5_crops.py`; logs `results/night5-*.log`; crops
`pictures/night5/`.

### Verdict

**The recommendation stands, with conditions, and its noise figure does not.** In the same capture time, 3.2 s at
step 20 gives the same detail as 1 s at step 9 and less noise with the restoration off. As installed, the extra
light goes into sharper fine detail, not lower noise. At the owner's Web size the two cannot be told apart. At full
size B is slightly crisper. The lane's "0.52 to 0.59 of the noise power" is one estimator's reading. Two other
estimators read 0.76 to 0.80 on the subject's low-signal tiles. **Failing case:** a subject with broad specular areas
(the green scarab's elytra) and no stored fit within 1 000 focus units. There a longer base makes the restoration's
tiles hot. The scarab's 3.2 s head already had 6 of 7 planned tiles hot. The stack then loses the restoration,
which rungs do not give back. That picture is worse, not better.

### 1. Masters and restoration, per arm (VERIFIED)

A2 and B2 rebuilt equal to the lane's (`6c1f8088`, `785a54e6`). From the logs of this night's renders on the
installed build (the lane's, and this review's for A2, B2, B2c):

| Arm | Exposure, step, planes | Restored? | Why, in the planner's terms |
| --- | --- | --- | --- |
| A1 to A3 | 1 s, 9, 32 | yes, own fit, green 0.472 to 0.476 | 79 to 107 tiles planned, 0 near clipping |
| B1 to B3 | 3.2 s, 20, 15 | yes, own fit, green 0.424 to 0.440 | 83 to 106 planned, 5 to 8 near clipping |
| C1, C2 | 3.2 s, 23, 13, rungs every second plane | yes, own fit, green 0.416 to 0.420 | 68 to 73 planned, 6 to 7 near clipping |
| D1, D3 | 5 s, 20, 8 (the middle 140 units) | **no**: "0 usable in-focus tiles (0 planned, ... 0 near clipping)" | no tile had half its depth cells confident |
| P (product D1) | 5 s, 20, 8 | **no**: "only 3908 of 235224 cells show a focus peak" | depth failed; the render ran again unrestored |

(b) **The rung comparison and claim 5 were made on unrestored pictures.** D1 against D3, fused and not, and P against
both, are all unrestored. For the rungs this does not change the conclusion. C1 against C1-off is the same
comparison on a restored stack (3.2 s) and reads the same: 891 pixels moved, detail 0.985 to 1.000. For claim 5 it
removes a candidate cause. P's restoration was not on to lift it, so the excess is not the restoration (finding 6
below).

(c) **The boundary is not where the root's question puts it.** On the beetle the 5 s stacks lost the restoration
before clipping came into it: 0 tiles were refused as near clipping. Their 8 planes covered only half the span, and
the planner found no tile whose depth cells were confident (P: 1.7 % of cells peaked). That is the plan's plane
count and span, not the exposure. Night 5 therefore does not show where exposure ends the restoration on the
beetle. 3.2 s works; 5 s is untested at full span. On the scarab the boundary is set by glints and by the store:
- At 1 s it already had only 7 usable tiles (short of 8).
- At 3.2 s it had 1 to 2, with 6 of 7 planned tiles hot.
- Both are restored only because the owner's store holds a screened fit 90 units away (`STREHL_RESTORE_STORED_WHEN_SHORT`).
- At a focus with no such fit, neither is restored.

In the planner's own terms, the restoration needs 8 usable tiles, or a screened stored fit within 1 000 focus
units:
- A tile must first be planned: at least half its depth cells confident, which needs enough planes across the
  subject's depth.
- A planned tile is then usable unless member 1 of its base nears clipping (hot). Rungs do not change that.

A longer base therefore costs the restoration where clipping is broad enough to make tiles hot (glinting, specular
subjects). Plans with too few planes lose it at any exposure. ARGUED from the code and the logs above; MEASURED
counts.

### 2. Why the 3.2 s stacks fit a lower cutoff

The fitted cutoff falls with the step, not with the light:
- green 0.472 to 0.476 at step 9 (1 s);
- 0.424 to 0.440 at step 20 (3.2 s);
- 0.416 to 0.420 at step 23 (3.2 s, the same exposure as B).

The fit measures the system from "the two frames at each tile's focus". At a coarser step those frames lie further
from a tile's true focus (up to 10 units at step 20, 4.5 at step 9), so the fitted system includes more defocus.
Hot tiles are too few to move it (5 to 8 of about 90). MEASURED (the values); ARGUED (the cause; C against B is the
only same-exposure, different-step comparison).

Whether the fit is right is not settled here: the derived diffraction cutoff (0.38 to 0.40) is below both. What
it does is clear. B as installed carries 1.03 to 1.05 of A's detail in B2 and 1.09 to 1.15 in B3. Restored at A2's
own cutoff, B2 carries 1.006 / 1.000, today's look (`results/night5-detail.log`). MEASURED.

### 3. Noise, three ways (subject tiles, restoration off unless said)

| Estimator | B2 (0.15-0.30) | B3 (0.30-0.41) | Its null | How it can be fooled |
| --- | --- | --- | --- | --- |
| Lane: half a repeat difference within an arm | not readable (drift) | 0.52 to 0.59 | B3 within 10 % | patterns a repeat shares (sensor- or plan-locked) cancel and are not counted |
| Three-cornered, partners from the same arm, 135 low-signal tiles | 0.80 [0.70, 0.87] | 0.76 to 0.79 [0.70, 0.90] | A and B captures 0.85 to 1.10 in B2, 0.91 to 1.11 in B3 | the same, partly |
| Three-cornered, A partners for B | 0.95 to 1.10 | 0.79 to 0.88 | as above | anything B does not share with A counts as B's noise: an upper bound |
| Own power on noise-dominated tiles | (12 tiles, all on the dim upper edge near the ground) | | | not used for the subject |
| As installed, same-arm three-cornered | 0.86 to 0.90 | 0.88 to 0.90 | | |

**B is cleaner with the restoration off. The gain is 20 to 45 % of the power depending on the estimator, not
reliably 45 %.** As installed, B is at most about 10 % cleaner, and by the cross-arm reading slightly noisier.
B1 is not readable by any of them, because of drift. The light alone predicts 0.67; the read noise on this dark
subject would push it lower. MEASURED (each estimator); ARGUED (which is nearer the truth).

### 4. What the owner sees (crops: `pictures/night5/`; one transform, native, A2 | B2 | B2 at A2's cutoff)

Places were chosen by rule before any crop was looked at (`results/night5/places.json`):
- `full-mid.png`: the textured tile at the median level. Alike; B a little crisper on the setae.
- `full-shadow.png`: the 3rd-percentile subject level. Defocused in both, no grain to see. B renders a few
  defocused blobs differently (its planes sample the depth differently).
- `full-glint.png`: B2's hottest glint, a seta. **A shows a pale envelope round the glinting seta that B does not.**
  B's seta is clean. Cause not separated: the fold of more planes near it, or the restoration.
- `full-depth.png`: the textured tile 10 units from B's nearest plane, the worst depth. No gap visible; the setae
  are as sharp in B.
- `web-*.png`: an SDR emulation of the Web preset (2546 px, Mitchell in linear light, the export's sharpening).
  **A, B and B at A's cutoff cannot be told apart in any of the four places.** At 3.7 times smaller, only band B1
  survives, where detail is level.

For the owner: `pictures/night5/owner-mid-A2-B2.png` and `pictures/night5/owner-glint-A2-B2.png` (A2 left, B2 right,
as installed, the desktop's own rendering, 384 px, unresized).

### 5. Capture time, drift and depth

- **Time** (journals, first focus to last group): A1 to A3 230.6 to 232.5 s, B1 to B3 239.7 to 239.8 s. B is 3 to 4 %
  longer. On the product path the error-correction checks add about 0.3 s a group, more for 32 planes than for 15.
  DERIVED from P's gaps, 0.40 against 0.11 s.
- **Drift:** the drift-affected first captures read 2.5 to 4.5 % less detail in B3 than the settled 1 s pair (A1
  0.968, B1 0.955). The settled B2 reads 0.987. So drift biases each arm's early capture alike, by up to about 4 %.
  The arms alternate, so the settled comparison is fair. In B2, the band the eye reads at full size, detail is
  repeatable within 2.5 %, and noise only to about 15 %. MEASURED.
- **Depth:** at the worst half step no gap is visible at native scale (`full-depth.png`). The lane's 3 % stands as a
  bound on this subject.

### 6. Claim 5, the product path

Against the settled 1 s pair, all unrestored:
- P reads 0.998 / 0.984 / 0.948;
- D1 reads 0.997 / 0.974 / 0.935;
- D3 reads 0.991 / 0.962 / 0.923.

P over D1 is 1.01 in B2 and B3, and P over D3 1.02 to 1.03; D1 against D3 differ by 1 to 2.5 %. **The "2 to 8 %"
does not reproduce beyond repeat size.** The lane read it through A1 and A2 as partners, A1 drift-affected; through
the settled pair it is 1 to 3 %. The capture paths do differ:
- identical focus readbacks and settles;
- error-correction gaps of 0.40 against 0.11 s;
- P shot last, when the drift was slowest.

None of these is separated. The assembled arms do not understate the product by more than about 3 %. MEASURED.

### 7. Rungs, and the policy this review would sign

- On both subjects, rungs changed nothing visible where the base clipped isolated sites. Fused or not, on every
  plane or every second plane, at most 7 395 of 60 million pixels moved.
- Beside the brightest glints at 3.2 s without rungs there is no colour fringe or halo in B (`full-glint.png`).
- The scarab's cores were white in the desktop's rendering either way (first part of this review).

The policy this review would sign:
- **None when the survey finds only isolated clipped sites.**
- **Every second plane when it finds clipped areas.** On the 2 s scarab stack D, rungs at that rate brought back
  the cores' colour.
- **Every plane: not until a subject with clipped body areas shows a loss at every second plane.**

It is safe for the scarab's elytra only together with one more rule. A longer base must not be chosen where the
survey's clipping would leave the restoration short (fewer than 8 unclipped planned tiles and no stored fit within
1 000 units). Rungs recover colour, not the restoration's tiles.

### 8. The recommendation, in words for the capture screen

"On a still stand (heating hold settled, furnace off), at a base of about 1 s, set the shutter to 3.2 s and the
step to 20 (or the step Calibrate measures). Same capture time, same detail, and the picture comes out a little
crisper at full size; at Web size it looks the same.
- Check that the render's Checks line says the restoration was applied. If it was not, go back to the shorter
  exposure.
- On shiny subjects that clip over areas, not just pinpoint glints, keep the shorter exposure.
- Do not use fewer than about 15 planes across the subject.
- From a base near 2 s it is not worth changing: the light gained is about 11 % (DERIVED from the camera's cadence,
  not measured)."

### Labels (night 5)

| Claim | Lane | Review |
| --- | --- | --- |
| 1. Detail 0.97 to 1.00 at equal time, restoration off | MEASURED | MEASURED: 0.96 to 1.00 |
| 1. Noise 0.52 to 0.59 | MEASURED | one estimator; others 0.76 to 0.80 (MEASURED). Range 0.55 to 0.80 |
| 1. Step 20 costs at most 3 %, no gap visible | MEASURED / ARGUED | agreed (crop at 10 units) |
| 2. Installed: sharper, not cleaner; cutoff 10 % lower | MEASURED | MEASURED; the cutoff falls with the step (ARGUED); at A's cutoff B matches A's detail |
| 3. Recommendation | | stands with conditions (section 8); "not over 2 s" is DERIVED only |
| 4. Rungs did nothing visible | MEASURED / ARGUED | agreed, on matte or isolated-glint subjects; also on a restored stack (C) |
| 5. Product D1 2 to 8 % more detail | MEASURED | not reproduced: 1 to 3 %, repeat size |
| 6. Planner change not ready (rung on every plane) | | agreed; it also needs the hot-tile limit of section 7 |
| 5 s ends the restoration | (root's question) | not shown: the 5 s arms failed on plan span and depth, not clipping |

Scratch `C:\strehl-scratch\impl\review-expose\` (at most 6 GB: tiles, three display results) deleted at the end.
The lane's kept renders were read, not changed. No process of this review is left; no timings.

## Delta review: the three rules for a base past the full exposure (lane head feeed50c4)

Against main 28e5c599d: `capture-exposure-rule.rs`, its tests and `capture-workspace.rs`. Merged into this branch
(a7a01174b; the code equals feeed50c4). Built with the lane's target directory. The lane's record, section 12. A
real Calibrate survey of the beetle exists and was not used by the lane: night 3's
(`caps\night3\survey\stack-1797077356007-12054`, read in place). `strehl survey --coherent-width` from the
installed CLI, exit 0, `results/delta/beetle-survey-n3-cw.json`. The whole plans come from a temporary test, run
once and not committed (`scripts/delta_whole_plans_test.rs.txt`, output `results/delta/whole-plans.log`).

### Verdict

- **Fit to merge behind `plan.exposure`, off by default: yes.** With the switch off nothing changes, and the code
  does what the record says.
- **Fit for the owner to switch on: no.**
  - **The plans it gives lie outside what was shot.** On a stand recorded still to long exposures, the beetle's
    real survey gets 5 s at ISO 100, step 26, 63 planes, 28 minutes. Night 5 shot 1 s, 3.2 s and 5 s at steps 9
    to 23, and never 5 s over the whole span. That plan comes from the existing C1 rule, not from this change;
    this change adds the scarab's 6.3 s at step 32 over 10 planes.
  - **Rule 3 is not a working guard.** Its tile estimate is wrong by a factor of 4 in two places and blind to the
    plan's plane count. On the beetle's real survey at 5 s it estimates 801 usable tiles; night 5's 5 s stacks
    planned 0.
  - **Seven tests read the owner's real store.**

### 1. The whole plans (MEASURED by the temporary test; the code's own arithmetic)

| Survey | Stand record | Stored fit | Plan with the switch on | Today's plan, same survey |
| --- | --- | --- | --- | --- |
| Beetle, real (night 3; ISO 800, `plan.step` on) | none (the owner's machine now) | either | 1 s ISO 100, step 26, 63 planes, no rung, 449 s | 1 s (ISO 800), step 19, 86 planes, 1/8 s rungs every second plane, 1 323 s |
| Beetle, real, `plan.step` off | none | either | 1 s ISO 100, step 19, 86 planes, 612 s | the same today |
| Beetle, real | still to 16 s | either | **5.04 s ISO 100, rung 1 s every second plane, step 26, 63 planes, 1 691 s** (not past the full exposure: the C1 rule's choice) | as above |
| Beetle, the lane's fixture | either | either | 8 s ISO 100, step 23, 14 planes, no rung, 492 s | 8 s, step 9, 32 planes, 1 124 s |
| Scarab pronotum (recorded) | none | either | 2 s, 1/25 s rung every second plane, step 32, 10 planes, 134 s | 2 s, step 10, 29 planes, 389 s |
| Scarab pronotum | still to 16 s | no | 2 s, as above; the "not lengthened" sentence | as above |
| Scarab pronotum | still to 16 s | yes | **6.35 s, rungs 1/3 s and 1/25 s every second plane, step 32, 10 planes, 331 s** | as above |

- **On the owner's machine today the new branch cannot act.** His lens memory holds no stand record, so the rule's
  shutter cap is the calibration's 1.3 s, and every base past the full exposure exceeds it. It acts once a
  stillness probe records a longer still exposure.
- **The beetle's "8 s" is the fixture's, not the product's.** The lane's test plants `advice.accept.code` = 8 s.
  The real survey says accept 1 s **at ISO 800** (the same light as 8 s at ISO 100) and suggests a highlight pass.
  So today's plan on the real survey is 1 s ISO 800 with 1/8 s rungs, which the fixture leaves out.
- The fixture's full exposure (7.5 s at ISO 100) agrees with the real survey (1.04 s at ISO 800, 8.3 s at ISO 100).
  It agrees with night 5 too: about 0.3 green sites a frame clipped at 3.2 s and 16 at 5 s are isolated sites,
  far under the body's 99.9th percentile reaching 0.8. **"Full" in the planner is the shutter at which the body's
  99.9th percentile (highlights set aside) reaches 0.8 of full scale** (`strehl survey`, `TARGET / body_top`).
  - Nothing in the survey caps it.
  - The planner's stillness cap and capture-time rule bound only candidates other than today's: "today's exposure
    is always a candidate, past the cap or not", and rules 1 to 3 never check today's base.
- **Outside the evidence:**
  - With `plan.step` on, steps 26 (beetle) and 32 (scarab) were never shot (largest: 23).
  - With a stand record, the beetle's 5 s over 63 planes (C1) and the scarab's 6.35 s over 10 planes (this change)
    were never shot.

### 2. Rule 3's estimate against the truth (`scripts/delta_tile_estimate.py`, `results/delta/est.log`)

| Base (ISO 100) | Lane's estimate, real survey | Units corrected | Lane's fixture | What the renders planned |
| --- | --- | --- | --- | --- |
| 1 s | 1 198 | 300 | 79 | 79 to 107, 0 hot (A, 32 planes) |
| 3.2 s | 1 150 | 254 | 76 | 83 to 106, 5 to 8 hot (B, 15 planes) |
| 5 s | **801** | 60 | 54 | **0** (D, 8 planes over half the span; P's depth failed) |
| 8 s | 0 | 0 | 0 | no render |

- **Two factor-of-four errors, both making the estimate too high.** They are ARGUED from the code.
  - The survey's tiles are 64 **sensor** px (`survey-cmd.rs`, `TILE` 32 green sites, "64 sensor px"). The
    restoration's are 128 **plane** px = 256 sensor px (`core::TILE` 256, `TP` = 128). So 16 survey tiles make one
    restoration tile, not 4 (`SURVEY_TILES_PER_RESTORE_TILE`).
  - A restoration tile's crop holds 136 x 136 sites of each of member 1's four site planes, not 136 x 136 / 4
    (`TILE_SITES`).
- **The fixture hides it.** Its `step.tiles` (316) was set from night 5's own planned count with the same factor
  of 4, so on the fixture the estimate matches the renders by construction.
- **The estimate cannot see the plan.** Planning needs half a tile's depth cells confident, which needs enough
  planes across the subject. Night 5's 8-plane stacks planned nothing at an exposure where the estimate reads
  hundreds. The rule's own choices thin the planes (10 at step 32 on the scarab).
- **Failing case:** the beetle at 5 s with few planes. Estimate 801 (or 60 corrected), truth 0, rule 3 passes.
  The real estimate falls under 8 only where clipping is so heavy that the census alone rules the base out. Rule 3
  then adds nothing to rule 2's class.
- **The store read.** `stored_fit_near` reads `%LOCALAPPDATA%\strehl\warpmaps\optical-cutoffs.json`, the engine's
  store, the right file. It is read at the end of a calibration (`refresh_exposure_rule`), not per frame, and only
  read (its hash `e5fb8436...` is unchanged). Two faults in it:
  - It ignores `STREHL_CACHE_DIR`, so a desktop started with a private cache plans from the product's store.
  - **Seven `strehl-ui` tests read the owner's real store** (`results/delta/store-read-tests.log`; shown by a
    temporary print, run once and reverted). These are `a_probe_after_the_fill_holds_the_rule`,
    `the_choice_replaces_the_advice_in_a_fill`, `the_desktop_computes_and_shows_the_rule_only_behind_its_switch`
    and four more. Their results then depend on the machine's store.

### 3. The 1 in 10 000 line

It is the census's finest resolution (its 99.99th percentile), not a measured visibility threshold. Distances from
it:
- night 5's beetle at 3.2 s: about 2e-7 (three decades under);
- the scarab head pair at 3.2 s: about 4e-6 (cores white either way);
- the fixture at 8 s: 0.96e-4 (4 % under, so "isolated");
- the real beetle survey at 2 s ISO 800: over (areas);
- the scarab pronotum: over 1e-4 already at 1 s, a decade and more above.

Nothing measured between 1e-5 and 1e-3 ties the line to what the owner sees. ARGUED.

### 4. Off, the sentence and checks

- **Off.** `refresh_exposure_rule` returns at its first line when the switch is off. The store read and the depth
  hoist come after it, so plans and journals the desktop writes cannot change. VERIFIED by reading.
- **The sentence.** It is true in each branch as coded:
  - areas: groups every second plane;
  - isolated: no groups, under 1 in 10 000;
  - not lengthened: the shortest excluded base, its class, the estimate and the store's state.
  Its tile number is rule 3's estimate, so the "about N clear in-focus tiles" it shows the owner carries the
  errors of section 2.
- **Checks** (`results/delta/checks.log`):
  - `cargo test --locked -p strehl-ui --bins -- exposure_rule`: 33 passed, "Compiling strehl-ui", exit 0.
  - The full `--bins` run: 1 846 passed, 0 failed, exit 0. This run carried the temporary print and the temporary
    test, so 1 846 = the lane's 1 845 + 1.
  - `clippy` and `fmt --check`: exit 0.
  - The lane's two mutants: not re-run.
- **Hygiene.** The lane committed `expose-long/scripts/__pycache__/*.pyc` (feeed50c4).

### 5. What would make it fit to switch on

1. Fix the two unit factors.
2. Make rule 3 also refuse plans under the depth map's needs, at least 15 planes across the subject (night 5: 15
   worked, 8 over half the span did not).
3. Read the store through the engine's cache root (`STREHL_CACHE_DIR`), and give the tests a temporary one.
4. Capture each plan the switch would choose before the owner relies on it: the beetle at 5 s over the full span
   at step 26, the scarab at 6.35 s at step 32.
5. Label the beetle fixture's today as planted, or replace the fixture by the real survey.

## Re-read: the lane's answer to the delta review (feeed50c4..b50418cb7)

Merged into this branch (2103c72d5; the code equals b50418cb7). Built with the lane's target directory.

### Verdict

**Fit to merge behind `plan.exposure` (off): yes.** Every finding of the delta review is answered.

**One failing case remains, and it is stated here, not fixed.** Rule 3 now asks for at least 13 planes and a
stored fit near the focus. A stored fit does not help a stack with no usable tile. The short path restores "a stack
with at least one usable in-focus tile ... With no usable tile nothing is restored" (`restore-gear.rs`). A base past
the full exposure clips more, and clipped tiles are judged from member 1 of the base, which rungs do not change. On a
subject whose few in-focus tiles carry its glints, the longer base can leave none. The scarab's head at 3.2 s
already had 6 of 7 planned tiles hot. The render then comes out unrestored, a worse picture, and only the render's
Checks line says so.

Until a capture past the full exposure shows a usable tile kept, the conservative reading is:
- lengthen past the full exposure only where the class is Clear or Isolated, or
- say in the plan's sentence that the restoration is not assured.

ARGUED from the code and the scarab's logs. The architect's choice.

### What was checked

- **Store path.** The planner reads `STREHL_CACHE_DIR`, else the engine's default (`engine_store_path`). Under
  `cfg(test)` it reads a file beside the test's own settings. VERIFIED by reading. The full `strehl-ui --bins` suite
  passes with `LOCALAPPDATA` and `STREHL_CACHE_DIR` both pointed at an empty scratch folder: 1 845 passed, 0
  failed, "Compiling strehl-ui", exit 0.
- **Planner against renders.** The desktop's render jobs always set `STREHL_CACHE_DIR` to
  `strehl_cli::default_cache_root()` (`jobs.rs`). On the owner's machine (no variable set) the planner and the
  renders read the same store. They disagree only in a desktop started with `STREHL_CACHE_DIR`, as the lanes
  start theirs: the planner then reads the private store, the renders the default one.
  - Not an owner problem. The consistent choice would be for the planner to read exactly where the jobs write
    (`default_cache_root()`, with the test injection kept).
  - A one-line change; not a merge blocker.
- **Rule 3.** The tile estimate is gone. A past-full base now needs at least 13 planes over the subject (C on night
  5: 13 planes at step 23 planned 68 to 73 tiles) and a stored fit near the focus. The sentence names which was
  missing. True in each branch as coded.
- **Mutant.** One mutant re-run here: the plane guard switched off fails 2 tests, exit 101 (`never_past_..._could_be_short`
  and `what_the_switch_plans_on_the_real_surveys`). Source restored.
- **Fixtures and threshold.** The real night 3 beetle survey replaces the planted one. It has no body-first ceiling,
  so it is never lengthened. The 1 in 10 000 line is stated as the census's resolution, with the subjects'
  distances. `.pyc` files removed (789b400fb).

### The rig plan

**The pair as proposed does not decide C1 by itself.** It changes five things at once:
- (a) 1 s at ISO 800, step 19, 86 planes, 1/8 s rungs, 1 323 s.
- (b) 5.04 s at ISO 100, step 26, 63 planes, 1 s rungs, 1 691 s.

Two corrections:
- The time ratio is 1.28, not about five. (b) opens the shutter 3.7 times as long: 63 x 4 x 5 s against 86 x 4 x
  1 s.
- (a)'s ISO 800 is not a choice anyone made. It is the camera's ISO when night 3's calibration ran: day 3 had left
  it at 800. Today's plan depends on that ISO, so fix the calibration's ISO for the session and record it.

(a) against (b) answers "is the long-stand plan better than today's", which is the owner's question. It cannot say
why. The analysis must hold equal:
1. **The focus span.** The same bounds for every capture: 86 x 19 and 63 x 26 both cover about 1 612 units.
2. **The step's effect on the restoration.** At a coarser step the fit reads a lower cutoff and sharpens harder:
   night 5 read 0.474 at step 9, 0.43 at 20 and 0.42 at 23. So render each capture:
   - as installed;
   - restoration off;
   - the long arm at the short arm's own cutoff (`STREHL_OPTICAL_RESTORE_CUTOFF`).
   Otherwise "better" may be sharpening the owner does not want.
3. **The store.** A scratch copy of the owner's store for every render. A desktop render of a long stack stores
   its own fit near the beetle's focus, and every later render of a short stack would take it.
4. **Drift and stillness.** Night 5's first captures drifted 4.6 px in 4 minutes.
   - Order A B A B or A B B A, with a repeat of each arm as its null.
   - Read the smear report on every capture.
   - (b) needs a stillness record to 5 s before the switch would plan it; the probe is part of the session.
5. **The highlight rungs.** Different in each arm. Compare glints fused and not, and read the restoration's
   near-clip count per capture: the failing case above.
6. **Display.** The same places by rule, native and at the Web preset. At Web size night 5's arms could not be told
   apart.

**Which of section 14's plans must be shot before the switch is offered:**
- **Now, both:**
  - the beetle at 1 s, ISO 100, step 26, 63 planes;
  - the scarab at 2 s, step 32, 10 planes.
  These are what the switch gives on the owner's machine as it stands, with no stand record. Step 32 and the
  10-plane depth map have never been rendered. Their differences from today come from C1 and C2 as built, not this
  lane.
- **Before a stillness probe is offered with the switch:** the beetle at 5 s, step 26, rungs every second plane,
  over the full span.
- **Can wait:** the scarab at 4 s, step 20, with a stored fit. It is the only past-full plan; it needs the scarab
  on the stage and the failing case above settled.

**Shortest version that still decides the owner's question.**
- One standing hold, settled once, so the 15-minute settle is paid once. Survey-kind arms, as night 5; the product
  path only for the last capture, as a check.
- A slab of the beetle wide enough for at least 15 planes at step 26: about 400 units around its busiest focus.
- Order: today's (a) over the slab, the switch's (b) over the slab, then (a) again, then (b) again. At the planner's
  own times a plane (15.4 s and 26.8 s) these take about 6 and 7 minutes each: about 26 minutes in all, about 45
  with the settle and the moves. DERIVED.
- Add one capture of the switch's no-stand plan (1 s, ISO 100, step 26) over the same slab: about 2 minutes.
- The scarab's two plans need the scarab on the stage: another night.

## Last read: b50418cb7..d629ba5c7 (record sections 13.6 and 15)

Merged into this branch; the code equals d629ba5c7. `cargo test --locked -p strehl-ui --bins -- exposure_rule`:
33 passed, "Compiling strehl-ui", exit 0. I did not re-run the lane's areas mutant or its full suite.

### The planner: fit to merge behind `plan.exposure` (off): yes

- **Areas are never lengthened past the full exposure,** stored fit or not, and the covering rung is gone. The
  failing case of the re-read is closed for areas.
- For clear and isolated bases the stored-fit condition stays, as the root ruled. The residual risk (an isolated
  subject whose few in-focus tiles carry its glints, as the scarab's head) is named in the code's comment.
- The store path is now `strehl_cli::default_cache_root()`, the root the render jobs set, so the planner and the
  renders read one store on every machine. Tests keep their injected temporary file.
- The sentence's branches are true as coded; the areas branch names the lost tiles and says rungs do not give them
  back. VERIFIED by reading.

### The night 6 list: not as written

**Arm A is not today's plan.**
- The 1 s rungs under a 1.3 s base give it away. They are night 3's highlight pass, 1/8 s at ISO 800 mapped to
  ISO 100. That short group belongs to the survey's base, which is about 8 s at ISO 100 (1 s at ISO 800).
- The 1.3 s is `LONG_MAX_S`, the cap on the **survey's long frame**, not on the plan's base. The survey writes
  `accept` and `highlight_pass.base_code` as `t_long x 0.8 / body_top`, with no cap (`survey-cmd.rs`). The
  desktop fills the plan from them (`calibrated`), and today's exposure is "always a candidate, past the cap or
  not".
- So a fresh calibration at ISO 100 on this beetle should plan about 8 s, step 19, with 1 s rungs every second
  plane (DERIVED from night 3's survey scaled to ISO 100). That is a longer base than B's 5 s. The owner's
  question then becomes whether the switch's shorter base loses anything, not whether a longer one gains.
- Nobody has measured what the product plans at ISO 100 on this beetle. So do not compute A and B by hand.

**The list I would sign** (same slab, ISO 100 fixed, one standing hold settled once):
1. A fresh calibration over the slab at ISO 100, the product's own (about 8 to 10 minutes). Record A = the plan
   it fills with `plan.exposure` off, and N = the plan with it on, both read from the desktop's readout.
2. The stillness probe, 5 s against 1/2 s. Then B = the plan with the switch on, read from the readout. If the
   probe reads motion at 5 s, B is not planned: record that and shoot A against N only.
3. **Order N, A1, B1, B2, A2.**
   - N first, short (about 2 minutes), takes the worst of the early drift. Night 5's subject moved 4.6 px in its
     first 4 minutes and 0.8 px in 8 minutes later.
   - A B B A cancels a steady drift for the pair better than A B A B.
   - A3 and B3 after, if time allows.
4. P (the product path, last) only if time remains: night 5 put it within 1 to 3 % of the assembled arms.

**Drop:** N-full. It does not bear on "is B better than A".

**Missing:**
- The calibration itself (A and B must be the product's, not derived).
- A lamp check before the first arm.
- If A comes out near 8 s, a smear verdict on A as much as on B.

**Time.** With A at about 8 s (22 planes, about 14 minutes) and B at 5 s (17 planes, about 8 minutes): calibration
10, probe 1, N 2, A1 14, B1 8, B2 8, A2 14 makes about 57 minutes. That is within the hold's 75 without A3, B3 and
P. DERIVED from the camera's cadence.

The analysis section of the record (three renders per arm, a scratch store per render, smear per arm, places by
rule, Web emulation) stands as written.

## What the owner shoots, what the product plans, and whether a session is worth running

From records, not models. Script `scripts/owner_headroom.py` (exit 0), output `results/owner/owner-headroom.json`.
- The owner's captures are the 13 stacks in the desktop library (`%LOCALAPPDATA%\strehl\projects.json`, read only).
  The rig lanes' captures are not in it.
- For each, the base exposure comes from its journal. For journals before 2026-11-24, which predate the exposure
  field, it is the camera's state at the start.
- The levels come from 6 member-1 base frames per stack, restored from their archives into scratch, decoded and
  deleted. D: was read only.

### 1. The owner's captures (MEASURED)

| Date | Capture | Base, ISO, f | Step, planes | Rungs (shutter, groups) | Green subject sites, 50th / 99th percentile of full scale | Subject sites clipped (green) |
| --- | --- | --- | --- | --- | --- | --- |
| 11-21 | `...6430` | 1/10 s, 100, 5.6 (camera at start) | 7, 211 | none | 0.03 / 0.58 | 0.4 % |
| 11-22 | `...6430` | 0.6 s, 100, 5.6 (camera) | 5, 162 | none | 0.10 / 0.32 | 0 |
| 11-23 | `...8651` | 2 s, 100, 5.6 (camera) | 10, 136 | none | 0.09 / 0.27 | 0 |
| 11-23 | `...8651` | 1/4 s, 100, 5.6 (camera) | 7, 199 | none | 0.04 / 0.13 | 0 |
| 11-23 | `...8651` | 1/4 s, 100, 5.6 (camera) | 13, 153 | none | 0.03 / 0.06 | 0 |
| 11-25 | `...14989` (backlit slide) | 1.3 s, 100, 5.6 | 9, 6 | 0.4 s, 3 | 0.10 / 1.00 | 26 % (the lit ground) |
| 11-25 | `...14989` (slide) | 1.3 s, 100, 5.6 | 9, 5 | 0.4 s, 3 | 0.09 / 1.00 | 26 % |
| 11-25 | `...14989` (slide) | 2 s, 100, 5.6 | 9, 11 | 0.6 s, 6 | 0.12 / 1.00 | 26 % |
| 11-26 | `...14989` (slide) | 1.3 s, 100, 5.6 | 8, 151 | 1/40 s, 76 | 0.03 / 1.00 | 3.4 % |
| 12-02 | `...23913` | 2.5 s, 100, 5.6 | 7, 182 | 1/30 s, 91 | 0.08 / 0.56 | 0.36 % |
| 12-05 | `...650` | 0.4 s, 100, 5.6 | 6, 135 | 1/15 s, 68 | 0.05 / 1.00 | 1.3 % |
| 12-06 | `...2293` (butterfly) | 0.5 s, 100, 5.6 | 8, 99 | 1/20 s and 1/200 s, 100 | 0.09 / 0.58 | 0.23 % |
| 12-07 | `...2293` (butterfly) | 1 s, 100, 8 | 8, 99 | 1/10 s and 1/100 s, 100 | 0.10 / 0.71 | 0.42 % |

- Rungs fall on every second plane in every stack that has them.
- Whether a plan came from a calibration is not recorded: the survey is deleted at Start. The rung structure from
  11-25 on (a highlight group every second plane, then a ladder with a shorter rung) is the calibration's fill.
- Before the calibration existed (11-21 to 11-23) the bases sat 1.3 to 3.7 stops under the survey's "full",
  judged by the green 99th percentile against 0.8.
- From 12-02 on, the four insect stacks have:
  - their bulk at 0.56 to 0.71 of full scale, or clipped (12-05);
  - 0.2 to 1.3 % of the subject's sites clipped;
  - those sites carried by the rungs.

**The owner's practice today, MEASURED from the table:** ISO 100 always. A base of 0.4 to 2.5 s set at or just
past the survey's full exposure for each subject. 0.2 to 1.3 % of the subject's sites left to the highlight groups
every second plane. Steps 6 to 8, f/5.6 and lately f/8.

### 2. What the product plans (code and a real survey)

**For the owner, in two sentences:**
- With `plan.exposure` off, the calibration sets the base to the shutter at which the subject's body reaches 0.8 of
  full scale at the camera's current ISO, with no upper cap (`strehl-cli` `survey-cmd.rs`, the advice's
  `base_s = t_long x 0.8 / body_top`, taken by `strehl-ui` `capture-measure.rs` `fill_with`, through
  `calibrated()`). It adds highlight groups every second plane when the subject's highlights stand over twice the
  body.
- The 1.3 s limit caps only the calibration's own long test frames (`LONG_MAX_S`), never the plan's base. A
  stillness hold on the base applies only with "Body first" turned on (`fill_with`, the `body` branch).

**On the beetle:**
- Night 3's real survey ran at ISO 800, because day 3 had left the camera there. Its plan: 1 s at ISO 800, 1/8 s
  rungs every second plane, step 19. MEASURED, `results/delta/beetle-survey-n3-cw.json`.
- **Correction to my earlier wording.** 1 s at ISO 800 has the brightness of 8 s at ISO 100, **not the same
  light**: it collects three stops fewer photons.
- A calibration at ISO 100 would plan about 8 s: the long frames capped at 1.3 s, the body's top at about 0.12
  there. DERIVED from that survey and from night 5's A1 RAWs (body 99.9th at 0.107 at 1 s). Not run.

### 3. Is there an exposure question left?

**Not the one the lanes asked.**
- The product already exposes the base to full, and the owner's own stacks sit there.
- Night 5's arms (1 s and 3.2 s at ISO 100) were both two to three stops **under** what a calibration at ISO 100
  plans on the beetle. Their result says more light helps; the product already takes it.
- The switch's base past the full exposure would almost never act on the owner's subjects. At their full exposure
  they already clip 2e-3 to 1e-2 of their sites, far over the 1e-4 line, so any longer base is "areas" and is
  never lengthened. It can act only on dark matte subjects like the beetle, and only with a stillness record and a
  stored fit.

**Two questions are left, and only the second is worth a session:**
1. **The ISO trap.** The calibration inherits the camera's ISO. Night 3's ISO 800 gave a plan with three stops
   fewer photons than ISO 100 would. No session is needed: tell the owner to calibrate at ISO 100. It is also a
   product fix: the calibration should set base ISO.
2. **Whether "full" is worth its cost on a dark subject.** On the beetle it is about 8 s a frame, a 14-minute
   slab, and frames long enough for sway: the quiet stand kept 0.975 at 4 s and 0.86 at 15 s, 8 s unmeasured.
   The pair that isolates it: the product's own full plan at ISO 100 against the same plan at ISO 400 with a
   quarter of the shutter.
   - Same brightness, step, planes, rungs (scaled) and restoration; only the photons and the frame length differ.
   - I expect the 8 s plan to be visibly cleaner in the deep shadows at full size, by up to half the noise power,
     if the stand holds still at 8 s. Not at Web size, where night 5's arms already looked alike.
   - If sway at 8 s costs fine detail, the 2 s plan wins, and the product should cap the base by stillness.

### 4. The capture list I would sign (optional; for question 2 only)

Beetle as loaded, ISO 100 set before the calibration and recorded, f/8, four shots. One standing heating hold,
settled once (15 minutes), furnace off, lamp settled. Survey-kind runs for the arms, as night 5.

| # | What | Shutter, ISO, f | Step | Planes (slab 62 480 to 62 880) | Rungs | Minutes |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | Lamp check | as the rig's | - | - | - | 1 |
| 1 | The product's Calibrate at ISO 100; record its plan (switch off) | read from the readout (expect about 8 s, ISO 100) | read (expect 19) | - | read (expect about 1 s every second plane) | 8 to 10 |
| 2 | Stillness probe at the plan's base against 1/2 s | - | - | 1 | - | 2 |
| 3 | Q1: the plan at a quarter of the shutter, ISO 400 | about 2 s, 400, f/8 | as 1 | about 22 | rungs a quarter of 1's | 5.5 |
| 4 | F1: the calibration's plan | about 8 s, 100, f/8 | as 1 | about 22 | as 1 | 14 |
| 5 | F2: as F1 | | | | | 14 |
| 6 | Q2: as Q1 | | | | | 5.5 |

- **Order** Q1 F1 F2 Q2. The short arm first takes the early drift. A B B A cancels a steady drift.
- **Total** about 61 minutes after the settle, within the hold's 75.
- **Drop first:** Q2, then F2.
- **Minimum:** 0 to 4 (about 31 minutes).
- If the probe in step 2 reads motion at the plan's base, say so and shoot Q1 against F1 only: the answer is then
  already "cap by stillness".
- **Analysis:** as section 15's (scratch store per render; as installed, restoration off, and F at Q's cutoff;
  smear per capture; places by rule; full size and Web emulation). Read the smear verdict on F before any
  comparison.

**What this does not need:** a session for the switch's past-full branch. On the owner's subjects it cannot act,
and on the beetle "full" is already 8 s.
