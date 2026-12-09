# Fix round 2026-12-09, exposure lane: expose the base for the body

**RIG REQUEST (exposure lane, 01:05, revised 01:30; for the root to relay to the rig lane):
request E1 under "Rig requests" below, after R2/R3. One 16-plane stack at closest focus on the
PLA part and the razor, every plane carrying three groups: base at 4x the calibration's base
(capped at 1/2 s; raise ISO for E1 only if the calibration's base is over 1/8 s), then the
calibration's base, then its short; ~24 GB on D:, ~5 min. It tests the fusion's hand-over when
the base clips part of the body, which nothing has tested (only glints, under 1.5 % pinned).
Plus two notes on the planned R2/R3 exposure-time series.**

**Status:** reported (lane fix-exposure-2026-12-09). Author-run; no independent review of this
lane's numbers yet. Code on main behind a default-off switch after the checks below; desktop not
installed; nothing deployed (no Pi change is needed).
**Worktree:** `C:\strehl-wt\exposure` on `fix/exposure`; scratch `C:\strehl-scratch\sw\exposure`.

## Answer in one paragraph

The calibration already exposes the base for the body: since 2026-11-27 its `accept` advice places
the body's brightest thousandth (highlights set aside) at 0.8 of full scale, and the highlight
groups carry what lies above. The audit's "6-8 stops under" is the median of clip-free tiles (the
review lane showed the selection bias) on stacks that mostly predate or ignore that rule: on the
weevils the rule would have given 2.3-3.6 stops more, on the butterfly and scarab -0.3 to +0.75
(DERIVED, `body_first_sim.py`). What remains is the body's own spread: letting 1 % of the body's
sites reach the fusion's hand-over gains 0-0.7 stops over `accept`, 3 % gains 0.3-1.3, 10 % gains
1-2.3, with highlight groups on every plane carrying 4-28 % of the lit area. At life size, time
is free of sway up to 1 s (MEASURED by the audit), so a stop more is about +0.05-0.1 of B3 kept by
one group (0.77 to 0.81-0.89), less after the merge's averaging (0.95 to 0.96-0.97 on the
butterfly). At closest focus time is a loss, not a gain: the model fitted to the audit's 1 s / 1/4
s ratio says +1 stop of time keeps 0.35-0.46 of B3 against 0.48-0.49 now, +2 stops 0.21-0.36;
the same stops from light give 0.52-0.66 and 0.55-0.79. **The lever at closest focus is light (R3),
and the planner's existing advice is unsafe there**: it places the body's top without regard to
sway, so on the close weevil it would advise about 3 s. Built: "Body first" (survey advice +
desktop row + default-off switch) and, under the same switch, a stillness hold on every
calibration-filled base.

## How the base exposure is chosen today (VERIFIED by reading, file:line on `dca4e743a`)

- **The Pi chooses nothing.** `strehl_capture::model::Plan` has no ISO/shutter/aperture; a stack
  runs at the camera's settings when Start arrives (`worker.rs` `Tier::BASE` with `shutter: None`;
  highlight groups restore the run's initial shutter). `exposure_problem` (`worker.rs:3683`) only
  requires M mode, fixed ISO and a timed shutter.
- **The desktop sets it** with `Command::Exposure {iso, shutter}` in three ways: by hand (the
  Exposure step's pickers), by clicking one of the calibration's advice rows (`capture-plan.rs`
  `advice_rows`), or when a finished calibration fills the exposure the owner has not held
  (`capture-measure.rs` `fill` -> `PlanIntent::UseAdvice`, applied in `capture-station.rs`; ISO kept,
  fallback 100).
- **The calibration's rule** (`strehl survey`, `survey-cmd.rs` `census`): two shutters per
  position (the camera's, capped at 1.3 s, and one 5 stops shorter); body = subject sites with
  highlights set aside (within 2 px of a site the short frame shows above 2x the body's p99);
  `body_top` = the brightest colour's p99.9; `accept`/`highlight_pass.base` = t_long x 0.8 /
  body_top; `short` = the census top with a stop of margin at 0.8; a ladder of up to two middle
  rungs where they bring 200+ highlight sites a plane over SNR 50 (N13/N15). Suggested:
  `highlight_pass` (groups every second plane) when the census top exceeds 2x the body top.
- **Test-shot guidance** (`capture-guide.rs`): advisory, the longest exposure whose brightest
  0.1 % stays at or below 0.9.
- **No sway limit is enforced anywhere.** The stillness check (`capture-stillness.rs`) computes
  "the longest exposure whose blur stays under a quarter pixel" and only displays it. Shutter caps
  exist only for the survey's own frames (1.3 s) and aperture arms (4 s).
- **What the fusion carries** (`highlight-fusion.rs`, VERIFIED by reading): a site takes the
  companion where the 8 x 8-photosite window max reaches 0.75 of the pin (smoothstep to 0.90), no
  inverse-variance weighting; ratio fitted on 8 x 8 cells with the base at 0.05-0.7 of full (100
  cells, refused beyond +-0.25 EV of commanded, or halves disagreeing by over 1 %, or a hand-over
  median outside 1 +- 0.03); shift registered with both sides clipped at 0.6 of the pin; N11
  rebuilds refused groups; companions every second plane are borrowed from the neighbouring plane.
  No limit on the clipped share. **Tested only on glints** (at most 1.45 % pinned, scarab ladder);
  no planted body-scale clipping test exists. Risks at body scale (ARGUED from the code): the
  replaced footprint takes the companion's noise; tone's `near_pin` sets aside quads at 0.95 of
  the unfused ceiling (white moved 0.63 stops when pinned went 1.12 -> 1.45 %); restoration
  refuses in-focus tiles with a merged sample over 0.8 of range; borrowed companions put a
  neighbouring focus into clipped body.

## Measurements and model

All on D:\StrehlCaptures, read only (archives restored to scratch, decoded with rawpy 0.27.0
through the audit's `common.decode`, deleted at once). Python 3.12, numpy 2.4.4, scipy 1.17.1.

### Headroom of the captured stacks (MEASURED, `exposure/headroom.py`)

Six base groups spread over each stack, member 0; "body" = the audit's reference tiles (these
are **selected against clipping**, review.md row 1, so the body rows are lower bounds; the frame
row is not selected). Fractions at +0 / +1 / +2 / +3 stops:

| Stack (base) | frame samples at the clip | body samples at the hand-over (0.75) | body inside the fusion's 8 x 8 footprint |
| --- | --- | --- | --- |
| Butterfly (1 s) | 0.17 % / 1.0 % / 5.1 % / 17 % | 0.01 % / 0.19 % / 1.6 % / 7.8 % | 0.05 % / 0.73 % / 6.2 % / 22 % |
| Scarab (2.5 s) | 0.04 % / 0.13 % / 0.70 % / 3.0 % | 0.00 % / 0.04 % / 0.11 % / 0.29 % | 0.03 % / 0.15 % / 0.40 % / 1.1 % |
| Weevil 2.83x (1/4 s) | 0.00 % / 0.00 % / 0.00 % / 0.01 % | 0.00 % / 0.01 % / 0.05 % / 0.28 % | 0.01 % / 0.13 % / 0.56 % / 2.1 % |
| Weevil 1x (1/4 s) | 0.00 % / 0.00 % / 0.00 % / 0.15 % | 0.00 % / 0.00 % / 0.06 % / 1.9 % | 0.01 % / 0.11 % / 0.81 % / 8.9 % |

The review lane's unselected lit-quad table (review.md row 1) is the better description of the
butterfly and scarab (+2 stops clips 12 % and 4.4 % of lit quads in some channel).

### What the calibration's rules would set (DERIVED, `exposure/body_first_sim.py`)

The survey's arithmetic re-run on the base frame at two in-focus planes (lit = quads above 16x the
frame's p5 green and 20 DN; highlights set aside approximately: within 2 px of a site over 2x its
colour's p99, from the base frame, not a short one). Stops over the capture's base for `accept`;
stops over `accept` for body first at a share of body sites at the hand-over, with the lit
footprint the fusion would hand to companions:

| Stack, plane | `accept` vs capture | 1 % | 3 % | 5 % | 10 % |
| --- | --- | --- | --- | --- | --- |
| Butterfly 37 / 58 | -0.32 / -0.32 | +0.67 (6.8 %) / +0.67 (3.8 %) | +1.33 (12 %) / +1.33 (8.5 %) | +1.67 (17 %) / +1.67 (12 %) | +2.33 (28 %) / +2.33 (25 %) |
| Scarab 61 / 108 | +0.75 / -0.08 | +0.33 (1.2 %) / +0.67 (3.1 %) | +0.67 (3.3 %) / +1.33 (8.7 %) | +1.00 (7.3 %) / +1.67 (14 %) | +1.33 (14 %) / +2.00 (20 %) |
| Weevil 2.83x 65 / 90 | +3.58 / +3.64 | 0 (1.0 %) / 0 (0.9 %) | +0.33 (4.4 %) / +0.33 (5.1 %) | +0.67 (12 %) / +0.33 (5.1 %) | +1.00 (19 %) / +1.00 (21 %) |
| Weevil 1x 46 / 86 | +2.45 / +2.34 | +0.33 (3.4 %) / +0.33 (3.6 %) | +0.67 (8.5 %) / +0.67 (8.5 %) | +0.67 / +0.67 | +1.00 (16 %) / +1.33 (25 %) |

Third-stop steps; the butterfly's set-aside misses its pinned sites (its p99 is over half of full),
so its rows are approximate. UNVERIFIED against a real `strehl survey` run on these subjects (no
survey frames exist for them).

### Gain model (DERIVED, `exposure/gain_model.py`, `results/gain-model.json`)

Per in-focus reference tile (audit capture lane): signal S, noise N, level L. Noise in contrast
units at +k stops = model(2^k L) + excess, model = (0.404 L + 1.334^2) / L^2 per sample in the
band's bins; excess = N - model (misregistration, G1/G2 imbalance), bounded two ways: fixed
(conservative) or scaling with the model (optimistic). Motion inside the exposure at closest
focus: vertical Gaussian blur whose variance grows as a random walk (a T) or as drift ((v T)^2),
fitted to the audit's MEASURED 1 s / 1/4 s B3 ratio 0.53 (check: predicts B2 0.74 / 0.78 against
the measured 0.71). Kept = m S'/(S' + N_k), S' = m S, m relative to the captured base. Medians of
B3 kept by one group (all tiles / darkest third), then "averaged" over the groups within half the
band's width (what a merge could reach):

| Subject (base) | now | +1 stop light | +2 stops light | +1 stop time | +2 stops time |
| --- | --- | --- | --- | --- | --- |
| Butterfly 1x (1 s) | 0.76-0.77 / 0.66-0.67; avg 0.95 | 0.81-0.87 / 0.72-0.81; avg 0.96-0.97 | 0.84-0.93 / 0.78-0.89; avg 0.97-0.99 | as light (no sway to 1 s; beyond 1 s UNVERIFIED) | as light, UNVERIFIED |
| Scarab (2.5 s) | 0.76-0.77 / 0.34-0.48; avg 0.83-0.86 | 0.84-0.87 / 0.53-0.67; avg 0.89-0.93 | 0.89-0.93 / 0.70-0.81; avg 0.93-0.96 | as light, UNVERIFIED past 1 s | as light, UNVERIFIED |
| Weevil 1x (1/4 s) | 0.77-0.80 / 0.31-0.64; avg 0.87-0.89 | 0.84-0.89 / 0.47-0.78; avg 0.92-0.94 | 0.88-0.94 / 0.64-0.88; avg 0.94-0.97 | as light | as light |
| Weevil 2.83x (1/4 s) | 0.48-0.49 / 0.17-0.22; avg 0.72-0.73 | 0.52-0.66 / 0.27-0.37; avg 0.78-0.85 | 0.55-0.79 / 0.40-0.55; avg 0.82-0.92 | **0.35-0.46** / 0.17-0.24; avg 0.56-0.62 | **0.21-0.36** / 0.14-0.21; avg 0.37-0.45 |

Read: at closest focus a longer exposure loses more to sway than it gains in noise, under either
motion law (random walk shown; drift is worse from +2). The review lane rates the audit's B3 ratio
UNSETTLED (its placebo reads 0.76) and B2's 0.71 (placebo 0.985) plausible; fitted to B2 instead,
the laws predict B3 0.45-0.51 for 1 s / 1/4 s and the closest-focus rows barely move (+1 stop of
time 0.34-0.49, +2 stops 0.16-0.34, against 0.48-0.49 now): the conclusion does not rest on the
B3 figure. More light is the lever there, and its
size depends on how much of the B3 "noise" is unshared signal (the excess bound: 0.55 against
0.79 at +2 stops). ISO does not help: the A7CR at ISO 100 is shot-noise limited at body levels
(read noise is 15 % of the variance at 24 DN, under 2 % at 300 DN; DERIVED from the profile).
Costs not in the table: time a plane (four exposures per group, plus every-plane highlight
groups), camera heat (drives drift, survey 2), and the replaced footprint (read at the old base's
noise, not worse, when its first highlight group is the old base on every plane).

## What was built (behind a default-off switch; no Pi change)

- **`strehl survey` advice `body_first`** (`crates/strehl-cli/src/survey-cmd.rs`,
  `body_first_advice`): the longest offered shutter 0.6-2 stops over `accept` whose base puts at
  most 1 % of the body's sites (pooled colours, highlights set aside) at or over the fusion's
  hand-over (0.75); highlight groups on every plane, first rung `accept`, then the two shortest of
  the suggested highlight shutters (three rungs at most, as the host's N13 ladder takes); body
  share and pinned share, and exposure seconds a plane against the suggested plan. Additive JSON
  (absent when no shutter qualifies); existing advice unchanged. Tests
  `body_first_gives_a_dark_body_two_stops`, `body_first_stops_where_too_much_of_the_body_would_clip`,
  `body_first_rungs_are_accept_then_the_shortest`, `census_offers_body_first_only_with_room`.
- **Desktop, by hand** (`capture-plan.rs` `body_first_row`): a "Body first" row under "From the
  calibration", never the suggested one: base, groups on every plane, stops more light on the
  body, the share read from the old base's group, seconds a plane against the suggestion; held by
  the stillness check (`body_first_choice`); before the check it says "Check stillness first"; with
  no room it says why and offers nothing. Square ruled row like the others (owner's UI taste).
- **Desktop, automatic** (`capture-measure.rs` `fill_with`, switch "Body first when a calibration
  fills the exposure", **off by default**, session-only like guide frames): when on and the
  stillness check has run, the calibration fills the body-first exposure; and **every** filled
  base is held to the stillness check's longest still exposure, with the stops of light it is
  short said in the readout (closest focus: the advice's ~3 s would be held, e.g. to 1/4 s). Off
  is the old `fill` exactly (tested). `PlanIntent::UseAdvice` gained `every` (2 everywhere it was
  implicit before).
- Tests `body_first_is_held_by_the_stillness_check`, `body_first_fills_only_after_the_stillness_check`.
- The capture fixture's survey (`capture-fixture.rs` `survey_result`) carries a `body_first` block so
  `--capture-fixture plan+survey` shows the row (screenshot inspected at 1440 x 1900, debug build:
  the row sits under "Accept specks" in the same ruled column, the switch below it; VERIFIED by
  looking).

### Checks (commit `d436a7c88` on `fix/exposure`)

- `cargo test --locked -p strehl-ui` (bin): 1701 passed, 57 ignored, 0 failed (VERIFIED).
- `cargo test --locked -p strehl-cli --lib survey`: 18 passed (4 new). The whole lib: 501 passed,
  13 failed, all private-corpus or independent-input tests (`gatefloor` native probes, M194f/g
  bridges) that fail without their environment, none touching the survey (VERIFIED from the log;
  their retained temp folders from this run deleted).
- `cargo clippy -p strehl-ui --all-targets --no-deps -- -D warnings`: clean. `strehl-cli`: 37
  errors, all in files this lane did not touch (`image_out.rs`, `merge_cmd.rs`,
  `measured-assembly.rs`, `focus-step-cmd.rs`, experiment sources); none in `survey-cmd*.rs`
  (VERIFIED by file list; the toolchain's newer lints, pre-existing).
- `cargo fmt -p strehl-ui -- --check` clean; `fmt-mine.py` on the two survey files: 0 hunks in
  this lane's changes.
- `scripts/check-defaults.py`: 1 failure (the existing off quality switch), no new switch: the
  body-first switch is a desktop session toggle, not an environment variable.
- Byte-freeze: `cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze` under
  `render.lock` (01:56-01:57): 5 passed (VERIFIED; the change touches no render path).
- Smoothness, **probe under load** (not a gate: no host-quiet window tonight; other lanes' cargo,
  rustc and a strehl render running, CPU 34-74 % at the runs): `scripts/check-smoothness.py run
  --capture-fixture plan+survey --size 1440x1900`, release builds base `31cb6fc3e` and cand
  `d436a7c88`, order A B B A. The plan view has no scripted input target (scrub/photo phases
  INVALID), so the comparison is the per-frame CPU of drawing the plan with and without the row
  (stages from `trace.json`): update p50 / p95 base 0.89 / 3.38 and 1.03 / 3.61 ms, cand 0.92 / 2.77
  and 0.87 / 1.96 ms; tessellate p50 0.17 / 0.21 base, 0.18 / 0.15 cand (MEASURED, no difference
  above the run-to-run spread). A quiet-host gate run is owed (`compare` on a fixture with an input
  target in the Exposure step does not exist; the plan's row is static text and one toggle).


Candidate default: **none yet.** The switch stays off until E1 shows the hand-over clean at body
scale and the review lane checks it. The stillness hold is the part most worth turning on (it only
ever shortens an advised base that the check measured as blurring); its own evidence is the audit's
closest-focus ratio and R2/R3 tonight.

## Rig requests

### E1: one stack, two base exposures at the same focus (proves the hand-over at body scale)

Priority after R2/R3. Answers the review lane's ask (score the hand-over region, every-plane
companions), which no existing stack can.

- **Subject and framing:** the owner's staging (matte black PLA part with print lines, razor
  blade on the right), closest focus, f/8 (the current default aperture) unless the rig lane's R1
  sweep shows another aperture is now the default. Camera warmed as for R2.
- **Calibration first** (the desktop's one-button calibration, as the rig lane runs it anyway):
  record its advice JSON (`accept` / `highlight_pass` / `ladder` / new builds' `body_first`
  shutters, body levels, census top). Call its base shutter **T_cal** and its short (highlight)
  shutter **T_short**.
- **ISO for E1 only:** if T_cal is over 1/8 s, raise ISO until it is 1/8 s or shorter (E1 tests
  the fusion's hand-over, not noise; it keeps sway inside the exposure small).
- **The stack:** 16 planes through the razor edge and the PLA surface at the calibration's step
  (or 13 units if none), four-shot, light unchanged. **Base shutter T_hi = the camera's setting
  nearest 4 x T_cal, capped at 1/2 s.** Highlight ladder on **every** plane
  (`highlight.every = 1`): rung 1 = **T_cal**, rung 2 = **T_short** (`shorter`/`shortest` as the
  host's N13 ladder takes them; react may stay on). Error correction on as usual.
- **Why one stack:** every plane holds the old base (T_cal) and a base 2 stops brighter at the
  same focus within seconds, so the lane renders both arms from the same capture (arm A: T_cal as
  base, T_short as tier; arm B: T_hi base with the ladder), compares B3 signal and noise on the PLA
  print lines, and scores the hand-over region on the razor and the PLA's bright edges.
- **Disk and time:** 16 planes x 3 groups x 4 RAWs = 192 RAWs, about 24 GB on receipt (about 123
  MB a RAW); about 4-6 minutes. Desktop not stacking during it. The lane reads it read-only.
- **How it is read:** (1) per plane, the audit's shared unit (`capture/bands.py`) on the T_hi base
  group and on the T_cal group at the same tiles, B1-B3 signal and noise, unclipped tiles only:
  the measured SNR gain of +2 stops against the model's 4x (the excess-noise bound); (2) two renders
  from one isolated copy of the stack journal (arm A: T_cal relabelled base, T_short its tier;
  arm B: as captured), each under `render.lock` with `STREHL_WARPMAP` / `STREHL_CACHE_DIR` in
  scratch, same build; (3) on the masters: B3 kept on the PLA print lines (dark and mid tones), the
  hand-over band (sites whose B window max lies between 0.6 and 0.95 of the pin) for seams, colour
  shifts and a step in level against arm A, the razor's glint and edge at native crops with one
  display transform, the fusion's ratio and hand-over reports, tone's white placement and
  restoration's refused tiles. Controls first: arm A against itself (two renders, bytes equal),
  and a planted 3 % ratio error on arm B's rung (must show as a step in the hand-over band).

### Notes on the planned R2/R3 exposure-time series

- Keep ISO 100 and the light fixed across 1/8, 1/4, 1/2 and 1 s, so the series measures signal
  against noise (2x photons per step) and sway inside the exposure together; the lane fits both
  against `gain_model.py`'s random-walk and drift laws.
- Record the calibration's advice for the same framing (T_cal, T_short, body top) and, if the
  desktop is up, the stillness check's longest still exposure, so the hold can be compared with
  what the series measures.

**Status of the requests:** written; not yet run (the rig lane owns the rig after 02:30).

## Not settled

- Whether the fusion's hand-over is clean when it carries body, not glints (E1).
- Sway inside 1/4 s itself at closest focus, and the motion law (R2); past 1 s at life size.
- The excess B3 noise (unshared signal) bounds the closest-focus gain from light by 0.55 to 0.79
  at +2 stops; R3 measures it.
- The stillness check's quarter-pixel limit reads live view, which reads vertical motion about
  2x the frozen RAWs (memory of 2026-11-25), so the hold is conservative; not calibrated against
  RAW sway.
- Tone's white placement and restoration's tile refusal with several percent of the body fused
  (ARGUED risks, E1 renders both arms).

## Files

- `exposure/headroom.py`, `exposure/body_first_sim.py`, `exposure/gain_model.py`
- `exposure/results/*-headroom.json`, `*-body-first-sim.json`, `gain-model.json` (and logs)
