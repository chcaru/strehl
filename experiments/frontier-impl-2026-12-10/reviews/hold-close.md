# Review of lane hold-close: a clean close of the desktop in a kept time (2026-12-16)

Independent review, one round, of `impl/hold-close` at e58a1e8d9 (code 04b2c714d, 2fd6b0141; record
[../hold-close.md](../hold-close.md)), on `impl/review-hold-close` made from it. Findings and tests, no
product fix. Scratch: `C:\strehl-scratch\impl\review-hold-close\`. Scripts: [hold-close/](hold-close/).

Nothing here reached the owner's thermostat, the Pi, the camera, the owner's receiver or install. Every
host was `strehl-capture-headless --demo` on a free scratch port; every desktop was launched by
`scripts/strehl-control.py launch --capture [--gui]` on scratch Capture settings, catalog and
`LOCALAPPDATA`; the hold was the `hold-fixture` (a state file). Window messages went only to this
review's own test desktops, found by process id and image path: `WM_CLOSE` and a minimise to the main
window, and `WM_QUERYENDSESSION`, `WM_ENDSESSION`, `WM_POWERBROADCAST` to the hidden `StrehlHoldNotice`
window. Nothing was broadcast.

## Verdict

**Fit after one named change (H1).** The change does what it says for the case it was built for, and I
found no way for it to report "released" to the host for a hold that was not given back. One defect
weakens the reviewed session-end path: a shut-down or sleep that comes while the close's own release
runs is not held for it (H1, reproduced in unit tests and on the real desktop; a one-line fix, tested).
A second gap (H2) is not a regression from main but leaves the rig's symptom, and worse, in the last
moment of the kept time; it can follow later.

## Builds and binaries

- **Built here** (VERIFIED): the lane's head e58a1e8d9, `cargo build --locked -p strehl-capture --bins
  --examples` and `-p strehl-ui`, debug, `CARGO_BUILD_JOBS=4`, line-tables debug info, NASM on `PATH`,
  exit 0, "Compiling strehl-capture" and "Compiling strehl-ui" seen. Frozen copies in
  `bins-head\` (host, desktop, fixture, agent). Every "head" result below rests on these.
- **The lane's binaries** used only for main: `C:\strehl-scratch\impl\hold-close\bin\base-fc52adab2\`
  (debug builds of fc52adab2). Results marked "base" rest on them. The host source did not change between
  candidate 16's install (67a223b4e) and fc52adab2 (`git diff --stat 67a223b4e fc52adab2 --
  crates/strehl-capture/src crates/strehl-capture/web`: empty), so that host stands for the installed
  candidate 16 host (DERIVED).

## H1. A shut-down or sleep during the close's release is not held for it (defect, reproduced)

**What.** The close (`Agent::begin_close`, `leave(.., close = true)`) marks each hold it gives back in
`leaving` as `true` ("a notice's"). A sleep or session-end notice then calls `leave` again, which counts
in its time limit only the entries **not yet** marked (`.filter(|(_, notice)| !**notice)`), and the
close's give-back has already taken the hold out of `held`. So the notice's limit is 0: `WM_QUERYENDSESSION`
and `WM_ENDSESSION` return at once while the close's release program is still running. In a real
shut-down Windows then ends the process, and with it the release program (hold programs run in the
owner's kill-on-close job, session-hold 9.4); the record stays and the heating stays held until the PC
starts again and the receiver sweeps. This is the hole session-hold round 3 (R1) closed for a release
the host asked for, opened again for the close's own. The other order is also cut: a close that comes
between the query and the end replaces the notice with its own, whose limit counts nothing, and
`WM_ENDSESSION` stops waiting.

**Why it matters.** The owner's natural sequence is close Strehl, then Start, Shut down. On the rig the
heating's release takes about 5 s (rig-day8 step 12: the release read back 5.4 s after the close), so
the window is seconds wide. The kept row and the phone page promise "A shut-down of the PC that runs it
waits (up to its time limit) until it is given back". On main the same sequence is no better (the
process ends at once and its helper needs about 2 s, and a shut-down also ends the helper), so this is
not a regression from main in the heating's state; it is a promise the change keeps the process alive
to keep and then does not, and the reviewed notice path is weaker while a close waits.

**Unit tests (MEASURED).** Three new tests, in [hold-close/review-tests.patch](hold-close/review-tests.patch)
(applied to `hold-session-tests.rs`):

| Test | On the head e58a1e8d9 | With the fix |
| --- | --- | --- |
| `review_a_session_end_during_a_close_waits_for_its_release` (release 3 s, notice 0.5 s in) | **fails**: query held 216 us, end 1.8 us, not done | passes |
| `review_a_sleep_during_a_close_waits_its_moment` | **fails**: the sleep held 171 us | passes |
| `review_a_close_during_a_session_end_keeps_its_wait` (release 6 s, limit 20 s) | **fails**: end held 2.6 us, not done | passes |

`cargo test --locked -p strehl-capture -- review_`: 3 failed, exit 101, "Compiling strehl-capture" (log
`logs\review-tests-head.txt`). With the fix, `cargo test --locked -p strehl-capture --
hold::tests::session`: **32 passed** (the session tests, the lane's four and these three), exit 0,
"Compiling strehl-capture" (`logs\review-tests-fix.txt`).

**On the real desktop (MEASURED, head binaries).** `attacks.py --only close_then_session_end
close_then_sleep`: a kept Heating hold, its release 3 s; `WM_CLOSE`; 0.5 s into the release the
notice to the desktop's own notice window. Session end: `WM_QUERYENDSESSION` held **0 ms**,
`WM_ENDSESSION` **0 ms**; the release finished 2,483 ms after the notice, outlasting the block by 2,483
ms. Sleep: `PBT_APMSUSPEND` held **0 ms**; release done 2,493 ms after. (In the test nothing ends the
process, so the release then finished; a real shut-down would have cut it.)

**The smallest change** ([hold-close/h1-fix.patch](hold-close/h1-fix.patch)): in `leave`, count every
release under way, not only those not yet marked a notice's (delete the one `.filter(..)` line; marking
an entry already `true` as `true` changes nothing). The close's wait then also counts a release a notice
began, which is right.

## H2. A close in the last moment of the kept time leaves the host's row releasing (gap, not a regression)

**What.** If the host has just begun its own release of the kept hold (`between_stacks`) and this
desktop's last reading already shows the row `releasing` but its request has not yet been picked up,
`begin_close` finds nothing standing and nothing under way, waits for nothing, and the process ends.
The host's request is never answered: `desktop_call` waits for a desktop that has gone, the row reads
`releasing` through the 40 s watched, and the next Start is refused: "Heating: its earlier release has
not succeeded yet; Retry it, or release it by hand and Retry; the capture did not start". The heating
itself was given back (by the helper; the fixture read `released`, one release).

**Reproduced (MEASURED, head).** `attacks.py --only close_at_kept_end_late` (settle 8 s, so the kept
time is 8 s; release 2 s; `WM_CLOSE` 400 ms after `kept_until`): process gone 313 ms after the close,
no "hold close" line in its log, row `releasing` for the whole 40 s, next stack `stopped` with the words
above (journal `hold_applied` `outcome: failed`). **On main the same** (base binaries, the same
scenario): process gone 190 ms after the close, row `releasing` throughout, next stack `stopped`, the
heating released by the helper. So not a regression. It depends on timing: a second run on the head
(`attacks-head2.jsonl`) passed, because the desktop had picked up the host's request before the close
and waited for it (gone after 2,247 ms, row `released` `between_stacks`, next stack complete, unmarked,
kept). One failure in two tries at 400 ms after `kept_until`.

300 ms **before** `kept_until` (`close_at_kept_end`, head) it is fine, as the lane argued: the close gave
the hold back, "Release now" was refused (the host was already releasing), the close ended Unconfirmed
after 2,777 ms, and the host's own request was answered in order: row `released`, `between_stacks`, no
alert, next stack complete, unmarked, kept.

**The smallest change (ARGUED, not built):** at a close, also take a hold of this desktop that the
host's last state shows `releasing` (or asks of it in `desktop_requests`), give it back the same way,
and do not tell the host for it: wait (within the same limit) until `host_has_released` reads it, so the
host's own request is answered in order before the process ends.

## The attacks, item by item

### 1. Could the heating be left held, or reported released when it was not?

- **Reported released when not given back: not found.** The host is told only after `give_back_taken`
  succeeded, and `undo` runs the record's `check`: a release that exits 0 while `check` reads held is an
  error, so the close is Unconfirmed and the host is not told (VERIFIED by reading `undo_with`,
  hold.rs 1228). A hold program with no `check` is trusted on its exit code, as every other release path
  is (ARGUED; not new).
- **Release fails** (lane's `window-fails`, rerun on head): not told, row `held` then `unknown`, next stack
  marked `over_unsettled`, as main (MEASURED, table in section 7).
- **Host unreachable at the close** (`host_down`, head, MEASURED): host killed 1 s before `WM_CLOSE`; the
  heating released 364 ms after the close (by the desktop), the process gone 2,998 ms after it, log "not
  confirmed (a release failed or the host was not told)", one release. Not hung.
- **Host slow:** the tell has a 2 s connect and 5 s total timeout (`http_poster`); a failure is
  Unconfirmed at once (VERIFIED by reading). Not run.
- **Host restarted:** a new host's state has no row of this desktop; `host_has_released` is then true and
  the close is Confirmed without telling, which is right (it holds nothing of it). The desktop's own
  `release_unwanted` would release it anyway on the next fresh reading (ARGUED from `note_wanted`).
- **Two holds standing:** each is given back and told; `all()` stops telling at the first refused name,
  and one failed release makes the whole close Unconfirmed, so a successful one is then not told and its
  row reads `unknown` as on main (ARGUED; safe, conservative). Not run.
- **Closed again mid-release** (`close_twice`, head, MEASURED): release 6 s; second `WM_CLOSE` 0.5 s in;
  process gone **200 ms** after it, log "closed again before it was confirmed"; the heating came back
  (the helper; one completed release in the fixture's log). The host's row then read `releasing` from
  5.5 s, because this test's 8 s kept time ended while the gone desktop still counted as fresh (15 s);
  that is the host's behaviour for any desktop lost in the last 15 s of a kept time, main included, and
  not this change's.

### 2. Races with the paths that already give a hold back

- **Release now pressed just before the close** (`release_now_then_close`, head, MEASURED): release 3 s;
  `hold_release_now` from the phone page's command; `WM_CLOSE` 0.3 s into the release. The close waited
  for it (process gone 3,223 ms after the close), one release, row `released` `by_hand`, no alert, nothing
  `releasing` or `failing`; next stack complete, unmarked, kept, full settle (8.06 s). Its log line reads
  "hold close: : given back; the host has it": the names are empty in this case (cosmetic, L2).
- **The host's release at the end of the kept time:** before it, fine; after it, H2.
- **Sleep and session-end notices during the close:** H1. A notice first and the close after: the close
  replaces the notice and its limit (the third H1 test).
- **The helper's watchdog:** a Confirmed close removes the record, so the helper has nothing to do; a
  failed or cut release leaves the record and the helper releases it (seen in `close_twice` and
  `window-fails`). A double release is harmless (the release puts back what it found).
- **The receiver's sweep at the next start:** it sweeps only records whose owner's lock is free; a clean
  close leaves none (VERIFIED by the lane's unit test `records_left == 0`, rerun here). Not run.

### 3. A close while a capture runs

`close_during_capture` (MEASURED): Start, its hold held (`standing: false`), capturing; `WM_CLOSE` 5 s in.


| | Head | Base (main) |
| --- | --- | --- |
| Process gone after the close | 325 ms, no "hold close" line | 191 ms |
| Heating released after the close | 4,859 ms (the helper) | 4,865 ms (the helper) |
| Host's row | `held`, `unknown` from 12.87 s | `held`, `unknown` from 12.93 s |
| The stack | marked from plane 1, `desktop_lost` | the same |

So "a capture's own hold is left as today" holds at process level. Not run: a close in the second or so
between a stack's end and the desktop's next reading showing the row kept; by reading, the row is then
not yet `standing` in this desktop's view, so the close does as main (ARGUED).

### 4. The wait at close

- **How long:** at most the holds' own `timeout_s` plus 10 s (VERIFIED by reading `begin_close`). In the
  runs: 0.6 s to 3.9 s (above and section 7). On the rig the release takes about 5 s, so expect about 6 s.
- **What the owner sees:** the window stays open with the status line "Giving back Heating before closing;
  close again to close now" (VERIFIED by reading; not rendered, the offscreen helper has no close).
- **Second close:** closes at once (200 ms, above).
- **Minimised** (`minimised`, head, MEASURED): window minimised (`IsIconic` true), then `WM_CLOSE`: the
  close finished by itself, process gone 1,448 ms after it, released 319 ms after it by the desktop, row
  `released` `by_hand`, no alert, log "given back; the host has it". The lane's UNVERIFIED point is
  answered: the desktop keeps running its frame while minimised (app.rs already asks for one every 200
  ms then).
- **A session end or a kill during the wait:** a kill is as main (the lane's `killed`, rerun). A session
  end is H1.

### 5. Host code untouched; old and new hosts

- `git diff --name-only fc52adab2..e58a1e8d9`: in `strehl-capture`, only `hold-desktop.rs` (the agent)
  and `hold-session-tests.rs`; `hold.rs`, `session.rs`, `worker.rs`, `web/` and `src/bin/` untouched
  (VERIFIED). The agent has no caller in the host crate outside tests and the `hold-desktop-agent`
  example (VERIFIED by search), so no host behaviour changes. Whether the host binary's bytes change was
  not checked by a cross-build (UNVERIFIED); if it does, it is dead code.
- **What the desktop sends at the close:** only `hold_release_now`, a command bound to no revision and
  dispatched with no phase gate (`session.rs` 458), present since c8a (bd1b1cfa0); and it reads
  `holds.active[].standing`, present since c8b (87970be05). Against a host before c8b no row reads
  standing, so the close gives nothing back and behaves as main (ARGUED from the code). Against the
  candidate 16 host (same source as fc52adab2): every head scenario here ran the head host, whose source
  equals candidate 16's; the new desktop with the base host was not run (UNVERIFIED, DERIVED equal).

### 6. The off value and the default

- `STREHL_HOLD_CLOSE=off`: `begin_close_holds` returns `None` before touching the agent; the close then
  takes the same branches as main (`hold_close_pending` false, then `waited..` or the plain close), and
  headless `shutdown` too (VERIFIED by reading). The lane's `window-off`, rerun on head: row `unknown`,
  next stack marked, as main (MEASURED).
- **Default on:** justified as a bug fix once H1 is fixed: the same release program runs either way and
  the change only routes a successful one through the host. Until H1 is fixed, default on keeps a
  process alive whose notice window does not wait for the release it is running.

### 7. The lane's evidence, rerun

**The lane's process scenarios on the head** (`e2e-close.py`, head binaries, run `run-lane-head`,
**exit 0, 5 of 5 pass**; MEASURED):

| Scenario | Gone after | Heating released after | Row | Next stack |
| --- | --- | --- | --- | --- |
| window close | 960 ms | 90 ms (desktop) | `released` `by_hand` from the first read | complete, unmarked, kept, settle 90.01 s, no alert, words "Heating released" |
| `shutdown` | 2,301 ms | 1,208 ms | `released` `by_hand` | the same, settle 90.02 s |
| release fails | 606 ms | never (held) | `held`, `unknown` from 12.6 s | marked `over_unsettled`, not kept, one alert during |
| killed | 517 ms | 1,118 ms (helper) | `held`, `unknown` from 13.9 s | marked, not kept |
| window, off | 204 ms | 2,090 ms (helper) | `held`, `unknown` from 13.1 s | marked, not kept |

No journal leaked the fixture's token or arguments (`journal_leaks` empty, every scenario).

**On main** (base binaries, `--only window shutdown`, exit 1, both fail the clean-close check, for the
reason claimed): window close gone 181 ms, heating released 2,188 ms after (helper), row `held` then
`unknown` from 13.0 s, next stack marked `over_unsettled` from plane 1, not kept, one alert during it;
`shutdown` the same (359 ms, 2,057 ms, `unknown` from 12.7 s). MEASURED.

**The lane's unit tests and the mutations each catches** (by reading the mutations and tests):

| New test | Mutation it catches |
| --- | --- |
| `a_close_gives_back_a_kept_desktop_hold_and_the_host_has_it` | `Confirmed` once told (before the row reads released); the close gives nothing back |
| `a_close_whose_release_fails_is_not_confirmed` | a failed release not Unconfirmed; the host told before the release (the first build) |
| `a_close_leaves_a_captures_own_hold_as_before` | a capture's own hold given back at a close |
| `a_close_with_nothing_held_waits_for_nothing` | none of the lane's five; it pins the zero wait |

**Further mutations of mine** (`hold-close/mutations-review.py`, each written, the `a_close_` tests
rebuilt and run, the file restored byte for byte; `git status` clean of source after): **all four
survive** (4 passed, exit 0, "Compiling strehl-capture" each; MEASURED):

| Mutation | Effect if shipped |
| --- | --- |
| `Confirmed` while the host still asks this desktop for the release (`!asked` dropped) | the close may end before its answer reaches the host |
| a row ended by a watchdog counts as the host having it | log words only |
| a host that refused or could not be told counts as `Confirmed` | log words only (the close ends either way) |
| the wait is zero when the close gives nothing back of its own (a release under way not waited for) | a close during a release the host asked for ends at once, as main; `release_now_then_close` would show it |

None of them can leave the heating held (the release has run before any of these is read); they show
the "host has it" side is held by the process scenarios, not by the unit tests.

No unit test covers the desktop side (`app-editing.rs`: the second close, the status line, the Close sent
when done; `capture-client.rs`: the off value). They rest on the process scenarios only.

**Suites, lint, format at e58a1e8d9** (MEASURED; logs in `logs\`):

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-capture` | first run (beside the process scenarios): 300 passed, 1 failed, exit 101 (`worker::checker_tests::a_late_verdict_..._are_recorded`, a timed replay, no holds); alone: **301 passed**, exit 0 |
| the same, `--no-default-features` | first run (beside them): 299 passed, 2 failed (`the_desktop_releases_a_hold_its_host_no_longer_asks_for`, the known timed flake of session-hold 9.3, and `a_checker_killed_in_a_long_stack_is_still_given_up_on`); alone: **301 passed**, exit 0 |
| `cargo test --locked -p strehl-ui` | **1903 passed**, 61 ignored, exit 0, "Compiling strehl-ui" |
| `cargo clippy --locked -p strehl-capture --all-targets --no-deps -- -D warnings`, both feature sets | exit 0 each, "Checking strehl-capture" |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0; "Checking strehl-capture" and "Compiling strehl-ui" seen (not cached) |
| `cargo fmt -p strehl-capture -p strehl-ui -- --check` | exit 0 |

### 8. The owner's next evening after a clean close

At process level (the window and `shutdown` rows above, head): the heating given back by the desktop,
the host's row `released` `by_hand` from its first read, no alert in the host's state after the close,
before the next Start or during it (the phone page lists exactly those alerts, `web/app.js` line 120;
its row word for a released row is "Heating released", line 96: VERIFIED by reading), the desktop's own
words before the Start "Heating released", and the next stack held afresh, settled in full (90.01 s
and 90.02 s against 90 s), unmarked, and kept at its end.

## Lower findings

- **L1.** The close's give-back is told and confirmed per close, but a refused "Release now" for any
  name ends the whole close Unconfirmed without telling the rest (above, two holds). Conservative; note
  only.
- **L2.** Log line with no names: "hold close: : given back; the host has it" when the close waited only
  for a release already under way. Say "a release under way" instead.
- **L3.** `shutdown` (headless) has no "close again" path: a second `shutdown` waits the same limit. Rig
  scripts only.

## Not checked

The rig; a real Windows shut-down; the new desktop against the frozen base host; an old (c8a) host;
two holds standing at a close; a host that is slow rather than gone; the receiver's sweep after a
failed close; a cross-built Pi host to compare bytes; the status line on screen.

## Processes and scratch

Every process this review started was a child of its scripts and was stopped by them (desktops by
`WM_CLOSE` or `taskkill /PID` of their own id, hosts by their handle, helpers by the harness's
`kill_helpers` on this review's scratch folders). After the last run no process had this review's
scratch folder in its path or command line (`Get-CimInstance Win32_Process`). The build's `target`
folder (7.2 GB) is deleted. Kept: `bins-head\` (157 MB, the frozen head binaries), `logs\` (every
suite, lint, mutation and scenario log quoted here) and the scenario folders, all small.

## Second pass: the lane's answer at 736f00f26 (record cb0c81652)

One bounded pass by diff (`git diff 2fd6b0141 736f00f26 -- crates`) and runs. **Verdict: fit to
integrate at 736f00f26.**

- **H1, fixed as meant (VERIFIED by reading, MEASURED).** `leave` no longer filters on `!notice`: every
  release under way counts in a notice's limit, the close's own included. The three review tests pass:
  `cargo test --locked -p strehl-capture -- hold::tests::session` at 736f00f26, **37 passed**, exit 0,
  "Compiling strehl-capture". On the real desktop (the lane's binaries `branch-736f00f26`, `attacks.py
  --only close_then_session_end close_then_sleep close_at_kept_end close_at_kept_end_late`, exit 0): a
  session end 0.5 s into the close's 3 s release was held **2,579 ms** (the release done 96 ms before
  the block ended; 0 ms at e58a1e8d9); a sleep was held **1,513 ms** (its most; 0 ms before).
- **H2, as the lane says (VERIFIED by reading).** At a close a hold the host shows `releasing` (or asks
  of this desktop) is given back and not told; `Told::Failed` now waits up to 3 s for a state read after
  the refusal and keeps waiting only if that read shows the host releasing them itself. `Confirmed`
  still comes only from `host_has_released` (rows of this desktop released, not by a watchdog, nothing
  asked), so it cannot report released falsely. A host that never leaves `releasing`: `Waiting` until
  the unchanged limit (`timeout_s` plus 10 s), then "not confirmed in time" and the close goes on; the
  second close is unchanged. A refusal then a read showing released: `Confirmed` (checked before the
  told state). A row released another way (`watchdog`) or not releasing: `Unconfirmed`. MEASURED at
  process level: the close 300 ms before the kept time's end is now Confirmed (row `between_stacks`,
  next stack complete, unmarked, kept); 400 ms after it passed too, but in this one try the desktop had
  already taken the host's request ("a release under way"), so the new path rests on the lane's unit
  tests (`a_close_gives_back_a_hold_the_host_is_releasing_and_waits_for_its_answer`,
  `a_close_as_the_kept_time_ends_waits_for_the_hosts_own_release`), not on my run.
- **Outside the close path (VERIFIED by reading).** The notice path changes only by the H1 line. The
  `releasing` take applies only when `close` is set; it also covers a capture's own hold the host is
  already releasing (a cap, Release now), which the close now waits for instead of leaving to the
  helper: the host had asked for that release, so this is the safe side. Kept time and host code: not
  touched. Off: `hold_close_off` now trims and ignores case; `off` still returns `None` before the
  agent, so a close with it equals main's.
- **My four surviving mutations are now caught** (`mutations-review.py --filter hold::tests::session`,
  each "Compiling strehl-capture", exit 101, file restored, `git status` clean): `!asked` dropped and
  the watchdog end ignored, by `a_close_reads_the_hosts_rows_of_this_desktop_only`; a refused tell
  counted `Confirmed`, by `a_close_whose_host_refused_and_is_not_read_again_is_not_confirmed` and
  `a_close_as_the_kept_time_ends_waits_for_the_hosts_own_release`; a zero wait with only a release
  under way, by `a_close_during_a_release_the_host_asked_for_waits_for_it`. Desktop side:
  `cargo test --locked -p strehl-ui -- hold_close`, **8 passed**, exit 0. The lane's other eleven
  mutations were not rerun.
- **Not checked this pass:** the full suites, clippy and fmt at 736f00f26; the new `releasing` path at
  process level with the request not yet taken; the rig. Results: `hold-close/results/attacks-736.jsonl`
  and `mutations-736.jsonl`. The target folder is deleted again.
