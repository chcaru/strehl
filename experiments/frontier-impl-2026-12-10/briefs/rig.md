# Lane rig: the day session of 2026-12-10 (captures with the installed host)

The owner wrote on 2026-12-10: "I'm not home until 7pm tonight. so you can use the rig etc. until then."
The house is empty, so the rig is as still as a day allows. You are the only lane that touches the
camera, the lamp, the heater and the capture host. This session gathers the raw frames that the
acceptance of C1, C3, C5, C8, P4 and P6 needs and that do not depend on code still being built. It uses
the installed host on the Pi and the installed receiver as they are: you deploy nothing and install
nothing.

**Hard times (local):** stop capturing at 18:20. Rig restored and verified by 18:30. If you start late,
drop work from the end of the list, never the restore.

## Before you touch anything

1. Read `experiments/frontier-2026-12-10/rig.md` (how the rig is driven, and its traps) and
   `experiments/frontier-2026-12-10/rig/fr.py` (the driver: `state`, `heater off|restore|read`,
   `restore`, `safe`, `lock`, `unlock`, `survey`, `shot`, `repeat`, `singles`, `dense`, `dark`, `dark4`,
   `product`, `move`) and `rig/furnace.py`. Run them from your worktree. `fr.py` writes its own notes
   under `C:\strehl-scratch\frontier\rig\`; that folder is yours to delete at the end.
2. Record the state as found (`fr.py state`, `fr.py heater read`) in your record. The root last
   verified at 08:53 today: lamp plug off at 0.0 W, camera off, Manage power on, thermostat in Heat at
   21 °C, start and end marks 55760 and 56780. If what you find differs, what you find is "as found".
3. Start a dead-man restore before the first capture: a detached process of your own that, at 18:35
   local time, switches lamp and camera off, restores the heater to as found and restores the host's
   settings, whether or not you are still running. Write it as a script file, try its restore sequence
   once now while everything is still as found, and record its process id. When you have restored and
   verified by hand at the end, stop that process (it is yours).

## Never

- Close, restart or attach to the owner's Strehl window. It is the receiver that stores your frames.
- Print, copy or commit the thermostat pairing file, or any key or address from it.
- Touch a stack in `D:\StrehlCaptures` that you did not capture in this session. Yours are the ones
  whose identifiers your own commands returned.
- Render, or use the GPU. Analysis here is a sanity check only; other lanes do the measuring.

## Disk

Frames land in the owner's library on `D:` (about 55 GB free). Keep at least 25 GB free there at all
times: move each finished capture of yours to `C:\strehl-scratch\impl\rig\caps\` before the next large
one, the way the research round did (rig.md). Keep at most 45 GB from this session. Write
`captures.json` beside them: for each capture its identifier, what it is for, shutter, ISO, aperture,
planes, step, focus range, start time, heater and lamp state.

## Traps you must plan around

- The host bounds every frame of a planned run at twice the largest file stored in the session (the
  bug lane `c6` is fixing). One high-ISO frame makes later stacks be refused. Take high-ISO frames
  **last**.
- With Manage power on, the host lights the lamp for every capture. The camera keeps the exposure of
  its last capture.
- It is day. Take one frame with the lamp off at the longest shutter you will use, and state the
  room's light as a fraction of the lit level. Above 0.5 %, say so in the record and carry on.
- Nine build lanes are compiling on this PC. Note the host load with each capture.

## What to capture, in this order

The heater is held off for A, B, D and E (`fr.py heater off`), as the owner asked for the night
session, and put back at the end.

**A. The lamp from cold (for C5).** The lamp has been off since 08:32 and cannot be made cold again
today, so this is first. Twenty identical single RAWs of the defocused subject, beginning the moment
the lamp lights, as fast as the host allows; then twenty more at about 5, 15 and 30 minutes of lamp-on
time, taken between the items below if the lamp stays lit. These become fixtures for the steadiness
check in `docs/proposals/2026-12-image-quality-frontier/capture.md`, item C5, step 1.

**B. The equal-time pair (for C1).** Read item C1 in the same file, its acceptance, and
`experiments/frontier-2026-12-10/exposure.md`. Decide from `C:\strehl-scratch\frontier\caps\captures.json`
whether the kept stacks already form the pair C1's acceptance asks for (the same subject, range and
aperture, the same capture time, two exposure choices). If they do not, capture the pair: f/8, the
marks as found, both arms back to back under the same conditions, in the order A B A B if time allows,
so that drift and the arm can be told apart. State why each exposure and ISO was chosen.

**C. A hold, measured (for C3 and C8).** Read C8 step 6 and C3. At one focus position, the frames
that "Measure this hold" needs: the stillness probe every 30 s for five minutes with the heater held
off, then five minutes with it running, twice over. `furnace.py` made the heater run at night; the
thermostat goes back to as found afterwards.

**D. A fresh product stack (for P4).** One f/8 stack at 2 s between the marks, as the night's
`stack-1796903300319-8919` was taken, so that P4's group report and offsets can be judged on a second
capture taken in an empty house.

**E. Flats for the filled blue rows (for P6), last.** Defocused, evenly lit frames at ISO 100, 400,
1600 and 6400, the shutter chosen to hold the level, each as a single shot and as one four-shot group.
Under 3 GB. These answer whether the filled rows depend on anything but the body.

## At the end

Lamp off, camera off, heater as found, host settings and marks as found, your lock files and your
processes gone, `C:\strehl-scratch\frontier\rig\` deleted. Verify each by reading it back and put the
readings in the record.

## Record and report

`experiments/frontier-impl-2026-12-10/rig.md` on your branch: the timeline, as found and as left, every
capture with where it is kept and its sanity numbers (frame count complete, levels, the room's light),
what was dropped and why. Scripts you wrote go in `experiments/frontier-impl-2026-12-10/rig/`. Your
final message follows the contract's rule 14.
