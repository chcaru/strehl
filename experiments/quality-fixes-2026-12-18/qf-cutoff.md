# Lane qf-cutoff: a restoration cutoff that does not move between renders (Q16)

Worktree `C:\strehl-scratch\impl\wt\qf-cutoff`, branch `impl/qf-cutoff`, base main `f145d884d`. Code commit
`eb1d99a44`. Scripts in [qf-cutoff/scripts/](qf-cutoff/scripts/), tables in [qf-cutoff/results/](qf-cutoff/results/),
crops in [qf-cutoff/owner-pairs/](qf-cutoff/owner-pairs/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.
No rig, Pi, installed build or owner file was touched. No timing was taken.

## The answer

- **The cutoff no longer moves between renders of one capture.** Night 11's close-up, full stack and its even and
  odd halves: today green's cutoff 0.460 / 0.424 / 0.416 (10.6 % apart); with the switch on and an empty store
  0.428 / 0.440 / 0.428 (2.8 %), each green's own fit; with a copy of the owner's store all of them take the screened
  fit of the same gear 721 units away, 0.436 (full rendered; the halves follow by construction). MEASURED.
- **The restoration's fine-band gain moves less, not within a few per cent.** At 0.30-0.40 cycles/px the three
  renders spread 18 to 34 % today and 8 to 12 % with the switch on. The rest is not the cutoff: the full and the odd
  render, both at 0.428, still differ 3 to 12 %, because a half has half the frames and more noise, and the filter
  is designed against each render's own noise (designed rise x6.45 full, x5.10 odd). MEASURED (gains), ARGUED
  (cause). That part is right for a noisier render and is not this switch's to remove.
- **The switch restores the close-up harder, not gentler.** Today's full render used the joint 0.460 that blue
  (0.764, no zero inside the fit window) lifted; green's own 0.428 is what the hunt measured green's band to end at.
  The full render's fine-band gain rises from 1.78-1.90 to 2.16-2.38 (the pinned arms' level), its designed noise
  rise from x4.15 to x6.45 against a budget of x1.70. MEASURED.
- **The green-gold scarab is written unrestored with the switch on.** Its own fits all sit at the ceiling (0.900);
  today it borrows the 0.768 seed stored at focus 16 120 (an empty store, the hunt's case) or, with the owner's
  store, the unscreened 0.876 at 22 667. Neither is a screened fit of its band, so the rule writes it unrestored.
  MEASURED. This changes what the owner sees: **a question for the architect** (below).
- **Visible at native scale? No for the close-up, barely for the scarab.** Off against on at the windows where they
  differ most: close-up mean 0.6 to 1.0 display codes (99th percentile 3.9 to 7.8), and I cannot tell the panels
  apart; scarab mean 1.0 codes (99th percentile 11.8), a faint loss of grain-like texture in the smooth green field,
  nothing at the pits or edges. ARGUED (my inspection). So the gain is honest comparisons between renders, not a
  visibly better picture, and it is recorded as exactly that (rule 57).
- **Off is the base build, byte for byte, on the GPU fold** (the scarab, and the close-up against the hunt's own
  master). The CPU fold could not be run on a four-shot stack under the round's memory rule (stopped under 10 GB in
  four tries); see the controls. On a stack whose fit passes the screen (the kept product stack) the switch changes
  nothing: base, unset and on give one master. MEASURED.

## The design

The switch is `STREHL_RESTORE_STEADY_CUTOFF` (`on`; unset, empty or `off` is the base build). Under it a stack with
eight or more usable tiles chooses its cutoff by these rules, in order:

1. **A passing fit is unchanged.** A joint fit that measures (under the ceiling 0.88, relative residual at most 0.05)
   and passes the store's screen is used and stored exactly as today: the same branch of the code runs.
2. **Else the stored fit for this band.** A screened, passing stored fit of the same camera, lens with converter
   (`LensType3`), f-number and system model, within 1 000 focus units of this stack's median focus, never this
   capture's own: the reader the short path already uses (`stand_in_screened`, `gear_rules::FOCUS_WINDOW`).
3. **Else green's own fit, if it stands on its own.** Not within two grid steps of the ceiling, its cube-root zero
   present and at most 0.49 (the roll-off is seen inside the fit window), and green's reference signal-to-noise from
   its own fit to 0.47 cycles/px at most 1 (check B of the screen, on green's own fit). Red and blue follow by the
   diffraction ratios, as everywhere today.
4. **Else not restored**, with the reason in plain words. Nothing is borrowed from another focus band (today: any
   record within 16 000 units, screened or not, and the four f/5.6 seeds), and no unscreened record is read.

Two consequences, stated as rules too:

- **A joint fit that failed the screen is never used**, so a channel that fails its own test (the close-up's blue,
  fitted 0.764 with no zero inside the window) cannot lift the cutoff.
- **A short stack (1 to 7 tiles) is as today** (its recorded or screened in-band value, else not restored), except
  that it never takes the long path's stand-in (`STREHL_RESTORE_SHORT_STAND_IN`, off and not offered) under the switch.

What the rule does not do: it writes no new saved state, adds no field to the store or the choices file, and does not
pin a long stack's choice per capture. The store is written only where it is today (a passing joint fit, with its
screen) and read only through the screened reader. So rules 52 and 56 are met by not adding state (ARGUED below).

### When nothing stands in: what the picture gets (the architect's question)

With no screened fit in the band and green's own fit not standing, the picture is **written unrestored**: the fold's
own detail, with the plain line "the lens could not be measured on this stack, and no checked lens value is saved for
this lens, converter and aperture near this focus. Fine detail is softer than in a restored picture." This is what
every stack with no usable value already gets today (the weevil window of lane restore-short, D1, D3).

Why that is the conservative choice (ARGUED): a restoration designed on a cutoff that this magnification never
measured is wrong in an unknown direction. On the green-gold scarab the borrowed 0.768 (focus 16 120 against 23 023)
over-restores by about 13 % at 0.3 and 23 % at 0.4 cycles/px if the true cutoff is at or above 0.9, as its own fits
suggest (qh-ux review, DERIVED with a diffraction model). An unrestored picture can lose lift but cannot gain grain,
rings or overshoot, and it is reversible: a screened fit of the gear stored in the band restores the next render.
The other arms considered and not built: (a) today's borrowing from 16 000 units (the defect); (b) the gentlest cutoff
the fit allows, the grid's ceiling 0.900, which keeps a mild lift but invents a value no measurement gave.

**It changes what the owner sees** on any stack in that case (the green-gold scarab among the published pictures),
so it is the architect's decision. Built: the conservative arm.

### The report (for a later lane's Checks, Q25)

Under the switch the log gains one line, `steady cutoff   : ON (STREHL_RESTORE_STEADY_CUTOFF=on) -- <source>; each
channel's own fit: R ... (cube-root ...) stands|fails: <why>, G ..., B ...; screen passes|fails (<reasons>) (<n>
effective tiles); designed noise rise x<r> against the budget x<b>: within it|OVER it`. The desktop's
`event=optical-restore` line keeps every token it has today and gains, after them:

| Token | Values | Meaning |
| --- | --- | --- |
| `steady` | `on` | the rule ran |
| `cutoff_from` | `fitted`, `stored-band`, `none`, `given` | which cutoff was used |
| `fit` | `joint`, `green` (with `fitted` only) | the stack's own joint fit, or green's own |
| `own` | `R,G,B` each `<fit>:<test>`; test `ok`, `ceiling`, `no-zero`, `signal-past` | each channel's own fit and its own test |
| `screen` | `pass`, or `fail:<tests>` joined by `+`: `grid-end`, `green-ceiling`, `red-over-green`, `effective-tiles`, `signal-past` | the store's screen on this stack's joint fit |
| `n_eff` | number | effective tiles by power |
| `rise`, `budget`, `rise_within` | numbers, `yes`/`no` (only when a Detail budget chose the target) | the designed noise rise against the budget |

On a stack written unrestored by the rule the same tokens (without `rise`) follow the `state=off ... reason=...
plain=...` line. A stored fit under the rule reads `state=stored ... why=screen-failed` (today's desktop shows it as
"Restored with a stored lens cutoff ... this stack could not measure its own"). A Checks row could read: "Look:
restored on its own green fit, 4.5 effective tiles (the joint fit fails the screen); noise rise x6.45 against x1.70".
No desktop work was done (the brief).

### Files

- `crates/strehl-cli/src/merge_cmd/restore-steady.rs` (new, module `steady`): the switch, each channel's own test
  (`Own::of`), the order (`decide`), the report (`Report::line`, `Report::tokens`), the plain words.
- `optical-restore.rs`: the screen is computed when the switch is on even with `STREHL_RESTORE_STORED_WHEN_SHORT=off`;
  `choose_cutoffs_steady` (today's `choose_cutoffs_short` plus the rule; the old name stays as a test wrapper);
  `steady_cutoffs` (rules 2 to 4); the log line and the tokens; `not_applied` passes the tokens on.
- `restore-short.rs`: `Skipped` carries optional tokens (`with_fields`, `fields_of`); `ui-progress.rs`:
  `optical_restore_off_fields`.
- `scripts/check-defaults.py`: the switch declared, kind quality, default off.

## Builds and tests (VERIFIED)

The lean environment of the README (`CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`,
`CARGO_PROFILE_DEV_DEBUG=line-tables-only`), NASM on `PATH`. Logs in `C:\strehl-scratch\impl\qf-cutoff\logs\`.

| Command | Exit | Reading |
| --- | --- | --- |
| `cargo build --release --locked -p strehl-cli --bin strehl` at the base, before any edit | 0 | "Compiling strehl-cli"; `strehl 0.1.0-alpha.6 (f145d884dd97-dirty)`, SHA-256 `7555a3be...`. "Dirty" only because the new, not yet referenced `restore-steady.rs` was already on disk under `crates/`: the code compiled is the base's |
| the same at `eb1d99a44` | 0 | "Compiling strehl-cli"; `strehl 0.1.0-alpha.6 (eb1d99a44543)`, SHA-256 `90a4ed56...` (`strehl-lane.exe`, every switch arm below) |
| `cargo test --locked -p strehl-cli --lib -- optical_restore short_rules ui_progress steady gear_rules` | 0 | "Compiling strehl-cli"; 83 passed, 0 failed (after `rustfmt`, again 83) |
| `cargo test --locked -p strehl-cli --lib` | 101 | 679 passed, 13 failed, 31 ignored. The 13 are the known private-corpus set (gatefloor 2, m194f 5, m194g 6), as every lane since restore-short records |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | 101 | 33 findings, none in the four files touched (image_out.rs, merge_cmd.rs, gatefloor.rs, experiment sources and others, as on main) |
| `cargo fmt -p strehl-cli -- --check` | 1 | only files not touched; `rustfmt --edition 2024 --check` on `optical-restore.rs` and `ui-progress.rs` (with their modules) exit 0 |

New tests, one per rule, and each rule test seen failing against a disabled rule first:

- `a_failed_channel_cannot_lift_the_joint_cutoff`: the close-up's numbers from its log (joint 0.460, per channel
  0.400 / 0.428 / 0.764, blue with no zero, 2.5 effective tiles). Today's choice is 0.460; the rule's is green's own
  0.428 with an empty store, the screened 0.436 stored 721 units away when there is one, and not restored when
  green fails its own test too.
- `a_stored_fit_from_another_focus_band_is_not_borrowed`: the scarab's case. Today takes the 0.768 seed at 16 120,
  then an unscreened 0.876 planted at 22 667; the rule takes neither, nor a screened fit 1 477 units away, and takes
  a screened fit 377 units away.
- `a_passing_fit_is_unchanged`: a passing fit (the product stack's numbers, blue failing its own test) gives the
  same cutoffs, log text, report and stored record with the rule as without.
- In `restore-steady.rs`: the switch refuses a typo; each channel's own test; the order; the report's tokens and
  line. In `restore-short.rs`: added tokens ride on a skipped error and survive the recount. In `ui-progress.rs`: the
  `state=off` line keeps its tokens before the added ones.
- **Failing first (the controls for the tests).** With the rule disabled (`&& std::hint::black_box(false)` on its
  branch), `a_failed_channel...` and `a_stored_fit_from_another...` FAILED and `a_passing_fit...` passed (exit 101,
  `test-mutant.log`). With the rule forced onto passing fits too, `a_passing_fit...` FAILED (exit 101,
  `test-mutant2.log`). The file was restored from a copy after each.

## Renders and controls

Every render: [scripts/render.py](qf-cutoff/scripts/render.py) (the qh-shadow review's driver with the round's rules:
the desktop's four-shot environment, a fresh private cache, `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`,
`STREHL_PYRAMID_WORKERS=2`, a `<UTC>-qf-cutoff.txt` ticket, `gpu.lock`, 33 GB available and the owner away by the idle
probe, a watchdog stopping it under 10 GB), queued by [queue.sh](qf-cutoff/scripts/queue.sh),
[queue2.sh](qf-cutoff/scripts/queue2.sh) and [queue3.sh](qf-cutoff/scripts/queue3.sh). Each capture's listing
(names, sizes, write times) was the same before and after every render. The close-up's arms share the first render's
alignment map (its cache copied in, its store left out); the store is empty unless named. The lines each render's
log gives are in [results/lines.txt](qf-cutoff/results/lines.txt), every render's result row in
[results/renders.txt](qf-cutoff/results/renders.txt). A first start of the queue named its ticket without the `T...Z`
form the other lanes use, which sorted ahead of theirs; it was stopped before it took the lock, the ticket removed
and the driver corrected.

### 1. Failing input first: today's instability (PASS: the failure is shown)

Night 11's close-up (`product\stack-1797591159745-115392`, 64 four-shot planes, focus 60 000 to 61 071, f/8),
switch unset, the full stack and its two halves (`STREHL_FRAME_PARITY=even|odd`, inside the full stack's alignment).
MEASURED:

| Render | Usable tiles (planned, near clipping) | Own fits R / G / B (cube-root) | Joint, used | Effective tiles | Designed rise |
| --- | --- | --- | --- | --- | --- |
| full `c-off-full` | 9 (75, 66) | 0.400 (0.396) / 0.428 (0.427) / 0.764 (-) | **0.460** | 4.5 | x4.15 |
| even `c-off-even` | 9 (76, 67) | 0.400 (0.387) / 0.440 (0.433) / 0.484 (0.467) | **0.424** | 2.5 | x5.89 |
| odd `c-off-odd` | 11 (76, 65) | 0.400 (0.394) / 0.428 (0.424) / 0.476 (0.475) | **0.416** | 4.9 | x6.17 |

All three fail the screen on effective tiles and are applied anyway. The full render's master is `9c4616c7...`, the
hunt's own `n11-decode8` master byte for byte; the halves' restored gains below equal the qh-shadow review's pinned
arms to the third decimal.

Fine-band gain, [scripts/restore_gain.py](qf-cutoff/scripts/restore_gain.py) (the qh-shadow review's measure and
places: per 96 px tile, sqrt of restored over unrestored green power, median over tiles; each restored render against
the restoration-off render of the same frames and map). Its controls first ([results/gain-control.txt](qf-cutoff/results/gain-control.txt)):
a master against itself reads 1.000 in every band; against itself blurred by 0.6 px it reads 0.82 / 0.65 / 0.61 /
0.60 / 0.65 (club), so it sees a softer picture. ([results/gain-closeup.txt](qf-cutoff/results/gain-closeup.txt)):

| Arm | Club 0.30-0.35 / 0.35-0.40 | Pronotum 0.30-0.35 / 0.35-0.40 |
| --- | --- | --- |
| off, full / even / odd | 1.785 / 1.902; 2.187 / 2.253; 2.239 / 2.211 | 1.731 / 1.903; 2.220 / 2.477; 2.311 / 2.360 |
| spread (largest over smallest) | 25 % / 18 % | 34 % / 30 % |

### 2. Switch on: the three renders agree (cutoff PASS; fine-band gain FAIL as written, narrowed)

The same three renders with `STREHL_RESTORE_STEADY_CUTOFF=on`, an empty store. MEASURED:

| Render | Cutoff used | Report tokens (added) | Designed rise |
| --- | --- | --- | --- |
| full `c-on-full` | **0.428**, green's own | `cutoff_from=fitted fit=green own=0.400:ok,0.428:ok,0.764:no-zero screen=fail:effective-tiles n_eff=4.5` | x6.45 |
| even `c-on-even` | **0.440**, green's own | `own=0.400:ok,0.440:ok,0.484:ok ... n_eff=2.5` | x5.11 |
| odd `c-on-odd` | **0.428**, green's own | `own=0.400:ok,0.428:ok,0.476:ok ... n_eff=4.9` | x5.10 |
| full, the owner's store copy `c-own-on-full` | **0.436**, `cutoff_from=stored-band`, stack-1797021511920-643 at 59 814 | `state=stored ... why=screen-failed` | x5.89 |

| Arm | Club 0.30-0.35 / 0.35-0.40 | Pronotum 0.30-0.35 / 0.35-0.40 |
| --- | --- | --- |
| on, full / even / odd | 2.156 / 2.346; 1.967 / 2.132; 2.038 / 2.103 | 2.163 / 2.377; 1.972 / 2.313; 2.096 / 2.204 |
| spread | 10 % / 12 % | 10 % / 8 % |
| on, full with the owner's store (0.436) | 2.036 / 2.251 | 2.030 / 2.287 |

- Cutoffs: 2.8 % apart against 10.6 % today. PASS. With a screened fit in the band (the owner's store holds one at
  59 814, 721 units from 60 536) every render takes the same value: DERIVED for the halves (they read the same store
  by the same rule; not rendered).
- Gains: 8 to 12 % apart against 18 to 34 % today; "within a few per cent" is not met. The full and the odd render
  share the cutoff 0.428 and still differ 3 to 12 % (club 2.156 / 2.038 and 2.346 / 2.103; pronotum 2.163 / 2.096
  and 2.377 / 2.204), so the rest is not the cutoff. ARGUED: a half has half the frames, its noise spectrum is
  higher, and the Wiener filter is designed against each render's own noise (designed rise x6.45 against x5.10 at
  the same cutoff). A filter that restored a noisier render as hard as a cleaner one would be the defect; the brief's
  target for the gain does not hold for halves of different noise, and I did not chase it.
- Direction: the full render now restores at the pinned arms' strength (about 2.2 against 1.8-1.9 today), not the
  other way round. MEASURED.

### 3. A unit test for each rule (PASS)

See "Builds and tests" above: three rule tests, each failing against a disabled or over-applied rule.

### 4. The green-gold scarab, switch off and on (PASS: which cutoff each used is shown)

The owner's `D:\StrehlCaptures\stack-1796516720085-650` (135 four-shot planes, f/5.6, median focus 23 023), read in
place. MEASURED:

| Render | Store | Cutoff used | Master |
| --- | --- | --- | --- |
| base build `g-base-gpu` | empty (seeds only) | STORED 0.768 of stack-1795371396674-6430 (the harlequin's seed, focus 16 120) | `73b5aae7...` (the hunt atlas's `ggs`, `73b5aae7d1cd`) |
| lane, unset `g-off-gpu` | empty | the same | `73b5aae7...` |
| lane, on `g-on-gpu` | empty | none: `state=off ... cutoff_from=none own=0.900:ceiling,0.900:ceiling,0.900:ceiling screen=fail:grid-end+green-ceiling n_eff=42.6`, plain line "the lens could not be measured on this stack, and no checked lens value is saved for this lens, converter and aperture near this focus." | `e326caab...` |
| lane, unset `g-own-off` | the owner's store as copied on 2026-12-12 (SHA-256 `e5fb8436...`) | STORED 0.876 of stack-1796590004308-2293 (focus 22 667, **unscreened**, written before the screen) | `088a4d76...` |
| lane, on `g-own-on` | the same copy | none, as above | `e326caab...` (equal to `g-on-gpu`) |

So with the owner's store the scarab does not borrow another magnification today: it takes an unscreened fit of its
own band (356 units away), of another subject. The rule refuses it for the same reason the short path does
(unscreened records can carry a contaminated reference or a grid end; lane restore-short's planted test).

### 5. Rule 57 pairs (done; no visible difference on the close-up, a faint one on the scarab)

[owner-pairs/](qf-cutoff/owner-pairs/), captions in [captions.txt](qf-cutoff/owner-pairs/captions.txt); native 384 px
crops, each picture's own tone points as one display transform; the window chosen where off and on differ most in
green high-pass energy ([scripts/pairs.py](qf-cutoff/scripts/pairs.py) `--find`), and the hunt's club. Display-code
differences ([scripts/codes.py](qf-cutoff/scripts/codes.py), [results/codes.txt](qf-cutoff/results/codes.txt)):

| Pair | Mean / 99th percentile / largest (codes) | Seen at native scale (ARGUED) |
| --- | --- | --- |
| close-up, off against on, most-changed window (3456, 4800) | 0.96 / 7.8 / 91 | no difference I can see; restoration off beside them is visibly softer (4.2 / 32) |
| close-up, off against on, club (1684, 1492) | 0.62 / 3.9 / 76 | none; even, odd and full with the switch on look alike too |
| scarab, off (0.768) against on (unrestored), most-changed window (4800, 4224) | 0.99 / 11.8 / 172 | a faint loss of fine speckle in the smooth green field; the pits, the dark stripe and the specular band look alike |

The owner's settings: the crops use the render's own tone points (black, white, sRGB), not the owner's develop and
export presets (not opened); the hunt's crops used the same transform. That the presets would show more is
UNVERIFIED.

**What this fix is:** honest comparisons between renders of one capture (the cutoff no longer depends on which
frames a render saw, and a stack never borrows another band's value), not a visibly better picture.

### Off is the base build (GPU PASS; CPU NOT RUN on a four-shot stack)

| Stack | Fold | Base `strehl-base.exe` | Lane, switch unset | Lane, on |
| --- | --- | --- | --- | --- |
| green-gold scarab | GPU | `73b5aae7d1cd9b9b...` | `73b5aae7d1cd9b9b...` | (changes, above) |
| product (`frontier\caps\stack-1796903300319-8919`, 52 planes, passes the screen) | GPU | `dbbd6f276db58b78...` | `dbbd6f276db58b78...` | `dbbd6f276db58b78...` (a passing fit is unchanged: rule 1 on a real stack; its report says `fit=joint screen=pass`) |
| close-up | GPU | (the hunt's `n11-decode8`, main of 2026-12-18) `9c4616c7...` | `9c4616c7...` | (changes, above) |
| scarab, product | CPU | STOPPED by the watchdog under 10 GB available (lowest 7.4 and 8.7 GB, 45 to 88 s in) | STOPPED (9.4 and 9.1 GB) | |

A fourth try, the product stack's even planes on the CPU fold (`pe-base-cpu`), stopped too (lowest 9.7 GB, 110 s
in); its lane arm was then withdrawn from the queue. The other lanes' CPU identities ran on a single-shot folder,
where the restoration does not run, so they would not exercise this change. **CPU fold: NOT RUN** on a stack that
reaches the restoration. ARGUED that off is identical there too: with the switch unset `steady::on()` is false, the
screen is computed exactly when it was (`screening == candidate`), `choose_cutoffs_steady` takes no new branch, and
the restoration runs after the fold on both folds and reads none of the fold's state that differs between them. The
root can run the pair in its timing session, where more memory is free (two renders of the product stack, base and
lane, `STREHL_GPU_FOLD=off`).

## What a reviewer should attack

1. **Green's own fit as the fallback is a choice, not a measurement of the truth.** The hunt measured the close-up's
   green band ending near 0.42-0.43 from single RAWs and masters, which green's own 0.428 / 0.440 / 0.428 agree with;
   which cutoff is "right" is still not shown. Check whether green's own fit at so few tiles (2.5 to 4.9 effective)
   is itself biased low (restore-short found fits fall with a coarser step); the even half read 0.440 against 0.428.
2. **The rule restores the close-up harder** (gain 1.8-1.9 to 2.2-2.4, designed rise x4.15 to x6.45 against a budget
   of x1.70). The owner prefers today's strength. Lane restore-gear's review tied dropping blue from the joint fit to
   R3's target (the aperture-family target) for this reason; this rule drops a failing joint fit without that tie.
   Attack whether the switch should only ever be offered together with R3, or with a gentler target when the rise is
   over budget.
3. **A passing fit is left alone even when a channel fails its own test.** On the product stack the passing joint is
   0.460 while green's own is 0.440 and blue (0.552) has no zero inside the window: blue lifts it about 4.5 %, and
   the rule keeps it (rule 1, the brief's "a passing fit is unchanged"). The tokens report it (`own=...:no-zero
   screen=pass`). Is the screen the right arbiter there?
4. **The per-channel test is two thresholds I chose**: the ceiling (two grid steps, the existing screen's) and "a
   cube-root zero at or under 0.49" (the existing `cube_root_cutoff`, window end of the fit). Red at the grid's floor
   (0.400, true cutoff likely lower) passes it; red is reported only, never used alone. Plant a channel that passes
   both tests and is still wrong.
5. **The focus band is 1 000 units, borrowed from the short path** (the cutoff moves 1.4 to 2.6 % per 1 000 units on
   this lens). At the close-up 721 units separate the stored 0.436 (another subject, `stack-1797021511920-643`) from
   this stack: is a screened fit of another subject at the same gear and band better than this stack's own green?
   The rule says yes (the brief's order); the stored fit read 2 % above green's own here.
6. **No pin per capture.** Under the rule a long stack's stored choice is not recorded, so a screened fit stored
   later, nearer in focus, changes the next render of the same capture. The short path pins its choice; this lane
   adds no saved state (rules 52 and 56) and so does not. Attack whether that is the right trade.
7. **Rule 52.** The store is not keyed on the binary's hash today (its records carry `build`, and the screen a
   `SCREEN_VERSION` constant, which rule 52 calls no key). This lane reads it as the short path does and adds nothing
   to it. Keying it on the binary would empty the owner's store at every install, so it is left; ARGUED, not decided
   here.
8. **The report duplicates two words.** `fit=green` appears twice on the green branch (today's own token and the
   added one, the same value), and the log line names the effective tiles twice. A parser that takes the first
   `fit=` reads the right value; a stricter one may not.
9. **Not restoring is the conservative arm only if softness is preferred to a borrowed lift.** On the scarab the
   difference is faint at native scale either way (1.0 code mean). Attack the claim that 0.768 over-restores: it rests
   on a diffraction model and fits at the ceiling (qh-ux review, DERIVED), not on a measurement at 23 023.
10. **The CPU fold's identity is argued, not measured, on a four-shot stack** (see the controls). The changed code
    runs after the fold on both paths and reads no fold state, but that is ARGUED.

## Not done, and why

- No desktop work (the brief): the tokens are described above for a later lane (Q25).
- The halves with the owner's store were not rendered (DERIVED that they take the same 0.436).
- No second subject at the close-up, no other aperture, no single-shot stack under the switch (single-shot stacks
  cannot measure their cutoff and take a given or stored value; under the switch a stored one must be screened and in
  the band).
- The switch is off and stays off: defaults are the root's.
- No timing (the root's).

## Kept on disk

`C:\strehl-scratch\impl\qf-cutoff\` (9.0 GB), kept for the review to re-measure: the ten close-up masters with their
logs and caches (`render\c-off-*`, `c-on-*`, `c-nr-*`, `c-own-on-full`), the scarab's `g-off-gpu`, `g-on-gpu` and
`g-own-off`; the two binaries (`bin\strehl-base.exe`, `bin\strehl-lane.exe`); the store copy
(`store\owner-store-20261212.json`, SHA-256 `e5fb8436...`, copied from `step0-analysis\store-seed`); build and test
logs. Deleted (one folder each): the stopped CPU renders, the product stack's renders and the scarab arms equal to a
kept one. Nothing was written into a capture folder or the owner's library or cache. The worktree's `target` is left
for the root.

## Commits

- `eb1d99a44`: the code, the tests and the switch's declaration.
- The commit after it: this record, its scripts, tables and crops.
