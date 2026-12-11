# Independent review of lane p4a (P4 steps 1, 2 and 6)

Reviewer: an agent that did not write the lane's work. Branch `impl/p4a`, base e7b7bd752, lane head e2c7a4239.
Specification: `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`, P4. Evidence of this review is in
`reviews/p4a/` beside this file. Scratch was `C:\strehl-scratch\impl\p4a-review\` (deleted at the end).

## Verdict: ACCEPT WITH FIXES

The lane may merge. With every switch off the master is byte-identical to the base, GPU and CPU fold, on the final
build. Step 1 works in the engine and in the desktop. Step 6's explanation holds under a control of my own. I made
one fix (the desktop cut the four-shot line; commit 26e910422).

`STREHL_PIXEL_SHIFT_OFFSETS=windows` must not feed lane p4b's exact assembly as it stands. Its estimator over-reads
a member's sub-photosite residual by up to 10 %, its spread does not state its error, and on weak texture it accepts
positions that are wrong by up to half a photosite. Findings 1 to 3 say what to change. None of this reaches a
default.

## Findings, in order of weight

1. **The block estimator over-reads residuals; the 0.023 at 0.4 cycles is that bias, not scatter.** MEASURED,
   planted sweep (`review_calibration_sweep`, an ignored test added to `pixel-shift-windows-tests.rs`; 96 planted
   groups over six kinds of content, four exposures, residuals 0 to 0.5; `reviews/p4a/sweep.txt`,
   `sweep-analysis.txt`). On accepted members, the error rises in proportion to the distance from the nearest whole
   photosite: +1.6 % of the residual on coarse detail, +4 to +5 % on mid detail, +6 % on fine detail, +9.9 % on fine
   detail at good light. At residuals of 0.4 to 0.5 the errors reach 0.04 to 0.06 photosite. After the scale is taken
   out, fine detail at 1500 DN reads 0.006 rms. The lane's plant has residuals up to 0.21, so 0.1 x 0.21 = 0.021
   explains its 0.023. Real groups sit up to 0.5 off (product stack: 0.27 rms down), so this matters for an assembly
   that needs 0.01 to 0.03. The likely cause is the single linear step from the converged whole offset
   (`pixel_shift::fit_with`) and its noise attenuation correction. That cause is ARGUED, not tested. The fix belongs
   to the next lane: refine the step at the sub-photosite position, for example by resampling member k and stepping
   again, then rerun the sweep.
2. **The stated spread is not an honest error.** MEASURED, same sweep. The spread is the robust scatter over windows.
   A bias that every window shares does not show in it. At good light only 27 to 55 % of errors fall within two
   spreads, and 19 to 33 % within two errors of a ten-window median. Coverage reaches 88 % only at zero residual,
   where there is no bias. On real groups the spread over windows partly measures real differences between windows,
   so neither reading is a standard error. P4b should not use it as one.
3. **On weak texture the windows accept wrong positions.** MEASURED. Fine detail at 20 % contrast. At 80 DN, 2 of
   8 planted groups had members accepted with errors of 0.12 to 0.47 photosite and spreads of 0.02 to 0.04. Their
   windows agree on a wrong answer. In one group all three members were accepted, the worst off by 0.47. At 300 DN,
   accepted members were off by 0.05 to 0.10 with spreads of 0.02 to 0.045. The binned estimate of the same windows
   was within 0.06 at 80 DN. A guard is needed before `windows` is
   used: per-window structure at the gate's own 0.8, or agreement between the binned and block estimates. Neither is
   tested here. Real windows are chosen for the most fine detail, so this is a stress case, but dim stacks are where
   `windows` is meant to work.
4. **The green witness's pair shift over-reads, and the gate uses it.** This is outside the lane's code, but it
   decides how the lane's numbers read. Planted (same sweep): the pair shift reads +30 % of the truth on fine detail,
   +13 % on mid, -8 % on coarse, +25 % on colour detail. On the 2 s product stack every registration estimator reads
   0.74 to 0.82 of the witness's pair shift (74 pairs; `reviews/p4a/pair-witness-product.txt`). That fits a witness
   that over-reads by about 1.3. The gate's "witness pairs misregistered" test sets that pair shift against the
   residuals with a 0.2 tolerance. When the members of a pair are 0.4 to 0.7 apart, the scale alone accounts for 0.1
   to 0.2. So some of the product stack's 4 "misregistered" refusals (0.208 to 0.262) and `stillD` group 2 (0.245)
   are probably the witness's own scale. DERIVED, not tested in the engine. This also weakens the plan's evidence
   item 2 ("the engine's verdicts are right"). It is a question for the root and for P4b.
5. **The failing input is held by the level floor, not by the spread or the score.** MEASURED. In the lane's
   dark-ground test the windows chosen by the squared mean read the fixed pattern at zero with spreads of 0.006 to
   0.023. The spread would accept them. That test refuses them only because it keeps four windows, fewer than five.
   When I switched the shipped score to `OverMeanSquared`, all six tests still passed, because the 40 DN floor
   already excludes a 4 DN ground. The record's words "refused by level and by spread" overstate the case. The
   acceptance line is met by level. A ground above the floor with fixed pattern is not tested.
6. **The desktop cut the four-shot line (fixed).** MEASURED. `pipeline.rs` kept 400 characters of each summary
   line. The line is 416 characters on the product stack and 519 with the windows clause, so the residuals were
   lost. Commit 26e910422 raises the cap to 800 for this key only. Its test fails with the old cap and passes with
   the new one.
7. **The record's name in desktop runs.** The desktop renders to `result.partial.tiff` and then renames it, so the
   record stays `result.partial.four-shot-groups.json` beside `result.tiff` (VERIFIED in a desktop run). It is
   harmless but misleading. The desktop should rename it with the result, or the engine should name it after the
   final output.
8. **The Checks tab and the new line disagree on the number rebuilt.** Observed in the desktop. "Four-shot planes:
   52 of 52 from four shots · 19 of them rebuilt", where the line says 22 rebuilt (18 from 4 shots, 3 from 3, 1 from
   2). The check is older code, not the lane's. The root should decide which count the owner sees.
9. **Small points.** The module doc says windows may overlap "by no more than half". The code (and `memberstack.py`)
   allows no overlap at all. The record has no failure `reason` per member (the lane notes this). The plan's rename
   of "a shot slipped by a whole photosite" is deferred to the root, which is right (the words are parsed elsewhere).

## Specification, step by step

| Step | Built? | Notes |
| --- | --- | --- |
| 1. Line, record | Built | The line has every part the specification names. The record is beside the output, not in a "capture evidence file". That follows the brief. The rename is deferred (finding 9). |
| 2. Offsets from windows | Built differently | Re-measures only groups the witness failed to place (unmeasurable, or offsets read as zeros), not every group whose offsets miss a parity. That is a conservative reading, in line with the brief. The registration is the unbinned block estimator, not binned cross-correlation. The plant and the witness support that choice (below), with findings 1 to 3. The windows need five or more, and the spread is robust. |
| 6. Red of a rebuilt plane | Explained, no change | Confirmed under my own control (question 4). |

## Acceptance lines, re-run

| Line | Lane | Review |
| --- | --- | --- |
| Off identical, GPU and CPU fold | PASS (final build ARGUED) | **VERIFIED** on the final build (question 1) |
| Planted control within 0.02 | 0.014 PASS, 0.023 FAIL | 0.023 reproduced in the lane's test. It is a scale bias of up to 10 %, which reaches 0.06 at a residual of 0.5 (finding 1) |
| Failing input refused | PASS | PASS by level only (finding 5) |
| Dense: no group unmeasurable | FAIL, 7 left | Same 7 (question 3) |
| Dense: within 0.05 of the Python | not chased | Not re-run. Against the green witness, block has the least scatter (question 2) |
| Product: verdicts unchanged | 21 not 22 | The one changed group is placed correctly and passes (question 3) |
| Step 1 line and record | PASS (desktop by unit test) | **VERIFIED** in a running desktop (question 8) |
| Step 6 cause | found | **VERIFIED** (question 4) |

## The root's questions

**1. Off is identical, on the final build.** VERIFIED. I built the base binary from e7b7bd752 sources in the lane's
worktree and the head binary from e2c7a4239. Both are release builds, and "Compiling strehl-core / strehl-cli"
appeared for each (SHA-256 `ea687f9a...` base, `fbccdc7c...` head). I rendered the product stack
`stack-1796903300319-8919` with the lane's desktop settings (`reviews/p4a/render.py`). Each arm had its own fresh
`STREHL_CACHE_DIR`, so no arm read another's warp map or group journal. The master SHA-256 was
`8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78` for base GPU, head GPU, base CPU
(`STREHL_GPU_FOLD=off`) and head CPU, all exit 0 (`reviews/p4a/renders-sha256.txt`). That is the lane's hash too.
`STREHL_WARPMAP` only names an existing sidecar to load; pointing it at a new path fails ("cannot find the file"), so
I isolated with the cache folder. The capture folder's newest file is still from 04:00.

**2. The estimator.** See findings 1 to 3. On the bias question: there is no measurable bias toward zero on strong
texture. The bias is a small over-read that grows with the residual and is largest near half a photosite (+0.04 to
+0.06 at 0.4 to 0.5 on fine detail). Weak texture gives large errors that the spread does not flag (finding 3). The
fixed pattern is not tested above the floor (finding 5). The 0.023 is a bias. It matters for an assembly that needs
0.01 to 0.03, because real residuals reach 0.5. On real data the block estimator is the least noisy measure I have.
I compared each estimator's predicted pair difference with the green witness's pair shift on 74 pairs of the product
stack, after a fitted scale. The rms left over was block 0.017 / 0.014 (x / y), binned 0.025 / 0.032, Python
0.024 / 0.029, and the witness's own whole-frame fit 0.022 / 0.048. MEASURED. That supports the lane's switch from
binned to block. The 6.5 % "over 0.05 against the Python" is the Python's scatter plus the shared witness scale, not
an error of block.

**3. The groups it changes.** Product plane 26 (`ptp-9792-807`) failed in the witness only because member 4's
whole-frame structure was 0.794, under the gate's 0.8. Lane c3c2's `group_placement` (its binary copied from
`impl/c3c2` at 4133551c2, its placement code unchanged by the rework then in progress; `strehl stillness probe` with
long = short = the group) gives m2 (-0.001, -1.043), m3 (0.966, -1.061), m4 (1.070, -0.436). Spreads are 0.003 to
0.010. These are within 0.008 / 0.019 / 0.021 of the lane's. The green witness agrees on member 3: pair 1-3
(-0.022, -0.054) against (-0.032, -0.042). With these positions the gate passes the group, on the same rules as any
other (pair misregistration 0.12, local 0.27). "Passes" is right. VERIFIED, with one caveat: the c3c2 estimator is
the same Lucas-Kanade, so only the window choice is independent.

The 7 dense groups the windows leave unplaced are dense-a planes 20, 21, 23 and 25, dense-b plane 4, and dense-c
planes 26 and 31. All are dim. In all of them the witness read zeros or was unmeasurable (structure 0). The windows
measured every member, but one or two had a spread down the frame of 0.060 to 0.133, over the 0.05 limit. On the same
groups c3c2 places every member with a spread (SD) of 0.046 or less. Its positions are within 0.01 to 0.08 of the
lane's (`reviews/p4a/c3c2-placements.txt`). The lane's windows include dimmer ones (the floor is on the whole
window), while c3c2 asks every quarter of a window to be lit. Refusing these groups is right under the plan's rule as
written, and it is safe: they stay as today. Given finding 2, the rule should be stated on the error of the median,
with c3c2's window choice and the guard of finding 3, before anyone relies on it.

**4. Step 6.** VERIFIED. All renders were of `stillD`, base binary, restoration off, measured with the lane's
`measure-red.py` (control: a master against itself reads 0.000). First I rendered the whole 30-group stack once. Its
log has one lateral-colour fit (red t (-0.263, +0.265) px, +308 ppm, 301 tiles), installed globally
(`merge_cmd.rs` `run_refined` → `optics::set_ca_refinement`). So in a real many-group render a rebuilt plane and an
assembled plane share one correction. Then each one-group render reused that fit (`STREHL_REUSE_CA_FROM`):

| Pair | Red less green, rms | Red | Green |
| --- | --- | --- | --- |
| Group 0 (assembled) vs group 2 (rebuilt), one shared correction | 0.071 px | 0.154 | 0.126 |
| Group 0 assembled vs group 0 rebuilt (`ASSEMBLY=measured`), one shared correction | 0.023 px | 0.032 | 0.028 |
| Group 0 vs group 2, each fitting its own (the round's instrument) | 0.734 px | 0.758 | 0.134 |

The last row reproduces the lane's 0.734 to the digit. The fits differ: +39.9 ppm for group 0 against +371.6 ppm for
group 2. How the round's 0.47 px arose: `fusion/member.py` rendered each group alone (`STREHL_FRAME_PARITY=k-k`,
restoration off) and did not reuse the lateral-colour fit (`batch.py` did, `member.py` did not). Each one-group
render ran its own preview over that one plane and applied its own red translation and scale. `pair_stats` then
registered each tile of the red channel rigidly between two planes, and "plane shift" is the rms of those shifts over
pairs. Mixed pairs read 0.47 because the rebuilt planes' own fits differ more. The number measures the instrument,
not the rebuild. It should be replaced with the same measurement under one shared correction: about 0.07 px red less
green between a rebuilt and an assembled plane (this table, one pair), and 0.02 px for the same group both ways.
Evidence item 9 of P4 and `fusion.md` 3.9 should say so, and the plan's "red within 0.1 px (from 0.47)" acceptance
lines should be read against 0.07. Why a single plane's fit moves so much (rms 1.5 px over the tiles) is not run down.

**5. The per-group record.** It is written beside `--out` as `<stem>.four-shot-groups.json`, or beside
`--linear-master` when there is no `--out`, after the render. It is not written for the lateral-colour preview. It
is never in a capture folder unless the user puts the output there. VERIFIED in a desktop run (finding 7 for its
name). The schema is in the lane's record and on `GroupRecord`: version 1, fields only added. It holds the frame,
plane, group id, target, `captured_unix_ms` (member 1's), each member's offset, residual, position, structure and
gain, the verdict, the reason, members used and variance scale. For a stillness trace it lacks four things:
- an uncertainty for witness-measured groups (only windowed groups carry `spread`; the fit's `se` is not kept);
- capture times of members 2 to 4 (the trace's x axis within a group);
- `pair_members`, without which `witness.pair_shift` cannot be read;
- the windows' per-member `reason`.

All four are additions, so the schema does not need to change.

**6. Rule 51.** I read the diff. With both switches off: one mutex update per group for the record; one
`format!("{noise:?}")` and a map lookup per N11 group; one parse of `events.jsonl` (0.5 MB) when `StackGroups` is
built, which happens twice with the preview; one JSON write after the fold. Nothing per site, nothing per frame on
the fold's path, nothing on the device. With `windows`: only groups the witness failed on pay, on the decoder thread
(decoding the members early, then a CPU witness re-run), once per process. That is within the rule. No timings were
taken (the `accept` lane's).

**7. One shared function.** On the 52 product groups the two implementations differ by 0.0067 rms (largest 0.041;
`vs-c3c2-product.txt`). On the 7 dense groups they differ by up to 0.08. The estimator is the same:
`pixel_shift::Reference::new_in` on a 512-photosite window, search 3, step 2, structure at least 0.5. So are the
window size, step, margin and score. They differ in five ways:
- c3c2 asks all four quarters to be lit (at least 40 DN); p4a floors the whole window from the noise model;
- c3c2 allows windows to overlap by half; p4a allows no overlap;
- c3c2's spread is the SD; p4a's is 1.4826 MAD;
- c3c2 has no acceptance rule; p4a needs five windows and a spread under 0.05;
- p4a checks that the members' active areas match.

The one to keep is `strehl_core::pixel_shift_windows::measure`. It is already in core, takes `MemberView`, and
returns per member a position, spread, gain and reason. It should gain c3c2's quarter-lit rule as a setting, and
the per-window values for the trace. c3c2's `group_placement` would then call it and keep its places,
displacements, covering places and drift in the CLI. Moving it touches:
- `pixel-shift-windows.rs` (settings and outputs);
- `stillness-cmd.rs` (`placement_windows`, `group_placement_in`) and `stillness-cmd-tests.rs`;
- the p4a probe;
- C1 and the c8b trace, which read c3c2's spread, so SD against MAD changes their numbers.

Fix finding 1 in the shared function before either consumer relies on it. I moved nothing.

**8. The desktop's stack report line.** VERIFIED. I built a debug `strehl-ui` from the lane's tree (the dev profile
the lane's tests already used) and ran it headless with `--engine` set to the lane's release `strehl.exe`. I passed
`--capture-settings` pointing to a scratch file. I also set `LOCALAPPDATA` to scratch for that process, because the
desktop's engine cache, history and activity files live under `%LOCALAPPDATA%\Strehl` and `--capture-settings` alone
does not move them. That folder received `Strehl\source-previews` and `Strehl\warpmaps`; the owner's folder received
nothing from this instance. I imported the product stack, sent `start_stack` through the control helper, and it was
saved after 69 s. I shut down through the helper, then reopened the run offscreen with the helper's `screenshot`
command (`--open-run`, `--overlay activity`). The Activity drawer shows a "Four-shot groups" row after "Highlights"
with the engine's words. It is a plain grid row in the house style. The row was cut at 400 characters (finding 6,
fixed). I did not see the cut on screen, because the row ran below the fold; it is DERIVED from the code and the
416-character line in the log. The Checks tab showed the mismatch of finding 8.

## Hygiene

- The lane's commits touch only its item's files. The base files I checked out to build the base binary are restored
  (`git status` was clean apart from my own changes).
- Tests (debug, `--locked`): strehl-core `pixel_shift` 19 passed, 1 ignored (my sweep); strehl-cli `pixel_shift` 28
  passed, 3 ignored; strehl-ui `pipeline::` 50 passed (49 plus mine). All exit 0.
- Clippy `-D warnings`: strehl-ui exits 0. strehl-core and strehl-cli exit 101. All 48 core errors are in files the
  lane did not touch, and the strehl-cli ones are in `merge_cmd.rs` lines 2363, 3833 and 5134, outside the lane's
  hunk. These match what the lane reported. My test had two lints; I fixed them.
- `cargo fmt -p strehl-core --check` fails on files the lane did not touch. The lane's files and my changes pass
  `rustfmt --edition 2024 --check`.
- No process of the lane is running. The lane's scratch `C:\strehl-scratch\impl\p4a` is gone.
- GPU lock: I took it through the queue for every render. My desktop render's wait loop did not see the render end,
  so I held the lock for about 5 minutes after it finished. I then released it by hand.

## Evidence labels for the lane's headline claims

| Claim | Label |
| --- | --- |
| Off identical, GPU and CPU fold, final build | VERIFIED (review) |
| Planted control 0.014 / 0.023 | VERIFIED. 0.023 is a scale bias (MEASURED, review) |
| Block is the better estimator than binned | VERIFIED against the green witness, after scale (review) |
| Spread under 0.05 means the position is known to that | Not supported (finding 2) |
| Failing input refused by level and by spread | By level only (finding 5) |
| Product plane 26 placed correctly and passes | VERIFIED (c3c2 and witness) |
| 7 dense groups left unmeasurable | VERIFIED. Refusal conservative |
| Step 6 cause: per-render lateral-colour fit | VERIFIED with a shared-fit control (review) |
| Step 1 line and record, desktop | VERIFIED (running instance) |

## Not checked

- The dense stack under `windows` in a full render: the lane's probe numbers were not re-run. I checked the 7
  groups with c3c2.
- The windows arm's master on the product stack (the lane reports `c10f00c7...`).
- A fixed pattern on ground above the level floor, and a plant with non-rigid (row-dependent) motion. Both matter for
  findings 2 and 5.
- Desktop smoothness: the change is one text row.
