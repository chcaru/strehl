# Lane hold-close: a clean close of the desktop in a hold's kept time (2026-12-16)

Worktree `C:\strehl-scratch\impl\wt\hold-close`, branch `impl/hold-close`, from main fc52adab2. The
ledger row was allocated by the root. One build round; the independent review is the root's to run.
Scratch: `C:\strehl-scratch\impl\hold-close\`. No rig, no install, no deploy, no push.

The finding being fixed is [rig-day8.md](rig-day8.md), Part B, steps 12 and 13: a test desktop closed
(`shutdown`) in a kept time; the heating came back within seconds, but the host's Heating row read
`unknown`, an alert stood at the next Start, and that stack was marked `over_unsettled` from plane 1 and
released at its end instead of kept.

## 1. What a close did on main (fc52adab2)

**From the code (VERIFIED by reading):**

- The desktop's holds agent (`crates/strehl-capture/src/hold-desktop.rs`, `Agent`) is a thread of the
  desktop process, started by the Capture client (`crates/strehl-ui/src/capture-client.rs`, `run`). It
  has no `Drop` and no close path. Nothing on the way out tells the host anything.
- **Window close** (the owner's way: the close button, Alt+F4 or `WM_CLOSE`): `handle_close`
  (`app-editing.rs`) waits only for an export, presets, photograph history and edits; then eframe's
  `on_exit` saves preferences and the catalog, and the process ends.
- **Control interface `shutdown`** (the rig lane's way; headless only): `prepare_headless_shutdown`
  saves, `run_headless` returns, and the process ends.
- So both end the process exactly as a kill does, seen from the host. The hold's record lock goes with
  the process; the desktop's watchdog helper (`--hold-watchdog`) runs the hold's release program with
  the record's token. The host's desktop entry goes stale after `desktop_fresh` (15 s), the row turns
  `unknown` (`desktop_lost`), and the next hold put on over it is in `over` (`hold.rs`, "a hold put on
  over one never confirmed put back ... every such capture is marked from its first shot").
- **The rig's finding applies to the owner's window close.** The window path and the headless path
  differ only in what they save.

**At process level (MEASURED).**
`python -I -B experiments/frontier-impl-2026-12-10/hold-close/e2e-close.py --bin <bins>`
`--exe <bins>\strehl-ui.exe --out <scratch>`: the real `strehl-capture-headless --demo` on a scratch port, the hold fixture (a state file), and the real desktop launched by `scripts/strehl-control.py
launch --capture` (with `--gui` for a window) on scratch Capture settings, catalog and `LOCALAPPDATA`.
The host's entry: `Heating`, `on: desktop`, settle 90 s. One stack of 3 planes completes and keeps the
hold; 2 s later the desktop is closed; the host's row is watched for 22 s; then a second desktop is
started on the same settings, its words read (`plan-view`), and a second stack started, its alerts
read every 0.25 s. The window is the test desktop's own top-level window titled Strehl, found by process
id and image path, sent `WM_CLOSE` with `PostMessageW`; a kill is `taskkill /F` of that process id.
Base binaries: debug builds of fc52adab2 (`bins-base`). Run `run-base-2`, exit 1 (as expected on main).

| On main | Window close | `shutdown` | Killed |
| --- | --- | --- | --- |
| Process gone after | 191 ms, exit 0 | 363 ms, exit 0 | 121 ms |
| Heating released (fixture) after | 1993 ms (helper) | 2009 ms (helper) | 1983 ms (helper) |
| Host's row | `held`, then `unknown` from 12.98 s | `held`, then `unknown` from 12.77 s | `held`, then `unknown` from 13.01 s |
| Desktop's words before the next Start | "Heating: its desktop was lost, state unknown" | the same | the same |
| Alert during the next stack | the lost-desktop alert (below) | the same | the same |
| Next stack | marked `over_unsettled` from plane 1; `hold_released` `capture_end`, not kept; settle 90.06 s | the same (90.06 s) | the same (90.07 s) |

The alert, as the host gives it and the desktop shows it (`plan_view.holds.alerts`): "Heating: the desktop
that applied it was lost, so its state is unknown. That desktop puts it back on its own (its watchdog, or
30 s after losing this host); check it by hand. This clears when that desktop reports it released, or
when you dismiss it." The phone page (`web/app.js`, line 120) shows that same message with **Dismiss**
(and **Release now** when a desktop that runs it is connected); its row word for an unknown row is ":
its desktop was lost, state unknown (dismissed)" (VERIFIED by reading; not rendered). The alert cleared
when the marked stack ended (`alerts_after` empty), as on the rig.

So what the owner sees today after closing Strehl by its window within 15 minutes of a stack: the
heating comes back within about 2 s (by the helper), but the next evening's first stack shows the lost-
desktop alert, is marked from its first shot and gives its hold back at its end. A false alarm in
ordinary use.

## 2. The change

**Desktop only, in behaviour.** The host's code is unchanged (`hold.rs`, `worker.rs`, `web/app.js` are not
touched). The agent's code lives in the `strehl-capture` crate but only the desktop runs it; the host
binary does not use `Agent` (ARGUED from the code: no non-test caller in `strehl-capture`; not verified
by comparing release binaries). No saved file changes; no setting is added.

- **`hold-desktop.rs`.** `Agent::begin_close()` and `Agent::close_state()`, with `CloseState`
  (`Waiting`, `Confirmed`, `Unconfirmed`) and `CLOSE_CONFIRM_WAIT` (10 s). `begin_close` refuses any
  further hold ("Heating is not held now: Strehl is closing; press Start again once Strehl is open on
  this PC") and gives back, each with its own record and token, **only the holds the host's last state
  shows standing for this desktop** (kept for the next stack, or a stand). It does **not** tell the host
  first. `close_state`, once each is given back here, tells the host `hold_release_now` for each (on a
  thread of its own; a command every host since C8 knows). The host then asks this desktop for the
  release, which answers `released` in order (the release program is not run twice). `Confirmed` only
  when the host's state shows every such row of this desktop `released` (not by a watchdog) and nothing
  asked of it. A release that fails is never told to the host: `Unconfirmed` at once, and the record
  stays for the helper. A host that cannot be told: `Unconfirmed`. A release the host had already asked
  for is waited for too. `leave` gained a `close` flag; sleep and session end are unchanged.
- **`capture-client.rs`.** The agent is shared with the `Connection` (`OnceLock`), which gains
  `begin_close_holds` and `close_holds_state`. `STREHL_HOLD_CLOSE=off` is the off value: a close as on
  main.
- **`app-editing.rs`, `app-headless.rs`, `app.rs`, `capture-workspace.rs`.** The window's close, after
  everything else that holds a close up, cancels the close once, shows "Giving back Heating before
  closing; close again to close now", and closes when the close is `Confirmed` or `Unconfirmed`, at the
  holds' own time limit plus 10 s, or when the owner closes again. The headless `shutdown` waits the same
  way before the process ends. The desktop's log gets one line ("hold close: Heating: given back; the
  host has it", or why not), names only.

**What is deliberately left as on main:**

- A capture's own hold (a stack running when Strehl is closed): not given back by the close. The
  helper releases it when the process has gone and the host marks the stack from its last contact, as
  designed. Telling the host after the release would leave the shots taken during the release unmarked.
- A killed desktop, a crash, a power cut: no close runs; unchanged.

**Why the order matters (MEASURED, the first build, 04b2c714d).** The first build told the host first,
as the session-end notice does. With a release that fails (`fixture.fail-release` = `always`), the host's
row then read `releasing` through the 22 s watched (DERIVED from `desktop_call`: it waits `timeout_s` x 2
+ 15 = 35 s for a desktop that has gone), no alert stood, and the next Start did not start: "Heating: its
earlier release has not succeeded yet; Retry it, or release it by hand and Retry; the capture did not
start". That is worse than main, not the same, so 2fd6b0141 gives back first and tells only after
success. Run `run-br1` (binaries of 04b2c714d's code), scenario `window-fails`, exit 1; its window,
`shutdown`, killed and off scenarios passed.

**Default and off value.** On by default as a bug fix: the same release program runs at a close either
way; the change only routes a successful one through the host. `STREHL_HOLD_CLOSE=off` restores main's
close (shown below). The cost is a wait at the close of at most the hold's time limit plus 10 s; in the
runs below the process was gone 0.9 s to 1.1 s after the close.

## 3. Evidence on the change (MEASURED)

Branch binaries: debug builds of 2fd6b0141 (`bins-br2`). Run `run-br2`, the same script.

| On the branch | Window close | `shutdown` | Window close, release fails | Killed | Window close, `STREHL_HOLD_CLOSE=off` |
| --- | --- | --- | --- | --- | --- |
| Process gone after | 899 ms, exit 0 | 1051 ms, exit 0 | 281 ms, exit 0 | 129 ms (killed) | 179 ms, exit 0 |
| Heating released after | 67 ms (by the desktop) | 283 ms (by the desktop) | never (held) | 2017 ms (helper) | 1858 ms (helper) |
| Host's row | `released`, `by_hand`, from the first read | `released`, `by_hand` | `held`, then `unknown` from 13.05 s | `held`, then `unknown` from 13.09 s | `held`, then `unknown` from 12.95 s |
| Desktop's log | "given back; the host has it" | the same | "not confirmed (a release failed or the host was not told)" | none | none |
| Desktop's words before the next Start | "Heating released" | "Heating released" | "Heating: its desktop was lost, state unknown" | lost, as main | lost, as main |
| Alerts | none, before or during the next stack | none | the lost-desktop alert during the next stack | the same alert | the same alert |
| Next stack | no mark; held afresh, settle 90.00 s; `hold_kept` | no mark; settle 90.09 s; `hold_kept` | `over_unsettled` from plane 1; not kept; settle 90.10 s | `over_unsettled` from plane 1; `hold_released` `capture_end`; settle 90.09 s | `over_unsettled` from plane 1; `capture_end`; settle 90.09 s |
| Script verdict | pass | pass | pass (as main) | pass (as main) | pass (as main) |

The run: **5 of 5 pass, exit 0**. No journal carries the fixture's token or arguments (`journal_clean`,
every scenario). In the release-fails case the appliance stayed held, as on main: the old desktop's
helper keeps trying the failing release until the script stops it.

On main the same window and `shutdown` scenarios fail the script's clean-close check (section 1); on the
branch they pass. The release-fails, killed and off scenarios give main's result on both.

**Unit tests** (`hold::tests::session`, new): `a_close_gives_back_a_kept_desktop_hold_and_the_host_has_it`
(never `Confirmed` before the host's row reads released; row `released` `by_hand`; no alert, nothing
unsettled, no record left; the release program ran once; a hold asked while closing is refused),
`a_close_whose_release_fails_is_not_confirmed` (`Unconfirmed`; the host's row stays `held` for 3 s; the
record stays), `a_close_leaves_a_captures_own_hold_as_before`,
`a_close_with_nothing_held_waits_for_nothing`.
`cargo test --locked -p strehl-capture -- a_close_`: 4 passed, exit 0, "Compiling strehl-capture".

**Controls** (`python -I -B experiments/frontier-impl-2026-12-10/hold-close/mutations.py --repo <worktree>
--log <scratch>`; each mutation written, its test rebuilt ("Compiling strehl-capture") and run, the file
restored byte for byte): **5 of 5 caught**, exit 101 each, exit 0 overall.

| Broken | Caught by |
| --- | --- |
| a failed release is not `Unconfirmed` | `a_close_whose_release_fails_is_not_confirmed` |
| `Confirmed` once the host is told, before its row reads released | `a_close_gives_back_a_kept_desktop_hold_and_the_host_has_it` |
| the close gives nothing back | `a_close_gives_back_a_kept_desktop_hold_and_the_host_has_it` |
| the host told before the release (the first build) | `a_close_whose_release_fails_is_not_confirmed` |
| a capture's own hold given back at a close | `a_close_leaves_a_captures_own_hold_as_before` |

**Suites, lint, format** (Windows, debug, `CARGO_BUILD_JOBS=4`, line-tables debug info, NASM on `PATH`):

| Check, at 2fd6b0141 | Result |
| --- | --- |
| `cargo test --locked -p strehl-capture` | **301 passed**, exit 0 (297 before; 4 new) |
| the same, `--no-default-features` | first run: 300 passed, 1 failed, exit 101; again: **301 passed**, exit 0 |
| `cargo test --locked -p strehl-ui` | **1903 passed**, 61 ignored, exit 0 |
| `cargo clippy --locked -p strehl-capture [--no-default-features] --all-targets --no-deps -- -D warnings` | exit 0, both |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo fmt -p strehl-capture -p strehl-ui -- --check` | exit 0 |

"Compiling strehl-capture" (tests) and "Checking strehl-capture", "Checking strehl-ui" (clippy) were seen.
The one failure was `hold::tests::a_hold_over_an_unsettled_one_tells_the_owner_at_its_end` ("Timeout
waiting for held again"), a timed test with a 300 ms `desktop_fresh` that uses the tests' fake desktop,
not the agent this lane changed. It passed 5 of 5 alone (exit 0 each) and in the rerun of the whole suite.

## 4. Not done, risks

- **The review.** One independent review is owed; the root runs it.
- **The rig.** Not run here: the next rig night should repeat step 12 (close the test desktop by its
  window in the kept time, read the thermostat and the row, then Start) on the installed build.
- **The window's wait.** While the close waits, the window stays open with the status line. Not
  exercised on screen beyond `WM_CLOSE` and the process's exit times; no screenshot of the line (the
  offscreen helper has no close). Whether eframe keeps calling `update` while the window is minimised
  was not checked; closing from the taskbar of a minimised window may then wait the full limit or until
  closed again (UNVERIFIED).
- **A close in the instant the kept time ends.** If the host's own release of the kept hold is asked at
  the same moment, `hold_release_now` may be refused ("not held"); the close is then `Unconfirmed` and
  ends at once, but the host's own release is answered by the desktop first (it waits for the give-back),
  so its row still reads released (ARGUED).
- **The Pi payload.** None is needed for the behaviour (ARGUED: the host's code is unchanged). Whether
  the host binary's bytes change with the agent's code was not checked by a cross-build.
- **Mixed versions.** A new desktop with an old host: the new desktop uses only `hold_release_now` and
  the host's `/api/state`, both there since C8 (ARGUED; all scenarios here used the same build for both,
  and the host is unchanged). An old desktop with a new host: the host is unchanged, so as main.
- Saved state: none changed (rule 56 not engaged).

## 5. Scratch

Kept for the reviewer in `C:\strehl-scratch\impl\hold-close\bin\`: `base-fc52adab2\` and
`branch-2fd6b0141\`, each with `strehl-capture-headless.exe`, `strehl-ui.exe` (the desktop, also its own
watchdog helper) and `examples\hold-fixture.exe`, `examples\hold-desktop-agent.exe` (debug builds, 314 MB
in all). The scenario script takes either folder as `--bin` and its `strehl-ui.exe` as `--exe`. Run
outputs (`run-base-2.jsonl`, `run-br1.jsonl`, `run-br2.jsonl`, with their scratch folders) and the logs of
the suites, lint and mutations are beside it. The worktree's `target` folder was deleted. No process of
this lane is left running (`Get-CimInstance Win32_Process`, by path and command line under the scratch
folder).
