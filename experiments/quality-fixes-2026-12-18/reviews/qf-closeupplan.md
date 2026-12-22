# Review of qf-closeupplan: the plan for one whole-depth close-up capture

Independent review of lane `qf-closeupplan` (`qf-closeupplan.md` on `impl/qf-closeupplan`, head 3f00ae29f).
Reviewer's branch `impl/qf-review-closeupplan` from main d96d55858 of 2026-12-21. Main has since moved one
commit, which changes two times in the milestone ledger. Paper only: code, journals, sizes. No rig, capture,
render, build or test run. Scripts and tables are in [qf-closeupplan/](qf-closeupplan/).

Labels: MEASURED, VERIFIED (read in the code, not run), DERIVED, ARGUED, UNVERIFIED. GB are decimal. Code is
`crates/strehl-capture/src/` unless said.

## Verdict

**SOUND WITH CHANGES.** The arithmetic holds. The plan is right not to run yet. These must change first:

1. **The free-space retry alone does not carry a run over a PC absence.** Every RAW first registers with a 10 s
   limit, and the journal has 10 s. An absence over about 10 to 20 s still ends the run. (a)
2. **The wait for the last checks has no limit when the PC is gone.** Camera, lamp and hold stay on. (a, f)
3. **A fault inside an exposure leaves the lamp on as well as the camera.** The plan's table says it is cut. So
   plug off-timers are needed in every rig step that lights anything, not only in the capture. (f)
4. **C: no longer has the room the plan needs.** By the plan's own line its fallback now applies. (d)
5. **Night 11 can answer two of the plan's questions now, with no rig:** the 1.4 line at f/8, and the sparser
   rungs. Both belong before the rig work. (g, h)
6. **The gain will probably not show as detail at Web size.** A crop of the published picture already holds
   about all the detail a Web export can carry. The pass line must say so before the night is spent. (h)
7. **Defocus spill from parts far apart in depth is not in the plan.** It may decide the picture. (h)
8. **A Windows restart is pending on this PC,** and a night capture can fall outside its active hours. (f)

## a. The network calls of a run

**The free-space reading (VERIFIED, `transfer.rs` 217-233, 1170-1229).** It is one GET with a 3 s limit and no
second try. Its error passes up through `take_group` to the fault path of `capture_program`. The end state:
journal "uncertain"; the lamp is cut, because no exposure is open at that moment; a camera that still answers
stays on; the host then waits in `Phase::Fault` with no time limit. The finding is confirmed.

**"Up to 561 times" is about 374 (DERIVED from a MEASURED rate).** A reading is made only when the last is 5 s
old. On night 11 the plane after a 1/8 s rung starts 4.63 s after that rung (4.56 to 4.85, 32 of 32 under 5 s;
[journal.txt](qf-closeupplan/tables/journal.txt)). So there are two readings a plane, not three. The rule replayed
on 249 captures gives 4,645 readings in 5,778 groups, none fatal
([readings.txt](qf-closeupplan/tables/readings.txt)). For 374 readings the 95 % limit is 0.21, not 0.3.

**Every network call on the path (VERIFIED by reading; none was tried).**

| Call | When | Limit and tries | What its failure does |
| --- | --- | --- | --- |
| Free space | before a group, last reading 5 s old | 3 s, one try | ends the run |
| Free space at Start | once | 3 s, one try | Start refused or ended |
| **Run registration** | **before every RAW** | **10 s of tries, 2 s apart** | **ends the run at the next group** |
| RAW upload | every member | 180 s of tries | ends the run; RAWs stay in the Pi's memory |
| Receiver's answer to a RAW | with the upload | the same 180 s | the same; a 4xx answer ends it at once |
| **Journal: append, then full copy** | **after each group** | **append once, copy 10 s of tries** | **ends the run at the next group** |
| Verdict, during the stack | when a check is owed | 2 s, asked again | no fault; error correction off after 60 s |
| **Verdict, after the last plane** | **until all are in** | **2 s, asked again without end** | **waits for ever if the PC does not answer** |
| PC status for the display | at most every 2 s | 1 s, one try | free space shown empty; harmless |
| Transfers' end | end or Stop | as the RAW and the journal | fault, "uncertain" |
| Plug status | every 4 s | 3 s, one try | shown; never ends a run |
| Plug set and read, with a `.local` lookup | lamp on, both off | one try on main; six in `qf-plugretry` | lamp on: ends the run. Off: may stay on |
| Hold request and heartbeat, PC side | from hold-on to release | released after 30 s of silence | planes marked; the stack goes on |
| Plug switches of a hold (`hold.rs`) | if the hold has one | one try | the hold's own failure rule |

No time sync and no call to the phone page is on the path. The page is served by the Pi and asks the host. A
receiver error 409 counts as a 4xx and ends the run at once.

**Why the planned fix is not enough (DERIVED).** `deliver_pending` calls `register` before each upload (line 585),
and `register` uses the 10 s limit (339-341). A base member arrives every 8.5 s and there are two upload workers.
So when the PC goes away a RAW already uploading waits 180 s, but the next one gives up after 10 s or a little
more. Its error sets the queue's error, and the next `room_for` ends the run. P5's 60 s case, which the plan
expects to pass "by itself", should fail. The lane `qf-pcread` must cover registration and the journal too, under
one stated limit, and still end a run whose PC is truly gone. Two smaller points for it:
- One worker can write "ready" while the other waits, so a free-space reading can be made during an absence.
- The receiver keeps verdicts in memory only. A receiver restart loses them, and error correction then goes off.

**The endless wait (VERIFIED, `worker.rs` 3937-4005).** In `collect_verdicts` a request error that is not 404 or
405 counts as "may come later". The 60 s rule applies only to an answer of "not yet". With `wait` set after the
last plane the loop repeats until somebody presses Stop. Neither this plan nor `qf-plugretry` has it. The fix is
small: apply the same 60 s to errors.

**Has the PC ever been away?** Two stacks of November pause for 113 s and 64 s in mid-run
([gaps.txt](qf-closeupplan/tables/gaps.txt), MEASURED). The journals do not say why. They may be waits or the owner's
hand. So "never seen" is too strong.

## b. The span

- 6,324 units and 187 planes are right: 6,324 / 34 + 1, and the host adds the end mark (`model.rs`).
- **The ends fit.** 62,410 leaves 1,077 units to the lens's far end at 63,487. Running down starts 128 beyond
  the mark, at 62,538. The near end of 54,082 is far from 1,509. A run into an end gives a plain error at Start's
  approach. Day 12's three calibrations agree on the near end within 94 units (56,098 to 56,192).
- **The 8,018 case** is 237 planes and stays refused by the size limit. The plan is right to let P3 settle it.
- **Scale.** The widest range of any solved map found in the lanes' folders is **1.97 %** (night 11; 14 maps,
  [scales.txt](qf-closeupplan/tables/scales.txt)). This stack needs about 11 to 12 %. The solver is general: scale is
  either a free value per plane or a cubic in focus, chosen on held-out tiles (`align-infocus.rs`). No fixed limit
  on the whole range was found. The unproven part is the start values for long pairs, 54 px off at a corner.
- The close tile covers 1,970 units, so P0 tests a third of the range. The 216-plane stacks on D: cover 3,010
  units at another focus position. P0 should add one of them if its scale per unit is similar, and the planted
  scale change with measured curvature that the ledger row already names.
- **What shows it early:** P0 only. P4's 16 planes cover 510 units and cannot show it.

## c. Time

- 48.8 s and 35.2 s a plane are confirmed, and so is 156 minutes with six retakes.
- **The preflight's own time is not added up.** P2 30 to 60 minutes, P3 10, P4 about 56, P5 five starts of about
  20 each with warm-up. That is over three hours before a capture of three. It is two sessions, not one.
- **The lamp is cut between P4, P5 and the capture.** The plan also says to light it once and never cut it. Hunt
  log Q11 saw a re-lit lamp step the level by 20 %. So P3's exposure may be wrong by the capture. Add: after the
  last lighting and its settling, one test exposure against P3's level, before Start is confirmed.
- **Longer than 65 minutes:** no single run. Day 10 ran near-continuous stacks for about two hours
  (MEASURED from its journals; the plug was not logged throughout). Three hours is new, but not by a factor of three.
- **The camera's own heat limit is not in the plan.** The maker says the body may switch itself off when hot, and
  that "Auto Power OFF Temp." has a High setting
  ([help guide](https://helpguide.sony.net/ilc/2370/v1/en/print.pdf)). No record says how it is set here. Read it
  on the camera before the night (UNVERIFIED). The body runs on a dummy battery, so charge is not a limit, and
  RAWs go to the PC, so the card is not one either.

## d. Disk

- 46.15, 35.28 and 26.43 MB, and 0.431 GB a plane: confirmed from the receipts
  ([sizes.txt](qf-closeupplan/tables/sizes.txt)). Start asks for 122 GB at 187 planes: confirmed.
- **The room has gone.** C: had 201.5 GB in the plan. It had 188.9, 184.1 and 180.4 GB at three readings during
  this review, while other lanes worked. The plan's own line sends it to the fallback under "about 185".

| On C: from 180.4 GB (DERIVED) | Left |
| --- | --- |
| After 187 planes with both rungs (81 GB) | 99 |
| After 210 planes (91 GB) | 90 |
| With P4 (7 GB) and P5 (up to 17 GB) kept there too | 75 and 66 |

  The floor is 100. So: free about 30 GB on C: first, put P5 on D: and remove it, and start the capture only with
  195 GB free or more (floor 100, RAWs 81, render 2, some margin).
- **Compression must stay on.** The camera's RAW is 125.7 MB; the receiver stores 26 to 47. The folder control
  sends the compression choice with the folder (`capture-client.rs`, `Work::Storage`). With it off the capture
  writes about 280 GB. Read both back after the change.
- **What moves.** Only the receiver's folder for new stacks. The library's entry points at the RAWs on C:, so
  moving them later means updating the entry. Setting it back does not touch a running or finished stack.
- **A disk that fills:** the host refuses the next group from its own reading. If something else fills the disk,
  the receiver answers 503 below the file plus 512 MiB, the host tries for 180 s, then the run ends with up to 8
  RAWs in the Pi's memory. The RAWs already saved are kept.

## e. The hold

- Confirmed: 90 minutes by default, 1 to 1,440 allowed, set in the Pi's holds file; no code change for 200. At
  the cap the hold is released, the plane marked, and the stack goes on. 92 of 187 planes fit under 90 minutes.
- 200 minutes covers 187 planes with 24 retakes (about 183). It does not surely cover 210 planes.
- **If the PC dies during the hold, nothing gives the heating back** until its owner logs on. The undo record is
  on the PC, and the receiver starts only at log-on. A power loss would do exactly that. A longer cap does not
  make this worse by itself, because the cap is not what fails.
- If the Pi dies, the desktop releases after 30 s. Good.
- Better cover, if the thermostat has it: a timed hold of its own, which ends without the PC (UNVERIFIED). Ask
  the owner; do not look for it on the device during this capture.

## f. Safety

**The plug's own off-timer is the only cover that needs no other machine.** The maker documents it as
`toggle_after` ([Shelly API](https://shelly-api-docs.shelly.cloud/gen2/ComponentsAndServices/Switch/)). It is sound,
with these limits:

| Failure | Camera | Lamp | Covered by |
| --- | --- | --- | --- |
| Fault between exposures | on, no limit | cut | timer |
| Fault inside an exposure (`exposure_uncertain`) | on, no limit | **on** | timer |
| PC gone during the last checks | on, no limit | on | timer |
| One missed switch-off at the end | on | on or off | `qf-plugretry`; timer |
| Pi dies | on | on | timer; the PC-side dead-man |
| PC dies | as a fault | as a fault | timer |
| House power cut and return | as the plug's power-on setting | the same | **nothing sure** |

- **Read each plug's power-on setting before the night.** The maker offers off, on, or the last state. With "last
  state" a cut and return lights both again. The timer probably does not survive a cut (UNVERIFIED). The host's
  start-up sweep should cut them if the Pi comes back (VERIFIED by reading, never tried). "Off" is the safe value.
- **A lamp timer that fires in mid-run does not stop the run.** The status thread sees the plug off and says so,
  but nothing ends the stack (VERIFIED). The rest is shot dark. So the lamp's timer must not be the shorter one,
  and P5's case must look for this.
- Planned length plus 45 minutes is enough. Arm it after the host has switched the plug on, and read it back.
  Clear it at the end.
- No conflict with the owed switch-off was found: a plug already off reads off.
- **Arm timers in P2 to P5 too.** The camera must never be left on, and P5 makes faults on purpose.

**The PC (MEASURED, read only).** Sleep and hibernation on mains are off, and the receiver also asks Windows to
stay awake. But Windows Update has a restart pending, and it may restart by itself outside the active hours.
That would end the run and strand the hold until somebody logs on. Before the night the owner
should restart, log on, and pause updates. During the capture no lane may build, render or install on this PC: a
busy receiver misses 3 s readings.

## g. The fallback

- **It can be tested now.** Night 11 has a rung pair on every second plane at step 17, so its odd planes are a
  step-34 stack with both rungs on every plane (MEASURED from the journal). Drop every second pair and that is
  the plan's fallback exactly: step 34, rungs 68 units apart, 32 planes. One render against the arm that already
  exists. The ladder capture of 12-06 can repeat it, but at step 6 and life size it is a weaker match.
- Half the depth is a different picture, not a fallback. Rungs only where glints clip need new code.
- Moving the guides for more light shortens everything and is the best lever for time. But it changes the glints'
  places and sizes and the shadows, so the picture is then not comparable with night 11, and P3 must be done
  again after it.
- f/7.1: equal or a little more fine detail at one plane, but less depth in focus. Step 34 was accepted at f/8,
  at its limit. Do not combine the two untested.

## h. The picture

**The 1.4 line can be read now.** Night 11 is the same animal at the same magnification and f/8, 64 planes. The
measure of section 8 runs on its half-stacks as on any other. If night 11 does not reach 1.4 against the published
stack, the long capture will hardly do so: more depth adds none to one place. (Night 11's lamp was failing, so a
narrow miss is not a verdict; its groups before plane 23 are the cleaner ones.) Do this in P0, before the rig. The
prediction of 1.7 to 1.9 has never been checked at f/8.

**Can the measure be fooled?** Only a little by light. From the 2026-11-23 table, four times the light would move
the published stack's reading by about 1.6 cycles per scale spacing at most, and its pixels end at 7.5. So at most
about 1.07 times (DERIVED). The plan's guards for pattern, flat areas and a reduced input are right. Matching the
light would remove the rest. The aperture difference is stated and works against the new stack.

**At Web size the detail gain is about nothing (DERIVED).**

| | Pixels per scale of the weevil | Finest it can carry, cycles per scale |
| --- | --- | --- |
| Close-up, native | 42.7 | signal over noise 10 near 13 (f/5.6) |
| Close-up, Web export (3.7 times smaller) | 11.5 | 5.8 |
| Published master, native | 15.1 | 7.5; signal over noise 23 at 6 |

A crop of the published master to the same frame, exported at the same size, already resolves more than the export
can hold. What is left at Web size is framing, lower noise and somewhat more contrast in the finest detail. The
plan's page one asks the difference to show "in the owner's Web and HDR exports". Asked as detail, that will
probably fail. **Add the missing control: the published master cropped to the same frame, both at Web size, shown
unlabelled.** The gain is for native viewing, large prints and zoom.

**Spill between far-apart parts.** One unit is 0.88 to 0.96 um. At an aperture of 0.077 and 1.33 um a pixel, a
defocus disc grows about 0.11 px a unit. Parts 3,000 units apart smear each other over about 320 px; the full
depth gives about 670 px, 7 % of the frame's width (DERIVED). A near leg or antenna in front of a bright
body is then a wide soft veil, on planes where the body is sharp. Hunt log Q15 already sees this at one step on
night 11: 15 to 34 % of the eye's lift stays with even light. Here the steps are up to six times deeper. No stacker
gets back what a near part hides (ARGUED). P3 should note the depth pairs in the frame, and the drawn outline
should be chosen to avoid the worst.

**What the owner is likely to get (ARGUED).** A close-up of part of the animal, about 11.9 x 7.9 mm, sharp through
its depth, that rewards zooming in. Soft halos where thin near parts cross far ones. At Web size, a new framing
rather than a sharper weevil. Not the whole animal.

## i. The preflight

| Step | Needed | Change |
| --- | --- | --- |
| P0 | yes | add night 11 against the published stack, the sparser rungs, the planted scale |
| P1 | yes | the fix covers registration, the journal and the last wait; planted absences in tests first |
| P1b | no, prudent | the plug's watts can stand in |
| P2 | yes | arm the lamp's timer; the end state is right |
| P3 | yes | note depth pairs; run after any guide move |
| P4 | yes | the only trial of the timed release; add a timer and the exposure check |
| P5 | in part | the three PC absences belong in host tests on the PC. On the rig keep one 60 s absence and one timer |

- Missing: the plugs' power-on setting, the camera's heat setting, the pending restart, the free space on the
  night, one PC absence during the last checks.
- The end state is stated once for all steps and is right. It does not say who reads it back. Name one person or
  lane, and make it the first act after a fault too.
- P4 cannot prove the long hold, the long scale range or three hours of heat. Say so in the plan.

## j. Reasons to refuse to start

Any one of these: less than 195 GB free on C:; registration and journal limits not
mended; no timer read back on both plugs; a restart pending; night 11 under 1.4; P0 refusing a plane.

## The plan's figures

| Figure | Result |
| --- | --- |
| 178, 187, 237 planes; 6,324 units | confirmed |
| 48.8 and 35.2 s a plane; 156 min | confirmed |
| 0.431 GB a plane; 82 GB; Start asks 122 GB | confirmed (81 without retakes) |
| Up to 561 PC readings; 3 runs in 10 | corrected: about 374; at most 0.21 |
| A RAW's upload waits 180 s | corrected: only after a registration limited to 10 s |
| C: ends near 120 GB; 210 planes leave 110 | corrected: about 99 and 90 now |
| USB fault: "the lamp is cut" | corrected: not inside an exposure |
| Night 11's 1,071 units the longest shown to align | nuance: the longest in a map read here; the close tile is longer |
| Hold: 90 default, 1,440 most, no code change | confirmed |
| 92 of 187 planes under 90 minutes | confirmed |
| Scale 1.73e-5 to 1.86e-5 a unit | the range agrees with the maps; the straight line is unproven |
| 1.7 to 1.9 times the detail at f/8 | not checkable from paper; night 11 can check it |
| Render time and memory | not checked |

## Before the rig, in order

Truly needed:
1. Night 11 against the published stack by the plan's measure, after the 1.96 control.
2. P0's long range, with the planted scale.
3. The host: one limit for free space, registration and journal; a limit on the last wait. Tests with a planted
   absence in each place.
4. `qf-plugretry` merged, and the Pi updated.
5. C: freed; the PC restarted and updates paused; the plugs' power-on setting and the camera's heat setting read.
6. P2, P3, P4, and the short P5, each with timers.

Prudent: the light warning, the sparser-rung render, the lamp cut on faults inside an exposure.

## Decisions for the owner

1. **Hold?** One hold of up to 200 minutes. Recommended: yes, if the owner accepts that a dead PC leaves it on.
2. **C:?** Recommended: yes, once 195 GB is free there at Start.
3. **Restart?** Restart Windows and pause updates before the night. Recommended: yes.
4. **Native?** Is a picture whose gain shows only when zoomed or printed large worth the night? Recommended: decide
   after the night 11 reading and the cropped Web pair.

## Not established

- None of the failures in (a) and (f) was run. They are read from the code.
- Why two November stacks paused; the camera's heat setting; the plugs' power-on setting; whether a timer
  survives a power cut; the thermostat's own timed hold.
- The receiver's present folder and history, and the Pi's holds file: closed files, not opened.
- How much of the frame's depth pairs will show spill. No picture was looked at in this review.

## Files

`journal.py` (seconds and spacing), `readings.py` (free-space readings replayed), `gaps.py` (pauses between saved
RAWs), `sizes.py` (bytes and room), `scales.py` (scale range of solved maps); outputs in `tables/`.
