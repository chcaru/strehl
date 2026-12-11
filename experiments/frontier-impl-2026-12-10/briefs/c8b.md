# Lane c8b: C8 steps 6 to 8, and what the reviews of holds left open

Your item is C8 ("holds") in `docs/proposals/2026-12-image-quality-frontier/capture.md`. Lane `c8a` built
its steps 1 to 5, 9 and 10 and has been reviewed twice. You build steps 6, 7 and 8 and close what those
reviews left. Read the whole item, including the owner's decision at its head: holds are built for
arbitrary set-ups, and nothing in the product names an appliance.

Your branch `impl/c8b` starts at the head of `impl/integration`, which holds the reviewed lanes merged
together. Read, in your worktree, under `experiments/frontier-impl-2026-12-10/`:

- `c8a.md` and `reviews/c8a.md` (both reviews): what exists, the hooks left for you, what is owed.
- `c3c2.md` and `reviews/c3c2.md`: the stillness probe you call. A result can be "inconclusive"; its
  honest error is `kept_err`; without a camera profile it reads low and says so.
- `integration.md`: where holds, the lamp chip and the disk rows sit in the Capture step, and the
  settings table.
- `p4a.md` (on branch `impl/p4a`, worktree `C:\strehl-scratch\impl\wt\p4a`, read only, if it is not yet
  in your tree): the per-group record. Its schema is version 1; a rework is adding, as version 2, an
  uncertainty for witness-measured groups, capture times for members 2 to 4, and `pair_members`.

## Build

1. **"Measure this hold" (step 6).** The stillness probe with the hold released and with it held, in
   turns, for five minutes each, as often as the probe allows (one probe took 33 s on the rig, so every
   30 s is not reachable: use the probe's own time and say so). The result in plain words: the hold
   helps, makes no measurable difference, or the measurement is inconclusive, from the probe's stated
   error. A difference inside two sigmas is "no measurable difference". A by-hand path for a user with
   no driver. Real frames to prove it on: series C in `C:\strehl-scratch\impl\rig\caps` (read only;
   `captures.json`): probes every 60 s with a heater held off, running, off, idle.
2. **The stillness trace (step 7).** For each stack, from the per-group record: how far the shots of
   each group landed from where they should, against capture time, with holds and marks drawn on it,
   in the stack's report. Build it against schema version 1 and use version 2's fields when present.
3. **Holds kept through a calibration's review (step 8)**, as the item specifies.
4. **From the reviews:**
   - Holds can be created and edited in the UI for the `ask` and `outlet` routes. `command` holds stay
     defined only in the settings file of the machine that runs them: the UI shows them and can
     enable, disable, test and reorder, and nothing else. Keep the network rule and its tests.
   - A line in every stack's report: which holds were applied, the settle wait, the releases, the
     marks. Today that is only in the journal.
   - A hold program that died with its owner is recorded as such, so that release does not wait the
     hold's whole time limit plus ten seconds for a program that is already gone.
   - When the watchdog cannot be started outside the host's process group, the user is told, in a
     standing notice, that release after a crash is not guaranteed. No silent failure.
5. **Layout.** Holds live where integration put them. Everything fits at 1440 px and at 1060 px.

## Prove

The item's acceptance lines for steps 6 to 8 on a hold that needs no hardware, with a failing input
shown first for each test. "Measure this hold" on the rig's series C: state what it reads and whether
that is believable against the furnace result in the research record. The on-rig run belongs to the
`rig` lane: write in your record exactly what it must do.

## Rules

The contract binds you. Any desktop or host instance you start passes `--capture-settings` pointing
into your scratch folder; nothing is written under the owner's `%LOCALAPPDATA%\Strehl`. Leave no
process running: list what you started and confirm each is gone. The Linux build of the host has
never been compiled by anyone: keep new `cfg(unix)` code small and list it in your record.

Queue for the GPU lock (`C:\strehl-scratch\impl\locks\queue\<yyyymmddHHMMSS>-c8b.txt`, oldest ticket
first; `mkdir C:\strehl-scratch\impl\locks\gpu.lock`; hold it only while a render runs). Disk is
tight: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=line-tables-only`,
`CARGO_PROFILE_TEST_DEBUG=line-tables-only`.

If the item cannot be finished, the order of value is: the four points from the reviews; "Measure
this hold"; the trace; step 8. Stop at a state that builds and passes tests and say exactly what is
left.
