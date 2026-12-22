# Lane qf-closeupplan (2026-12-21): the plan for one whole-depth close-up capture

> **Status, 2026-12-21:** reviewed as **sound with changes**; the changes and corrected figures are in
> [the review](reviews/qf-closeupplan.md). The preflight on the PC (P0,
> [qf-closeupp0.md](qf-closeupp0.md)) is done and [reviewed](reviews/qf-closeupp0.md): the alignment holds
> over the planned range, and a whole-depth close-up of the subject already stacks from 141 single test
> shots on disk. The capture is not scheduled, and the owner's decision on it is open.

Paper only: records, code and files on disk. No rig, no capture, no render, no build, no engine change.
Branch `impl/qf-closeupplan` from main 5bca0a758 of 2026-12-21. Scripts and tables are in
[qf-closeupplan/](qf-closeupplan/).

Labels: MEASURED (read from files here, or in the record named), VERIFIED (read in the code), DERIVED
(arithmetic on those), ARGUED, UNVERIFIED. GB are decimal. Code lines are main's at 5bca0a758.

## The plan in one page

**What it is.** One four-shot stack of the staged weevil at the lens's closest focus (2.83x), through
the whole depth in the frame. The frame is about 12.6 x 8.4 mm, so this is a part of the animal in full
depth, not the whole animal (section 1).

**Do not run it yet.** The rig has no proven light. The host can end a run on one missed plug reading,
and also on one missed answer from the PC, which it asks for before every group (section 6; new here).
The alignment has never been run over a focus range this long. In order:

1. **PC only, now: the alignment over a long range** (P0). The 2026-11-23 close tile is on disk: 153
   planes over 1,970 lens units at this magnification. Align and render it whole, and as every third
   plane (step 39). This also runs the picture test's control (section 8).
2. **The host's two single tries mended, then deployed to the Pi** (P1): the plug retry once its delta
   review passes, and a small fix of the PC reading in the same payload. **The light warning on the PC**
   (P1b), once its review passes.
3. **The new bulb** (P2): lit once, 30 minutes at least, steady by the lines in section 5.
4. **Calibrate again** (P3). The new bulb's light is not the old one's, so night 11's 8 s, 1.3 s and 1/8
   s are a starting point only.
5. **A short stack at the capture's own settings, on the capture's own path** (P4), hold included, left
   to the host's timed release. Then stop it, break it and render it (P5).
6. **The capture**, once, under one hold.
7. **The picture test** (section 8), before anything is compacted or deleted.

**What to set.**

| Setting | Value | Why |
| --- | --- | --- |
| Step | 34, held by hand in the plan | holds with limits ([qf-step34.md](qf-step34.md)) |
| Marks | the calibration's ends, the span a multiple of 34 | the host adds the end as a plane of its own |
| Size limit | no plan over 210 planes | the disk floor (section 2) |
| Exposure | the calibration's; 8 s, f/8, ISO 100 last time | the bulb is new |
| Rungs | both, on every plane | the only arrangement tested at step 34 |
| Error correction, reaction | on | as night 11 |
| Receiver's folder | a folder on C: | D: is refused at Start (section 2) |
| Heating hold's limit | 200 minutes, with the owner's yes | one hold covers the likely figure |
| Managed power | on; lamp and camera off at the end | as night 11 |
| Dead-man | each plug's own off timer, plus the PC-side one | the host leaves an answering camera on |

**What it costs.** Night 11's exposures and rates; `budget.py`,
[tables/budget.txt](qf-closeupplan/tables/budget.txt).

| | Low | Likely | High |
| --- | --- | --- | --- |
| Span, units | 5,985 | 6,300 | 8,018 |
| Planes, retakes | 178, 0 | 187, 6 | 237, 24 |
| Shooting, minutes | 145 | 156 | 209 |
| Hold (15 settling), minutes | 160 | 171 | 224 |
| Start to end, minutes | 173 | 184 | 237 |
| Written, GB | 77 | 82 | 107 |
| Free space Start asks for, GB | 116 | 122 | 155 |

Add about 15 to 25 minutes before Start for lighting, calibration and marks. The high case is over the
210-plane limit: it says what happens if the hunt log's low end is real, not a plan to run.

**How to know it worked.** At equal signal over noise the stack must resolve at least 1.4 times the
detail per millimetre of the published weevil (predicted 1.7 to 1.9), and the difference must show in
native crops and in the owner's Web and HDR exports. Below 1.4 it failed.

> **Note, 2026-12-21:** the line of 1.4 needs replacing before it is used. The preflight's review found
> that the measure does not test for four shots: one 8 s shot a plane would read about 1.76 and pass
> ([its section c](reviews/qf-closeupp0.md#c-detail-or-light)).

**Likeliest failures, and how each shows early.**

1. **The light moves.** Seen live as the light warning's sentence, and as steps in the lamp plug's
   watts.
2. **The run ends early**, by one missed answer from the PC, a plug or the lens. Nothing resumes it.
   Seen as "Waiting for PC receiver", a fault, or a stopped plane counter; P4 and P5 show how the rig
   behaves.
3. **The hold ends before the stack.** The heating starts at once and the plane then being shot has no
   neighbour 17 units away. Seen in the hold's line, which names the plane, before Start and at the cap.

## 1. The capture

**The span (MEASURED, [qf-step34.md](qf-step34.md) section 7, VERIFIED by its review).**

| Source | In focus | Span |
| --- | --- | --- |
| Night 11's survey, replayed | 56,152 to 62,137 | 5,985 |
| Day 12's widest ends | 56,086 to 62,386 | 6,300 |
| Hunt log Q10's low end | 54,082 to 62,100 | 8,018 |

- 177 and 186 are `floor(span / 34) + 1`, the records' count. The host takes one more: `Plan::positions`
  always adds the end mark (VERIFIED, `crates/strehl-capture/src/model.rs` 380-392), so 178 and 187. A
  span that is a multiple of 34 avoids a last plane almost on top of the one before. Example: 56,086 to
  62,410 is 6,324 units, 187 planes.
- **What moves the count.** The near end: 54,082 is a sweep's first non-zero reading, not a measured
  end, and costs 50 planes. The far end: day 12 read "past an end" there. And the bulb: a brighter
  survey can find weak detail further out. P3 settles all three.
- **What the frame holds.** 12.6 x 8.4 mm (DERIVED, [tiled
  scoping](../../docs/proposals/2026-12-tiled-capture-scoping.md) 2.1). The weevil's body alone is 14.8
  x 15.9 mm (same record, 2.3).
- **The frame's scale changes with focus.** Night 11's two warp maps give 1.73e-5 and 1.86e-5 a lens
  unit (MEASURED here, `breathing.py`, [tables/breathing.txt](qf-closeupplan/tables/breathing.txt);
  survey 2 has 16 to 18 ppm). Over 6,324 units that is plus or minus 5.5 to 5.9 % at the ends. The
  engine keeps only what every plane covers, so the picture loses about 6 % of its width, against 1.1 %
  on night 11 (DERIVED, linear). About 11.9 x 7.9 mm remains. Frame the subject with that margin.

**Members and rungs.** Four RAWs a group; three groups a plane (base, 1.3 s, 1/8 s): 12 RAWs a plane,
2,244 for 187 planes before retakes. The most any capture on disk holds is 1,548 (MEASURED, `census.py`,
[tables/captures.tsv](qf-closeupplan/tables/captures.tsv)).

**Seconds a plane (MEASURED, night 11's `events.jsonl`, 64 planes).** 48.8 s with both rungs, 35.2 s
with none, 41.99 s on average with rungs on every second plane. The 1.3 s group takes 8.16 s, the 1/8 s
group 4.29 s. No retake and no reaction in 64 planes.

**Before the first exposure.** 28.4 minutes from Start in the rig session of 2026-12-20: camera warm-up
about 13, lamp, 15 settling ([qf-rigsessions.md](qf-rigsessions.md) section 8, MEASURED). The warm-up
rule waits at most 20 (VERIFIED, `program.rs` 136).

**Retakes.** The early deep stacks on D: took up to 63 over 216 planes; the later ones 0 to 8
(MEASURED). Six and 24 are ARGUED from those. A base retake is taken as 40 s (DERIVED).

**Never done before.** The longest capture on disk ran 55.6 minutes. This one is about three times that.

**Levers.**

| Lever | Shooting | Written | State |
| --- | --- | --- | --- |
| Twice the light on the subject | 97 min | 82 GB | needs hands at the guides; best lever (hunt log Q10) |
| Rungs on every second plane | 135 min | 59 GB | 68 units between rung planes, untested |
| The 1.3 s rung only | 141 min | 62 GB | clips the brightest glints; untested here |
| No rungs | 114 min | 36 GB | loses the glints of a glittering subject |
| f/7.1 | about 20 min less | same | equal or better single frames (`aperture-closeup.md`); step 34 untested |

If the new bulb or the guides give twice the light, take it: the whole capture then fits a 120-minute
limit.

## 2. Disk

**What a plane writes (MEASURED, night 11).** Base RAW 46.15 MB, 1.3 s rung 35.28 MB, 1/8 s rung 26.43
MB: 0.431 GB a plane with both rungs, 0.185 GB without.

**What Start asks for is much more than what is written (VERIFIED, `capacity.rs`; `session.rs`
142-162).** Start is refused unless the disk has room for every planned RAW, rungs too, at 1.15 times
the largest recent RAW at that ISO, plus the group in flight at the camera's limit, plus 512 MiB. With
night 11's largest RAW (46.88 MB) 187 planes need **122 GB free to write 82**. Every later group is
checked the same way, so a capture can also stop part way if the RAWs grow. The words are "Stack needs
up to X GB including headroom; only Y GB is free".

**What there is (MEASURED, 2026-12-21, 13:23).** C: 201.5 GB free, floor 100. D: 59.4 GB free, floor 12.

| Option | Fits | Price, and what it takes |
| --- | --- | --- |
| **Receive onto C:** | **yes** | Start asks 122 of 201.5; C: ends near 120 GB. One setting |
| D: as it stands | no | refused at Start |
| Half the depth on D: | no | 94 planes ask 62 GB, D: has 59.4; it would also cross the floor |
| Rungs on every second plane, D: | no | asks 82 GB and writes 59 |
| No rungs, D: | yes, to a 23.8 GB rest | asks 41 GB; loses the rungs |
| Free 63 GB on D: first | yes | the owner's files: theirs to decide |

- **The setting.** The receiver's page and the desktop both offer the capture folder. "Saved for new
  stacks. Registered stacks keep their folder" (VERIFIED, `receiver.rs` 299-324; `docs/pi-capture.md`
  64-66, 473-474). So it is changed before Start and set back after the end. The running stack is not
  affected.
- **Rungs on some planes only.** `highlight` has `every` (1 to 16) and one window, `first_plane` to
  `last_plane` (VERIFIED, `model.rs`). The desktop offers `every`; no control for the window was found
  there. There is no list of planes, and a capture from given positions drops the rungs (`worker.rs`
  2532). A reaction adds one shorter group where glints still clip; it does not remove groups. So rungs
  "only where highlights clip" would be new code.
- **Compacting.** `strehl compact` refuses a folder without `result.json`, so it runs only after a
  capture (VERIFIED, `compact-cmd.rs`). It is lossy, drops the camera's JPEG, cannot be undone and is
  qualified on one stack ([a7cr-status.md](../../docs/a7cr-status.md) 94). Its estimate mode writes
  nothing. Not before the picture test. The compressed photograph (survey 2, E12) is about
  `result.tiff`, not the RAWs.
- **Two sessions.** A stopped capture is not resumed, and two folders are not joined by the product
  (section 6). A joined folder could be made by a script that renumbers planes and rewrites the journal,
  as test arms were made by `qf-step34/scripts/subset.py`; the seam's cost is unknown because the seam
  test (hunt log Q11) was never run. A re-lit lamp alone stepped the level by 20 % (Q11).

**Recommendation.** C:, no plan over 210 planes (91 GB, leaving about 110). **Fallback:** rungs on every
second plane, still on C:, if C: has less than about 185 GB free on the night.

## 3. The heating hold

- **Taken** after the camera's and the lamp's warm-up, then 900 s settling, then the first exposure
  (MEASURED, `qf-rigsessions.md` section 8).
- **Capped** from hold-on, not from the first exposure. `max_minutes` is 90 by default (VERIFIED,
  `hold.rs` 50), and may be 1 to 1,440 (395-398). It is set in the holds file on the Pi, which the host
  service only reads; the desktop's "At most, min" field covers only holds made in the desktop.
- **At the cap** the host releases the hold and the stack carries on. The journal gets `hold_marked`
  with the first plane shot after it. Seen once: day 10, plane 54 of 70, the stack completed
  ([rig-day10.md](../frontier-impl-2026-12-10/rig-day10.md) part 2, MEASURED).
- **It is not taken again** inside a stack. No code for that was found.
- **After a completed stack** it is kept for its settle, then released by the host. That timed release
  has never been seen to work (hunt log Q68). After a fault nothing is kept.
- **A hold of the desktop's route** ends if the desktop closes or the link is lost for 30 s
  (`hold-desktop.rs` 127), and the planes after it are marked. A PC that loses power leaves the hold on
  until it runs again (`docs/pi-capture.md`).

| Option | Planes held (both rungs) | Price |
| --- | --- | --- |
| **Limit 200 minutes** | 227: all of the likely case, 29 minutes to spare | the owner's yes; one number in the Pi's file |
| Limit 90, stack crosses it | 92 of 187 | the rest shot as below; nothing to change |
| Limit 120 with twice the light | all | hands at the guides |
| Two holds, two stacks | all | no join; the seam unknown |
| No hold needed | all | only when the heating would not run anyway; the owner knows when |

**What an unheld plane loses (MEASURED, one night; hunt log Q11).** With the furnace running 0.87 to
0.91 of the B2 detail is kept. The group that catches a start kept 0.55 (one case). It ran about 7
minutes in 24. So crossing the cap at plane 92 leaves about 95 planes unheld: about 28 at 0.9, and 3 or
4 that catch a start (DERIVED). At step 17 the next plane covers such a loss; at step 34 nothing does. A
tolerable fallback, not the plan.

**Not knowable without the owner.** Whether the house can take 200 minutes, on which night, and what
limit they want whatever the capture does. The hunt log worked with 170 minutes a night, and the likely
hold is 171 minutes. This record states no temperature.

## 4. Stability over two to three hours

| Effect | Size | On this stack |
| --- | --- | --- |
| Camera heat: the picture walks | 10.4 px, falling with a 6.7 min time constant; turns after about 25 min and returns by a third (survey 2, 3.1; `program.rs` 46-64) | the warm-up rule removes the fast part; the rest is slow and shared by neighbours. Absorbed |
| Rest after a similarity fit | 0.35 px at 46 min, about linear (survey 2, 3.1) | direct pairs are at most 32 planes, 26 min, apart: about 0.2 px (DERIVED) |
| Focus creep | -0.092 +- 0.010 units a minute (qh-capture 10.9) | about 14 units over 156 min, under half a step. No gap |
| Sway inside a group | members 0.22 px rms at 8 s (night 11's render log) | 11 of 64 groups refused and rebuilt from four shots. Expect about 30 of 187 (DERIVED) |
| Heating | section 3 | held, or marked |
| Light | steps up to 19.5 % between groups with the failing bulb | not corrected between planes (`qf-lampsteps.md`) |

- **What the alignment has not been shown.** Night 11 covered 1,071 lens units. This covers 6,324, six
  times as many. The frame's edge planes differ from the middle by about 5.5 % in scale: 156 plane px at
  a corner. The longest direct pair (32 planes) spans 1,088 units: 54 plane px at the corner, against 27
  at step 17 (DERIVED, `breathing.py`). The step-34 subset had 32 planes, so its longest pair was 16
  planes. The smooth scale model (Chebyshev, degree 3) was chosen on short ranges. No failure is known;
  none was looked for. That is P0.
- **Where it broke before.** A fixed reference fails on deep stacks; the engine solves direct pairs
  globally instead (ledger rule 6). Short pairs are biased but needed. The in-focus solve ended as
  singular on one short stack run bare (hunt log Q69), probably for want of
  `STREHL_PIXEL_SHIFT=remosaic` (UNVERIFIED). The two map kinds place planes 1 to 4 px apart (Q71), and
  which one the census picks cannot be foretold.
- **Settings and waits.** Keep the warm-up rule on. Light the lamp once and never cut it until the end.
  Do not touch the stage between P3 and the capture. One hold.

**The likeliest spoiler is the light.** It has already happened at the close-up: night 11 fell about 20
% over planes 23 to 34, and that made most of the veil at the depth step (hunt log Q66). The new bulb is
unproven. Nothing in the engine corrects it, so it must be seen during the capture. The light warning
(`qf-lightwarn`, in work) does this from member 1 of each plane: a step of 4 %, 6 % over 16 planes, or 6
% inside a group. Until it is installed, the lamp plug's watts are the only live sign (r 0.98 with the
light on the old bulb).

**Rule during the run.** A warning in the first 30 planes: stop, and keep the night. After plane 30: let
it run, and judge the picture. Stopping late saves nothing.

## 5. Preflight, in order

Every rig item leaves: camera off, lamp off, both plugs read at 0 W, their timers clear, no hold and no
alert, the setting found restored and read back twice, the receiver's folder as found.

**P0. The long range, on the PC.** Capture `stack-1795476520452-8651` (153 planes, step 13, 62,800 to
60,830, f/5.6). Copy the planes for a step-39 subset (51 planes, so a 32-plane pair spans 1,248 units).
Align and render both with the desktop's environment.
- *Fails if* a plane is refused, planes rest on the prior alone, the held-out census score at step 39 is
  more than twice step 13's, or a native crop shows a doubled edge at the depth ends.
- *Limit:* 1,970 units is a third of the capture's range.

**P1. The host with its retries.** Needs `qf-plugretry` through its review, the PC reading's fix
(section 6), an aarch64 build and `deploy-pi.py install`, first with `--dry-run`. The tool refuses while
a camera is connected or RAWs wait, keeps the old programs in a backup folder on the Pi and puts them
back if a step fails; `rollback --latest` undoes it (`docs/pi-capture.md`). The Pi goes from candidate
16's programs to this build, so everything in between arrives too: read that list first.
- *Switched:* nothing, then each plug on and off once from the host, a minute each.
- *Fails if* the host does not answer, the watchdog has no heartbeat, or a plug is not verified.

**P1b. The light warning on the PC.** After its review, in the next candidate. *Fails if* the short
stack of P4 leaves "Light steady" at "Not measured".

**P2. The new bulb.** Lamp only, lit once, by the owner's word that nobody is at the lamp.
- *30 minutes at least; 60 is better.* The old bulb held a state for minutes at a time.
- *Watts:* read every 2 s. From minute 3, no step of 4 W or more. The failing bulb made 19 in 28
  minutes.
- *Light:* the desktop's lamp check under its 0.5 % rms line at minute 3 and at the end. The failing
  bulb read 3.37 and 3.74 %. Then one four-shot group a minute at one plane. No step over 2 % between
  groups and none over 2 % inside one. The five published captures stay within 2.14 % and 2.36 %.
- The first three minutes do not count: from cold this lamp settles within 1.05 % only at 167 s.
- *Fails on* any one line. Then the lamp, not the capture, is the next job.

**P3. The calibration at the close-up.** About 10 minutes. It must end with both ends of the depth, an
exposure and a rung pair, and a drawn outline that fits. Day 12's three passes finished
(`rig-day12.md`). *Fails if* an end is missing, the span needs over 210 planes, or the base is over 10
s.

**P4. A short stack on the whole path.** 16 planes, step 34, all else as the capture: folder on C:, hold
taken by the host at its new limit, both rungs, plug timers, managed power at the end. About 28 minutes
to the first exposure and 13 of shooting. Then nobody touches it: the kept hold must be released **by
the host** after its settle (Q68), so allow another 15.
- *Fails if* more than one group is retaken, the light warning speaks, the hold's `until` is not the new
  limit, the timed release does not come or the setting found does not read back, or a plug stays on.
- Its rate checks this record's 48.8 s, and its largest RAW the space Start will ask for.

**P5. Break it, on purpose.** Five short stacks of 6 to 8 planes, no hold.
- Stop by hand after plane 5. The desktop offers to stack the planes taken, and does.
- Stop the test receiver for 5 s, for 60 s, and for more than 3 minutes, a stack each. With the fix the
  first two go on by themselves. Without it any of them may end the run. After the third the RAWs in the
  Pi's memory come with "Reconnect camera". Read what the camera and the lamp do each time.
- A plug timer set shorter than the stack. It must fire with the host running, both plugs then at 0 W.

**The dead-man for the capture.** The host cuts a camera only when the camera stops answering; after any
other fault it stays on (VERIFIED, `worker.rs` 1205-1217). So arm each plug's own off timer once the
plug is on, for the planned length plus 45 minutes, and read it back. The host does not disturb it:
switching on a plug that is on sends no switch request (`qf-plugretry.md` section 2). Run the PC-side
dead-man of `qf-rigsessions.md` section 8 as well. The plug timer is proven on the lamp's plug for 60 s.

## 6. Interruptions

| What stops it | What is on disk | What can go on |
| --- | --- | --- |
| Stop by hand | all RAWs, `result.json` "stopped" | desktop: "Stack the planes taken" |
| Plug, lens or USB fault | all sent RAWs, "uncertain" | the same; the lamp is cut, an answering camera stays on |
| PC or network away, even seconds | up to 8 RAWs wait in the Pi's memory | the run may end (below); reconnect sends them |
| Power cut, the Pi too | RAWs sent so far; those in Pi memory lost; no `result.json` | command line only |
| Disk check refuses a group | all RAWs, "uncertain" | the same as a fault |

- **One missed answer from the PC can end the run (VERIFIED by reading; not tried).** Before a group the
  host reads the PC's free space when its last reading is 5 s old, so about once a group here. That is
  one request with a 3 s wait and no second try, and its error ends the run (`transfer.rs` 1192-1203 and
  229-233; `worker.rs` 3801 and 4610 pass it on). A RAW's upload waits 180 s for the PC, a journal
  upload about 10 s (`transfer.rs` 171-200). So a short absence is bridged only if a RAW upload meets it
  first. This is the plug's fault again (Q67), but up to 561 times a run instead of five. It has not
  been seen in the 4,982 groups on disk, and the reading is as old as those captures. That record alone
  still allows about 3 runs in 10 of this length (95 % limit, DERIVED; faster stacks read less often, so
  a little more), so it is not cleared. **Fix, small:** try the reading a few times, and otherwise go on
  from the last one less what was stored since, as the host already does between readings (`transfer.rs`
  1205-1226).
- **No resume (VERIFIED).** A Start always makes a new folder. After a reconnect the host itself says
  "Start begins a new stack" (`worker.rs`, `Action::Recover`). Retakes after the end reach only planes
  already taken, and need `result.json` (`followup`, 4549 on). Folders that continue one another exist
  only in the multi-stack code, which default builds leave out (`docs/multi-stack.md`); no four-shot
  support was found.
- **Does a partial capture render?** Yes with `result.json`: the desktop accepts "stopped" and
  "uncertain" captures with at least one plane (`capture-client.rs` 1878). Without it the desktop
  refuses; the engine reads only the journal and the receipts (`pixel-shift-cmd.rs`), so the command
  line should render it (ARGUED). Test this on a copy of P5's stopped stack with `result.json` taken
  out.
- **Retakes and holes.** A failed plane is retaken while the stack goes on. After the last try it keeps
  its last complete group (`retake_exhausted`); if no group is complete, its first good member as one
  shot. So a plane is weak, not missing. If the PC stops checking for 60 s, error correction goes off
  for the rest of the run, and the end message says from which plane (`worker.rs` 3850 on). **So the
  desktop must stay open for the whole run.** A plane whose newest group passed cannot be retaken by
  hand: "its newest try passed". A plane softened by the heating may pass.
- **How often.** 161 captures and 4,982 groups on disk: three ended in a fault, two before the first
  group, one mid-run on a lens move at the close-up (MEASURED,
  [tables/faults.txt](qf-closeupplan/tables/faults.txt)). That lens case has a second try since
  (`f07140dfa`). All 19 captures of 100 groups or more ended without a fault. This run has 561 groups.
- **Order of the planes.** Because nothing resumes, shoot the part that matters first. The pronotum was
  sharp near 60,000 to 61,071. Starting at the high end and running down puts it in the first 40 %
  (ARGUED). The host allows it (`model.rs` 370) and the 2026-11-23 close tile ran that way; night 11 ran
  up. P4 must run in the direction chosen.

## 7. The render

| Measured run | Planes, RAWs | GPU first / later | CPU first / later | Peak private |
| --- | --- | --- | --- | --- |
| Night 11 | 64, 512 | 52 s / 21 s | 590 s / 434 s | 31 to 46 GB GPU, 28 GB CPU |
| Ladder of 12-06 | 135, 1,084 | 92 s / 25.5 s | 967 to 990 s (first) | 31 to 42 GB GPU, 24 to 28 GB CPU |
| **This, estimated** | **187, 2,244** | **2 to 3.5 min / 35 to 55 s** | **22 to 35 min** | **as above** |

Sources: [integration.md](integration.md)'s engine cells and the restack record (MEASURED). The estimate
scales by planes (low) and by RAWs (high), DERIVED.

- **Memory** hardly grew from 64 to 135 planes. The fold's plan is constant in the frame count (its own
  log line) and asked 5.1 GB of the graphics card at both depths. So the rules sheet's limits should do:
  4 decoders, 2,048 MB read-ahead, 2 workers. The CPU fold needs the lean set (3, 512 MB, 1); at the
  product's own limits it did not fit this PC. Keep 27 GB available at the start.
- **Alignment.** 1,059 direct pairs against 321 and 747 (6n - 63, matching both logs). About 5 s of
  survey and 9 s of tiles by the same scaling, on top of the first render. Cheap.
- **Map kind.** Render with both, `STREHL_ALIGN_CHOICE=infocus` and `ladder`, and compare native crops
  at the depth ends. Pin the restoration's cutoff to one value for every arm, or the arms differ by it.
- **Disk.** Two masters and exports, about 2 GB; caches measured at 4 to 6 MB a stack.
- **Only ever run shallower.** Two rungs: 135 planes. RAWs: 1,548. Focus range at 2.83x: 1,970 units. A
  rung on every plane of a real capture: never, only as subsets of 32.

## 8. The picture test

**Compared with** the published glitter weevil: `stack-1795460665629-8651`, 199 planes at about life
size, f/5.6, 1/4 s, RAWs and master kept. The life-size f/8 stacks of nights 7 and 8 are no longer on
disk.

**"About twice the real detail" is a claim about f/5.6**: 1.96 times, MEASURED on two stacks of
2026-11-23 ([results](../subject-highlights-detail-2026-11-23/results-close-tile.md), C1). At f/8 it is
a prediction, 1.7 to 1.9 (DERIVED, tiled scoping 2.2). The test below is that document's step 0,
unchanged in its line.

1. **Control that must pass, first (P0, PC only).** The method must read at least 1.4 on the two stacks of
   2026-11-23, restoration off. If it does not, stop: the instrument is wrong.

   > **Changed, 2026-12-22.** This control first asked for 1.96 again. It was run and read 1.76 (1.65 to
   > 1.84), so as written it failed ([qf-closeupp0.md](qf-closeupp0.md), section D; hunt log Q80). At 1.4
   > it passes. A copy with 5 % noise reads 1.07 and fails; one with 2 % noise reads 1.40, just on the
   > line. So it shows a badly wrong instrument only. It does not test for four shots, and nor does the
   > line of 1.4 in item 2 (see the note on page one).
   >
   > The other figure offered as an alarm, the share of in-focus tiles the alignment keeps, separates
   > little: 14 % or more on sound solves, 13.7 % on the plant of four times the range, 0.7 % on the one
   > of ten times, and about 70 % with a knock of the animal as without one
   > ([stepgap.txt](reviews/qf-closeupp0/tables/stepgap.txt)). Print it; do not stop on it.

2. **The measure.** Odd against even planes, restoration off: signal over noise power by cycles per
   scale spacing of the weevil, so in units of the animal. Read where it falls to 10. **Line: at least
   1.4 times the published stack's. Under it the claim is refuted.**
3. **Input that must fail.** The new stack reduced 2.83 times and enlarged again must read about 1.0.
4. **Flat areas first.** The same reading on smooth cuticle must show no gain.
5. **Against night 11.** Same animal, same place, step 17, planes 60,000 to 61,071. The new stack must
   keep about 0.99 of B1 and 0.96 of B0 there, as the step-34 test did. Less means this capture, not the
   step, lost it. Valid only if the stage was not touched.
6. **The finished picture (rule 57).** The owner's weevil preset, Web and HDR exports, both stacks.
   - Native crops, 384 px, one transform, same patch of the animal, the published one enlarged 2.83
     times with Lanczos. Four places: middle, a corner, both depth ends.
   - The same patch at Web size, each picture as exported. The owner looks at these, unlabelled.

**How each can be fooled.**

| Measure | Fooled upwards by | Guard |
| --- | --- | --- |
| Odd against even planes | sensor pattern, detail the merge elects | flat areas; the reduced input |
| Published stack as reference | f/5.6 there, and other light | state it; night 11 is the f/8 anchor |
| Native crops | noise and glints read as detail; a stronger restoration | restoration pinned; matched tone |
| Web size | framing alone makes everything larger | name the gain "framing" there, not "detail" |
| Any | another pose of the animal | compare flat, face-on patches only |

It can also be fooled downwards: a soft patch from one bad plane. Look at four places before calling it.

## 9. Decisions for the owner

1. **Hold?** Allow one heating hold of up to 200 minutes. *Recommended: yes.* It covers the likely 171.
   A no means the stack crosses the 90-minute limit and about half the planes are unheld.
2. **C:?** Receive this one capture on C:, about 82 GB, folder set back afterwards. *Recommended: yes.*
   D: cannot take it.
3. **Night?** Which one, about four hours unattended, with the PC left on. *Recommended: the
   first that suits after P0 to P5 pass.*

If the bulb is out anyway, one thing by hand is worth asking: move the light guides to about 0.7 of
their distance. That halves the time (hunt log Q10). It must come before P2, and it ends night 11's use
as a same-light comparison.

## Not ready today

| What | What makes it ready |
| --- | --- |
| Light | the owner's new bulb, then P2 |
| The plug retry on the Pi | `qf-plugretry`'s delta review, an aarch64 build, a rig lane |
| A second try for the PC reading | a new small host lane, best in the same payload; no item exists yet |
| The light warning | `qf-lightwarn`'s record and review, the next candidate |
| Alignment over a long focus range | P0: a PC lane, nothing to build |
| The hold's limit | the owner's word, then one number in the Pi's file |
| The host's timed release | hunt log Q68, in P4 |
| The picture test's scripts | P0; the 2026-11-23 scripts are in the repository |
| A resume, a join, a hold taken again | not planned; hunt log Q11 has the design |

## Not checked, or not known

- The hold's settings on the Pi today, the receiver's present folder and its size history. Those files
  were not opened. The free-space figures assume night 11's largest RAW is the largest recent one.
- How often the Pi's reading of the PC goes unanswered, and which of the host's waits meets an absence
  first. P5 tries it.
- The plug misses as the Pi sees them. The retry's own logs support only "at most 3.5 % a call".
- Whether a plug comes back on after a power cut, and whether its timer survives one. If it does come
  on, the host's start-up clears a dead run's power record (`hold.rs`); not tried with the Pi's power
  cut.
- The new bulb's brightness, and so every exposure and minute here.
- The near end of the depth between 54,082 and 56,086.
- The scale over 6,324 units is a straight line from 1,071. The true curve is not known.
- Any night's drift past 65 minutes. The figures in section 4 are carried on from there.
- The CPU fold's time at this depth, and memory at 2,244 RAWs, by a run.
- `qf-plugretry` and `qf-lightwarn` were read as they stood in their worktrees, not as merged work.

## Files

`census.py` (captures on disk), `budget.py` (planes, minutes, GB), `breathing.py` (scale against focus),
`faults.py` (how captures ended); outputs in `tables/`. All read journals, names and sizes only.
