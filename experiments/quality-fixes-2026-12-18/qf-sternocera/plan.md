# Lane qf-sternocera: the plan for the second jewel beetle (stage A)

Ledger row `quality-fixes-qf-sternocera-2026-12-22`, branch `impl/qf-sternocera`, base main f3b9660e6. Written before
the session. The subject is a *Sternocera aequisignata*, staged by the owner's hand. Times are minutes from the start
of the session (T). Labels: MEASURED (in the record named), VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED.

## 1. Method

As the last session ran it ([qf-javanica/plan.md](../qf-javanica/plan.md), [qf-javanica.md](../qf-javanica.md)): the
installed host on the Pi, one headless test desktop with everything of its own in scratch, `jav.py` and `deadman.py`
copied here. The heating goes only through the installed hold program. Frames come through the owner's receiver.

What changes:

- **The test desktop is a copy of the installed candidate**, its hash compared with the installed program first.
- **Dark frames.** The camera is on, the lamp's plug is off, and managed power is off for them. With managed power on,
  a run lights the lamp by itself (it did on night 11). The lamp's plug is read before and after each set. One run
  of eight four-shot groups at one focus, the shutters 6, 25, 6, 25, ... s: about 9 minutes (DERIVED).
- **The automatic stack.** Error correction needs the desktop's checker, and the checker needs the cache folder. So
  the passes run on a desktop with a working cache, and that desktop is ended by its process id when the pass is
  complete, before it can stack. The exposure test, the last dark frames and the restore run on a second desktop
  whose cache folder is blocked by a file, as in the last exposure test. 15 s lie between the two.
- **The ends get a margin**: planes are added at both ends until the frame at the end holds nothing sharper than its
  neighbour inside, at least eight a side, inside the lens's travel. Single frames, read tile by tile with the measure
  that found the last subject's ends.

## 2. Step and planes (the root's decision of 2026-12-22, after the paper)

| Window | Pass 1 | Pass 2 |
| --- | --- | --- |
| Under 5 h | three times the calibration's step, 45 at most | none |
| 5 h or more | the calibration's own step | none |
| About 7 h or more | the calibration's own step | three times the step, on every third plane of pass 1 |

**How the calibration's step fits the heating.** At the last subject's step of 19 the depth and its margins need about
268 planes, 145 minutes (DERIVED). One hold allows 70 to 75 minutes of shooting. So pass 1 is shot as three grids, each
over the whole depth at three times the step, the second and third one and two steps later. That is the last session's
method. Each grid is about 90 planes and 49 minutes, and the first is a complete picture by itself. The grids are joined
by focus afterwards with `join.py`.

If a grid would take more than 70 minutes, the base goes down by what is missing, and the record says by how much.

## 3. Exposure

- What the calibration asks is recorded. Base 6 s if it asks 6 s or longer, otherwise what it asks.
- Highlight groups on every second plane, reaction on. The rungs are fixed from the headroom reading at three planes by
  the last plan's rule: the brightest glint, in the worst colour, at or under half of full scale in the shortest rung.
- The exposure test: ten neighbouring planes on a smooth dark part of a wing case, chosen from pass 1's frames; arm A
  6 s, arm B 25 s, arm A again; no highlight groups; error correction off by plan.

## 4. Guard

- **On the PC:** `deadman.py`, armed before the camera is powered. It fires on a heartbeat older than 360 s or at a
  deadline 20 minutes before the window's end: plugs cut, test desktop closed, the heating given back, all read back.
- **Outside the PC:** each lit plug's own 45-minute off timer, set again every 10 minutes. If the PC dies, the camera
  and the lamp go off by themselves. Nothing is installed on the Pi.
- **If the PC dies during a hold** the heating stays at the hold's setting until the owner's account logs on; then the
  receiver gives it back. Nothing else can.

## 5. Heating

900 s of settle before frames of the subject, none before dark frames; cap 90 minutes; at least 20 minutes given back
between long holds; a read-back after every release. The calibration runs with the Heating tick off, as last time (accepted
by the root).

## 6. Timeline (DERIVED, for the last subject's depth, step 19 and a 6 s base)

| Time | Step |
| --- | --- |
| T+0 | B0: state as found, the owner test; desktop; host |
| T+5 | B1: guard armed, then the camera on, the lamp off |
| T+7 | B2: hold 1, dark frames, their level read; release |
| T+20 | B3: lamp lit; six groups a minute apart from the third minute |
| T+30 | B4: calibration, the two ends with their margin, an early frame for the framing |
| T+45 | B5: hold 2, headroom reading in its settle, settings written down and committed |
| T+60 | B6: grid 1, to T+109; release |
| T+129 | hold 3: grid 2 from T+144 to T+193, then the exposure test's arms A and B to T+216; release |
| T+236 | hold 4: grid 3 from T+251 to T+300; release |
| T+301 | B9: hold 5, lamp off, dark frames |
| T+312 | B10: the restore, done by T+318 |

- **5 h 20 min as it stands.** Dropped first: grid 3 with the joined picture, then arm B's repeat of A (not in the table),
  then the last dark frames. Never dropped: the first dark frames, grid 1, the restore.
- **At 7 h or more** a hold with pass 2 (settle, 49 minutes, 20 minutes given back) comes before the last dark frames, and
  arm A is shot again in it: about 6 h 50 min.
- **Under 5 h:** one pass at three times the step, 45 at most: about 123 planes, 67 minutes, to T+127; then the exposure
  test in a hold of its own (T+147 to T+195, the repeat of A included), the last dark frames, the restore by T+215.

**The lamp at the end:** the host gets 30 s to switch it off, then its plug is cut directly. The host's own "off" timed out
after 150 s on 2026-12-22.

At most two attempts for each arm. If an arm fails twice: restore, record, stop.

## 7. Disk

Three grids 54 GB, exposure test 5 GB, dark frames 2 x 1 GB, test groups and survey 4 GB: 65 GB; 83 GB with pass 2; 35 GB
for the short programme (DERIVED).
The driver starts no pass under 150 GB free on C: and stops one at 101 GB.

## 8. Not settled

- Whether stray light spoils the dark frames. Their mean over black and its slope across the frame are read before the
  lamp is lit. If the 25 s frames read more than about 1 DN over the 6 s ones in smoothed patches, that is said and the
  set is not called dark.
- Dark current warms with the camera. The two sets differ in it, so sites are compared with the frame's own factor.
- How long this subject is in depth, and what exposure it asks.

## 9. Added after the third look: where the subject is

- **The trap.** On connecting, the host puts the lens to the place it remembers. The calibration's sweep covers 3,000 units
  either side of the lens, or of the marks if they are set (VERIFIED, `capture-measure.rs` `seed`, `capture-sweep.rs`
  `window`). From 59523 it would not have seen a subject at 36231.
- **The route.** The driver moves the lens to 36,000 before it calibrates, so the sweep covers 33,000 to 39,000. If nothing is
  found, or the range found does not hold 34,900 to 36,200, `search_whole_travel` once. If that fails: restore and report.
- **Many more planes than planned.** Near this focus a plane was sharp over about 52 units on earlier subjects, against 137 at
  60,000 (MEASURED, the lens memory). The step will then be nearer 7 than 19. A depth of 32,000 to 37,000 is about 700
  planes at that step, or 240 at three times it (DERIVED). At 6 s that is over two hours for one grid. The body is brighter now, so a
  base of about 2.5 s gives nearly the first beetle's signal; 240 planes then take about 70 minutes. The calibration decides.
