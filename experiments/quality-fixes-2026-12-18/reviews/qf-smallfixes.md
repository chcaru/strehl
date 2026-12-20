# Independent review: lane qf-smallfixes

Reviewer's branch `impl/qf-review-smallfixes`, worktree based on the lane's head `0e2463b24` (lane base main of
2026-12-20). This review tries to refute the lane's fixes rather than repeat its checks. The item commits below are
named by their cherry-picked ids on `impl/qf-c23`. The scripts, logs and crops are in
[`qf-smallfixes/`](qf-smallfixes/). Captions are in [`qf-smallfixes/captions.txt`](qf-smallfixes/captions.txt).

## Build identity and environment

- Release build of the lane head: `strehl.exe` sha256 `310c5d32f06e8ef5...` and `strehl-ui.exe` `8264e9b444d8c3ee...`,
  `STREHL_BUILD_ID=qf-review-smallfixes-0e2463b24`. "Compiling" was seen for strehl-cli, strehl-ui, strehl-edit
  and strehl-raw-codec (`build-release.ps1`).
- The base for comparison is candidate 22's package (`integration\c22b\package`).
  `git diff --stat` between candidate 22's head `0a8c6eb6e` and the lane base, `-- crates scripts`, is empty, so
  c22b's engine is the lane base. DERIVED.
- Base unit tests ran in a detached worktree at the lane base with its own target directory.
- Renders: GPU fold (the default), `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`,
  `STREHL_PYRAMID_WORKERS=2`, isolated `STREHL_WARPMAP`, scratch cache. Each render took a queue ticket and the
  lock, and started only with `wow=0`, at least 27 GB available and no build of this review running.
  - The renders started after the rules update of 15:10 probed `idle_s >= 300` before taking the lock (`run.py`).
  - One earlier runner held the lock while waiting for this review's test build. It was stopped by its own pid at
    15:09 and its lock and ticket were released; no render had started.
- No timings are reported.

## Verdict by item

| Item | Commit | Verdict |
| --- | --- | --- |
| Q63 pin count reads every member | `b3004bebd` | FIT (a miss noted, not blocking) |
| Q64 highlights line names the setting | `8b521567d` | FIT (nit) |
| Q65 a held empty relief slot is never forgotten | `f8ce6612f` | FIT |
| Q58 flaky cancellation test | `91701a274` | FIT |
| Q45 read-ahead: fold panic, panicking reader | `5f2156abb` | FIT WITH A CHANGE |
| Q52 `strehl align` makes the in-focus map when asked | `bebc406cd` | FIT |
| Q62 queued re-stack carries the recipe | `8192de4f6` | FIT |
| Q19 depth sidecar carries the cover scale | `e29d85a50` | FIT |
| Q25 + Q60 restoration row and record | `6c285d395` | FIT (round trip DERIVED, not exercised) |

## Q63: why 4 more ladder planes take the lift path and no pixel moves

**The count.** MEASURED, `renders/ledger.txt`.
- On the ladder (`stack-...-2293`, pinned map `45637d80210bdb2c`), this build's `auto` took the lift path on 12 of
  135 fused planes. Per the highlight report, these are planes 99, 100, 103-108 and 113-116, with companion counts
  1, 1, 4, 4, 4, 4, 9, 9, 2, 2, 2, 2.
- The master is `6816d8d2...`, the same as candidate 22, which took the lift path on 8 planes (lane record).
- With `STREHL_HIGHLIGHT_PINNED_HUE=lift`, the lift was **forced on all 135 fused planes**. The master is still
  `6816d8d2b1a51015...`.

**What follows.** DERIVED.
- The lift changes no output sample anywhere on this capture: on 0, 8, 12 or all 135 planes, the master is the
  same.
- So the 4 extra planes cannot move a pixel. This is not because of where their pins lie.
- The lane's "likely reading" (pins only in members 2 to 4, where the lift has nothing of member 1's to change) is
  neither needed nor shown.
- Why the lift is a no-op on the ladder is ARGUED. The lift raises a pinned colour only when another, unclipped
  colour is brighter after white balance. At the ladder's pinned sites that never holds (all colours pinned, or
  the open colour not brighter). An instrumented count of lifted sites would settle it; this review did not make
  one.

**The green-gold scarab.** MEASURED. The master is `704a43aa6ca53337...` (lift on 135 of 135, as before), as
the hunt log's identity requires.

**Planted input: pins only in members 2 to 4.** MEASURED, `plant.py`, `q63core.py`.
- Input: planes 1 to 6 of the dragonfly. In plane 3's highlight group, a 32 x 32 block at sensor (7584, 1064):
  - member 2 set to 16383 (pinned);
  - members 1, 3 and 4 set to 0.85 of the range above black (unclipped).
- All renders used one pinned map.

| Render | Plane 3/4 companion count | Lift path | Master |
| --- | --- | --- | --- |
| candidate 22, `auto` | 0 | 0 of 6 | `bc754521b1bbbf57...` |
| candidate 22, `lift` forced | - | 6 of 6 | `f757541064a6d60c...` |
| this build, `auto` | 1024 and 1024 | 2 of 6 | `f757541064a6d60c...` |
| this build, `auto`, unplanted control | 0 | 0 of 6 | `040ba0642396177a...` |
| candidate 22, `auto`, unplanted control | 0 | 0 of 6 | `040ba0642396177a...` |

- The base reads 0 because it counts member 1 only. This build counts all four members and finds 1024 on the
  plane that owns the group and on the plane that borrows it.
- The fix makes `auto` choose the path the hunt log asked for: this build's `auto` master is byte-identical to the
  base with the lift forced.
- The unplanted control is identical between the builds.
- At the block, 289 pixels change by at least 0.01. Mean RGB moves from 42.39/32.78/36.03 to 43.27/33.65/36.67,
  hue median 274.7 to 274.6 degrees.
- The planted member 2 is pinned in every colour, so the lift has little to raise there. This plant proves the
  decision, not a hue rescue.
- Crops: `q63-plant-base.png` and `q63-plant-head.png`, 128 px native, the same display transform.

**A case it misses.** ARGUED. For a rebuilt (N11 virtual) group, the members are resampled frames. A pinned
photosite can read below the pin after resampling, so the count can still miss pins outside member 1. This is not
blocking: it can only under-count, which is the base's behaviour.

**A case it breaks.** None found. The count reads more frames: it adds one integer pass per member, once per
decoded companion. That cost is not timed here.

**The lane's open question about the preview pass.** VERIFIED from the code.
- The ladder's preview pass reads "0 of 17 fused planes ... the most on a plane 4". That is consistent.
- `frame_choice` returns `Off` in the lateral-colour preview whatever the count, but `auto_note` still reports the
  counts.
- Nit: the line could say that the preview blends as off.

## Q64: FIT

- The line now names `auto` or `lift` as in force.
- Nit: the doc comment in `ui-progress.rs` (around line 282) still names only the `clipped_hue=lift` token.

## Q65: FIT

**Evidence.**
- MEASURED: the lane's test `a_held_empty_slot_is_never_forgotten` FAILED on the base with "the held empty slot
  was forgotten" (exit 101).
- MEASURED: it passes on head (strehl-edit lib, 140 passed, 4 ignored).
- MEASURED: 40 repeats of the strehl-edit and strehl-raw-codec test binaries had 0 failures (`small-tests.ps1`).

**Concurrency.** ARGUED.
- The lock order is unchanged: `FIELDS`, then the slot's state.
- The new predicate reads `Arc::strong_count` under `FIELDS`. A clone taken after the check needs `FIELDS`, so it
  cannot race the eviction.
- No guard can run twice.
- A held slot is forgotten once released, so nothing is kept for ever.
- `REMEMBERED` can be exceeded only while more than 8 slots are held at once, which is the intended behaviour.

**Smoothness.** It sits on the Develop Relief path, at one atomic read per slot per lookup.

## Q58: FIT

ARGUED from the code:
- The hook `tests::row_developed` is `#[cfg(test)]`, so it is compiled out of release builds and out of
  dependants' test builds. It cannot change behaviour when unset.
- The fix is deterministic by construction: the final `ensure!(!cancelled)` follows the row loop.
- The 40 repeats are consistent with this but prove little on their own.

## Q45: FIT WITH A CHANGE

**Evidence.** MEASURED: the lane's `decode_ahead` tests passed on head 20 times out of 20 (`t4-locked.log`), and
the codec's panicking-reader test passed 40 times out of 40.

**The change.** ARGUED.
- `EndOnUnwind` (decode-ahead.rs, line 337) calls `stop()` and `preload::clear()`.
- The fold's normal end (merge_cmd.rs, lines 11722-11727) also calls `crate::highlight_fusion::end_pass()`.
- The guard's own comment says it "ends the pass ... as the fold's normal end does", but it does not.
- On a fold panic in a render with highlight groups, a decoder already waiting in `await_shift` waits out
  `SHIFT_WAIT` (20 s) before the scope can join. The pass state also outlives the render inside the same process.
- The hang is gone; a delay of up to 20 s remains.
- Proposed one-line change, inside the `if std::thread::panicking()` block:
  ```rust
  self.0.stop();
  crate::highlight_fusion::end_pass();
  strehl_raw::preload::clear();
  ```
- `end_pass` is idempotent (it bumps a generation and clears the pass), so a second call is harmless.
- Lock order: `end_pass` takes the pass lock, then the shifts lock. The guard holds neither.

**A panic inside the guard.** ARGUED. `stop()` uses a poison-tolerant lock, so a second panic during unwind
(an abort) needs a poisoned state the code already tolerates. None found.

## Q52: FIT

**Evidence.** MEASURED on the ladder:
- `strehl align` with `STREHL_ALIGN_TILES` unset made `S3-ba-unit-measured-component-v1`, map `8b472e36acc520e5`,
  and printed the NOTE: "this is the ordinary map. A render solves the in-focus map ... Set
  STREHL_ALIGN_TILES=infocus to make that map here."
- With the switch set, it made `S4-infocus-information-v1`, map `45637d80210bdb2c`.
- That map is byte-identical to the render's own in-focus map pinned by qf-restack
  (`ggs-ladder\...-d2a3ae7afaa9c2a7.warpmap.txt`, sha256 prefix `45637d80210bdb2c`).

**Does it match the log?** "Explicit only, else a NOTE" matches the hunt log's ask (align makes the map the
render uses when asked, and does not change silently).

**Does any script get a different map silently?** ARGUED.
- The only other caller of `align_cmd::run` is `session-cmd.rs` `prepare_alignment`. It sits behind the
  `multi-stack` feature, which is off by default and not in shipped builds.
- The desktop sets `STREHL_ALIGN_TILES` explicitly, so in a multi-stack build, desktop sessions would now get the
  in-focus map. That is a change in an experimental feature; it should be stated in the record.
- `scripts/check-defaults.py`'s `STREHL_ALIGN_TILES` entry does not mention `align`. This is a documentation nit.

## Q62: FIT

**Desktop exercise.** MEASURED, `desk.py a`, `result-a.json`.
- Setup: a headless scratch desktop of this build on dragonfly planes 1 to 6, with a scratch catalog, cache,
  `LOCALAPPDATA` and dead-end capture settings.
- Sequence: `start_stack`, then `set_adjustments` contrast 37, then `queue_stack`.
- The re-stack's new revision `result.strehl-edits.json` carries `"contrast": 37.0`, and so does the first
  revision.
- Both masters are `040ba064...`, as expected: contrast is a develop edit.
- The input was unchanged.

**Smoothness.** ARGUED. `queue_stack` now does a `saved_photograph` lookup on the UI thread per click (a stat), and
for a photograph that is not open, a small JSON read of its saved edits. It runs per click, not per frame. Time a
Library re-stack click with a long run list.

## Q19: FIT

- The cover scale and centre are written. The disparity scale and sign are left, as stated.
- The test's plane size (9504 x 6336) is twice a real four-shot plane (4752 x 3168). This is harmless.

## Q25 and Q60: FIT

**Tests.** MEASURED on head: `the_optical_restoration_report`, `the_restoration_row_looks...`,
`the_record_keeps_which...`, `run_record` (11 passed, 1 ignored) and the engine tests
`a_spectrum_without_roll_off...` and `a_failed_channel_cannot_lift...`.

**Desktop.** MEASURED. On a 6-plane stack, the row reads "Not restored: only 6 frames could be placed..." with a
Look mark. That path was already present. The new `why=` and over-budget paths were not reached in a running
desktop here; they are covered by the tests only.

**Rule 56 round trip.** The source analysis is DERIVED; the exercise is UNVERIFIED.
- From the source:
  - `RunRecord` and `RunFigures` are `#[serde(default)]` without `deny_unknown_fields` in both the base (= c22)
    and head.
  - `Entry` and the top-level `Stored` (which does deny unknown fields) are unchanged.
  - Head writes `restore_from` and `restore_fit` only when set.
  - So c22 ignores them and head reads a c22 record with both `None`.
- I could not exercise it in running programs:
  - `depth-signatures.json` is written only by a live session's throttled worker save, and it is not saved on
    exit (`app.rs` `on_exit`).
  - Offscreen screenshots of the Library, Develop and Stack routes exited before any save: three runs, no file
    (`desk.log`).
  - A headless session paints no station, so it asks for no record.
  - No agent operation changes the station, and driving a native window needs input events, which this review may
    not send.
- The integrator should do the round trip with two GUI sessions on a scratch library: open Export on a render
  (`export_checks` asks for the record), wait for `depth-signatures.json`, close, open it in the other build.

**Missed case.** ARGUED.
- `RECORD_VERSION` stays 1, so records already cached by candidate 22 are never replayed.
- `restore_from` is parsed from the `from=` token, which older logs already carry. Renders cached before this build
  will therefore show no source capture until they are evicted.
- The new `fit_*`, `why=` and `rise*` tokens are absent from old logs, so the lane's reason holds for them.
- Bumping the version would replay each shown render once, on a worker, when idle. It is the owner's call; it is
  not blocking.

**One commit or two.** They share the event line, parser and test, so one commit is defensible. But neither can
be reverted alone. To drop one, revert the commit and re-apply the other by hand. The `pipeline.rs` hunks separate
cleanly: Q25 is `why` and `restore_over_budget`, Q60 is `fit` plus the run-record figures.

## Merge into main

`git merge-tree --write-tree --name-only main impl/qf-smallfixes` against main `a6fb311d9` exits 1 with one
conflict, in `docs/agents/milestone-ledger.md`. In the merged file the hunk is at lines 1029-1043:
- **main's side** carries the rows lampsteps, holdrestore, clidevelop, smallfixes, step34, rigsessions and
  veilbuild.
- **the branch's side** carries clidevelop, smallfixes (status changed to BUILT), step34, an older form of the
  rig lane's row, and veilbuild.

To resolve, take main's block and replace only the smallfixes row's status cell with the branch's.

**Wording: change needed before merge.** The branch's side of the hunk (inherited from its base, not written
by the lane) carries an older form of the rig lane's row. Main has since rewritten that row as `qf-rigsessions`
("Unattended rig sessions"). A resolution that keeps the branch's side would bring the old wording back.

The lane's own added lines, its record and its commit messages contain nothing the repository's wording rules
exclude (searched).

## What the integrator must time or measure

- **Q63:** the extra clipped-photosite pass over members 2 to 4 of every decoded companion (render wall time on
  the ladder and the green-gold scarab, GPU and CPU fold, against candidate 22).
- **Q62:** a Library re-stack click with a long run list (UI-thread stat and read).
- **Q65:** Develop Relief interaction smoothness, before and after (a small cost expected).
- **Q45:** a fold panic in a render with highlight groups, after the proposed `end_pass` line: the scope should end
  at once, not after 20 s.
- The rule 56 round trip in GUI sessions, both directions.

## What I could not verify

- The desktop round trip of the run record (above).
- The Q25 `why=` and over-budget rows in a running desktop.
- The mechanism behind the ladder's no-op lift (the fact is measured).
- The N11 rebuilt-group miss in Q63.

## Evidence index

- `ledger.txt`: every render and align, with exit, master hash, lift counts and probes.
- `batch1.txt`: the render list.
- `t4-locked.log`: head's targeted strehl-cli and strehl-ui tests and the 20 `decode_ahead` repeats.
- `result-a.json`: the Q62 desktop exercise.
- `q63-core.txt`, `q63-base-vs-head.txt`: the planted comparison. `q63cmp.py` passed its planted control
  (50 of 50 pixels found).
