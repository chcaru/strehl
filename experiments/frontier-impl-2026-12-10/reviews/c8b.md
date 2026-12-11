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
