# Lane qf-sternocera: the plan for the second jewel beetle (stage A)

**Revised on 2026-12-22 after the third look, to the root's decisions for the night.** The staging stays as the third look saw it.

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

## 2. The passes

**Pass A, the picture.** The whole range, the calibration's ends widened by their margin, legs and antennae inside, at
**three times the calibration's step**. Expected: step about 7, so 21; 32,000 to 37,000; about 240 planes (DERIVED from the
lens memory's widths; the calibration decides).

**Pass B, the fine slab.** 165 to 230 planes in a row, the number set by the clock (section 6), at the **calibration's own step**, 1,150 to 1,600 units, over the slab that
holds the most sharp surface: the pits of the pronotum and the upper side of the wing cases. It is chosen from pass A's
frames, and the reason is written down before it is shot. Its first plane is a plane of pass A and it runs the same way,
so every third plane of B is a plane of A.

- B answers whether three times the step is enough, by its own every second and every third plane.
- A's planes inside the slab, 55 to 77, are the witness for strikes and hot sites. There is no separate second pass.

Both: four shots, f/8, ISO 100, error correction on, the same base and rungs, far to near.

## 3. Exposure

- **Base:** what the calibration asks if that is shorter than 6 s, otherwise 6 s. About 2.5 s is expected.
- **Highlight groups** on every second plane by the product's rule, reaction on. The rungs are fixed from the headroom reading
  at three planes: the brightest glint, in the worst colour, at or under half of full scale in the shortest rung. If
  neighbouring exposures are then more than ten times apart, one more goes between (last plan's rule, the base counted).
- **The lamp's bands** (MEASURED on the paper, amplitude): 0.3 % at 1/60 s, 3 % at 1/250 s, 4 % at 1/1000 s. 1/60 s is preferred
  to anything shorter where the headroom allows. If the glints need a shorter rung, it is used and its band written down.
- **What fits a hold:** 72 minutes of shooting. A plane takes 4 T + 3.2 s, and one short rung on every second plane adds about
  4.2 s to the average (DERIVED; the last session's 107 planes at 6 s with a 0.6 s rung took 31.9 s each, MEASURED).

| Pass A, 240 planes | One rung | Two rungs |
| --- | --- | --- |
| 2.5 s | 17.4 s a plane, 70 min | 21.6 s, 86 min: does not fit |
| 1.6 s | 13.8 s, 55 min | 18.0 s, 72 min |

- **Two rungs are likely** (ARGUED): the glints clip at 1.6 s, so the shortest rung may lie well over ten times under the
  base. **Decided by the root:** if the headroom reading asks for two rungs, both passes are shot at 1.6 s, each inside one
  hold, 0.6 stop less light. If one rung holds the glints, the base is what the calibration asks.
- **The exposure test:** ten neighbouring planes on a smooth dark part of a wing case, away from pits and large glints. Arm A
  at the passes' base, arm B at four times it, arm A once more. No highlight groups, error correction off by plan.

## 4. Guard

- **On the PC:** `deadman.py`, armed before the camera is powered. It fires on a heartbeat older than 360 s or at a
  deadline 20 minutes before the window's end, T+280: plugs cut, test desktop closed, the heating given back, all read back.
- **Outside the PC:** each lit plug's own 45-minute off timer, set again every 10 minutes. If the PC dies, the camera
  and the lamp go off by themselves. Nothing is installed on the Pi.
- **If the PC dies during a hold** the heating stays at the hold's setting until the owner's account logs on; then the
  receiver gives it back. Nothing else can.

## 5. Heating

900 s of settle before frames of the subject, none before dark frames; cap 90 minutes; at least 20 minutes given back
between long holds; a read-back after every release. The calibration runs with the Heating tick off, as last time (accepted
by the root).

## 6. Timeline (DERIVED: step 7, base 2.5 s with one rung, or 1.6 s with two)

The window is 5 hours. **The restore is done by T+285 at the latest**, so it starts by T+270.

| Time | Step |
| --- | --- |
| T+0 | B0: state as found, the owner test; desktop with a working cache; host |
| T+5 | B1: guard armed, then the camera on, the lamp off, managed power off |
| T+7 | B2: hold 1, dark frames to T+16, release; their level read |
| T+20 | B3: lamp lit, managed power on; six groups a minute apart from the third minute |
| T+30 | B4: lens to 36,000, calibration, the ends with their margin, an early frame for the framing |
| T+45 | B5: hold 2; headroom reading in its settle; settings written down and committed |
| T+60 | **Pass A**, to T+132; release; the slab for B and the planes for the test chosen from its frames |
| T+152 | hold 3; **pass B** from T+167 to about T+217; the desktop changed for the one that cannot stack |
| T+217 | in the same hold: the exposure test to T+231, lamp off, dark frames to T+242; release |
| T+242 | B10: the restore, done by T+249 |

**Why one hold for B, the test and the last dark frames.** A fourth hold costs 35 minutes of giving back and settling. With it
only about 150 planes would fit before T+270. In one hold about 170 fit, and 28 minutes are left over for faults.

**The rule for pass B, applied at its start.** Minutes for B = the smaller of 75 and what is left to T+270, less 25 for the test
and the dark frames (less if the base is 1.6 s, by the test's own sum). Planes = those minutes over the seconds a plane
measured on pass A, 230 at most, rounded down to a multiple of three plus one.

- If pass A ends late, pass B shrinks. Under 120 planes the test's repeat of arm A is dropped first, then the test.
- If the test is dropped for another reason, B may grow into its time, to 230 planes at most.

**If the first dark set or the power-up with the lamp off faults:** one retry, then the night goes on without the first dark set
and the record says so. The second dark set is taken at the end as planned.

Order of worth: pass A, pass B, the exposure test, the last dark frames. The restore is never dropped.

**The lamp at the end:** the host gets 30 s to switch it off, then its plug is cut directly. The host's own "off" timed out
after 150 s once on 2026-12-22 and took 7 to 8 s the three times after.

At most two attempts for each arm. If an arm fails twice: restore, record, stop.

## 7. Disk

0.129 GB a four-shot group (MEASURED, last session's pass 1: 161 groups, 20.7 GB).

| | One rung | Two rungs |
| --- | --- | --- |
| Pass A, 240 planes | 46 GB | 62 GB |
| Pass B, 230 planes at most | 45 GB | 59 GB |
| Exposure test, 30 groups | 5 GB | 5 GB |
| Dark frames, 16 groups | 2 GB | 2 GB |
| Survey, ends, headroom, steadiness | 5 GB | 5 GB |
| **Together** | **103 GB** | **133 GB** |

C: has 441 GB free (MEASURED, 2026-12-22). It would end at about 308 to 338 GB, over the 150 GB mark, if no other lane fills it.
The driver starts no pass under 150 GB free and stops one at 101 GB.

## 8. Not settled

- Whether stray light spoils the dark frames. Their mean over black and its slope across the frame are read before the
  lamp is lit. If the 25 s frames read more than about 1 DN over the 6 s ones in smoothed patches, that is said and the
  set is not called dark.
- Dark current warms with the camera. The two sets differ in it, so sites are compared with the frame's own factor.
- How long this subject is in depth, and what exposure it asks.

## 9. Where the subject is, and where the lens is left

- **The trap.** On connecting, the host puts the lens to the place it remembers, 59523 now. The calibration's sweep covers
  3,000 units either side of the lens, or of the marks if they are set (VERIFIED, `capture-measure.rs` `seed`,
  `capture-sweep.rs` `window`). From there it would not see a subject at 36231.
- **The route.** The driver moves the lens to 36,000 before it calibrates, so the sweep covers 33,000 to 39,000. If nothing is
  found, or the range found does not hold 34,900 to 36,200, `search_whole_travel` once. If that fails: restore and report.
- **The restore leaves the lens at the subject**, at 36231 or where the calibration finds it sharpest, not at 59523. This is the
  root's decision. The record's restore state says so. Everything else goes back as found.

## 10. The driver, before the go

Written, checked for syntax and import only, not run against a host: the desktop as a copy of the installed candidate
24, with a working or a blocked cache; its end by process id; power-up with the lamp off; the dark set; a plan with error
correction off; the lens left at the subject. The dark set and that power-up have never run. Dark frames come first in the
night, so a fault there shows before anything else depends on it.
