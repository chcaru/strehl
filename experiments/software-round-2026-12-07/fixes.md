# Fixes lane: the review's follow-ups (2026-12-07)

The independent review ([review.md](review.md)) asked for follow-ups on four of the defaults it
checked. This lane did them, except the GS3 glint layer, which another lane reworks. Worktree
`C:\strehl-wt\fixes` on `sw/fixes` from origin/main `80fada102`; scratch
`C:\strehl-scratch\sw\fixes` (deleted at the end); owner-facing images in
`C:\strehl-scratch\sw\shared\fixes`. No rig or Pi contact. Captures were read only, and every
render used a private `STREHL_CACHE_DIR` in scratch.

| Item | Change | Verdict | Commit | Pi deploy |
| --- | --- | --- | --- | --- |
| 1. Warm-up rule (review section 5) | A lower-bound camera age offers the wait instead of imposing it; stored settings are checked on load; a lost clock counts on | fixed | `f90c9ee24` | **needed** (host code) |
| 2. Aperture compare (section 4) | A narrower aperture must beat a wider one by 10 %; two-shutter placebo and planted positive control; the record's physics corrected | f/8 kept | `15754fa69` | no |
| 3. Q13 device group checks (section 3) | A device failure is an error that falls back to the CPU, never a panic; slots let go when a render's checks end (60 s idle bound otherwise) | identical results | this commit | no |
| 4. Site lift and green-pair lift (section 2) | Checks only; no default changed | defaults hold; one look owed | this commit | no |

## 1. Warm-up rule

**The bug (VERIFIED by the review, by reading the code).** `Warmth::new` ignored `known`. A camera
whose age was only a lower bound (the age counted from the camera's connection, or from a plug
already on when the Pi restarted) was made to wait up to 13.7 min, though it might be warm.

**Change (host, `strehl-capture`).**
- `Warmth` imposes `wait_s` only when the age is exact. For a lower bound the wait is offered as
  `offered_wait_s` and imposed only when the owner asks. The ask is a new command,
  `warm_up_wait {wait}`, advertised by the capability `warm_up_wait`; the next stack uses it up.
  The journal's `camera_warm_up` outcome is `offered` when the wait was offered and not taken.
- A clock lost during the wait counts on from its last reading instead of freezing the wait.
- Stored program settings are checked on load as a command's are. A rule the commands would refuse
  (for example `tau_min: 0`, which gave NaN, or a negative duration, which panicked) is replaced
  by the default, and the reason is logged and kept as the store's error. The law's arithmetic no
  longer panics or returns NaN on such values.

**Desktop (`strehl-ui`).** With a lower-bound age the camera chip reads **Camera warm?** and says
the stack starts without the warm-up. Clicking it asks for the wait (**Camera warming**);
clicking again withdraws it. An older host has no offer and no capability, and reads as before.

**Tests, written first (VERIFIED).** All five new host tests failed before the change:
- `a_lower_bound_age_offers_the_wait_and_does_not_impose_it` (the wait was imposed);
- `stored_settings_are_checked_on_load` (panicked in `core::time` on a negative duration);
- `a_stored_rule_the_commands_would_refuse_is_replaced_on_open`;
- `a_lower_bound_age_is_not_held` (the outcome was `waited`);
- `a_wait_asked_for_is_kept_and_survives_a_lost_clock`.

After the change, `cargo test --locked -p strehl-capture` passed 124 and `-p strehl-ui` passed
1,699 (57 ignored). The two UI tests (`a_lower_bound_age_offers_the_warm_up_in_words`,
`..._on_the_camera_chip`) could not fail first: the fields they read did not exist, so they did
not compile. Clippy `-D warnings` and fmt were clean on both crates.

**UI exercise (VERIFIED, `fixes/ui-exercise.py`).** The debug desktop ran offscreen against the
host's simulator (`strehl-capture-headless --demo`) on 127.0.0.1, with scratch settings and
`LOCALAPPDATA`; the owner's settings were never read. The simulator's camera age counts from its
connection, a lower bound:

| Step | Host warmth | `program.warm_up_wait_s` | Chip |
| --- | --- | --- | --- |
| connected | `known` false, `wait_s` 0, `offered_wait_s` 823 | 0 | Camera warm? |
| `warm_up_wait {wait: true}` | `wait_requested` true, `wait_s` 816 | 816 | Camera warming |
| `warm_up_wait {wait: false}` | `wait_requested` false, `wait_s` 0 | 0 | |

The screenshots are `C:\strehl-scratch\sw\shared\fixes\warm-up-chip\chip-offered.png` and
`chip-asked.png`; the host's readings are in [fixes/ui-warmth.json](fixes/ui-warmth.json). The
chip's own click was not driven (offscreen); it sends the same command, covered by the preflight
test.

**The law itself is unchanged, as the brief asked.** The reviewer's argument, recorded for the
owner's decision (review section 5, MEASURED by the reviewer's refits): the rule waits by the
*capturing* law (10.4 px, tau 6.7 min, 13.7 min to 0.2 px/min), but the camera spends the wait
*idle*. The idle arm is under 0.2 px/min by 6.5 to 7 min, and the walk that capturing adds grows
only once shooting starts (3 to 4 px by 25 to 40 min). So the last 7 min or so of the wait buy
little, and a camera warmed while idle still walks during the stack. Confounds: one run per arm, in
a fixed order; the room cooled from 21 to 19.5 °C; the capturing arm started warmer. The reviewer
suggests waiting by the idle law (about 7 min) or warming up by shooting, settled by a repeated,
counterbalanced night with the heater in normal use and the room temperature logged.

## 2. Aperture compare

**The tie rule.** `TIE_SHARE` went from 0.05 to 0.10: a narrower aperture is chosen only when it
beats every wider one by about 10 % (or by two bootstrap errors, if that is larger). The number
comes from the record's own data (DERIVED):
- Both known biases favour the narrower aperture: lattice aliasing about 2 %, and 128 px tiles
  about 5 % against 32 px (review section 4).
- The bootstrap error understates the spread between regions. The same compare, f/11 against f/8,
  read 1.008, 1.012 and 0.940 on three tile sets (aperture record section 6); half that range is
  3.6 %.

That is about 7 % of bias plus 3 % of spread. f/8's verdict on the butterfly does not change: f/8
beats f/5.6 by 21 to 37 % wherever it was measured. A consequence worth knowing: an f/5.6
reading within 10 % of f/8 would now choose f/5.6.

Tests (VERIFIED, written first): `a_narrower_aperture_must_beat_the_wider_by_ten_percent` failed
under the 5 % rule (an 8 % f/11 reading chose f/11) and passes now.
`the_recorded_readings_keep_f8` replays the record's readings (whole butterfly x1.281; rig
0.728/1.008 and 0.747/1.012; calibration pass 0.826/0.940): f/8 each time.

**Controls on real frames (MEASURED).** Two hidden options were added to `strehl aperture-check`:
- `--tier <f>=<tier>` reads only an arm's frames of one capture tier;
- `--plant-blur <f>=<sigma>` blurs an arm's two green lattices with a discrete Gaussian
  (Lindeberg). Its transfer along an axis is exactly exp(-s^2 (1 - cos 2 pi f)) at any sigma.

The first planted runs used a sampled continuous Gaussian. At sigma 0.15 that is a delta, and it
read exactly 1.000. `the_planted_blur_has_its_gaussian_transfer` now checks sigmas 0.15 to 1.5
against the formula.

Butterfly stacks, `fixes/aperture-controls.ps1`, summary in
[fixes/aperture-results/summary.txt](fixes/aperture-results/summary.txt):

| Run | Arms | Reads (arm / reference) | Choice |
| --- | --- | --- | --- |
| whole | f/8 against f/5.6, the record's compare | x1.281 +- 0.009 (300 tiles) | f/8 |
| placebo, f/8 | base frames (1 s) against highlight frames (short shutter), labelled f/11 | 1.0047 +- 0.0006 (314) | f/8 |
| placebo, f/8, labelled wider | the same, labelled f/5.6 | 1.0047 +- 0.0006 | f/5.6 (a tie) |
| placebo, f/5.6 | base (0.5 s) against highlight, labelled f/8 | 1.0053 +- 0.0008 (411) | f/5.6 |
| plant 0.3, narrower | f/8 against itself blurred, labelled f/11 | 0.883; rings within 0.006 of the plant | f/8 (x1.13) |
| plant 0.5, narrower | the same, sigma 0.5 | 0.715; rings within 0.012 | f/8 (x1.40) |
| plant 0.18, wider | f/8 against itself blurred, labelled f/5.6 | 0.956 | f/5.6 (a tie, under 5 % too) |
| **plant 0.24, wider** | the same, sigma 0.24 | **0.923 (f/8 x1.08)** | **f/5.6 now; the 5 % rule chose f/8** |
| plant 0.3, wider | the same, sigma 0.3 | 0.883 (f/8 x1.13) | f/8 |

Every control (each reference's even against odd frames) read 0.999 to 1.001.

- **The placebo passes, with a lesson.** Two shutters at one aperture read 0.5 % apart, which is
  inside the margin but 6 to 8 bootstrap sigmas from 1. The bootstrap error cannot stand alone as
  the tie rule. That 0.5 % may be real: less blur in the short exposure (ARGUED).
- **The positive control passes.** A planted loss is read as planted, ring by ring, to about
  0.01 (it is predicted from a uniform average over each ring, an assumption). A blurred narrower
  arm loses.
- **Limit (ARGUED).** No f/16 or f/22 sweep exists on disk, so this is not the review's real
  stopped-down control. A planted blur has no depth of field, so it cannot reproduce the bias of
  a tile's best focus that favours the narrower aperture. That control still needs the rig.

**The record's physics, corrected.** A dated correction was appended to
[../decisions-2026-12-07/aperture.md](../decisions-2026-12-07/aperture.md) section 2; the
paragraph itself is unchanged. With N_eff 13.1, 18.7 and 25.7, diffraction alone predicts f/11/f/8
= 0.55 at 0.175 cycles/px, but the check read 1.008, 1.012 and 0.940. For diffraction alone to
give 0.94, f/8's N_eff would have to be about 4.3, and it cannot be below about 16 at life size
(DERIVED, [fixes/neff.py](fixes/neff.py)). The statements that rest on the model are withdrawn as
derivations, and the cause is open (UNVERIFIED). f/8 stays the default on the measurements alone.

The desktop's calibration compare shows the engine's choice, so it follows without a change.

## 3. Q13 device group checks

**Faults are errors, not panics.** `map_async`'s callbacks no longer `expect`. Each records its
outcome (mapped or failed), and the check returns `Err` on a failure. That covers a read-back the
device could not map, an upload buffer not re-mapped, a buffer destroyed under its mapping (a lost
device; `fill_stage` now returns an error) and a failed wait. Nothing of the slot is kept after a
failure: its buffers may be lost or still mapped, so a later group builds it again.
`pixel_shift_cmd::device_check` already sent an `Err` to the CPU with one logged line
(`group check    : on the CPU (<reason>)`) and kept the process there.

Tests, written first (VERIFIED; `crates/strehl-gpu/tests/group-check-faults.rs`, `group-check-lost.rs`,
`--ignored`, needing the GPU):
- **Injected faults.** A read-back reported unmapped, or an upload re-map reported failed (the
  fault is thread-local, so it cannot reach other tests). Before: a panic at `group-check.rs:570`,
  and the next test in the process panicked too, because the slot came back to the pool still
  mapped. After: each is an `Err`, and the next check equals the CPU's bit for bit.
- **A really lost device.** The process's device is destroyed. Before: a panic in `fill_stage`
  ("Buffer with 'group-check-upload' label has been destroyed"), on four threads. After: three
  checks in a row return `Err`.
- **The CLI's fallback.** `a_device_fault_measures_the_group_on_the_cpu` (strehl-cli, `--ignored`):
  with the read-back fault injected, `measure` gives the CPU's pinned digest, nothing is counted
  on the device, and the process stays on the CPU.

**A race the first version introduced, found on a stack.** The first version read the read-back
callback's flag right after waiting for its submission. On the butterfly the flag was sometimes
not yet set: the mapping was done, but another decoder thread's poll had taken the callback and
not yet run it. The stack then went to the CPU after 87 of 199 groups, and the scarab after 20 of
273 (MEASURED; both masters were still identical, because the CPU measures the same bits). The
upload buffer's re-map flag had the same race before this lane (the "not re-mapped" error). Both
now wait for the callback, polling, for at most 2 s (`settled`).

**Device memory.** The two slots (about 1.1 GB each at 61 MP) were held for the rest of the
process.
- A render now lets them go when its fold ends (`release_slots`, called after the fold trace,
  except in a lateral-colour preview, whose main pass follows).
- A thread lets them go after 60 s with no check, as a bound for any other process.

An idle release of 10 s was tried first. On the butterfly it let the slots go between the
preview's checks and the main pass's (a gap of about 18 s, verifying, on a busy host), which
would rebuild them once a render. Hence the explicit release, and the long bound.
`released_slots_are_rebuilt_with_the_same_result` and `idle_slots_are_released_and_rebuilt` check
that the next check after a release builds a slot again and gives the same bits.

**On the stacks (VERIFIED, `STREHL_GROUP_CHECK_VERIFY=1`, `fixes/q13-verify.py`; a first render,
no group journal; the process's dedicated device memory from Windows' GPU Process Memory counter):**

| Stack | Groups on the device, equal to the CPU bit for bit | Master pixels (sha256) | Slots let go |
| --- | --- | --- | --- |
| Butterfly f/5.6 `stack-1796590004308-2293` | 199 of 199 (preview 39, then 160) | `b4af5d325806aca2...` | after the render's fold (722.8 s); once mid-run after 60 s idle (115.5 s) |
| Scarab `stack-1796268703331-23913` | 273 of 273 (46, then 227) | `af3918abdd981a69...` | after the render's fold (678.8 s); once mid-run after 60 s idle (344.0 s) |

- Both masters equal the hashes of the night's Q13 record (`../night-2026-12-07/q13.md`, 18 runs
  each, GPU and CPU fold, before and after Q13), so rule 50 holds: output pixels unchanged.
- The process's device memory fell when the render let its slots go: on the butterfly from
  10,460 to 7,835 MiB within 3 s (MEASURED, 1 s samples; the counter covers everything the process
  holds, and the fold's buffers are also being freed then, so the drop is not the slots alone).
- These runs were slow: 788 and 695 s, against about 70 s when quiet. `VERIFY` doubles every group
  check, and three other lanes were rendering at the same time. At that pace the preview and the
  main pass were more than 60 s apart, so the idle bound let the slots go once mid-run, and the
  main pass built them again. On a quiet host the passes are seconds apart (ARGUED from the night's
  timings), and the bound does not fire.

**Timing (rule 51).** Not measured: the host was never quiet while this lane could render (three lanes rendering; then
the root's render-lock rule). The change adds no work to the fold's critical path (ARGUED): the
callbacks store a byte instead of panicking; `settled` returns at once when the callback has
already run, which is the usual case; `release_slots` runs once a render, after the fold, and
drops 12 buffers and polls once without blocking (its time is now printed under
`STREHL_GROUP_CHECK_PROFILE`). The cost a mid-run release can add, rebuilding two slots, comes only
after 60 s without a check. **Owed:** a rule-51 pair, butterfly and scarab, cold and journal-less,
GPU fold, this build against `15754fa69`, on a quiet host.

## 4. Site lift and green-pair lift

The checks the review listed were run by a forked agent of this lane; its full section, with
commands and hashes, is [fixes/site-lift/SECTION.md](fixes/site-lift/SECTION.md), with scripts and
logs beside it. No source, default or freeze changed. Summary:

| Check | Result | Default |
| --- | --- | --- |
| 1. One-frame identity with `STREHL_HULL=unclamped` (scarab frame 100, restoration off) | Site lift on against off: at most 1.9e-6 (2e-7 relative, float rounding). Green pair: the 1.46e-4 difference comes from the *off* arm leaving the frame; on stays within 1.9e-6 of it. The gate can fail: the whole stack unclamped differs in 97.6 % of samples. The old gate under the hull could not fail. | holds |
| 2. Flat-area noise, scarab and butterfly (controls first: planted 5 % noise read as predicted) | The lift alone: 0.990 to 1.006. On the default path (restoration on): +0.2 to 2.4 %, because the restoration designs more gain (scarab green x1.90 -> x2.06) when the lift has lowered the high-band noise | holds |
| 3. Butterfly (and scarab) fine texture, cross power by ring | 0.35-0.42 cycles/photosite: signal x0.94 (about 3 % amplitude), noise x0.60. **New:** noise power rises 12-14 % at 0.1-0.2 cycles/photosite, signal unchanged; total noise falls 3-5 % | holds; one visual check open |
| 4. Coffee bean, the 3.43 % the green pair moves | Row hashes reproduced. Only green moves: spread thinly (1,862 of 1,944 blocks), at most 1,233 DN binned. At full resolution it is the pair lattice being removed. Off and on cannot be told apart at native scale in the crops | holds |

**Verdict: both defaults hold.** One thing is owed: an owner look at matched off and on crops of
smooth body for the mid-band noise rise (check 3). Future identity gates should run with
`STREHL_HULL=unclamped`. The coffee-bean crops are in `C:\strehl-scratch\sw\shared\fixes\site-lift\`
(256 px native; off | on | difference x64).

## Hygiene

- Commits were scoped with `git commit -F <msg> -- <paths>`. Each was rebased on origin/main and
  pushed without force.
- **An incident, repaired.** A .NET file call with a relative path ran in the process's working
  directory, which is the main checkout. It applied four of item 3's replacements to the main
  checkout's `crates/strehl-gpu/src/group-check.rs`. The diff was exactly those four lines (checked
  with `git diff` before restoring), so the file was restored with `git checkout --`, and the main
  checkout is clean. Always use absolute paths with .NET file calls here.
- No timings were taken; the root's `render.lock` rule (19:20) arrived during this lane's last two renders, which were finished as instructed, and this lane's last test build then ran with `-j 8`.
- The whole `strehl-cli` lib suite: 476 passed, 13 failed. All 13 are private-corpus and experiment-fixture tests (`m194f`/`m194g` bridges, `native-green-probe`, `native-parallel-writeback`), which fail on missing files or variables and touch nothing changed here. Their temporary folders were deleted.
