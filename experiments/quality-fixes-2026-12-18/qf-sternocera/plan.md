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

## 2. Step and planes: one point for the root

The calibration's own step was 19 for the last subject. At that step about 270 planes are needed, 146 minutes and
two or three holds (DERIVED). The heating's cap allows 70 minutes of shooting in one hold.

**Proposed: three times the calibration's step, at most 45, as in the last session.** That was a third of the depth over
which a plane is sharp there (width 137, MEASURED). About 107 + 16 = 123 planes, 67 minutes, 24 GB (DERIVED). If the
subject is deeper than 129 planes at 45, the base goes down by what is missing, and the record says by how much.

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
between long holds; a read-back after every release. The calibration runs with the Heating tick off, as last time.

| Hold | For | Length |
| --- | --- | --- |
| 1 | dark frames, first set | 11 min |
| 2 | settle with the headroom reading in it, pass 1 | 15 + 67 min |
| 3 | settle, exposure test (A, B, A) | 15 + 30 min |
| 4 | settle, pass 2 | 15 + 67 min |
| 5 | dark frames, second set, straight after | 11 min |

## 6. Timeline

| Time | Step |
| --- | --- |
| T+0 | B0: state as found, the owner test; desktop; host |
| T+5 | B1: guard armed, then the camera on, the lamp off |
| T+7 | B2: hold 1, dark frames, their level read; release |
| T+20 | B3: lamp lit; six groups a minute apart from the third minute |
| T+30 | B4: calibration, the two ends with their margin, an early frame for the framing |
| T+45 | B5: hold 2, headroom reading, settings written down and committed |
| T+60 | B6: pass 1 to T+127; release |
| T+150 | B7: hold 3; exposure test from T+165 to T+195; release |
| T+217 | B8: hold 4; pass 2 from T+232 to T+299; release |
| T+301 | B9: hold 5, lamp off, dark frames |
| T+312 | B10: the restore, done by T+318 |

**Whole programme: 5 h 20 min.** Without pass 2: 3 h 35 min, with the dark frames at the end of hold 3. Without the
repeat of arm A as well: 3 h 30 min. Without the last dark frames: 3 h 20 min. Dropped in that order. Never dropped: the
first dark frames, pass 1, the restore.

At most two attempts for each arm. If an arm fails twice: restore, record, stop.

## 7. Disk

Pass 24 GB, exposure test 5 GB, dark frames 2 x 1 GB, test groups and survey 4 GB: 35 GB, 59 GB with pass 2 (DERIVED).
The driver starts no pass under 150 GB free on C: and stops one at 101 GB.

## 8. Not settled

- Whether stray light spoils the dark frames. Their mean over black and its slope across the frame are read before the
  lamp is lit. If the 25 s frames read more than about 1 DN over the 6 s ones in smoothed patches, that is said and the
  set is not called dark.
- Dark current warms with the camera. The two sets differ in it, so sites are compared with the frame's own factor.
- How long this subject is in depth, and what exposure it asks.
