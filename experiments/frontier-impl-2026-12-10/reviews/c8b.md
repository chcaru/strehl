# Review of lane c8b: C8 steps 6 to 8 and what the reviews of holds left open

Reviewer: the reviewer of c8a, 2026-12-10. Branch `impl/c8b`. The lane's head was c381aa7e6, on
59527213e. My fixes are one commit on top of it. Specification: `capture.md`, C8. A helper (a fork
of this review) did the series C and night-frame work (question 5) and the trace work (question 6).
Its numbers are quoted with its labels.

## Verdict

**REWORK of step 6 only (R0). The rest is ACCEPT WITH FIXES.**

- **Step 6 is the problem.** "Measure this hold" is built as specified, but it cannot see the
  disturbance it exists to measure. It compares a long exposure with a short one taken in the same
  minute, and a furnace that shakes the stand through both cancels in that ratio. MEASURED on
  series C:
  - the shipped measure reads "no measurable difference";
  - each arm compared with itself across the phases reads 0.88 to 0.89 kept with the furnace
    running against about 1.00 off: "the hold helps".
  - This needs a change to the specification (R0), not a fix by a reviewer.
- **The rest holds up:**
  - The four points from the c8a reviews are built, and I measured them myself: the network rule,
    the dead `hold` program, the standing notice, and the report line.
  - Steps 7 and 8 are built as specified, with the limits below.
  - I fixed four small things (F1 to F4).
  - Two items need the owner or a later lane: R1 and R2 under "Open".

## Fixes I made

- **F1. The test hook is gone from release builds.** `STREHL_HOLD_TEST_REFUSE_WMI` is now read only
  under `cfg(all(windows, debug_assertions))`; a release build compiles a `false` in its place
  (`hold.rs`, `mod test_hooks`). `docs/pi-capture.md` says so.
  - MEASURED: a release build of the host (`cargo build --release`, scratch target) contains the
    string 0 times; the debug build 1 time (`grep -c -a`).
  - MEASURED, process level: the release host, run with the variable set inside a kill-on-close job
    that forbids breakaway, raised no notice. Its helper was started through WMI and released the
    hold 4.6 s after the job closed.
  - The debug build still honours the variable (the lane's notice scenario passes).
  - `STREHL_HOLD_WATCHDOG_EVERY_MS` is still read by release builds. It changes a period, not
    whether release happens. Integration already lists it.
- **F2. The planner gave a standing hold a fresh cap.** A hold applied at a calibration's start keeps
  its original cap when the capture takes it over, but `Holds::plan` counted the full `max_minutes`
  from the capture's start. After a 20-minute calibration and review, a 30-minute cap would release
  the hold about 150 planes earlier than the warning said, with no warning at all. `plan` now uses
  the cap the standing hold has left.
  - New test `the_planner_counts_a_standing_holds_cap_from_when_it_was_applied`.
  - Control: with the old cap the test fails (exit 101).
- **F3. The hold form's route choice broke a word.** "By hand" and "Outlet" sat side by side in the
  rig settings' column, and "Outlet" wrapped to "Outle / t" at both 1440 and 1060 px (render below).
  Each route now has its own line.
- **F4. A fixture to render the form**, which opens only on a click: `--capture-fixture
  plan+holds-c8b-form` (the outlet hold made here) and `plan+holds-c8b-form-ask` (the by-hand
  one). It is a field read only by fixtures (`Local.form_fixture`, `hold_form_fixture`).

Checks after the fixes:

- `cargo test --locked -p strehl-capture`: 178 passed, exit 0 ("Compiling" seen).
- `cargo clippy ... -p strehl-capture --all-targets --no-deps -- -D warnings`: exit 0.
- `cargo test --locked -p strehl-ui --bin strehl-ui -- hold`: 41 passed, exit 0 (scratch target).
- `cargo clippy ... -p strehl-ui --all-targets --no-deps -- -D warnings`: exit 0.
- `cargo fmt -p strehl-capture -p strehl-ui -- --check`: exit 0.
- Build settings: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables debug info.

## Answers to the root's questions

### 1. The security rule, again

- **No path creates a `command` hold, turns an `ask` or `outlet` hold into one, or changes a
  command's program or arguments.** VERIFIED by reading the code, plus the lane's process test and
  mutation, which I reran (below).
  - `UiHold` has no program field and `deny_unknown_fields`. `validate` refuses
    `route: command`, both when a hold is defined and when `holds-ui.json` is loaded.
  - `entry()` builds every UI hold as `on: host` with empty `hold`, `release` and `check`, so a
    desktop is never asked to run it.
  - The file's holds win a name clash, and `hold_define` refuses a file hold's name, so a UI hold
    cannot shadow or replace a command.
  - `holds.json` is never written. The lane's process test shows it byte-identical after
    `hold_define`.
  - Reorder and enable are still by name only. The desktop writes no holds file: grep finds no
    write to `holds.json`.
- **Can a network client point an `outlet` hold at an arbitrary address? Only within narrow
  limits.** `Plug.ip` is accepted from the network, but every use goes through
  `PlugSwitch::address`:
  - It must be a private address inside the configured capture LAN. Loopback is refused because it
    is not `is_private`.
  - The plug must answer `Shelly.GetDeviceInfo` with the same id, model `S4PL-00116US` and gen 4.
  - Otherwise the host resolves `<id>.local`, and the id is checked as lowercase hex.
  - The rig's own light and camera plugs are refused (`reserve_plugs`, from `headless.json`).
  - So the worst a client can do with an address is make the host POST one identity query to
    port 80 of a LAN address.
- **Is it worse than the plug settings already allow? Yes, in reach.** Today the pairing key can
  switch only the rig's two plugs (`Command::Power`), and those plugs are configured in the file.
  With c8b, the same key can:
  - define an outlet hold on any plug of that model on the LAN;
  - `hold_stand` it outside any capture, which is also new;
  - keep it off for up to `max_minutes`, which can be 1440.

  That includes a freezer's or an aquarium's plug. The plug is put back afterwards, and caps and
  the watchdog still apply. This is the caution from the c8a review, now real. See R1.

### 2. The test hook

Fixed (F1); measured above.

### 3. Kill tests (MEASURED; my own scripts plus the lane's harness, debug build)

| Case | Result |
| --- | --- |
| Lane's `e2e-c8b.py`, all four scenarios | pass, exit 0. Dead program released 4.5 s after the kill; notice set (control none); UI holds never run a program; standing hold taken over and released (4.4 s after a kill) |
| Mine: kill 0.5 s into a 9 s Python `hold` (timeout 20 s) | released 4.5 s after the kill (it was 29.4 s in the c8a second review); no late apply |
| Mine: the same with the write done by a grandchild | released 4.7 s; the grandchild was killed with the host; no late apply |
| Mine: is the notice truthful? Host in a no-breakaway job, WMI refused by the hook | notice set; 20 s after the job closed the hold was still held; only `--hold-watchdog <dir> --once` released it |

4.5 s is the helper's 5 s sweep period, which is as fast as the design allows.

### 4. Step 8

The item says: the calibration's stillness probe is taken with the holds applied and settled; holds
applied for a calibration stay applied through the review that follows, within their caps; the
capture reuses them; the UI shows the time left; and leaving the Capture step releases them.

What was built matches this:

- The calibration sends `hold_stand` at its start, so the whole calibration runs held. That is a
  superset of "the probe is taken held", and it is the conservative reading.
- The probe waits for every standing hold to be settled.
- The capture takes the holds over, with one `hold` run in all and only the settle still left.
- "Leaving the Capture step" is read as leaving the Capture station.

What the user sees: under Holds, "Heating held until 23:14 (29 min left); the next capture keeps it,
and leaving Capture releases it; settling for 90 s more", with Release now. Rendered; see question 7.

The cap during a long review:

- It releases the standing hold and marks nothing. The capture then applies the hold again, with
  its full settle.
- The user is not told. The standing line simply disappears. Open, low.
- Before F2 the planner also ignored the minutes a standing hold had already used.

Is anything held when the user walks away?

- If the desktop stays open on Capture: yes, until each hold's cap (up to 24 h with
  `max_minutes: 1440`). That is "within their caps", as the item says.
- If the desktop is closed or crashes: the host keeps the standing holds until their caps. Nothing
  releases them sooner, because the host does not know who asked. See R2.
- An `ask` hold not yet ticked fails when stood, and is released at once.

### 5. "Measure this hold"

The helper's work. Its script and logs are kept in [c8b/](c8b/) (`cross.py`, `day.log`,
`night.log`).

- **The arithmetic of the verdict is sound** (`stillness-hold.rs:165-185`, `286-298`). The error is
  max(sd, rms of the stated errors) over √n, the band is two sigmas, inconclusive probes are
  excluded, and settle is offered only when the hold helps. Weaknesses (ARGUED):
  - The error assumes the probes are independent.
  - The phases run released then held, with no A-B-A, so a drift passes for the hold.
  - The held phase has no settle exclusion. In series C, phase 2 holds the fan's run-on of about
    150 s.
- **What the screen says.** The analysis lines go straight to the rig rows
  (`capture-hold-measure.rs:355-359`): "Mid-band signal kept: X +/- e released, Y +/- e held (n and
  m probes): ...".
  - Only the "no measurable difference" verdict states what it could have seen ("within +/-0.05").
  - An "inconclusive" result states no size at all. It should give the band it would have needed.
- **Series C reproduced exactly** (MEASURED). The (a), (b) and (c) readings are identical to the
  lane's JSON.
- **Why the afternoon reads no difference. The tool cannot see a disturbance like this one, by
  construction** (MEASURED).
  - The probe is C3's long/short ratio: 3.2 s at ISO 100 against 0.4 s at ISO 800.
  - The furnace blurs the short arm as much as the long one, and the ratio cancels it.
  - Measured arm by arm against the off phase's last group of the same arm, with the furnace
    running in all 16 thermostat reads:
    - the 3.2 s arm kept **0.89 ± 0.02**;
    - the 0.4 s arm kept **0.88 ± 0.03**;
    - both against about 1.00 with the furnace off, and both read "the hold helps".
  - The band is not the cause. The probe's B2 (0.15 to 0.30 cycles per photosite) is wider than the
    night's band (below 0.25). DERIVED.
  - The heater was running. The thermostat log says so for every read of phase 1.
- **Would the tool have called the night's series correctly? Only through a same-shutter pairing,
  which the action does not do.**
  - On `stack-1796906514061-8919` (3.2 s throughout, no short exposures), each group was probed
    against group 9 by `--pair i,9`:
    - released (furnace running, groups 10 to 29): 0.934 ± 0.007;
    - held (off, groups 0 to 8): 0.987 ± 0.009;
    - verdict "the hold helps" (+0.053 ± 0.011; settled groups only, +0.065 ± 0.012).
  - That agrees with the record's 0.925 (against all ten off groups) and 0.910 (against the seven
    settled ones).
  - The action's own long/short probe cannot be run on this series, and on series C it reads "no
    measurable difference".

**This is a defect of step 6 as specified, and the lane built what was specified.** "Measure this
hold" runs C3's stillness probe, a ratio of a long to a short exposure taken in the same minute. A
disturbance that shakes the stand through both exposures cancels in that ratio. The furnace is
exactly that, and so is anything else the hold exists for. Needs the architect's decision (R0
below).

### 6. The trace (the helper's work, MEASURED unless marked)

- **Rendered as text, not drawn.**
  - The helper rendered the product stack `stack-1796903300319-8919` with p4b's release build. The
    cache and warp map were in scratch, and the capture folder was unchanged. That wrote a
    version-2 per-group record.
  - c8b's `strehl stillness trace` on it, with `--capture`, exits 0 (`c8b/prod-v2.trace.txt`,
    `.json`; the render script is `c8b/render.py`): "nothing disturbed the stand
    that the groups could see; 0.39 photosite rms over 52 groups". The journal predates holds, so
    it has no hold lines.
  - The desktop drawing could not be rendered. It sits on the Stack station's Capture tab, which
    nothing but a real click selects: `--route` takes no tab and input scripts only scrub, zoom
    and pan. c8b's own build writes no record either, because p4a's writer is not merged here.
  - The drawing is UNVERIFIED. The night's run must look at it.
- **Why versions 1 and 2 read the product stack differently: a margin effect, not a defect.**
  - The positions are identical in both records.
  - Version 2 leaves out members whose `sigma` is null: 5 of 156, with witness structure 0.766 to
    0.799, just under the gate's 0.8 (`stillness-trace.rs:216-218`).
  - Group 35, inside the deciding window of planes 34 to 38, drops from 0.215 to 0.175. The
    window's margin moves from +0.005 photosite (named) to −0.010 (not named).
  - The call turns on structure values within 0.03 of a gate. Nothing named at that margin should
    be read as a finding.
- **Why it misses the furnace at 3.2 s: a limit of what is measured, not of the rule.**
  - In stillD the running groups do not score higher than the off groups (medians 0.222 against
    0.239), and the flagged groups are mostly in the off phase. No threshold on this score separates
    them.
  - The member positions are averaged over a 3.2 s exposure. The furnace's cost at 3.2 s is blur
    inside the exposure, which a position cannot show (ARGUED).
  - At 1 s the medians also match (0.192 against 0.195). stillE is named only from intermittent
    large groups.
  - Caveat on the lane's control: stillD's off-only record names planes 3 to 6. "The off series
    names nothing" holds for stillE, not for stillD.

### 7. The form and the rows (rendered; VERIFIED by inspection)

Renders were made from my build (scratch target) through `scripts/strehl-control.py screenshot`,
with `--capture-settings` and `LOCALAPPDATA` in scratch, under the GPU queue and lock. Sizes:
1440x4000 and 1060x4000 for the form; 1440x3400 and 1060x3400 for the rig rows; 1060x720 for plan
and flight. PNGs are not committed (git ignores them). The fixtures above reproduce them.

- **The form** is square, ruled and of a piece with the rig values. It has hairline-boxed fields,
  square toggles, Save and Cancel at the right, and plain help lines. Defects:
  - "Outlet" broke over two lines (fixed, F3).
  - The outlet's device id (27 characters) does not fit its field at either width; the end is cut
    off. Open, low: put the id field on its own line at full width.
- **Rig rows at 1060:**
  - Buttons sit on their own right-aligned line, and the notices wrap.
  - The standing line and the Measure, Change and Remove buttons fit.
- **Flight at 1060x720:**
  - The notice, "Heating held until", the failing release with Retry, and the reminder all fit
    above Pause and Stop.
  - The flight header's "272 RAWs taken" is overprinted by "4 retakes". That is not this lane's
    code and is not seen at 1440. Reported for integration.
- **Plan at 1060x720:** the Holds rows are below the fold of the step list, which scrolls. That is
  acceptable.

### 8. Leftover processes

- The lane: none. A `Win32_Process` query for the c8b worktree, `impl\c8b\` and `--hold-watchdog`
  finds nothing of the lane's.
- Mine from the c8a review: the two demo hosts (82716, 82684's parent; 76932) are gone. Three
  watchdog helpers are still running, and I may not stop them:

  | PID | Started | Watching |
  | --- | --- | --- |
  | 82684 | 17:58:42 | `c8a-review\out\kdh\state\holds` |
  | 69404 | 17:59:12 | `c8a-review\out\kdh-grand\state\holds` |
  | 31332 | 18:00:07 | `out\probe\state\holds`, a record that can never be released, retried every 5 s for up to 48 h |

- This review: nothing left running. A query at commit time finds only the three helpers above;
  the GPU lock is not mine (`p4b-review2`), and I hold no queue ticket.

## Open (for the owner or a later lane)

- **R0. Step 6's measurement.** Replace the long/short ratio with a same-shutter comparison:
  - groups at the plan's shutter, each paired with a reference group taken in the quiet state (the
    held phase), as the helper did with `--pair`;
  - phases in A-B-A order, so drift is not read as the hold;
  - the first `settle_s` of the held phase excluded.

  Until then the action's "no measurable difference" should not be shown as a finding. The rig's
  acceptance at 0.89/0.98 cannot pass with the current probe.

- **R1. Network reach of outlet holds** (question 1). Choose between:
  - keep it, and say it in the settings text and the docs;
  - allow outlet holds to be defined only from the desktop's local UI, by making the host refuse
    `hold_define` for outlets from a client that is not a paired desktop; all clients share one key
    today, so this needs a design;
  - lower the cap for UI-made outlet holds.

  The owner's decision.
- **R2. Standing holds outlive the desktop that asked for them** (question 4). Suggest: the host
  releases standing holds when no desktop has polled for a few minutes, or the desktop releases
  them when it exits.
- Low: the cap's release of a standing hold during review is not shown; the device id field is too
  narrow; a stack's report reads "Holds:" from the journal only.
- Still open from before: Linux and macOS never compiled; the trace drawing not rendered; the
  `strehl-cli` example `native-cfa-develop` does not compile on this branch's base (missing field
  `body` in `image_out::Tone`; not this lane's code). `cargo build --examples` across the
  workspace fails on it.

## What the night's on-rig run must establish

- **"Measure this hold" while the furnace runs**, at the plan's shutter, with the thermostat log
  kept. With the current probe it is expected to read "no measurable difference" (R0); that run is
  then the falsifying control for R0.
  - Keep the frames, so a same-shutter comparison can be made from them.
  - The released phase must actually contain furnace-on minutes; the log decides.
- **The trace drawn in the Stack station** on two stacks: one shot held (flat, the hold's band, the
  "Holds:" line), and one shot through a furnace start, at 1 s (named from the start).
- **Step 8 with the camera.** Calibration applies the hold, the probe waits its settle, the time
  left is shown, Start takes it over (one thermostat change), and leaving Capture releases it. Also
  the planner's cap warning after a long review (F2).
- The host compiled for the Pi (`hold-sys.rs` `cfg(unix)`: `process_group`, `kill(-pgid, 0)`,
  `PR_SET_PDEATHSIG`), and the kill tests repeated there with the systemd timer.

Scratch `C:\strehl-scratch\impl\c8b-review` (renders, both scratch targets, the helpers' outputs)
is deleted after this commit; what is cited is in [c8b/](c8b/).

## Step 6 after rework (8d2c0a061)

### Verdict

**ACCEPT WITH FIXES for the comparison itself. Step 6 cannot yet run against a host.**

- **The comparison is what was ruled, with one difference in its error, and its numbers reproduce.**
- **I made two fixes, S1 and S2 (below).**
- **"Measure this hold" gets its frames through the stillness probe's request, which every host
  refuses.** Measured against the demo host. The fix belongs to `impl/rr-lanes`; my end-to-end test
  `c8b/e2e-measure.py` fails today for exactly that reason.
- **The desktop's order cannot see an eight-minute settle.** It runs released, held, released, five
  minutes each, and series C's stand took about eight minutes to settle after the furnace stopped.
  Its held reading and any settle it offers are therefore not trustworthy for a hold like this one.
  The night should use the scripted series below.

Scripts and outputs are in [c8b/step6/](c8b/step6/) (`series.py`, `series.txt`, `nulls.py`,
`compare-*.json`, `after-fix-*`).

### Fixes

- **S1. The offered settle was read from a plateau that had not settled.** The rule took the held
  phase's own second half as "settled". On series C that phase levelled off at 0.95 of the detail the
  stand had before the release, so it offered 90 s; the stand actually took about eight minutes
  (below).
  - Now, when a held phase came before the release, the held phase after it must come back to that
    level within two group sigmas.
  - If it does not, no settle is offered, and the line reads: "The stand had not settled by the end
    of the held phase: its last groups kept 0.95 of the detail it had before the hold was released.
    Its settle is longer than one phase; no settle time is offered. Measure with longer phases to
    find it."
  - Series C now gives that line (`after-fix-day-measure.txt`).
  - New test `a_held_phase_that_levels_off_short_of_the_earlier_level_offers_no_settle`, with a
    control that does come back. With the guard disabled the test fails (exit 101).
  - Limit: in the desktop's released-held-released order there is no earlier held phase, so the
    guard cannot fire there.
- **S2. "Less still with the hold applied" now says it can also be settling.** The line adds: "That
  can also mean it was still settling from before the hold, when a released phase came first:
  measure again with a longer settle." On 0 against 2 it reads that way
  (`after-fix-day-off-0-vs-2.txt`).

Checks after the fixes:

- `cargo test --locked -p strehl-cli --lib -- stillness_phases stillness_hold stillness_trace
  stillness::`: 36 passed, exit 0.
- `rustfmt --edition 2024 --check` on both files: exit 0.
- `cargo clippy -p strehl-cli --lib --tests --no-deps`: no finding in `stillness-phases.rs` (the
  crate's base lints remain elsewhere).
- `cargo test --locked -p strehl-ui --bin strehl-ui -- hold`: 41 passed.

### 1. Is the comparison what was ruled? (MEASURED and by reading)

Yes:

- one shutter across phases, each arm separately;
- the detail that repeats: the cross power of each member's two green lattices, whose noise is
  independent;
- each released phase judged against the held phases on both sides in time.

The error differs from the ruling. It is the scatter between half-phase blocks of one kind, taken in
consecutive pairs, not the scatter between phases. In the A-B-A reading, three of the four pairs lie
inside one phase, so a difference between two phases of one kind counts only a quarter.

Reproduced: `phases.py` with a release build of this head writes `phases.txt` byte-identical to the
lane's (59 commands, all exit 0):

| Reading | Kept | Verdict |
| --- | --- | --- |
| Series C, held 0, released 1, held 2 | 0.920 ± 0.020 (short 0.899) | helps, fast |
| Night | 0.946 ± 0.009 | helps |
| 2 against 3 | 1.034 ± 0.032 | no difference |
| 0 against 2 | 1.057 ± 0.012 | worse |

### 2. Why 0.920 against my 0.88 to 0.89, and is ± 0.020 honest?

Group by group, at 3.2 s, B2 relative to phase 0's mean (`series.txt`, 44 tiles clear in all 24
groups):

| Phase | Furnace | Detail |
| --- | --- | --- |
| 0 | off | 1.000, sd 0.007 |
| 1 | on | 0.898 (0.82 to 0.93) |
| 2 | off | 0.951 |
| 3 | idle | 0.991 |

- The comparison judges phase 1 against the mean of phases 0 and 2.
- Phase 2 is still recovering, so that reference is lower and the reading higher (0.92).
- Against the settled stand (phase 0) the furnace's cost is **0.90 kept** (short arm 0.88). That is
  the better estimate of what the hold is worth, and agrees with my first figure.
- ± 0.020 understates the error when the two neighbours differ by 5 to 6 %. The reference itself is
  uncertain by about half that difference (± 0.028), so an honest error is about ± 0.03.
- "Helps" stands either way: a loss of 8 to 10 % against two errors of about 6 %.

### 3. Phase 0 against phase 2: an after-effect, not drift (MEASURED from the frames)

Per group against time (`series.txt`, furnace state from `C-hold-thermostat.jsonl`):

- **Phase 0** is flat: 0.992 to 1.010.
- **The furnace runs** (phase 1): 0.82 to 0.93.
- **The furnace stops at about 685 s:**
  - the first group, inside the fan's run-on, reads 0.90;
  - for the rest of phase 2 (60 to 300 s after the stop): 0.94 to 0.97;
  - phase 3 climbs 0.98, 0.95, 0.99, 0.99, 1.00, 1.04 and is back within phase 0's scatter from
    about 460 s after the stop.
- The 0.4 s arm has the same shape.

A dip that follows the furnace and comes back is an after-effect. A slow drift of focus or position
would not return, and phase 0 shows none. Each probe moves the lens and comes back to the same
position, so a lens creep would not reset either. ARGUED from the shape; one stop only.

On the root's plan:

- **Recording 0 against 2 as a settle finding is supported.**
- **The adjacent null (2 against 3) is weak.** Phase 3's first half is still recovering (0.973), so
  it reads "no difference" only because its error is 0.03.
- **Settled nulls are cleaner:**
  - null-A, A-B-A on frames with no furnace and at least seven minutes after one: phase 0's first
    three probes, its last three, then phase 3's last three. Reads **1.002 ± 0.010**, no difference.
  - null-B, phase 0 against phase 3's last three: **1.001 ± 0.010**.
- **The settle the evidence suggests for this hold:** about 8 minutes (480 s, rounded up to 600 s for
  margin) after the furnace is held off, at 3.2 s and 0.4 s alike. That is from one furnace stop on
  one afternoon (MEASURED once).
- **The tool's words.** "Less still with phase 2" (the measure's "less still with the hold applied")
  would have told a user the hold made things worse, when the stand was still recovering from what
  ran before it. Qualified (S2). The 90 s it offered as a settle would have been wrong by a factor of
  five (S1).

### 4. Planted losses at my sizes (MEASURED, null-A, `compare-null-A-plant-*.json`)

| Planted | 3.2 s | 0.4 s |
| --- | --- | --- |
| 3 % | 0.972 ± 0.010, **helps** | 0.972 ± 0.018, no difference |
| 5 % | helps | helps |
| 8 % | helps | helps |
| 12 % | helps | helps |

On settled frames with three blocks a phase, the 3.2 s arm finds a 3 % loss.

The plant multiplies the released groups' values. It tests the threshold and the arithmetic, not the
camera chain.

### 5. The trace fixture and the record's explanation

Both are present.

- `--capture-fixture plan+stack-trace --route stack`, rendered by me at 1440x940 and 1060x720, from
  this head's build under the GPU lock, with settings in scratch. VERIFIED by inspection:
  - the plot is square and ruled;
  - the shaded less-still span is there, with the cap's mark at plane 41 and the "Heating held"
    band;
  - the "Holds:" line is there;
  - "The trace shows how far the shots of a group moved between exposures, not blur within one
    exposure ..." is there;
  - "Read from the per-group record, version 2 ..." is there;
  - everything fits at both widths.
- The record's "Rework" section explains the version 1 / version 2 difference (null sigmas, group
  35, the window's margin).

### 6. Processes

None of the lane's are running (`Win32_Process` query). My three helpers from the c8a review are
still running: 82684, 69404, 31332.

### The root's added question: does the measure reach a host?

**No.** It takes its frames through `measure_stillness`, which asks for
`capture_positions {positions: [at, at], kind: "test", shutters: [long, short]}`
(`capture-workspace.rs`, around line 2801). That is the same request as the calibration's probe, and
the host refuses it.

- Against the demo host (`strehl-capture-headless --demo`, my own port and folder):
  `{"error":"A test shot is one focus position"}`. MEASURED.
- `c8b/e2e-measure.py` is marked **EXPECTED TO FAIL TODAY**. It exits 1 with
  `expected_today: true` now. Once `impl/rr-lanes` is merged it must exit 0: the run accepted, two
  groups journalled, `capture_kind: test`.
- No verdict can be produced end to end on the demo even then. The demo keeps its RAWs on the
  simulated card, so the desktop never reads frames. The full chain runs only on the rig, with the
  camera saving to the PC.

### The night's procedure for step 6

The desktop's measure cannot run until the probe request is fixed. Even then its fixed released,
held, released order of five minutes each is shorter than this stand's settle. Use the rig lane's
scripted series (`hold.py`, as series C), with the furnace's switch times logged.

1. **Shutter: 1 s** (the acceptance figure), ISO 100, f/8, one focus position. Keep the short arm
   (0.125 s, ISO 800) for "fast or slow".
2. **Phases, one probe every 60 s:**

   | Phase | State | Length |
   | --- | --- | --- |
   | H1 | heating held off | 10 min; the reference, after any earlier run has settled |
   | R | released while the furnace runs | 5 min; the thermostat log must show it running at every read, or repeat |
   | H2 | held off | 15 min; the settle, about 8 min, then a settled stretch |
   | R2 | released again, if the furnace runs | optional |

3. **Control the same night:** the same series with the furnace idle throughout. Expect no
   difference, with its stated band.
4. **Keep:**
   - every RAW of both arms (or at least each group's `strehl stillness powers` JSON);
   - the thermostat log every 20 s;
   - the switch times;
   - `captures.json`.
5. **Compute** with `strehl stillness compare`:
   - R against H1 alone: the cost against a settled stand. Acceptance: 0.89 ± 0.02 kept.
   - R against H1 and H2's last 7 minutes.
   - H2 group by group: the settle.

   Report the settle and whether the tool's offered settle and its words agree.
