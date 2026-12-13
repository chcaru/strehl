# Brief: rig session, night of 2026-12-11 (lane rig-night3)

Written by the root on 2026-12-11, about 22:45. The owner's word, given that evening from his phone:
yes to installing the candidate build on the PC and on the Pi tonight and to a capture check on the
rig, after the household is in bed. The stage is as the owner left it: the scarab, or a different
specimen put in its place (he was asked for a matte or hairy one at about the scarab's height, and
told it was optional). Find out which by looking, and record it.

Start only when the root says the timings are done and `C:\strehl-scratch\impl\locks\quiet.flag` is
gone.

**Update, 23:00, from the owner:** the subject is loaded and the rig is ready. He was advised to
load the Acrocinus longimanus (harlequin beetle), framed on the middle of one elytron; the other
offer was a lanternfly wing. The house is not still until 02:30. So the night has two halves:

- From the end of the timings (about midnight): Parts 0 and 1, and the checks of Part 2 that do not
  need a still house (1, 2, 4 and 5). Then the camera's plug off and the rig at rest until 02:30.
- From 02:30: Part 2 item 3 (the long stack, whose seam check needs stillness) and Part 3. Finish by
  04:30. Arm the timed restore for 05:30, not 04:30.

## Part 0: safety, before anything else

As on day 2 (`rig-day2.md`): record the state as found (plugs, thermostat, host settings, what runs
on the PC); back up the owner's settings; arm the timed restore for 04:30. Every failure path cuts
the camera's plug. The camera is never left powered, connected or faulted, while nothing is being
shot. The owner's standing heating hold stays as it is (Heat 15 °C during a capture, Heat 21 °C
after); he has agreed to it for every capture.

## Part 1: install the candidate

The candidate is `impl/integration` at 64f78fd68 (code 5b61589a1), in
`C:\strehl-scratch\impl\wt\integration`: main plus the tail of lane hold-state and lane
capture-fixes. Its record section gives the hashes (host `543d1130…`, bridge unchanged).

- The Pi through `tools/sony-control/deploy-pi.py`, with its backup and rollback.
- The desktop and receiver in place under `%LOCALAPPDATA%\Programs\Strehl`, built and installed the
  way day 2 did it, the present install (`desktop-1ad57166b2e10e96`) kept as the rollback. The
  owner has closed his Strehl window; restarting the receiver for the install is expected.
- Smoke: Connect, one group, Disconnect. If the smoke fails, roll both back, restore, and stop.

## Part 2: what only the rig can prove (from the two reviews)

Each with a plain pass or fail and the log lines behind it.

1. **Start with the desktop closed** and the standing hold: refused at once, with its reason, from
   the phone page and from the interface, before any plug switches and before any warm-up.
2. **A schedule with the desktop closed:** it waits up to two minutes and touches nothing, then
   fails with the reason on the phone page, and on the desktop when that returns. Then a schedule
   with the desktop started inside the two minutes: it proceeds.
3. **A long stack while the PC is loaded** (at least 60 planes with highlight groups, a CPU-fold
   render of a kept stack looping as the load): error correction stays on to the end; the end
   message's counts are right; every late verdict retakes its own plane at that plane's recorded
   focus position. Render the stack and show that a plane retaken a minute or more late leaves no
   seam (its sharpness against its neighbours, and a crop). If no retake happens by itself, ask for
   one with what the product already offers; build nothing for it.
4. **A checker that stops:** close the desktop you started, mid-stack. The planes go on, error
   correction goes off after about 60 s and the phone page and the end message say so. The hold:
   the heater comes back as lane hold-state built it, the state reads as lost, and a desktop
   started again undoes nothing and releases nothing twice. The thermostat ends on Heat 21 °C.
5. **One ordinary stack with the hold:** applied (Heat 15 °C read back), settled, released (Heat
   21 °C read back), state "released".

Do not test the one recorded gap of hold-state (dismiss, then kill) on the house's heating.

## Part 3: stacks for the restoration and the exposure pair (after Part 2 passes)

Captures go under `C:\strehl-scratch\impl\rig\caps\night3\`. Keep C: above 120 GB free.

- **If a different specimen is on the stage:** calibrate as the product does, then at f/8 four
  stacks of 32 planes with the recipes of day 2's pair stacks, alternating: 1 s (as B5), 3.2 s (as
  B7), 1 s, 3.2 s. Record the lens focus position of each and how far it is from 56 360. This is
  the second subject for two open questions: whether the restoration's cutoff belongs to the lens
  set-up, and whether the longer exposure's gain holds on another subject.
- **If the scarab is on the stage:** one 32-plane stack at f/8 and 1 s with B5's recipe, as the
  reference of this session. Nothing else.

No analysis in this lane beyond what Part 2 needs; other lanes read the stacks.

## Part 4: restore, verify, hand back

Camera's plug off, lamp off, thermostat on Heat 21 °C and read back, the host idle with the owner's
settings as found, the owner's receiver running from the install and nothing of this lane left
running. Disarm the timed restore only after reading all of that back; otherwise let it fire.

If Part 2 finds a defect that makes a capture unsafe or loses frames, roll the PC and the Pi back to
the present install before restoring, and say so. A defect that is only a wrong word or a late
message stays installed and is reported.

Record: `experiments/frontier-impl-2026-12-10/rig-night3.md`.
