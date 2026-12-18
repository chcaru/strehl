# Review of lane qf-cutoff (Q16): a steady restoration cutoff

Reviewer `qf-review-cutoff`, worktree `C:\strehl-scratch\impl\wt\qf-review-cutoff`, branch
`impl/qf-review-cutoff`, based on the lane's head `3fcfe958e` (code `eb1d99a44`, base main `f145d884d`).
Scripts in [qf-cutoff/scripts/](qf-cutoff/scripts/), small tables in
[qf-cutoff/results/](qf-cutoff/results/), crops in [qf-cutoff/owner-pairs/](qf-cutoff/owner-pairs/).
Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. No rig, Pi, installed build or owner file was
touched; no timing was taken. Night 11's captures and the day 12 aperture series were read in place and
never written.

## The two answers

- **Safe to merge as off: yes.** Off is the base byte for byte on the GPU fold (night 11's close-up, my
  own builds of both) and on the CPU fold (a single-shot stack restored on a stored cutoff, the only CPU
  case this machine can hold); the logs and saved state differ only by timings and keys built from the
  binary's hash. Merge it as off, not offered in the desktop.
- **Should it ever go on: only if** the rule is narrowed and today's strength is held ("What would have
  to be true", below). As built, no: the cutoff it picks at the close-up is about right, but it ties a
  better cutoff to a harder restoration the owner did not ask for, and it writes the green-gold scarab
  unrestored.

In short: the off path is today's build (proved on both folds; a four-shot CPU fold cannot run on this
machine under the round's memory rule whatever the plane count, so the CPU proof is on a single-shot
stack that runs the same cutoff code). One defect in the added report fields (`fit=green` twice) is
fixed; one rule (the short-stack guard) has no test. The cutoff the rule picks at the close-up is the
better one: single RAWs at f/8 read the lens's green cutoff at 0.438 (0.426-0.446), with f/11 as the
physics control, against today's 0.460 and green's own 0.428. Its harder restoration does not touch
smooth areas or the ground at all; it adds 9-14 % lift on textured detail, which I cannot see at native
or twice scale.

## Part 1: is it safe to merge as off?

### The off path by reading (VERIFIED, `git diff f145d884d..3fcfe958e -- crates`)

With `STREHL_RESTORE_STEADY_CUTOFF` unset, empty or `off`, `steady::on()` is false, so:

- `screening == candidate`: the screen is computed under the same condition as before, from the same
  arguments (`fits[1].0`, `joint`, the same spectra, `effective_tiles(&fit_powers)`). It moved from a
  closure in the call to a local before it; neither `gear_rules::cutoff_check` nor `gear_rules::screen`
  prints or writes, so the move changes no output and no order of log lines.
- `found` is `None`: `choose_cutoffs_steady(.., None)` takes no new branch (the new `if let Some(found)`
  is skipped, the short path's added `steady.is_none() &&` is true). No "steady cutoff" line, no added
  token, `with_fields` is never called, and `not_applied` takes its old call.
- The store is written only by the old `store_fit` calls, the choices file only by the old `pin_choice`.
  The new `steady_cutoffs` writes neither and is unreachable when off. Nothing new is read.
- A typo in the new switch (`1`, `ON`, `yes`) makes the restoration "NOT APPLIED"; the base ignores the
  variable. That is the project's usual switch behaviour, reachable only by setting it.

### Identity proofs (renders)

All renders by [scripts/render.py](qf-cutoff/scripts/render.py) (the lane's driver: the desktop's
environment, a fresh private cache, the round's memory switches, a ticket, the lock, 33 GB and the owner
away, a watchdog under 10 GB; available memory every 2 s to `memory.tsv`), queued by
[queue1.sh](qf-cutoff/scripts/queue1.sh) and [queue2.sh](qf-cutoff/scripts/queue2.sh); rows in
[results/renders.txt](qf-cutoff/results/renders.txt). Every capture's listing (names, sizes, write
times) was equal before and after. MEASURED:

| Stack | Fold | Base (`strehl-base.exe`, `f1da6eed...`) | Lane at `5fcf29416`, switch unset (`95789f76...`) | Note |
| --- | --- | --- | --- | --- |
| night 11's close-up (`product\stack-1797591159745-115392`, 64 four-shot planes), the lane's full-stack map copied in | GPU | `9c4616c75715be06...` | `9c4616c75715be06...` | = the lane's base and the hunt's `n11-decode8`. Restored on the joint 0.460; the screen fails, so the store is not written: the real "fails the screen" case the rule changes |
| the same, planes 0-15 (`STREHL_FRAME_PARITY=0-15`) | CPU | STOPPED by the watchdog, 9.8 GB, at the first plane's fold | not run | see below |
| day 12 round 1 f/8 (`aperture\r1-f800-stack-1797628965076-115392`, 33 single-shot planes), `STREHL_OPTICAL_RESTORE=on`, the store seeded with the lane's read-only copy of the owner's store | CPU | `cf834b7f1d7e8e87...` | `cf834b7f1d7e8e87...` | Restored on the stored 0.436 (fitted 0.900, 9 tiles): the screen, `choose_cutoffs_steady(.., None)` and the stand-in reader all ran on the CPU fold. The store after each render equals the seed byte for byte; no choices file |

**Why no four-shot CPU fold** (MEASURED,
[results/cu16-base-cpu-memory.tsv](qf-cutoff/results/cu16-base-cpu-memory.tsv)): with 16 planes and the
alignment map copied in, available memory held 23.7-24.8 GB through decoding and the member plans
(seconds 0-70), then fell to 9.8 GB within 6 s as the first plane's fold began (log: `fold
state=finished` for plane 0, then `focus ... level=1`). The CPU fold's first allocations need about 14
GB beyond what was already in use, whatever the plane count; the lane's four tries (whole stacks and a
half) stopped the same way. On this machine, with about 30 GB held by other work, a four-shot CPU fold
cannot finish under the 10 GB stop. The single-shot stack runs the same code after the fold; the fold's
own pixels are the part not covered (ARGUED: the changed code reads no fold state and runs after the
fold on both paths).

### The report fields and saved state

- **Off:** no field is added (above). MEASURED with [scripts/logdiff.py](qf-cutoff/scripts/logdiff.py)
  (lines as multisets, after removing the build line, timestamps, timings, file-cache counts and
  progress counters that follow thread order;
  [results/logdiff-cu.txt](qf-cutoff/results/logdiff-cu.txt),
  [logdiff-ss.txt](qf-cutoff/results/logdiff-ss.txt)): on the close-up 2 429 lines compared, the only
  difference is the GPU's free memory (27 629 against 27 631 MB); on the single-shot CPU pair 1 665
  lines, none differ. The restoration's own lines (`optical restore :`, `detail :`,
  `event=optical-restore`) are equal in order in both pairs. The caches hold the same files with the
  same contents, except the journals keyed on the binary's hash (rule 52), whose keys differ as they
  must; the highlight report differs only in its `seconds` fields.
- **On:** every existing token keeps its place and value; the added tokens follow (`steady=on
  cutoff_from=... own=... screen=... n_eff=... [rise= budget= rise_within=]`), on the not-restored line
  after `plain=`. The desktop's parser (`crates/strehl-ui/src/pipeline.rs`: `field()` takes the first
  `key=value` match; `OpticalRestore::parse` reads `state`, `cutoff`, `from`, `from_focus`, `focus`,
  `reason`, `plain`; `RestoreTiles::parse` reads `tiles`, `planned`, `hot`, `glints`; and `check`) reads
  none of the added keys, and none collides with an existing key (`cutoff_from` is not `from`). VERIFIED
  by reading.
- **The duplicate `fit=green` (the lane's attack 8): fixed**, `5fcf29416`. On green's branch the event
  already carries `fit=green` (`Used::of_event` reads it there) and the added tokens repeated it. They
  now say only `cutoff_from=fitted` there; `fit=joint` is still added when the joint fit is used, where
  the event has no `fit=`. The report test asserts one `fit=` token on the restored event. The change is
  inside `Report::tokens`, which runs only with the switch on. The log line naming the effective tiles
  twice is cosmetic and left.
- **Saved state** (rules 52, 56): no new file, field or key, off or on. VERIFIED by reading.

### Builds, tests, mutants (VERIFIED)

The round's lean environment, NASM on `PATH`. Logs in `C:\strehl-scratch\impl\qf-review-cutoff\logs\`.

| Command | Exit | Reading |
| --- | --- | --- |
| `cargo build --release --locked -p strehl-cli --bin strehl` at `3fcfe958e` | 0 | "Compiling strehl-cli"; `strehl 0.1.0-alpha.6 (3fcfe958ee9d)`, SHA-256 `979da658...` |
| the same with the lane's diff reversed in the working tree (`git apply -R`, so the base's sources; then `git checkout HEAD -- crates scripts/check-defaults.py`, tree clean) | 0 | "Compiling strehl-cli"; `strehl-base.exe` SHA-256 `f1da6eed...`. The string `STREHL_RESTORE_STEADY_CUTOFF` is absent from it (and from the lane's own base binary), present in the lane's |
| the same at my head `5fcf29416` | 0 | "Compiling strehl-cli"; `strehl 0.1.0-alpha.6 (5fcf294169f0)`, SHA-256 `95789f76...` (`strehl-lane.exe`, every lane arm below) |
| `cargo test --locked -p strehl-cli --lib -- optical_restore short_rules ui_progress steady gear_rules`, at `3fcfe958e` and at `5fcf29416` | 0, 0 | "Compiling strehl-cli" each time; 83 passed, 0 failed each time |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | 101 | 33 findings, none in `optical-restore.rs`, `restore-short.rs`, `restore-steady.rs` or `ui-progress.rs` (the pre-existing set the lane recorded) |
| `rustfmt --edition 2024 --check crates/strehl-cli/src/merge_cmd/restore-steady.rs` | 0 | |
| `python -I scripts/check-defaults.py` | 1 | 14 undeclared, all pre-existing; the base's registry run on this tree reads 15 (the 15th is this switch), so the lane's declaration covers it |

Mutants ([scripts/mutants.py](qf-cutoff/scripts/mutants.py),
[results/mutants-summary.txt](qf-cutoff/results/mutants-summary.txt)): each replaces one exact text,
runs the five test groups (strehl-cli compiled every time) and restores the file (tree clean after). m1
and m2 repeat the lane's controls; m3 to m7 are mine.

| Mutant | Exit | Tests that failed |
| --- | --- | --- |
| m1 the rule disabled (`&& black_box(false)` on its branch) | 101 | `a_failed_channel_cannot_lift_the_joint_cutoff`, `a_stored_fit_from_another_focus_band_is_not_borrowed` |
| m2 the rule forced onto passing fits | 101 | `a_passing_fit_is_unchanged` |
| m3 green's own fit before the stored fit in `decide` | 101 | `the_order_is_passing_fit_then_stored_then_green_then_none`, `a_failed_channel_cannot_lift_the_joint_cutoff` |
| m4 the band rule broken: `stand_in` (16 000 units, unscreened) for `stand_in_screened` | 101 | `a_stored_fit_from_another_focus_band_is_not_borrowed` |
| m5 green's branch restores on the joint fit (the lift back) | 101 | `a_failed_channel_cannot_lift_the_joint_cutoff` |
| m6 the short-stack guard removed (`steady.is_none() &&`) | **0** | **none** |
| m7 green's ceiling test at the grid's end only | 101 | `each_channel_is_tested_on_its_own` |

m6 survives: no test covers "a short stack never takes the long path's stand-in under the switch". The
guard is reachable only with `STREHL_RESTORE_SHORT_STAND_IN=on` (off, not offered), so a test would have
to set a process-wide variable. A gap, not a defect; not fixed.

## Part 2: is the design right?

### Which cutoff is nearer the truth at the close-up (attack 1, the brief's point a)

**Green's own 0.428 (and the stored 0.436) is nearer than today's joint 0.460. The lens's green cutoff
at f/8 at this magnification reads 0.43 to 0.44.** Three independent lines:

1. **Single RAWs of day 12's aperture series** (MEASURED, read-only;
   [scripts/raw_band.py](qf-cutoff/scripts/raw_band.py), [bandlib.py](qf-cutoff/scripts/bandlib.py),
   [snr_ci.py](qf-cutoff/scripts/snr_ci.py), [snr_model.py](qf-cutoff/scripts/snr_model.py)). Every f/8
   and f/11 RAW (33 positions x 2 rounds each) restored from its archive into scratch, decoded with
   rawpy (the copy inside the context; 9 564 x 6 376, black 512, white 16 383, RGGB as `[[0,1],[3,2]]`),
   deleted. Green on its quincunx, only the lines within 2 bins of each axis (there the folded term
   comes from a radius of at least 0.488, past any cutoff here), Hann window, 256 px tiles on the lit
   subject (474 of 888 by level and variance in the first frame). Noise debiased by the cross-spectrum
   of two exposures, each tile's translation removed (phase-correlation peak, then the fitted linear
   phase). Each tile at its best focus (the round 1 adjacent pair with most power at 0.10-0.20); tiles
   with any raw value at 15 000 DN or more dropped; tiles kept at selection signal-to-noise 1 or more
   (112 at f/8, 137 at f/11). Pairs: `rr` round 1 against round 2 at one position (minutes apart), `adj`
   round 1 at positions p and p+1 (the engine's reference is such a pair).

   Signal-to-noise per RAW, pooled over the tiles
   ([results/snr-f800.json](qf-cutoff/results/snr-f800.json),
   [snr-f1100.json](qf-cutoff/results/snr-f1100.json)):

   | cycles/px | 0.315 | 0.335 | 0.355 | 0.375 | 0.395 | 0.415 | 0.435 | 0.455 |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | f/8 rr | 1.83 | 0.95 | 0.46 | 0.15 | 0.081 | 0.062 | 0.016 | 0.006 |
   | f/8 adj | 1.96 | 1.14 | 0.47 | 0.14 | 0.024 | -0.011 | -0.016 | -0.010 |
   | f/11 rr | 0.030 | 0.060 | 0.005 | 0.037 | 0.016 | 0.043 | 0.050 | 0.055 |
   | f/8 placebo (different tiles) | -0.008 | -0.026 | 0.018 | -0.006 | -0.015 | 0.017 | 0.002 | -0.005 |

   (f/11 rr below its end: 1.49 at 0.255, 0.35 at 0.275, 0.14 at 0.295.)

   **Controls first.** (i) The placebo reads zero within +-0.05 in every bin. (ii) The planted control
   ([scripts/planted.py](qf-cutoff/scripts/planted.py),
   [results/planted-hi.json](qf-cutoff/results/planted-hi.json)): textures through a known cutoff, two
   noise draws, a sub-pixel shift, the same masking and estimator; the cube-root zero returns 0.405 /
   0.420 / 0.460 / 0.500 for planted 0.400 / 0.428 / 0.460 / 0.500 (power f^-2, high signal). At the
   RAWs' level ([results/planted-110.json](qf-cutoff/results/planted-110.json)) the engine's fit on a
   threshold-free average cannot recover it, so the readings below fit the whole roll-off with its
   uncertainty. (iii) **f/11 is the null band and the physics control, and it caught a defect in the
   plain reading:** past f/11's band `rr` still reads 0.03-0.08 (a pattern tied to the sensor position,
   common to two RAWs of one position; the placebo cannot see it). So a threshold "band end" from these
   RAWs is not sound below a signal-to-noise of about 0.08: on f/8 it puts the visible end at 0.40-0.42,
   which excludes neither value.

   **The roll-off's shape separates them.** The engine's single-wavelength model plus a floor for that
   pattern, `s(f) = A f^-alpha [MTF_diff(f / fc) sinc f]^2 + floor`, fitted to the per-bin
   signal-to-noise over 0.20-0.47 (27 bins, weights from a 300-draw bootstrap over tiles;
   [results/snr-model.json](qf-cutoff/results/snr-model.json)):

   | Aperture, pair | fc (best) | delta chi2 < 1 | delta chi2 < 4 | chi2 best / at 0.428 / at 0.460 |
   | --- | --- | --- | --- | --- |
   | f/8 rr | **0.438** | 0.426-0.446 | 0.418-0.462 | 10.9 / 11.9 / 14.2 |
   | f/8 adj | **0.430** | 0.430-0.434 | 0.426-0.442 | 14.3 / 15.6 / 27.3 |
   | f/11 rr | 0.322 | 0.318-0.330 | 0.310-0.338 | 13.1 |
   | f/11 adj | 0.318 | 0.314-0.322 | 0.306-0.334 | 22.0 |

   The physics control passes: f/8 over f/11 is 1.36 (rr) and 1.35 (adj), against 1.375 for the nominal
   8 and 11 (1.414 for an exact stop); f/11 scaled up gives 0.437-0.455 for f/8. With the floor forced
   to zero, f/8 rr reads 0.450 (0.442-0.462): ignoring the pattern is what makes a naive fit read high.
   `adj` carries a 15-unit focus mismatch inside each pair and reads a little lower, as the engine's
   reference would.

2. **The store's well-determined fits of this gear** (VERIFIED from the lane's copy of the owner's
   store, `owner-store-20261212.json`, opened read-only): screened, passing fits at f/8 of 0.464 at
   focus 56 270 (20.4 effective tiles) and 0.436 at 59 814 (54.4 effective tiles, another subject).
   Their line gives 0.430 at the close-up's 60 536 (DERIVED, linear in focus). The unscreened 10- and
   13-tile fits at 56 490 (0.452, 0.476) scatter +-0.012 about that line.

3. **The lane's own renders:** green's own fit 0.428 / 0.440 / 0.428 (full, even, odd); the joint 0.460
   is lifted by a blue fit of 0.764 with no zero inside the window (VERIFIED from its logs).

So 0.460 sits at the top of the single RAWs' two-sigma range and 7 % above the store's line; 0.428 is
inside the one-sigma range and on the line. ARGUED limit: the single RAWs carry no four-shot member
misregistration and no gather, which the engine's reference does and which pull its fit lower (the
code's own note), so the lens may sit a little above what the engine's estimator reads; not as high as
0.460. One framing, one subject (day 12 at 59 902 to 60 382, the close-up at 60 536).

**Is green's own fit at 2.5-4.9 effective tiles biased?** Not shown: the halves' 0.440 / 0.428 against
the full stack's 0.428 move in no consistent direction, and the store's few-tile fits scatter both ways.
It is noisy. What does bias it low is blur the model omits: the planted control with an extra 0.5 px
Gaussian reads 0.452 for a planted 0.460 and 0.412 for 0.428 (cube-root zero 0.442 and 0.406), and
green's own test still passes it
([results/planted-hi-blur0.5.json](qf-cutoff/results/planted-hi-blur0.5.json)). That is the plant the
lane's attack 4 asked for: a channel that passes both tests and is still wrong, low, and so restored
harder.

The unrestored half masters (`c-nr-even` against `c-nr-odd`;
[scripts/master_band.py](qf-cutoff/scripts/master_band.py),
[results/master-band-clip03.json](qf-cutoff/results/master-band-clip03.json),
[master-band.json](qf-cutoff/results/master-band.json)) are not a sound estimator here: the model fits
them only with alpha at its grid end (3.2), they carry a pattern into the null band (0.55-0.70 reads
0.02-0.07), and few unclipped tiles remain (5 to 13). Recorded, not used.

### The harder restoration (attack 2, the brief's point b)

MEASURED on the lane's kept close-up masters (full stack, one map: `c-nr-full` unrestored, `c-off-full`
joint 0.460, `c-on-full` green 0.428; [scripts/master_grain.py](qf-cutoff/scripts/master_grain.py),
[results/grain-full.json](qf-cutoff/results/grain-full.json)). 128 px tiles; median amplitude gain over
the unrestored by band; grain = standard deviation of display-coded green minus its 2 px Gaussian (the
lane's display transform):

| Tiles | 0.10-0.25 off / on | 0.25-0.35 off / on | 0.35-0.43 off / on | 0.43-0.50 off / on | grain, codes: unrestored / off / on |
| --- | --- | --- | --- | --- | --- |
| ground (1 499) | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 0.106 / 0.108 / 0.108 |
| smooth, lit (514) | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 1.000 | 0.086 / 0.086 / 0.086 |
| textured (343) | 1.26 / 1.29 | 1.49 / 1.68 | 1.77 / 1.99 | 0.92 / 0.96 | 1.72 / 2.01 / 2.05 |

- **Smooth areas and the ground do not change**: the gate holds them, so the "designed rise x6.45
  against x1.70" does not reach the places where grain would show. The over-budget rise is not a grain
  cost on smooth areas.
- **On textured tiles the switch lifts 0.25-0.43 cycles/px by another 9 to 14 %** in amplitude;
  high-pass energy in display codes rises 2 %. The lane saw no difference at native scale; I see none at
  twice scale either
  ([owner-pairs/closeup-most-changed-2x-off-on-unrestored-x3552-y4896-192px.png](qf-cutoff/owner-pairs/closeup-most-changed-2x-off-on-unrestored-x3552-y4896-192px.png):
  the lane's most-changed window, 192 px with each pixel repeated 2 x 2, panels off | on | restoration
  off). ARGUED (my inspection).
- The cost is therefore not grain; it is that the strength the owner prefers moves. The budget already
  fails open on this stack today ("even the widest target exceeds the budget, so it is used") and the
  switch moves it further. **A steady cutoff should come with a strength hold**: when the cutoff
  changes, keep the designed rise (or the fine-band gain) at today's, so a better cutoff does not become
  a harder picture by accident.

### Unrestored against borrowed on the scarab (attack 9, the brief's point c)

The lane's "the borrowed 0.768 over-restores" rests on more than a model, but on unscreened records
(VERIFIED from the store copy): in the scarab's band (23 023) the store holds an unscreened f/5.6 fit of
0.876 at 22 667 and an unscreened f/8 fit of 0.632 at 22 657 (another stack); 0.632 x 8 / 5.6 = 0.90
(DERIVED; the f/8 to f/11 control above shows aperture scaling holds on this lens to about 3 %). Two
independent measurements in the band put the scarab's cutoff at 0.88-0.90, as its own fits at the 0.900
ceiling suggest; the borrowed 0.768 (focus 16 120, another magnification) is 13-15 % low, so it restores
harder than the lens warrants. Caveat: the f/5.6 record at 58 375 (0.852) does not fit the same scaling
(0.464 x 1.43 = 0.66), so one unscreened record alone is not to be trusted; here two agree.

Whether unrestored or borrowed is better is not shown: they differ by a mean of 1.0 display code at the
most-changed window (the lane's pair). Writing a published picture unrestored is a visible policy change
for a faint effect; I would not do it under this switch.

### The lane's other attack points

| # | Point | Verdict |
| --- | --- | --- |
| 3 | A passing fit is left alone though blue fails its own test (product: joint 0.460, green 0.440, blue 0.552 with no zero) | Valid. The screen does not test blue, so "a failed channel cannot lift the cutoff" holds only when the screen fails. A consistent rule drops a failing channel from the joint fit always; that changes every product render (0.460 to about 0.44), so an owner pair first. |
| 4 | Green's own test is two thresholds | The plant above (extra blur) passes both and reads low. The test cannot see a low bias, which is the direction that over-restores. |
| 5 | A stored fit of another subject 721 units away before this stack's own green | Right order: the stored 0.436 rests on 54.4 effective tiles, this stack's green on 4.5; they agree within 2 %, and both sit on the store's line. |
| 6 | No pin per capture | A gap against Q16's own aim. For honest comparisons between renders, `STREHL_OPTICAL_RESTORE_CUTOFF=r,g,b` already pins a cutoff exactly with no new switch, so the switch is not needed as a comparison tool; its report fields are what is new. |
| 7 | Rule 52 and the store | Agree: leave. |
| 8 | `fit=green` twice | Fixed (above). |
| 10 | CPU fold argued | Now measured on the CPU fold with a single-shot stack that runs the restoration (identical); the four-shot CPU fold cannot be held on this machine (above). The fold-side ARGUED claim stands and is the same for every lane's CPU proof here. |

### What would have to be true to turn it on, and a rule I would rather build

To recommend it on: (1) the cutoff it picks shown nearer the truth on a second subject at the close-up
(shown here for one framing); (2) the owner's strength kept, so the change is invisible, or the owner's
word on a pair at his settings showing the harder lift; (3) a better outcome than "unrestored" for
stacks with no screened fit in their band, or the owner's word that unrestored is what he wants for
them; (4) the CPU-fold identity on a four-shot stack that reaches the restoration (done here only for a
single-shot stack; a four-shot pair needs a machine with about 14 GB more free); (5) a test for the
short-stack guard.

A rule that would serve the owner better, behind its own switch:

- keep the lane's two refusals: never borrow across focus bands, never read an unscreened record;
- never let a channel that fails its own test lift the joint fit, whether or not the screen passes
  (refit without it; green's own fit when only green stands);
- **hold today's strength**: choose the Wiener target so the designed rise equals what the old cutoff
  would have given, so a better cutoff moves where the lift ends, not how much there is;
- where nothing stands, prefer a screened fit of the same lens in the band at another aperture, scaled
  by the f-number ratio (the scarab would restore near 0.90), before writing a published picture
  unrestored.

## What I changed

- `5fcf29416`: one `fit=` token per event under the switch (above). On-path only. Nothing else in
  product code.
- This record, its scripts, tables and one crop.

## Kept and deleted

- **Deleted** (one explicit folder or file each, after the numbers above were recorded): my five render folders
  (2.8 GB), the two spectra arrays (53 MB), my three binaries, the empty decode and local scratch folders. No
  capture, library or owner file was written; the day 12 RAWs were restored one at a time into scratch and deleted
  at once.
- **Kept** in `C:\strehl-scratch\impl\qf-review-cutoff\` (about 1 MB): build, test, clippy and mutant logs, the
  analysis JSON (copied into [qf-cutoff/results/](qf-cutoff/results/)), the render rows. The worktree's `target`
  is left for the root.
- **The lane's kept renders can be deleted**: `C:\strehl-scratch\impl\qf-cutoff\` (9 GB: the close-up and scarab
  masters, caches, both binaries, the store copy). This review re-measured what it needed from them (the full
  stack's map, the restored and unrestored masters, the halves, the store copy) and recorded the numbers; the store
  copy's source stays in `step0-analysis\store-seed`.
