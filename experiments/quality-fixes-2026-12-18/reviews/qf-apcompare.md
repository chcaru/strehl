# Review of lane qf-apcompare (2026-12-18): the aperture comparison at the close-up

Independent review of [qf-apcompare.md](../qf-apcompare.md) at `eeb6af09b` (code `ab888774f`, base
`7258a2334`). Reviewer `qf-review-apcompare`, worktree `C:\strehl-scratch\impl\wt\qf-review-apcompare`,
branch `impl/qf-review-apcompare`. Scripts, jobs and results in [qf-apcompare/](qf-apcompare/). Data
read only: rig day 12's aperture series and pass 1's survey under `caps\day12`, and the butterfly's two
life-size stacks on `D:\StrehlCaptures` (read, nothing written; the folders `stack-1796590004308-2293`
and `stack-1796648455445-2293` named in `experiments/decisions-2026-12-07/aperture.md`).

**Verdict: ready for the rig pass**, with the run sheet's expected readings corrected (section 10) and
three tests added (section 7). Over 337 replays of the product's own comparison, f/5.6 and f/11 were
never chosen on real frames; f/8 was kept in every one that was not a planted gain, and a planted gain
of 18 % moved the plan every time.

## How the replay was built (the real code, proven equal)

[replay.rs](qf-apcompare/replay.rs) was placed in `crates/strehl-cli/src` for the review only (a
`#[cfg(test)]` module appended to `aperture-check-cmd.rs`, removed after, the file then equal to
`ab888774f` by SHA-256 `858b948b...`). `replay_powers` reads each run with the product's own `shots`,
`arm_shots` and `frame_powers` (window, start, reserve and planted blur as the CLI takes them) and
caches the tiles' powers; `replay_jobs` builds arms from chosen frames (by focus position) and calls the
product's `analyse`. Release test build, `strehl_cli` test binary SHA-256 `013805f0...`.

**Control: the harness equals the engine.** My own release `strehl-ui` (SHA-256 `2326a502...`, built at
this tree, `--engine-worker aperture-check` with `--stride 2` on round 1's f/8, f/5.6 and f/11) and the
harness's job `g17c-r1-s0-ph0` give the same `choice`, `within_error`, `kept_within_error`, `reason`,
`clean`, `control`, and per arm `fine`, `fine_error`, `fine_error_frames` and `fine_leave_one_out` bit
for bit (f/5.6 0.7993016620688395) ([cli-eq.json](qf-apcompare/results/cli-eq.json)). VERIFIED.

References: `s0`/`s1` the series' f/8 of the same round at the even or odd positions (30 units apart);
`p1` **the product's own reference**, pass 1's survey cluster as the pass reads it (the window 59,873 to
60,408, 26 frames at 1.3 s, first 59,874, last 60,407, as in pass 1's check JSON). Arms are frames of
the series at the positions planned. `g17p` is the product's own placement: centre = busiest 60,142 +
the table's offset (f/5.6 +11.5, f/11 -2.1), 17 positions 30.05 apart mapped to the nearest series frame
(f/5.6's top one falls past the series: 16 frames).

## 1. The cause (verdict: CONFIRMED, the three additions CONFIRMED)

Read at `7258a2334`: `ARM_POSITIONS` 9 and `ARM_SPACING_CLUSTERS` 3.0 (`capture-measure.rs` 95, 100);
`*ring = gauss_fit(&c, &z, Some(z0)).0` with the ring's width free (`aperture-check-cmd.rs` 712); `good`
with `s < S_MAX` (720); `choose` ends `.min()` over every candidate within the margin, the reference
included (916); `reason` says "finest detail" when `x >= 1.0 + TIE_SHARE` (1101), whatever the error.
Pass 1's arm: 9 frames 59,867 to 60,440 (71.6 apart). VERIFIED by reading.

- Sampling: my replay of the old geometry (seven or six frames 75 apart at five offsets, the lane's
  emulation) through the new code reads f/5.6 from 0.75 to 3.04 against the same reference (max/min 4.0)
  while dense arms read 0.79 to 0.81. MEASURED. The geometry is the cure of the reading.
- Addition 1 (ties broken wide): pass 2 margin max(2 x 0.214, 0.117) = 0.43 covers 1.167; pass 3
  max(0.159, 0.1) = 0.159 covers 0.118. Both tied with f/8 and `.min()` took f/5.6. VERIFIED (arithmetic
  on the passes' JSON).
- Addition 2 (words): pass 2's "f/5.6: finest detail x1.17 over f/8" came from the fixed 1.10. VERIFIED.
- Addition 3 (f/11 never judged): on every dense arm, **every** f/11 tile judged by the new code has a
  focus-band width of 80 or more (median 92, 10th percentile 86 to 88; f/8's median 64). Under the old
  top of 80 none could be good, so f/11 read 0 to 3 tiles on the rig. MEASURED (`widths` in
  [out1.jsonl](qf-apcompare/results/out1.jsonl)).
- The bootstrap was over tiles only: VERIFIED by reading `compare`.

## 2. The verdict's truth, by replay (verdict: CONFIRMED)

[gen_jobs.py](qf-apcompare/gen_jobs.py), [gen_bf.py](qf-apcompare/gen_bf.py); tables by
[table.py](qf-apcompare/table.py) and [summ.py](qf-apcompare/summ.py)
([summ1.txt](qf-apcompare/results/summ1.txt), [summ2.txt](qf-apcompare/results/summ2.txt)). Both rounds
in every row unless said. "Fine" is the product's fine-band amplitude over f/8.

| Group | Ref | Jobs | Chosen | f/5.6 (or the arm) | f/11 | Whole error, max | Tiles |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 17 at 30, centred, both phases (`g17c`) | s0, s1 | 8 | f/8 x8 | 0.792 to 0.808 | 0.830 to 0.837 | 0.015 | 107 to 121 |
| 17 at 30, as the product centres them (`g17p`) | s0, s1 | 4 | f/8 x4 | 0.792 to 0.808 | 0.830 to 0.835 | 0.015 | 107 to 121 |
| the same two | **p1** | 6 | f/8 x6 | **0.719 to 0.737** | **0.764 to 0.778** | 0.029 | 105 to 125 |
| 13 at 30, nine placements (centre -60 to +60) | s0, s1 | 36 | f/8 x36 | 0.793 to 0.812 | 0.821 to 0.840 | 0.053 | 80 to 99 |
| 13 at 30, nine placements | p1 | 18 | f/8 x18 | 0.715 to 0.747 | 0.746 to 0.797 | 0.056 | 84 to 97 |
| 11 at 45 (a width read 1.5 times high) | all | 18 | f/8 x18 | 0.719 to 0.812 | 0.763 to 0.836 | 0.031 | 101 to 114 |
| old geometry, 6 or 7 at 75, five offsets | all | 30 | f/8 x30 | 0.75 to 3.04 | 0.75 to 0.86 | 570 | 68 to 98 |
| 17 at 30, one f/5.6 frame dropped (each of 17) | s0 | 34 | f/8 x34 | 0.795 to 0.840 | 0.830 to 0.834 | 0.046 | 106 to 121 |
| 2, 3 or 4 frames dropped (middle, ends, alternate) | s0 | 10 | f/8 x10 | 0.787 to 0.807 | 0.824 to 0.838 | 0.019 | 92 to 122 |
| reference missing its 3 middle frames | s0 | 2 | f/8 x2 | 0.795 to 0.798 | 0.828 | 0.014 | 112 to 122 |
| centre shifted -60, -30, +30, +60 (truncated to the series) | s0 | 8 | f/8 x8 | 0.795 to 0.804 | 0.825 to 0.834 | 0.016 | 96 to 119 |
| fewer tiles: halves, quarters of tiles, centre block | s0 | 14 | f/8 x14 | 0.765 to 0.839 | 0.807 to 0.862 | 0.032 | 3 to 107 |
| f/7.1 alone, 17 at 30 and 13 at 30 x 9 | s0, s1 | 44 | f/8 x44 | f/7.1 0.962 to 0.983 | - | 0.011 | 88 to 124 |
| f/7.1 alone | p1 | 22 | f/8 x22 | f/7.1 0.878 to 0.901 | - | 0.039 | 89 to 122 |
| f/5.6, f/6.3, f/7.1, f/11 together | all | 12 | f/8 x12 | f/6.3 0.80 to 0.88, f/7.1 0.89 to 0.98 | 0.763 to 0.837 | 0.032 | 105 to 124 |
| life size, butterfly: 9 at 24 (old), 17 at 10, 17 at 11.25, 13 at 10; six places | f/8 25 at 8 | 24 | f/8 x24 | 0.746 to 0.808 | - | 0.054 | 13 to 161 |

- **How often each aperture won** on real frames: f/8 325 of 325; f/5.6 0; f/11 0; f/7.1 and f/6.3 0.
  f/5.6 or f/11 never read "within the error" of f/8 with dense arms (`within_error` [800] in every
  dense job). MEASURED.
- **Furnace frames:** round 2's f/8 (16 frames with the furnace running) and f/11 (29) are in every
  round-2 row; f/11 of round 2 reads 0.831 to 0.837 against round 1's 0.830 to 0.837. No effect on the
  choice. MEASURED.
- **Fewer tiles:** the centre block left 3 or 4 tiles; the check said "could not tell ... f/8 kept".
  MEASURED.
- **The product's reference reads the arms about 8 % lower.** Against pass 1's survey f/5.6 reads 0.72
  to 0.75 and f/11 0.75 to 0.80; against the series' own f/8, 0.79 to 0.81 and 0.82 to 0.84. The truth
  (review qf-aperture) has f/5.6's frames at 0.82 to 0.84 in the middle bands. Section 3 locates this as
  a drift between captures 35 to 60 minutes apart, not an error of the comparison. In a real pass the
  arms follow the survey within minutes.
- **Life size** (recorded data, the butterfly): f/8 kept at every place by every geometry; f/5.6 0.75 to
  0.81, as recorded in 2026-12-07 (f/8 over f/5.6 x1.23 to x1.37). Tiles: 17 at 10 judged 15 to 154, 9
  at 24 16 to 159, 13 at 10 only 13 to 113 (one place one tile over the minimum of 12). MEASURED.

## 3. The error (verdict: honest within a run; LOWERED across captures; power CONFIRMED)

| Null or power | Reading | Error | Choice |
| --- | --- | --- | --- |
| f/8 odd frames against even, one round (labelled f/5.6, f/7.1, f/11) | 0.995, 1.004 | 0.007 | f/8, within the error |
| f/8 round 2 against round 1 (the furnace in round 2), both phases | 0.982 to 0.986 | 0.008 | f/8, within the error |
| f/8 round 1 against round 2 | 1.015 to 1.018 | 0.008 | f/8, within the error |
| f/8 of the series (rounds 1, 2) against pass 1's survey (35 to 60 min earlier) | 0.910 to 0.927 | 0.030 to 0.034 | f/8, within the error |
| f/8 every 15 against every 30 as the reference | 1.016 against 1.018; 0.985 against 0.982 | | spacing is not the cause |
| **Power:** f/8 blurred 0.4 lattice samples (planted) against f/7.1 | 1.18 | 0.012 | **f/7.1** (4 of 4) |
| f/8 blurred 0.4 against f/5.6 and f/11 | 0.98, 1.015 | 0.017, 0.010 | f/8: equal to a blurred f/8, rightly a tie |
| f/8 blurred 0.7 against f/5.6 and f/11 | 1.43, 1.49 | 0.028, 0.014 | **f/5.6**, the widest within the error of f/11 |
| f/8 blurred 0.4 and 0.7, labelled f/5.6, against f/8 (a planted loss) | 0.815, 0.557 | 0.006 | f/8, clearly behind |

- **Within a run** the whole error matches the spread: the null reads 1 within one error, and the dense
  readings over every offset, placement and drop sit within about two errors of each other. MEASURED.
- **Across captures** the error does not see drift: 8 to 15 minutes apart the null misses by about two
  errors (0.982 +- 0.008); 35 to 60 minutes apart by 2.4 to 3 errors (0.91 +- 0.03), with best focus
  moved 20 to 25 units. The 10 % floor of the margin, not the error, carries that. The later capture
  read softer each time (survey > round 1 > round 2), so in a pass, where the arms always follow the
  survey, a drift biases toward keeping the standing aperture. A real gain of 10 % or less could be
  hidden by it. MEASURED (the readings), ARGUED (the direction in other sessions).
- **Not so wide that only f/8 is ever picked:** an 18 % planted gain moved the plan to f/7.1 every time,
  a 43 % one to f/5.6. The rule needs a gain beyond max(2 sigma, 10 %): at the close-up the whole error
  is 0.01 to 0.05, so the 10 % floor decides. MEASURED.
- **f/7.1** (truly equal in the finished picture, ahead in the lens's fine band) read 0.96 to 0.98
  against the series and 0.88 to 0.90 against the survey: it never moved the plan, and the product does
  not compare it (the owner's lens compares f/5.6 and f/11 only, `AperturePreference::owners_macro`).
- **At ordinary magnification** the butterfly replay is recorded data: f/8 kept, f/5.6 clearly behind.
  Where f/7.1 or f/8 beat wide open by more than 10 %, the rule keeps f/8 as before; where wide open
  were truly better by more than about 12 %, the power check says it would move. The scarab's f/7.1 to
  f/8 result has no RAWs to replay here: UNVERIFIED there.
- A rule corner (ARGUED from `choose`, not seen in any replay): with two arms, if a noisy arm is the
  best reading and f/8 is within its error, f/8 is kept even when the other arm is clearly beyond f/8
  (for example f/5.6 1.30 +- 0.20 and f/11 1.15 +- 0.01 keeps f/8, and the words then say "f/11 x1.15"
  beside "f/8"). The old rule chose f/5.6 there. Dense arms give errors of 0.01 to 0.05, so it needs two
  apertures both ahead of f/8. For the root: leave, or keep f/8 only when it is within the error of
  every arm clearly ahead of it.
- Pre-existing, not this lane's: the reference's even/odd control "passes" on nonsense when its own
  error is huge. With the reference's three middle frames removed it read 0.075 and 6.7 and passed
  (`dropref` jobs), since the test is `|fine - 1| <= max(3 sigma, 5 %)`. The choice was still f/8 from
  good arm readings.

## 4. The standing aperture (verdict: CONFIRMED, with a note)

It is a constant, not a setting: `AperturePreference::owners_macro().preferred` (800) in
`strehl-capture`, used by `pass_apertures` when the host names the owner's lens (or names none). The
pass sets it before its first frame and compares from it, so the engine's `--reference` is f/8 whenever
a comparison runs. If the owner set an aperture by hand since New capture (`held.aperture`), nothing is
compared and the pass measures at the owner's aperture; another lens: nothing compared. So "the owner's
choice" is respected by not comparing, and the rule only ever keeps the constant f/8. After New capture
a hand-set aperture is no longer held and the pass returns to f/8 (pre-existing, documented in
`docs/desktop-control.md`). VERIFIED by reading.

What a pass leaves: kept (clear or tie), the camera is put back at f/8 (host requests in both UI runs:
`aperture` 560, 1100, then 800), the survey is not restated, and the plan is filled from f/8's survey
(Step 17 in the UI runs). Picked, the camera is left at the pick and the survey restated (width by the
measured ratio, its step, shutters by the light, the in-focus range moved by the measured shift, the
summary leading with the restated values); the plan is filled from it without Accept (rig day 12's trap
4, pre-existing). VERIFIED by reading and in the UI (kept only).

## 5. The words (verdict: CONFIRMED)

| Outcome | Where | Aperture row | Agreement |
| --- | --- | --- | --- |
| f/8 kept, clearly better | UI run A, replay | "f/8: finest detail x1.36 over f/5.6; finest detail x1.30 over f/11" | Sharp depth 120, summary "about 120 ... a step of 17", Plan Step 17: agree, no restatement |
| f/8 kept within the error | UI run B (f/5.6 arm served f/8 round 2 frames: 0.909) | "f/8: f/5.6 no better; finest detail x1.30 over f/11"; `kept_within_error` true | as above |
| Another picked | replay (planted) | "f/7.1: finest detail x1.18 over f/8"; "f/5.6: finest detail x1.43 over f/8; f/11 x1.04, within the error and x3.9 the exposure" | restated readout and summary: unit test only (no real data gives a pick) |

The words are true to the rule. "no better" also covers a reading up to 10 % under the choice within the
error (pass 3's 0.88 is said "f/5.6 no better"); true, if mild. Running lines seen: "Comparing
apertures: 17 single RAWs at f/11", "Comparing apertures: reading the sweeps on this PC, 5 s",
"Calibrated".

## 6. Cost and limits (verdict: CONFIRMED)

+8 RAWs an arm, +16 a pass. The desktop asked for 17 positions 30 apart (f/5.6 59,865 to 60,346 about
busiest 60,094 + 11.5; f/11 59,852 to 60,332); `pass.aperture.plan` 34 RAWs, 115 s by the host's timing.
The lane's +49.6 s is the host's timing; rig day 12 ran 4.8 to 6.2 % over it, so about +52 s on the rig
(DERIVED). Limits: each arm is its own run under `SURVEY_TIMEOUT` 360 s; at the 4 s cap 17 x (4 + 1.55)
+ 1.5 = 96 s, under 90 % of it; with C1's cap the arm's longest shutter is `longest_fitting_s(17, 500,
360)` = 17.4 s. `MEASURE_TIMEOUT` 300 s against a reading of 4 to 18 s here. qf-survey's plan, deadline
and stall timer are untouched by the diff (`git diff 7258a2334 eeb6af09b` touches none of them) and its
tests pass (section 8).

## 7. The tests (verdict: CORRECTED; three tests added)

My own mutations of `aperture-check-cmd.rs`, each alone, the engine's tests run, the file written back
byte for byte (SHA-256 checked) ([mutate.py](qf-apcompare/mutate.py),
[mutate.txt](qf-apcompare/results/mutate.txt)):

| # | Mutation | Lane's tests | With the added tests |
| --- | --- | --- | --- |
| R1 | the frames' error four times too small (jackknife variance / 16) | **all pass** (exit 0) | `the_jackknife_variance_has_its_scale` fails (101) |
| R2 | the words read the tiles' error only | **all pass** (exit 0) | `the_words_read_the_frames_error` fails (101) |
| R3 | f/8 kept only when no arm reads above it | 2 fail (101) | |
| R4 | the jackknife refits with free ring widths | **all pass** (exit 0) | `the_jackknife_holds_the_ring_widths` fails (101) |

R1 matters most: the error decides whether f/8 stays, and nothing held its scale
(`the_frames_error_sees_a_sparse_arm` compares a ratio, which a scale slip keeps). Added to
`aperture-check-cmd-tests.rs`: an exact value of `jackknife_var`; a reading clear by the tiles' error
but inside the frames' error said "within the error"; the jackknife's refits keep the full fit's ring
widths.

## 8. Commands and exit codes

Environment (`cargo.sh`): `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`,
`CARGO_PROFILE_DEV_DEBUG=line-tables-only`, NASM on PATH, `--locked`, never `-q`, exit code written
before any filter; the quiet flag checked absent at every start. No speed measured: seconds quoted are
the engine's own or the host's timing.

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked --release -p strehl-cli --lib --no-run` (harness in) | 101, then 0 | first a harness syntax error; then "Compiling strehl-cli" |
| `replay.exe --ignored --exact aperture_check_cmd::replay::replay_powers` | 0 | 15 sources cached (10 series runs, pass 1's 110 long frames, two planted blurs, two butterfly stacks of 99) |
| `replay_jobs` on `jobs.jsonl` (301) and `jobs2.jsonl` (36) | 0, 0 | `out1.jsonl`, `out2.jsonl` |
| `cargo build --locked --release -p strehl-ui --bin strehl-ui` | 0 | "Compiling strehl-ui", SHA-256 `2326a502...` |
| `strehl-ui.exe --engine-worker aperture-check ...` (the equality control) | 0 | equal to the harness |
| `cargo test --locked -p strehl-cli --lib -- aperture_check_cmd` (lane's code, harness in) | 0 | 15 passed, 2 ignored (the harness) |
| `python -I mutate.py` (R1 to R4), then `mutate.py 1 2 4` with the added tests | 0, 0 | section 7 |
| `python -I apdrive.py <my strehl-ui> runA` / `runB` (`AP_ARM_MAP=560=2:800`) | 0, 0 | section 5, [ui-runs.json](qf-apcompare/ui/ui-runs.json) |
| `cargo test --locked -p strehl-cli --lib -- aperture_check_cmd` (final tree, harness out) | 0 | "Compiling strehl-cli"; 18 passed (the lane's 15 and the 3 added) |
| `rustfmt --check --edition 2024` on the two engine files | 0 | clean |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | 101 | the base's errors in `image_out.rs`, `merge_cmd.rs`, `measured-assembly.rs`, `focus-step-cmd.rs` and experiment sources; no line names `aperture-check` (as the lane found) |
| `cargo test --locked -p strehl-ui` | 0 | "Compiling strehl-ui"; 2037 passed, 0 failed, 65 ignored (qf-survey's tests in it) |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |

Scratch: the replay's powers cache (about 150 MB), the scratch desktops and their made-up keys, builds
and logs under `C:\strehl-scratch\impl\qf-review-apcompare\` were deleted after this record (section
11).

## 9. The lane's two questions

- **17 or 13 RAWs an arm: 17.** At the close-up 13 reads as steadily (0.793 to 0.812 against 0.792 to
  0.808) but with 80 to 99 tiles against 107 to 121 and a whole error up to 0.053 against 0.015. At life
  size 13 left one place one tile above the minimum (13 tiles) where 17 judged 15 and 16; 17 never did
  worse than the old nine. The cost is four RAWs an arm, about 25 s a pass. MEASURED.
- **Scale the focus-offset table with magnification: not for this fix.** At the close-up f/5.6's
  measured shift is +22 to +29 (rig passes +28, +29; table +11.5) and f/11's -17 to -22 (table -2.1), so
  the table is wrong there. But moving the arm's centre by -60 to +60 changed f/5.6's reading by 0.01
  (0.795 to 0.804 truncated; 0.793 to 0.812 for 13 at 30), and a pick restates the survey with the
  **measured** shift (its error 0.6 to 1.1 units, under the 3-unit test). Whether the guide frames or
  other users of the table need a magnification term is another question, not answered here. MEASURED
  (readings), VERIFIED by reading (`verdict`).

## 10. The rig run sheet (verdict: safe, CORRECTED expected readings)

Safe: every end of every step puts the host idle, the lamp off and the camera's plug cut, and step 5
restores the plan, exposure and lens (the pass fills the host's plan without Accept). Add, as rig day 12
did: a dead-man watcher started before the camera is powered and stopped by its id after the last plug
read; the test desktop's settings checked for no heating hold (`desktop_connected` false) before the
first pass; the passes run with the household still (the comparison is stillness-sensitive). It can
refute the fix: a pass leaving another aperture, f/11 not judged, or a large spread between passes. It
cannot show that a real gain would move the plan: that rests on the planted power check here.

Corrected expected readings (the sheet's came from the series' own f/8 as reference; the pass reads
against its survey, which read the series' frames 7 to 9 % lower here):

| Sheet's line | Corrected |
| --- | --- |
| f/5.6 `fine` 0.75 to 0.86 | **0.70 to 0.86** (replay against pass 1's survey 0.715 to 0.747; against the series 0.79 to 0.81) |
| f/11 judged, 0.78 to 0.88 | judged (100 or more tiles), **0.74 to 0.88** |
| "f/8: finest detail x1.2 over f/5.6; ... x1.1 to x1.3 over f/11" | **"f/8: finest detail x1.15 to x1.45 over f/5.6; finest detail x1.1 to x1.35 over f/11"** |
| f/5.6 within 0.05 between passes at one busiest position | keep; add: the refutation at 0.08 holds |
| `fine_error_frames` under 0.06 | keep (replay 0.002 to 0.015 on dense arms) |

## 11. What changed on this branch

- `crates/strehl-cli/src/aperture-check-cmd-tests.rs`: the three tests of section 7 (tests only).
- `docs/desktop-control.md`: the lane's paragraph rewrapped (one line ran to 114 columns); no words
  changed.
- This record and [qf-apcompare/](qf-apcompare/): the harness (not compiled in the product), job
  generators, mutation script, result tables, UI drivers (the lane's, pointed at this review's scratch;
  `aphost.py` takes `AP_ARM_MAP`).

## 12. For the root

- Ready for the rig pass with section 10's readings.
- Decide: the rule corner of section 3 (leave it, or require f/8 to be within the error of every arm
  clearly ahead).
- Know: across captures 35 to 60 minutes apart the reading drifted 7 to 9 %, inside the 10 % floor; the
  error does not carry drift. The reference's control passes on nonsense when its own error is huge
  (pre-existing).
