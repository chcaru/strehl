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
`--exe <bins>\strehl-ui.exe --out <scratch>`: the real `strehl-capture-headless --demo` on a scratch
port, the hold fixture (a state file), and the real desktop launched by `scripts/strehl-control.py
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

- **The review.** Done; its changes are in section 5.
- **The rig.** Not run here: the next rig night should repeat step 12 (close the test desktop by its
  window in the kept time, read the thermostat and the row, then Start) on the installed build.
- **The window's wait.** While the close waits, the window stays open with the status line. Not
  exercised on screen beyond `WM_CLOSE` and the process's exit times; no screenshot of the line (the
  offscreen helper has no close). A minimised window's close finishes by itself (the review, and 5.4).
- **A close in the instant the kept time ends.** Handled since 736f00f26 (section 5.2).
- **The Pi payload.** None is needed for the behaviour (ARGUED: the host's code is unchanged). Whether
  the host binary's bytes change with the agent's code was not checked by a cross-build.
- **Mixed versions.** A new desktop with an old host: the new desktop uses only `hold_release_now` and
  the host's `/api/state`, both there since C8 (ARGUED; all scenarios here used the same build for both,
  and the host is unchanged). An old desktop with a new host: the host is unchanged, so as main.
- Saved state: none changed (rule 56 not engaged).

## 5. After the review

Review: [reviews/hold-close.md](reviews/hold-close.md) on `impl/review-hold-close` (1c4de68de), verdict
"fit after one named change (H1)". The root asked for H1, H2 if small, and desktop-side unit tests.
Code: 736f00f26.

### 5.1 H1: a sleep or session end during the close's own release (fixed)

**The patch, read as its second reader.** `leave` counted in a notice's time limit only the releases in
`leaving` not yet marked as a notice's. The close marks its own, so a later notice counted nothing and
returned at once. The patch deletes that one `.filter`. Why it is safe for the notice path the three
earlier rounds checked:

- R1's case (a release the host asked for, under way, unmarked) is counted exactly as before: it was
  in the filter's output and still is.
- An entry already marked stays marked: setting `true` on `true` changes nothing.
- `wait_left` already waited on every marked entry; the only change is the bound it waits to. That bound
  is each release's own `timeout_s`, the same limit the earlier rounds accepted for a notice.
- A second notice after a first (a sleep after a query, say) was the same hole; it is now closed too.
- `Resume` reads the same limit to wait for releases the sleep froze; a longer limit only waits longer
  for a release that is still running, and returns as soon as none is.

**Evidence (MEASURED).**

- Unit, the reviewer's three tests taken as they are: on 2fd6b0141's agent all three fail
  (`failing-first.py`, below); on 736f00f26 they pass.
- Real desktop (`hold-close/attacks.py`, the reviewer's script copied with two scenarios added; kept
  Heating, release 3 s or 6 s):

| Scenario | 2fd6b0141 | 736f00f26 |
| --- | --- | --- |
| `WM_CLOSE`, then a session end 0.5 s into the 3 s release | query 0 ms, end 0 ms; release done 2,493 ms after the notice: **fail** | query held 2,577 ms; release done 2,491 ms after the notice, inside the block: pass |
| `WM_CLOSE`, then a sleep 0.5 s in | sleep held 0 ms: **fail** | sleep held 1,514 ms (its 1.5 s): pass |
| Session end first (6 s release, limit 20 s), `WM_CLOSE` between the query and the end (added here) | query 4,007 ms, end 0 ms; the release finished 10.5 s after the end (the process had gone; the helper ran it again): **fail** | query 4,015 ms, end held 1,653 ms, the release done 98 ms before the end returned; one release: pass |

### 5.2 H2: a close as the kept time ends (fixed)

**The change (small, in the agent).** At a close, a hold of this desktop that the host's last state
shows it releasing itself (row `releasing`, or a release asked of this desktop) is given back too, and
the host is not told of it; the close waits until the host's own request is answered, in order. When
"Release now" is refused (the host began its own release after this desktop's last read), the next
state read decides: the host releasing them is waited for; otherwise, or with no read within 3 s, the
close goes on Unconfirmed, as before. Never reported released on hope: the desktop answers the host's
request "released" only from a give-back that succeeded; a failed one leaves the record and the
helper, as on main. The second close and the time limit are unchanged.

**Evidence.**

- Unit (MEASURED): two tests, deterministic (the desktop's readings fed by hand).
  `a_close_gives_back_a_hold_the_host_is_releasing_and_waits_for_its_answer` (the reviewer's case: last
  reading `releasing`, no request yet) and `a_close_as_the_kept_time_ends_waits_for_the_hosts_own_release`
  (last reading still standing; "Release now" refused). Both fail on 2fd6b0141's agent and pass on
  736f00f26; each ends with the row `released` `between_stacks`, one release, no alert.
- Process (MEASURED): not reproduced failing here. On 2fd6b0141's binaries the reviewer's
  `close_at_kept_end_late` (close 400 ms after `kept_until`) passed 3 of 3, and a sweep at 60, 120, 200
  and 300 ms after it passed 4 of 4: each time the desktop had picked up the host's request before the
  close. (The reviewer saw 1 failure in 2.) On 736f00f26: `close_at_kept_end_late` 3 of 3 pass (gone
  2,175 to 2,197 ms after the close, row `released` `between_stacks`, next stack complete, unmarked);
  the sweep 4 of 4 pass, three of them through the new path (log "Heating: given back; the host has
  it").

### 5.3 Desktop-side tests and mutations

- `app-hold-close-tests.rs` (8 tests, `cargo test --locked -p strehl-ui -- hold_close_tests`: 8 passed,
  exit 0): the wait until confirmed and its log line said once; Unconfirmed goes on at once; the limit;
  the second close; "a release under way" when no name was given back (the review's L2); only `off`
  turns the close off; a workspace with no connection waits for nothing. The pure step is
  `HoldClose::{begin, step, closed_again}`; `hold_close_off` holds the off value's rule.
- Five more agent tests: the host's rows read (released, standing, releasing) for this desktop only; the
  two H2 cases; a refused telling with no read afterwards is Unconfirmed within 6 s; a close during a
  release the host asked for waits for it.
- `failing-first.py` (2fd6b0141's `hold-desktop.rs` written in with only the test reader added, the
  session tests run, the file restored byte for byte): 31 passed, **6 failed**, exit 101: the three
  review tests, the two H2 tests, and the reads test (that commit had no "releasing" read).
- `mutations.py`, **15 of 15 caught** (exit 101 each): the earlier five; the reviewer's four survivors
  (`!asked` dropped, a watchdog's row counted, a refused telling counted Confirmed, the wait zero
  without names); H1 undone; H2 undone twice (no give-back of a releasing hold; a refused telling not
  decided by a fresh read); three on the desktop side (the wait past its limit, a second close that does
  not stop it, the off value never off). The last H2 mutation first survived a parallel run, because the
  test's telling happened later than intended under load; the test now waits for the give-back and
  feeds its readings by hand, and the mutation is caught.

### 5.4 The lane's five and the reviewer's other attacks (736f00f26, MEASURED)

- `e2e-close.py`: **5 of 5 pass, exit 0**. Window: gone 802 ms after the close, released 68 ms after
  it, row `released` `by_hand`, next stack unmarked and kept. `shutdown`: 996 ms, 289 ms, the same.
  Release fails: row `held` then `unknown` from 12.8 s, next stack marked, as main. Killed and off: as
  main.
- `attacks.py`, all ten: **10 of 10 pass, exit 0**: the three H1 rows above, closed twice (gone at once,
  "closed again before it was confirmed"), minimised (gone 828 ms after, `by_hand`), host down
  (Unconfirmed, gone 5.3 s after: the 3 s wait for a read added 2.3 s), Release now then close (waited,
  `by_hand`, "a release under way"), 300 ms before the kept end, 400 ms after it, during a capture (left
  as main: gone 169 ms after, row `unknown`).

### 5.5 Suites, lint, format (736f00f26)

Run alone, nothing else of this lane running (Windows, debug, `CARGO_BUILD_JOBS=4`, line-tables debug
info, NASM on `PATH`):

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-capture` | **309 passed**, exit 0 (301 before; 8 new) |
| the same, `--no-default-features` | **309 passed**, exit 0 |
| `cargo test --locked -p strehl-ui` | **1911 passed**, 61 ignored, exit 0 (8 new) |
| `cargo clippy --locked -p strehl-capture [--no-default-features] --all-targets --no-deps -- -D warnings` | exit 0, both |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo fmt -p strehl-capture -p strehl-ui -- --check` | exit 0 |

"Compiling strehl-capture" and "Compiling strehl-ui" (tests), "Checking strehl-capture" (clippy) seen.

### 5.6 Not fixed, found

- L1 (the review): with two holds standing, one refused "Release now" leaves the whole close
  Unconfirmed. Unchanged; safe, conservative.
- L3: a second headless `shutdown` waits the same limit. Unchanged (rig scripts only).
- Host down: the close now waits up to 3 s for a fresh read before it goes on Unconfirmed.

## 6. Scratch

Kept for the reviewer in `C:\strehl-scratch\impl\hold-close\bin\`: `base-fc52adab2\`,
`branch-2fd6b0141\` (the reviewed code) and `branch-736f00f26\` (after the review), each with
`strehl-capture-headless.exe`, `strehl-ui.exe` (the desktop, also its own watchdog helper) and
`examples\hold-fixture.exe`, `examples\hold-desktop-agent.exe` (debug builds, about 470 MB in all).
The scenario scripts take any folder as `--bin` and its `strehl-ui.exe` as `--exe`. Run outputs (`run-*.jsonl`, `r2-*.jsonl`, `r3-*.jsonl`, with their scratch folders) and the logs of the
suites, lint and mutations are beside it. The worktree's `target` folder was deleted. No process of
this lane is left running (`Get-CimInstance Win32_Process`, by path and command line under the scratch
folder).
