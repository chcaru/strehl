# Lane spot-flake: the restart test that failed now and then (2026-12-14)

The question: can the installed build (candidate 13, whose `strehl-ui` is the same as candidate 14's)
lose or ignore a photograph's edits when a queued stack survives a restart? It started from one
intermittent desktop test,
`app::activities::tests::a_queued_start_across_a_restart_keeps_the_photographs_edits_and_dots`,
which the integration agent saw fail once in the full suite and twice in 8 solo runs, rendering
exposure 0.0 instead of the saved 0.75.

Worktree `C:\strehl-scratch\impl\wt\spot-flake`, branch `impl/spot-flake`, from main 3627c269e.

## The answer

- **The failure is in the test only (VERIFIED).** The test kept the session from before its simulated
  restart alive while that session's render ended. When the render's end fell in the session's first
  frame, that old session started its own copy of the queued Start. Its editor, which the test had
  filled by hand and never marked saved, then wrote its older edits (exposure 0.0) over the edits file
  the test had just written (0.75). The restarted queue read that file. A real restart ends the old
  process, so nothing of it runs again.
- **The installed build loses no edits on this path (MEASURED on candidate 13, below).** Across a real
  crash and restart, a queued stack that names a photograph reads that photograph's saved edits and dots
  when it starts, in 10 of 10 runs, 5 of them under load. The photograph's own edits and dots files were
  byte-identical after every run (13 of 13).
- **What the installed build does ignore, by design and already on the open list:** a stack queued with
  "Queue a render" never names a photograph, because no photograph is open while a stack renders. So the
  queued run, before or after a restart, carries no edits: its new photograph opens with default edits
  and no dots. The older photograph's files are untouched (MEASURED, 3 of 3 runs). This is open item 3 of
  the README's evening list ("a queued re-stack that survives a restart does not carry the dots,
  silently"); it is not a race, and this lane did not change it.

## 1. The cause, reproduced

**Where.** The test, `crates/strehl-ui/src/app-activities-tests.rs`, function
`a_queued_start_across_a_restart_keeps_the_photographs_edits_and_dots`, at its
`poll_until(&mut app, |app| app.job.is_none())` before the hub is swapped. The product functions on the
failing path:

1. `StrehlApp::activities_frame` (`app-activities.rs`) builds the queue's `StartGate` with
   `heavy_busy = self.job.is_some() || self.activity_hub.activities.heavy_busy()`.
   `Activities::heavy_busy` (`activity.rs`) reads the statuses reported in the previous frame.
2. In a session's first frame there is no previous report. If the render's `Finished` event is already
   waiting when that frame runs, `poll` (`app.rs`) clears `self.job` and `heavy_busy` is false in the
   same frame, so `drive_queue` takes the queued item and `launch_queued` starts it.
3. `launch_queued` reads the photograph's edits with `edits_of`: the editor holds the photograph, so it
   takes the editor's recipe (the test's fixture, exposure 0.0).
4. `launch_render` calls `EditWorkspace::reset_document`, which calls `EditWorkspace::flush`
   (`edit-workspace.rs`). The fixture's editor has `loaded` set and `saved_revision` unset, so `flush`
   saves the editor's recipe to `result.strehl-edits.json`, over the 0.75 the test wrote behind the
   editor's back.
5. The restarted hub's run then reads that file (`read_saved_edits`) and renders 0.0.

**How a healthy run differs at the failing instant.** In a healthy run the render's end is handled in the
second frame or later. The previous frame reported the running render, so `heavy_busy` holds the old
queue for that one frame; `job` is then `None`, the test's loop stops, and the old queue never starts.
The edits file still holds 0.75.

**Reproduced (MEASURED).** A probe test (`spot-flake/probe-tests.rs`, `probe_spot_flake`; appended to
the test file for the runs and removed before the commit) repeats the test's steps in a loop and records,
per run, the frame in which the first render's end was handled, whether the old queue started, what the
edits file held afterwards and what the restarted run rendered. Command:
`cargo test --locked -p strehl-ui -- app::activities::tests::probe_spot_flake --exact --ignored
--nocapture --test-threads=1` with `PROBE_RUNS` and `PROBE_DELAY_MS` (`spot-flake/probe.ps1`); exit 0 for
each run of the probe (it reports, it does not assert).

| Arm | Runs | End handled in frame | Old queue started | Edits file after | Rendered | Failed |
| --- | --- | --- | --- | --- | --- | --- |
| No delay (the test as it was) | 100 | 1: 1 run; 2: 97; 5: 1; 9: 1 | in the frame-1 run only | 0.0 in that run, 0.75 in 99 | 0.0 / 0.75 | 1 |
| 300 ms before the first frame | 30 | 1 in every run | 30 of 30 | 0.0 in 30 | 0.0 in 30 | 30 |
| 300 ms, saved dots differ from the editor's | 30 | 1 | 30 of 30 | 0.75 in 30 | 0.75 in 30 | 0 |
| 300 ms, old queue held (the fix) | 30 | 1 | 0 | 0.75 in 30 | 0.75 in 30 | 0 |
| No delay, old queue held (the fix) | 100 | 2: 98; 6: 1; 7: 1 | 0 | 0.75 in 100 | 0.75 in 100 | 0 |

- The deliberate 300 ms pause before the first frame makes the rare timing certain: 30 of 30 fail.
- **The dots file was never written** in any arm. When the saved dots equal the editor's, the save finds
  the file already holds them. When they differ, the save refuses ("The dust dots were not saved: their
  file on disk is not the one this photograph opened with") and, because the dots are saved first, it
  does not write the edits file either; the error lands in the editor's status.

## 2. Test fault or product race

It is (a), a fault in the test. The evidence:

- The bad interleaving needs two queues in one process: the old session's, still running, and the
  restarted one. A restart ends the old process. On candidate 13 a relaunch after a crash opened no
  photograph (`photo` null in every one of 13 snapshots after a restart) and the queue came back paused
  (MEASURED).
- The first-frame start is real product behaviour but harmless: in a session's first frame the queue may
  start in the same frame as a render's end, not one frame later. A restarted queue comes back paused,
  so this cannot meet a restart; within a session the queue then reads the open editor, which holds the
  owner's current edits (ARGUED from code).
- The write that harmed the file came from an editor holding older edits than the file on disk. In the
  product the editor is the only writer of an open photograph's edits file, and a photograph opened by
  the editor is marked saved on load (`saved_revision` set in `EditWorkspace::poll` on load), so `flush`
  writes only edits the owner made. The test's fixture set `loaded` by hand and left `saved_revision`
  unset, and then wrote the file behind it (ARGUED from code; the real-path runs below agree).
- On the real path, the run read the saved file and left it alone in every run (section 3).

What the owner would see if this ever happened (it cannot without a second writer of the edits file,
ARGUED): the photograph's edits file holding the editor's edits, which in the product are the owner's own
latest edits. Nothing in the product writes default edits over saved ones on this path.

## 3. The real path on candidate 13

`C:\strehl-scratch\impl\integration\c13\package\Strehl.exe`, headless through
`scripts/strehl-control.py`, on a scratch library (scratch `LOCALAPPDATA`, so the engine cache was
`...\real\lib\state\strehl\warpmaps` by the render log; scratch catalog, output and capture settings).
Sources: two copies (`a`, `b`) of the kept stack
`C:\strehl-scratch\impl\rig\caps\night5\stack-1797248726810-52011` (36 frames), copied to scratch so
nothing could write into the kept folder. Every render under `gpu.lock`, with 35.7 to 36.9 GB free.

Set-up (`spot-flake/setup.py`, `spot-flake/dots.py`; MEASURED):
- Stack B rendered once; its photograph (`result.tiff`) given exposure 0.75 with `set_develop`.
- The ground key was not seeded on opening ("not a dark ground"), so it was put on by hand
  (`backdrop` ground key, pedestal 0.00141, threshold 0.0005) and two dots were cleared with
  `clear_ground_spot` ("cleared 48 px", "cleared 330 px"). Saved beside the photograph: edits file
  `86d2fe7c1b22254c` (exposure 0.75), dots file `4cfdcf6147331448` (2 dots), first 16 hex digits of
  SHA-256.

Each trial (`spot-flake/trial.py`, `spot-flake/batch.ps1`): launch; render A; while it renders, queue B
with `queue_stack` (the product's "Queue a render"); end the desktop by its own process id with
`taskkill /T /F` (a crash); remove its catalog lease once the process is gone; launch again on the same
state; `resume_queue`; wait for B's run; read what the new run carried and hash B's photograph's files.
Two modes:
- **product**: the queued item as the product makes it. On disk it names no photograph
  (`"photo": null`) and there is no extras file.
- **attach**: after the crash, with no desktop running, this worktree's build gives the queued item B's
  photograph and an older frozen recipe (exposure 0.0, no dots), as a queued Start made with the
  photograph open would carry (`probe_attach_photo`, which uses the product's own `activity_queue::load`
  and `save`). This is the test's path; the product cannot make this state today (section 4).
Load: 24 busy processes (of 32 logical processors) from the restart to the run's end, started and stopped
by the trial by their own ids.

Results (MEASURED; `spot-flake/trials.jsonl`, one line per trial; every trial script exited 0):

| Mode | Load | Trials | Item on disk before the crash | After the restart | The queued run carried | New photograph opened with | B's edits and dots files |
| --- | --- | --- | --- | --- | --- | --- | --- |
| attach | none | 5 (a01, a03, a05, a07, a09) | no photograph; then attached, frozen exposure 0.0, no dots | no photograph open; queue paused | edits `86d2fe7c` (0.75), dots `4cfdcf61` (2): 5 of 5 | exposure 0.75, 2 dots | unchanged, 5 of 5 |
| attach | 24 | 5 (a02 to a10, even) | as above | as above | as above: 5 of 5 | exposure 0.75, 2 dots | unchanged, 5 of 5 |
| product | none | 1 (t02) | no photograph, no extras file | as above | nothing: no edits file in the run | exposure 0.0, no dots | unchanged |
| product | 24 | 2 (p03, p04) | as above | as above | nothing: 2 of 2 | exposure 0.0, no dots | unchanged, 2 of 2 |

- In every trial the run was B's (its log names `src\b`), it ended "Stack saved", the engine was not
  given `--region-recipe` (a development-only recipe is not sent, as designed), the desktop shut down
  cleanly and its process was gone.
- With the photograph named, the run took the photograph's saved edits and dots (0.75, 2 dots) over the
  older recipe frozen in the queue (0.0, none), byte for byte, 10 of 10. This is the test's path, in the
  real binary.
- A first trial (t01) stopped at the relaunch: the crashed desktop had left its catalog lease
  (`catalog.json.headless-lock`, holding its process id). The driver then removed the lease when it named
  the killed, verified-gone process; t02 first removed the queue item t01 had left.
- Timings are not claims here (the owner was using the PC). The B run took about 10 s idle and 13 s
  under load from `resume_queue` to the finished photograph, polled every 3 s.

## 4. Can the product make a queued Start that names a photograph?

Only `queue_while_running` attaches a photograph, and only when the editor holds the stack's result
during a render. `launch_render` resets the editor and clears `result`, and the paths that open a
photograph refuse while a stack runs (the review of `spot-tool`, round 6). One narrow way in remains
(ARGUED from code, not shown): a depth repair keeps `job` free, so Start can be pressed while it
rebuilds; if the repair's last step (`finish_depth_repair` spawns `strehl-repair-carry`) is in flight at
that moment, its result arrives during the stack and opens the repaired photograph. A Queue a render
pressed then would name it. The run would still read that photograph's current edits, so no edits would
be lost.

## 5. The fix

Test only, in `crates/strehl-ui/src/app-activities-tests.rs`:
- At the simulated restart the old session's queue is held (`app.activity_hub.queue.paused = true`), as
  a desktop that has quit starts nothing more. Its render is still let finish.
- New assertions, nothing removed: the ended session started nothing (its queue still holds the item),
  and after the restarted run starts, the edits file and the dots file are byte-identical to what was
  saved.
- No product code and no saved format changed, so rule 56 does not apply.

Shown (MEASURED; `spot-flake/loop-test.ps1`, each run `cargo test --locked -p strehl-ui -- <test>
--exact`, exit code captured per run):
- With the hold and a 300 ms pause before the first frame (a temporary env hook, removed): 30 of 30
  exit 0 (first run "Compiling strehl-ui").
- With the hold switched off by a temporary env hook (removed), same pause: 10 of 10 exit 101, at the new
  assertion "the ended session started nothing" (left 0, right 1). So the new assertion catches the old
  behaviour, and the hold is what makes the test pass.

## 6. Checks on the final source (MEASURED; `spot-flake/checks.txt`, `spot-flake/final-one.txt`)

Environment as the brief: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug, NASM on
`PATH`, `--locked`, no `-q`; the owner was using the PC.
- The one test, 30 times (`cargo test --locked -p strehl-ui -- <test> --exact`): 30 of 30 exit 0. Exit
  codes: 0 x 30. Run 1 compiled the final source ("Compiling strehl-ui").
- The desktop suite, 5 times (`cargo test --locked -p strehl-ui`): exit codes 101, 0, 0, 0, 0. Runs 2 to
  5: 1887 passed, 0 failed, 61 ignored. Run 1: 1886 passed, 1 failed:
  `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once` ("the scrub is not
  due yet", left `[0, 2]`, right `[0, 0]`), a wall-clock test of another lane, the same one the review
  of `spot-tool` saw fail with work beside it. Alone afterwards: 3 of 3 exit 0. The restart test passed
  in all five suites.
- `cargo fmt -p strehl-ui -- --check`: exit 0 (a first run, exit 1, wanted one assertion wrapped; fixed).
- `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`: exit 0, "Checking
  strehl-ui", after the file's time was refreshed so the final source was checked.

## What remains unshown

- The depth-repair corner in section 4 (ARGUED, not driven).
- A second writer of an open photograph's edits file (another desktop on the same library) was not
  tried; with one, `flush` would write the open editor's edits over the other's. Not this lane's scope.
- The integration agent's own failing runs were not re-run on candidate 14's tree; the probe reproduces
  the same failure (exposure 0.0 instead of 0.75) by the mechanism above.
