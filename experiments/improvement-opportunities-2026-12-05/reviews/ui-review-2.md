# Strehl desktop: second UI review (2026-12-05)

A second pass over the desktop (`crates/strehl-ui`, five stations) for what the
earlier lists do not hold: flows, concepts and capabilities, plus the craft,
smoothness and bug findings met on the way. It does not repeat
`docs/proposals/2026-11-improvement-opportunities.md` sections 9 (U1-U63) and
10 (O1-O10) or the first review
(`experiments/improvement-opportunities-2026-11-28/reviews/ui-review.md`, items
1-119, B1-B20). Where an item touches one of those it says "extends Un" (or
"extends item n" for the first review) and gives only what is new.

Items are numbered X1 to X62. Each has: what, evidence, why it matters to this
owner, effort (S, M, L).

## 0. What was launched, stopped and looked at

**Screenshot folder:** `C:\strehl-scratch\opps-2026-12-05\ui\shots\` (145 PNGs).
Everything else I made is under `C:\strehl-scratch\opps-2026-12-05\ui\`
(`seed\`, `work\`, `tools\`; 399 MB in all). Nothing else was written outside
the repository, and inside the repository only this file.

*Note added at the survey's clean-up, 2026-12-05:* the scratch folder, with the 145
screenshots, was deleted (the disk is short). The scripts that took them are kept beside
this file in `ui-tools/` (`shoot.py` and its batch files), so any screenshot named below
can be taken again from the same build.

**Launched.** The installed build, `%LOCALAPPDATA%\Programs\Strehl\Strehl.exe`,
build id `desktop-4c24c220cf1a732c` (from `desktop-package.json`), 145 times
with `--offscreen-screenshot`, one child process per picture, in five batches
(3, 95, 38, 6, 3). Process wall time per picture: median 1.0 s, longest 3.0 s.
That is launch-to-PNG time of an offscreen process, not interaction smoothness.

**Stopped.** Nothing had to be stopped. All 145 children exited by themselves
with code 0; none timed out and none was killed. The only `Strehl.exe` running
afterwards is the owner's own window (PID 116904, started 2026-12-04), which I
never touched.

**Isolation.** Each child ran with `LOCALAPPDATA` pointed at
`...\ui\work\state`, every `STREHL_*` variable removed, `--catalog` a copy of
the owner's catalog (re-copied from `seed\` before every picture),
`--output-dir` in scratch, and `--capture-settings` a scratch file with an
empty controller. Capture screens are the built-in fixtures
(`--capture-fixture plan+...`, `flight+...`, `glance`); nothing was sent to a
capture host and the owner's `capture.json` was never read. Eight saved runs
under `C:\Users\chris\Pictures\Strehl\` were opened read-only. Checked after the
last picture: the newest file under the owner's `%LOCALAPPDATA%\Strehl` is dated
2026-12-04 15:29 (my first scratch file is 2026-12-05 02:13), and no file in
the eight run folders changed.

**Also started.** One background code-reading agent (smoothness audit; no
builds, no edits). It finished and handed back; section D is its list, with the
lines I re-read marked. Two more reading agents were refused by the
concurrent-agent limit and were not retried; I did that reading myself.

**Not done.** No cargo, no build, no commit, no Computer Use, no live window,
no rig. I did not read the sibling reviews written the same night in this
folder, so that this one stays an independent read.

**Limits.**
- Static SDR frames. Hover probes are one frame each; a tooltip with a delay
  may not have appeared.
- Capture is fixtures only. Numbers on those screens are the fixture's.
- Code citations are to the working tree (HEAD `f4d89cf15` plus another
  session's uncommitted edits); pictures are of the installed build. Paths are
  relative to `crates/strehl-ui/src/` unless they start with `crates/`.
- 48 of the 145 pictures were inspected one by one (list at the end). The rest
  were rendered and not opened.
- No timing in this file is a measurement of the desktop's smoothness.

**Evidence labels.** OBS: seen in a named screenshot. CODE: I read the cited
lines. DERIVED: follows from code I read, not exercised. AGENT: reported by the
audit agent and not re-read by me. IDEA: a proposal.

**Built since the first review** (per
`experiments/improvements-impl-2026-11-28/README.md`), so not raised again: the
review card (U11 with U8), calibration stages (U12), "what happens next" on a
finished capture (U14), the attention request (part of U17), checks from the
engine's quiet give-ups (U23), the saved render's activity (U29), window place
(U55), the smoothness harness (U63), the proof picture, guide frames, the
exposure ladder.

## A. Flow review

The path walked: stage the specimen, connect, calibrate, review, capture
(watching or away), stack, check, develop, export, archive, come back in a
month. The table says where the flow leaks; the items follow.

| Step | Waits without information | Repeats | Loses context | The app knows and does not show | The app could decide |
| --- | --- | --- | --- | --- | --- |
| Stage, connect | - | Three "while it runs" switches every launch (X5) | Idle Capture shows nothing of the last session (X5) | Last subject, last plan, how long the light has been on | Offer "next view of <subject>" (X5, X19) |
| Calibrate, review | - | Accept all per stack | The review card scrolls with the inspector | The plan still differs from the calibration while "Ready" is green (X3); glints will pin and the plan has no highlight groups (X4) | Carry the review into pre-flight and name it on the Start button (X3, X4) |
| Capture, watching | - | - | Events scroll out of a long feed (X7) | Time left has no "up to" for retakes, disk has (X13) | - |
| Capture, away | Stack says "A photograph begins with a stack." (X6) | - | The Library strip says "Capture" (X6, X62) | Name, time left and retake tally are in the top bar only | A read-only glance off the PC (X24) |
| Stack | The old theatre with six "awaiting observation" columns (X31) | - | Which plane was one shot, and why (X8) | The plane numbers and reasons (X60) | Mark them on the rail (X8) |
| Check | - | A look that was judged fine comes back as a look every time (X1) | Leaving Stack, the look count is gone (X1) | Checks exist only while the run's progress is loaded | Persist, show on the card, accept a dismissal with a note (X1) |
| Failure | Top bar: "Opening saved run: Saved activity exceeds t..." (X34) | - | The reason is in the log, not on screen (X2) | The panic line and the device error | Offer "Render again on the CPU" (X2) |
| Develop, export | - | Description typed per photograph | The fourth export row cannot be reached (X59) | - | Fill the description from the subject (X20) |
| Archive | - | - | Compaction lives in another station's old window (X11) | "Compacting ... would free about ..." | A close-out sheet per subject (X11) |
| A month later | - | - | Journal has no settings or reasons (X9); the render does not say which engine made it (X10) | Build id is in the saved log | "Three defaults changed since this render" (X10) |

**X1. Checks never leave the Stack inspector.** (new; next to U22 and U23)
- What: the Stack station computes its check rows at display time from the
  loaded run's progress (`app-station-stack.rs:1072-1194`). Nothing stores
  them: `Run` has no field for them (`workspace-history.rs:58-77`). The
  Library's "To check", the card's four dashes and the subject page read a
  lifecycle in which "needs a look" means only that the latest render failed,
  was cancelled or was interrupted (`catalog-subjects.rs:1039-1045`,
  `1083-1086`). The top bar's Stack mark is `Fine` for any saved render
  (`studio-shell-bars.rs:1016-1050`).
- Evidence: OBS `03-stack-scarab.png` ("3 of 7 checks need a look": alignment
  above the engine's 4 px line, restoration from another stack's cutoff,
  highlight groups used on 94 of 182 planes) against `01-library.png` (the
  green-scarab card: four green dashes, "2 exports") and `04-develop-scarab.png`
  (Stack mark green). OBS `12-stack-weevil4.png` (1 look) with the same green
  mark. CODE as cited.
- Change: when a render is saved, store its checks summary (count, titles,
  facts). "To check" becomes "failed, or a look nobody has answered". Each row
  takes "Fine as it is" with one typed line, which goes to the journal (X9) and
  clears the mark for that render only. The station mark and the card dash go
  amber until then.
- Why: the scarab has two exports and three open looks, and nothing outside
  one inspector tab says so. A look the owner has judged fine must also stop
  asking. That is the difference between a list of facts and a checklist.
- Effort: M.

**X2. A failed render is a dead end.** (extends item 108)
- What: the failed run of test-slide shows "Processing stopped with an error"
  in small text (`process-theater.rs:2050`; the older view adds "The log
  contains the engine's explanation.", `processing-view.rs:85`), the old ADJUST
  / REVIEW tabs and a primary "Stack 5 photos". The reason is in that run's
  `render.log`, lines 244-255: a wgpu validation error, then a panic at
  `crates\strehl-gpu\src\lib.rs:2220:19`, "re-map upload buffer:
  BufferAsyncError". The catalog keeps only `status` for a run
  (`workspace-history.rs:65`). The Library shows the subject as "2 to check"
  with no way to answer it but deleting the stack.
- Evidence: OBS `03-stack-failed.png`, `01-library.png` (test-slide "2 TO
  CHECK"). CODE as cited; the log read directly.
- Change: a failure sheet in the new shell: what stopped (the last error lines,
  in words where the engine has them), what is safe (sources untouched), and
  three actions: "Render again on the CPU" when the failure is a device error,
  "Copy the report", "Dismiss" (the failure stays in the journal).
- Why: this owner's stacks do crash the GPU path now and then (the slide stack
  and the 2^31-byte highlight buffer are on record). The app has the reason and
  the workaround and shows neither.
- Effort: S-M.

**X3. An open calibration review is invisible to pre-flight.** (new; follows
the built U11)
- What: after calibration the card reads "Step: the plan holds 7, the
  calibration gives 6" with "Accept all" (`capture-plan.rs:1127-1200`), while
  the strip says "Ready - 96 planes - 384 RAWs - 7 min - 25.0 GB", every chip is
  green and "Start stack" is the primary button. `start_blockers` reads the
  pass for "running" (`capture-preflight.rs:314`) and for marks that miss the
  measured in-focus range (`138-160`); it does not read whether the card's
  other differences (step, shutter) were answered, and no chip group covers a
  review (`capture-preflight.rs:376-400`).
- Evidence: OBS `02-capture-plan-calibrated.png`,
  `02-capture-plan-lens-glints.png`. CODE as cited.
- Change: not a blocker. A "Review" chip in the warn colour ("step 7, the
  calibration gives 6"), and the button says what it will do: "Start with step
  7". Accepting or adjusting clears it.
- Why: the owner asked for "one button runs the whole calibration, then review,
  adjust, confirm". Confirm is the step the app does not track; at 1680 x 1050
  the card is one scroll away from being off screen while Start stays lit.
- Effort: S.

**X4. What a lens finds stays inside the lens.** (new)
- What: the Glints lens prints "1.5 % of the subject, up to 2.4 stops over; no
  highlight groups: they pin" (`capture-live.rs:815`). That sentence exists
  only while the Glints lens is on. The pre-flight Exposure chip is green, and
  the plan's highlight controls (`capture-plan.rs:1996-2050`) are a scroll
  away. Cover, Light and Still are the same kind of knowledge.
- Evidence: OBS `02-capture-plan-lens-glints.png`. CODE as cited.
- Change: each lens publishes its one-line finding to pre-flight as an
  advisory with its fix ("Glints will pin: add highlight groups"), whether or
  not the lens is the one on screen.
- Why: the scarab's stack is where this bit: highlight groups were the cure,
  and 88 of its 182 planes then went unfused (X1). The owner should not have to
  remember to press Glints before every iridescent subject.
- Effort: S-M.

**X5. The app does not remember the session.** (new; next to U13)
- What: "Stack it, then show the checks", following, and guide frames are
  in-memory defaults set at construction (`capture-workspace.rs:255-256`,
  `269`), so they return to the default at every launch. The idle Capture
  station shows "The live view appears here" and nothing of the last subject,
  plan or capture.
- Evidence: OBS `02-capture-idle.png`. CODE as cited.
- Change: keep the three switches in `studio.json`. On the idle canvas, a ruled
  line per capture of the last session ("Blue weevil - Dorsal - 96 planes -
  stacked, 1 look") and one action: "Next view of Blue weevil".
- Why: an evening at the rig is several stacks of one specimen. The app treats
  each as the first.
- Effort: S.

**X6. Away from Capture during a capture, the app says less than it knows.**
(extends U49 / item 2 for the Stack text only)
- What: with a capture running, the Stack station with nothing open still says
  "A photograph begins with a stack." (`app-workspace.rs:257`). The Library's
  "On the rig now" strip reads "Capture - Capturing plane 62 of 96" with a
  blank picture: its title looks only at catalog nodes
  (`app-station-library.rs:803-816`), so a capture going to a subject that
  does not exist yet has no name there, and it carries neither time left nor
  the retake tally, both of which the top bar has ("Capturing 61 / 96 - 3:18
  left").
- Evidence: OBS `02-capture-flight-on-stack.png`,
  `02-capture-flight-on-library.png`. CODE as cited. The blank picture may be
  the fixture; the title rule is in code.
- Change: Stack with nothing open shows the stack on the rig: the in-flight
  proof, the planes so far on the depth rail, "stacking starts when the last
  RAW lands". The Library strip takes the plan's typed name, time left and
  "6 retakes of 4 planes" from the same summary as the top bar.
- Why: "You can leave this page" is printed on the flight inspector. Where the
  owner goes next should carry the capture with it.
- Effort: S-M.

**X7. On a long capture the events drown.** (new; next to items 35 and 36)
- What: the flight feed is one list of every plane. With 6,000 planes the
  visible feed is twenty identical "Four shots agree 0.3 s" rows; a retake from
  an hour ago is thousands of rows up. The four chips above it (first try,
  after a retake, retaking, one shot) are counts, not filters: the hover probe
  shows no state, and I found no feed filter in `capture-flight.rs`.
- Evidence: OBS `02-capture-flight-long.png`, `11-flight-hover-chips.png`.
  CODE by search only.
- Change: the chips filter the feed; "events only" is the default once a
  capture passes a few hundred planes; consecutive clean planes fold into one
  row ("61-58: four shots agree").
- Why: the owner's deep stacks (1,444 planes on record) are the ones watched
  least and where one bad minute matters most.
- Effort: S.

**X8. The capture's events do not follow the stack into Stack.** (extends U22)
- What: the four-shot check knows which planes fell back to one shot and the
  engine's reason for each (`four_shot_check`, `app-station-stack.rs:1402-1456`,
  takes a map of plane to reason) and prints only counts. The depth rail marks
  none of them (no reference to the demoted set in `depth-rail.rs`). Retakes,
  their reasons and their pixel figures stay in the capture folder's
  `events.jsonl`, which only the live Capture station reads
  (`capture-planes.rs:199`, `draft-preview.rs:1023`).
- Evidence: OBS `12-stack-weevil4.png` ("198 of 199 planes from four shots - 1
  from one shot (1 other reasons)"). CODE as cited.
- Change: event marks on the Stack rail (one shot, retaken, rebuilt, highlight
  group not fused). A click holds the plane and shows the reason. The check row
  names the planes.
- Why: "which plane, and is it where the subject is" is the whole question
  after a look. Today the answer needs the log.
- Effort: M.

**X9. Coming back in a month: the journal is a derived list.** (extends item
12)
- What: the subject page's journal is rebuilt from the catalog on display
  (`subject-page.rs:109-315`): created, each render ("Render 2: saved - 299
  planes"), each version, each export, each capture time. It holds no
  settings, no reasons, no check results, no notes, and stops at 40 lines
  (`subject-page.rs:34`, `297`). Nothing that happened and left no catalog
  record can appear: a re-shoot, a retake by hand, a calibration result, an
  accepted look, a failed render's reason.
- Evidence: OBS `01-subject-weevil.png`, `01-subject-scarab.png`. CODE as
  cited.
- Change: an append-only journal per subject, written when things happen, each
  line a fact with its numbers ("Calibrated: 37,112-37,758, step 6",
  "Captured 96 planes, 6 retaken, 8 one shot", "Render 2: step limit raised,
  alignment 3.4 px", "Look accepted: 'wing tip, not the subject'", "Exported
  Web, HDR"), plus lines the owner types. Rows open what they name.
- Why: the owner's specimens are shot, re-staged and re-shot over weeks. The
  app is the only record of what was tried, and it currently reconstructs a
  thinner story than it lived through.
- Effort: M.

**X10. A render does not say which engine made it.** (new)
- What: the saved log of the scarab's render begins "strehl 0.1.0-alpha.6
  (desktop-12d12ac35e727f88)"; the installed build is
  `desktop-4c24c220cf1a732c`. `Run` records settings, exposure, gate and
  workers (`workspace-history.rs:58-77`) and no build. By the implementation
  records, engine defaults have changed several times since late November.
- Evidence: OBS `03-stack-scarab-activity.png`. CODE as cited.
- Change: record the build id and the resolved defaults with each render. A
  Renders row then says "made by an older engine: 3 defaults changed since"
  and offers "Render again and compare" (with U24).
- Why: the owner's best pictures were made by engines that no longer exist.
  The app can say which of them would change today, and the owner need not
  guess.
- Effort: S for the record, M with the comparison.

**X11. The end of a subject's life has no step.** (extends U52, U54)
- What: the storage sheet can say "Compacting {} would free about {}."
  (`library-station.rs:1853`) and then sends the user away: "Compaction is
  under Completed captures in Capture" (`app-station-library.rs:397`), an old
  window in another station. The Library shows 242 GB of sources on a drive
  with 503 GB free; three subjects hold 33 to 50 GB each.
- Evidence: OBS `01-library.png`. CODE as cited.
- Change: "Close out" on a subject: exports verified where they were written,
  master and recipe kept, sources compacted or moved to the archive volume,
  one journal line. One sheet, in the Library, with the saving stated first.
- Why: disk is this owner's scarce resource, and the decision is per specimen,
  made when the specimen leaves the stage.
- Effort: M.

**X12. The PC can sleep under a render.** (new)
- What: only the receiver process asks Windows to stay awake, for its own
  lifetime (`crates/strehl-capture/src/receiver-service.rs:8`, `34-58`). The
  desktop never does (no such call under `crates/strehl-ui/src`). A long render
  or export of an imported stack, with the receiver not running, is not
  protected. The schedule sheet instead tells the user: "Keep the Pi and this
  PC awake."
- Evidence: OBS `02-capture-plan-schedule.png`. CODE as cited.
- Change: the desktop holds the system awake while a scheduled capture is
  pending and while a render, a queue or an export runs, and releases it after.
  The sentence goes.
- Why: overnight queues of deep stacks are the plan of record for this rig.
- Effort: S.

**X13. Time estimates do not learn, and have no "up to".** (extends item 87,
which is exports only)
- What: plane and stack times are "the camera host's own estimate" (the What
  changes panel says so). Disk is quoted twice, "25.0 GB" and "needs up to 64.7
  GB", so it has a retake allowance; time is quoted once ("7 min", "Ends about
  02:22") and has none. Finished captures know what they took.
- Evidence: OBS `02-capture-plan-guide.png`, `02-capture-plan-calibrated.png`.
- Change: "7 min, up to 10 with retakes; the last five stacks ran 6 % over",
  from this rig's own finished captures.
- Why: the owner schedules stacks and walks away; "ends about" is a promise.
- Effort: S-M.

**X14. Every view of a specimen repeats five steps.** (new; leads to X19)
- What: a second view of the same specimen is: New stack, type a stack name
  (stacks otherwise get machine names, U50), calibrate, review, start. The
  subject's last in-focus range is remembered to centre the sweep
  (`capture-measure.rs:260-265`), and nothing else is. "Shoot again with these
  settings" carries almost nothing (X57).
- Evidence: CODE as cited; OBS `02-capture-plan-unnamed` was rendered, not
  inspected.
- Change: see X19 (a session sheet) and X27 (treatments).
- Why: four views is four times the same typing.
- Effort: with X19.

## B. Concept-level opportunities

Each was checked against the code first; what exists today is stated.

**X15. "Why does this pixel look like this": a provenance column.** (new;
builds on the core sample; needs part of O1)
- Exists: the core sample shows the final crop, three leading planes, "kept, by
  detail size and plane", one sentence, and the actions Show the plane, Repair
  here, Re-shoot (`core-sample.rs:166-210`, `406-520`, `598-601`). It holds
  nothing about highlight fusion, one-shot or rebuilt planes, placement or
  restoration (no such terms in the file).
- What: for a pinned region, a ruled stack read top to bottom, one fact and
  one action per row:
  1. Capture: planes in play, exposure, which were one shot, retaken or
     rebuilt; highlight group used here, or pinned.
  2. Placement: the local residual of those planes at this place.
  3. Merge: the plane that leads (depth), kept by size, the share filled by
     the fallback average.
  4. Restoration: the cutoff used and whether it was this stack's own.
  5. Develop: which adjustments and layers act here; clipped or not.
  The same popover opens from Develop.
- Evidence: OBS `03-stack-scarab-hover-photo.png`. CODE as cited. Rows 1 and 3
  are in the saved log today (demoted map, highlights event, fallback share);
  rows 2 and 5 need new engine output.
- Why: the owner's questions are of this form ("why are the weevil's scales
  soft"), and each has so far cost a research round. This is the avant-garde
  part: no stacker explains a pixel.
- Effort: M for rows 1, 3, 4; L for all five.

**X16. A loss budget per stack.** (new; next to O10)
- Exists: the numbers, each on its own screen: lens cutoff in cycles per pixel
  from the restoration (`pipeline.rs:252-259`), held-out alignment error in
  the Alignment check, shots-differ in px at p99 in the flight caption, overlap
  per step in the step table, SNR per exposure in What changes.
- What: one ruled bar per stack, "where the detail went", in one unit (px at
  the sensor, and um on the subject once a scale exists): diffraction at the
  working aperture, the lens, motion inside a plane, placement between planes,
  step coverage, noise, and what restoration gave back. The largest term is
  named and carries the action that addresses it.
- Evidence: OBS `03-stack-scarab.png`, `02-capture-flight-show.png`,
  `02-capture-plan-guide.png`. CODE as cited.
- Caution: these terms are not commensurable as they stand. Held-out error is
  a diagnostic, not a blur width; the engine ledger forbids mixing such
  quantities. The budget needs an engine-side definition before a pixel of UI.
- Why: it answers "is it worth re-shooting" before the owner spends an evening,
  and it says when a stack is at the diffraction limit and nothing will help.
- Effort: L.

**X17. A rig log: quality across stacks, before and after a change.** (new)
- Exists: nothing across stacks. Each capture's retake tally and each render's
  checks are visible only while that capture or run is open (X1, X8).
- What: with X1 and X8 stored, a page of small ruled charts over time: retake
  rate, shots-differ p99, drift per minute, held-out alignment error, planes
  per minute. The owner adds entries by hand ("2026-12-12: rigid frame, v3").
  The page says what moved after each entry.
- Evidence: DERIVED from X1 and X8; no screenshot.
- Why: the owner is building a rigid frame and choosing a flash and a rail.
  Each is an experiment on the rig, and the studio is the instrument that could
  score it without a research round.
- Effort: M after X1 and X8.

**X18. A keeper among stacks of one view.** (extends U24, U53)
- Exists: nothing compares renders or stacks. The subject page lists four
  weevil stacks, two both named "107MSDCF", each with its own lineage.
- What: beyond the light table of U53: a stack can be marked as the view's
  keeper and another as superseded by it; the pair opens registered to each
  other with a facts table of differences (step, exposure, planes, looks,
  time). Superseded stacks are what X11 offers to compact first.
- Evidence: OBS `01-subject-weevil.png`.
- Why: re-shooting is this owner's normal loop; the Library should know which
  attempt won.
- Effort: M.

**X19. A session sheet.** (extends U19 / item 44)
- Exists: one stack can be scheduled (`02-capture-plan-schedule.png`); "New
  stack of this subject" starts a clean plan.
- What: a sheet for tonight: the views to shoot of this specimen, each with
  its plan, total time and disk against what is free, "calibrate once per
  re-stage", and what is left tomorrow. Finished views tick themselves and
  carry their look count.
- Evidence: OBS as cited; CODE `app-station-library.rs:439-476`.
- Why: turns five repeated steps per view (X14) into one plan per specimen.
- Effort: M-L.

**X20. The specimen as a record.** (extends U51 / item 15)
- Exists: a subject holds a hero, optics, scale, created and notes.
- New here only: identity that outlives stacks and reaches the files: label
  photo, taxon, locality and date, source and provenance note, preparation,
  and "on the stage now". Export's "Description: Not set - what it shows"
  (`12-export-weevil4.png`) fills from it.
- Why: the owner buys named specimens and publishes them; the name is typed
  again at every export.
- Effort: M.

**X21. "What would improve this picture."** (new)
- Exists: a re-shoot loop from the Stack station's pinned region
  (`app-reshoot.rs:1-60`: another exposure pass, retakes, then stacked again).
  From the Stack core sample one can open Develop's depth brush
  (`core-sample.rs:97`). Nothing leads from a check, or from Develop, back to
  Capture.
- What: one panel, three ranked actions with cost and expected gain: render
  again with a changed setting (free, about 20 s), re-shoot planes 44-47 (one
  minute, rig needed), re-shoot the stack at step 6 (eight minutes), or
  "nothing: this is at the lens's limit". It says whether a partial re-shoot
  is still valid, by comparing the live view with the stack's proof picture
  ("the specimen has not moved"). Reachable from a look, from a region in
  Develop, and from the loss budget (X16).
- Evidence: CODE as cited.
- Why: the owner's standing instruction is to get the most from the camera.
  The app has the measurements to rank the options and currently leaves the
  ranking to a research agent.
- Effort: L.

**X22. Optics explained with this stack's numbers.** (extends item 111)
- Exists: the What changes panel is the model: four tabs (ISO and exposure,
  Step, Settle, Light warm-up), a table driven by this plan, and lines
  labelled MEASURED, ESTIMATE, ARGUED (`02-capture-plan-guide.png`).
- New here: the same device for the topics it lacks, placed where the decision
  is: working aperture and diffraction (this lens is wide open at an effective
  f/13), magnification against real detail, what four shots buy, why highlight
  groups, why the ends of a stack are empty. In Stack and Develop: the lens's
  measured cutoff against the pixel grid, drawn, when a look says "restored
  with a stored cutoff".
- Why: the owner learns the optics from the instrument. Item 111 asked for
  definitions; this asks for figures that move with the stack.
- Effort: M.

**X23. Continue a stopped capture; undo what the rig forgets.** (extends U61)
- Exists: Pause and Resume in flight (`capture-flight.rs:2474-2484`); a
  stopped capture can be imported as it stands. "New capture" clears the test
  shot, names and typed step and, on a host that offers it, tells the host to
  forget the marks, the subject box and the survey
  (`capture-station.rs:345-379`). There is no way back from that, and no
  "continue from plane 62" for a stopped capture (no such intent in the flight
  or plan code).
- What: a stopped or failed capture offers "Continue from plane 62" when the
  lens position and a stillness check say nothing moved. "New capture" keeps
  the last plan for one step of undo.
- Evidence: CODE as cited.
- Why: a camera that sleeps at plane 900 of 1,444 should cost the remaining
  planes, not the stack.
- Effort: M.

**X24. A glance off the PC.** (extends U17, U18)
- Exists: a phone link to the Pi's own control page, as a QR code in a stock
  egui window; the link carries the pairing key
  (`capture-workspace.rs:2248-2297`). The desktop's attention is a taskbar
  request (`attention.rs:11`). Glance mode is a desktop view.
- What: a read-only page served by the desktop with what only the desktop
  knows: checked planes and retakes, time left, "worth a look" and why, the
  proof picture, then the stacked photograph and its looks. No key in the URL,
  no controls. A push when "worth a look" turns on and when the photograph is
  ready.
- Evidence: CODE as cited. What the Pi's page shows was not reviewed.
- Why: the owner leaves the room during captures and games on the same PC.
- Effort: M-L.

**X25. A keyboard path through a whole capture and a whole check.** (extends
U56 / items 99-102)
- Exists: per-station keys (focus steps, S, E, T, Ctrl+Enter in Capture; G and
  Space in flight; 1, 2, Space, E, arrows in Stack; tool letters in Develop).
  The palette lists 12 actions on the Stack station
  (`03-stack-scarab-palette.png`).
- New here: keys for the steps that have none: Calibrate, Accept all, each
  lens; in Stack "next look" and "previous look", each moving the viewer to
  its evidence, and "next event" on the rail (with X8); palette verbs on the
  open object ("re-shoot planes 44-47", "accept this look", "export Web").
- Why: at the rig one hand is on the specimen.
- Effort: S-M.

**X26. A capture on a time axis.** (new)
- Exists: `events.jsonl` in every capture folder; the feed and the rail are by
  plane.
- What: a second rail mode by clock time: planes as ticks where they were
  taken, retakes, pauses, light changes, transfer lag, per-plane stillness.
  Patterns that the plane axis hides become visible: every retake inside one
  minute, a slow drift across four. Kept with the stack and shown in Stack and
  in the journal.
- Evidence: CODE `capture-planes.rs:199`, `draft-preview.rs:1023`,
  `capture-client.rs:1154`, `1168` (the only readers).
- Why: the owner's sway and stillness work was done by reading RAWs by hand;
  this is that analysis as a standing view.
- Effort: M.

**X27. Treatments: one recipe from capture to export.** (extends U19, U41, O9)
- Exists: four separate stores: the host's capture settings, `RenderSettings`
  per run (`workspace-history.rs:69`), `develop-presets.json`,
  `export-presets.json`.
- What: a named treatment ("Iridescent beetle, black ground") holding the
  capture rules (step rule, exposure rule, highlight groups, four shots), the
  stack recipe, the develop look and the ticked export presets. Chosen at New
  stack. Every station shows "from the treatment" and marks what was changed
  by hand; a change can be saved back.
- Evidence: CODE as cited; X57 for how little carries today.
- Why: the owner's subjects fall into a few kinds, and the right settings for
  each were hard won.
- Effort: M-L.

**X28. Events out, hooks in.** (extends U62 / items 115-119)
- Exists: a request and reply agent interface with many operations
  (`agent-interface.rs:99-175`) and a snapshot to poll. The MCP side handles
  one notification, the client's own `notifications/initialized`
  (`agent-mcp.rs:144`); nothing is pushed.
- What: (a) an events stream, JSON lines: capture finished, look raised,
  render saved, export written; (b) user hooks on those events ("after export,
  run ..."), for the owner's own publishing pipeline; (c) rules: "a capture
  that ends with no looks is developed with its treatment and exported to
  Web".
- Evidence: CODE as cited.
- Why: the owner's site already has an asset pipeline waiting for a file to
  appear, and agents that today must poll.
- Effort: S for (a), M for (b) and (c).

## C. Interaction and visual craft

Seen in the pictures, and either new since the Studio 2 rounds or missed by
the first review.

**X29. Core sample: colliding captions, a sentence that says nothing.**
(extends item 57)
- What: the three plane captions run into each other ("plane 141 - 100 %plane
  142 - 100 %plane 143 - 100 %"; each is laid at its tile with no width limit,
  `core-sample.rs:487-502`). The tiles are still blank with a number. On the
  ground or a blurred region the sentence reads "Detail at 2 px here comes
  from planes 71-182 (112 planes), with fainter support from planes 55-182":
  a half-height span over a flat profile (`core-sample.rs:185-209`).
- Evidence: OBS `03-stack-scarab-hover-photo.png`. CODE as cited.
- Change: fit the captions; when the span covers most of the stack say "no
  plane leads here: ground or blur".
- Why: the owner likes this popover; it should be right at the places it is
  most often pointed, which are the soft ones.
- Effort: S.

**X30. A saved render's activity reads as engine output.** (extends U29)
- What: variable names (`STREHL_READ_MODE`, `STREHL_ARCHIVE_VERIFY`,
  `STREHL_GROUP_JOURNAL`), a `\\?\D:\StrehlCaptures\...` path, a Highlights
  line cut mid-sentence ("prepared on the").
- Evidence: OBS `03-stack-scarab-activity.png`.
- Change: the summary first (stages, times, give-ups, build), the raw lines
  behind "Show the engine's log".
- Why: U29 made the log appear; it is not yet in the studio's voice.
- Effort: S.

**X31. The old theatre is what the user meets at the worst moments.** (extends
item 105)
- What: before a render, after a failure, and when a saved run will not open,
  the Stack and Develop stations fall back to the pre-Studio process theatre:
  six "awaiting observation" columns, ADJUST / REVIEW tabs, stock checkboxes
  and triangles, "CAMERA CONTEXT / FRAME 723", a "Live Sources Fit Undo Redo
  Camera metadata" strip (text at `process-journey.rs:49`).
- Evidence: OBS `03-stack-big.png`, `03-stack-failed.png`,
  `02-capture-flight-on-stack.png`, `12-develop-bug7.png`.
- Change: these three states get Studio 2 sheets of their own (X2, X6, X56).
  The theatre stays in the engine room.
- Why: this is the generic look the owner asked to be rid of, shown exactly
  when the app most needs to be trusted.
- Effort: M.

**X32. Survey auto-outline: stock sliders and raw parameters.** (new)
- What: the AUTO OUTLINE panel uses default egui sliders labelled
  "Sensitivity 4.00", "Grow 2.00", "Buffer px 24.0"
  (`capture-live.rs:2543-2553`); its first line is clipped and the Live View
  panel overlaps the outline.
- Evidence: OBS `02-capture-plan-survey.png`. CODE as cited.
- Change: the station's own ruled sliders; words for what each does to the
  outline; the outline answers while dragging.
- Why: it sits in the middle of the canvas the owner looks at most.
- Effort: S.

**X33. Develop's histogram on a black ground; the ground as a fact.** (extends
U32 / item 67)
- What: on the scarab the histogram is one spike with "SHADOWS 70 % BELOW 1 %"
  (whole-photograph samples, `develop-station.rs:339-374`). A faint grey
  texture is visible in the ground at the lower right of the same picture.
- Evidence: OBS `04-develop-scarab.png`. CODE as cited.
- Change: the histogram reads the subject only (a subject mask already exists
  for Backdrop), and the ground gets one line of its own: "Ground: pure
  black" or "Ground: up to 0.4 % in the lower right", with a click that shows
  where.
- Why: the owner's rule is that the ground renders pure black. It should be a
  stated fact of every photograph, not something found on a bright monitor.
- Effort: S-M.

**X34. The top-bar error is cut and cannot be read.** (new)
- What: "Opening saved run: Saved activity exceeds t..." is cut at the slot's
  width. The hover probe over it showed nothing more.
- Evidence: OBS `03-stack-big.png`, `13-stack-big-hover-error.png` (one frame;
  a delayed tooltip may not show).
- Change: an error opens the activity drawer on its full text, with Copy.
- Why: the cut-off word is the one that says what to do.
- Effort: S.

**X35. Check rows still speak engine.** (extends items 51, 52; one new point)
- New point only: hovering a row shows nothing, including on a row marked for
  a look.
- Evidence: OBS `11-stack-hover-highlight-check.png`.
- Change: with X1, each row carries "show me" and "fine as it is".
- Effort: with X1.

**X36. Minimum window: new collisions.** (extends U5)
- What, at 1060 x 720: the breadcrumb prints over the station labels; the
  pre-flight chips print over "Ready ..."; the rail's controls print over each
  other; Live View covers half the canvas; the Stack hint bar prints over the
  status text.
- Evidence: OBS `02-capture-plan-calibrated-min.png`, `03-stack-scarab-min.png`.
- Change: either raise the minimum to what the layouts hold, or give the top
  bar and the strips a collapse order.
- Why: the window is allowed to be this small, so it has to hold at this size.
- Effort: S-M.

**X37. Large window: nothing grows.** (extends U57, U18)
- What, at 2560 x 1440: type stays 10.5 to 13 px, the inspector's lower 40 %
  is empty, the Glance ring stays about 410 px.
- Evidence: OBS `10-stack-scarab-2560.png`, `10-capture-glance-2560.png` (the
  second rendered, judged from the 1680 picture).
- Change: one text-size setting; inspectors use their height (X1's stored
  checks and X8's events have a home there).
- Effort: S-M.

**X38. Schedule sheet wording.** (new)
- What: "in 35 m" reads as metres; "Keep the Pi and this PC awake" is the
  app's job (X12).
- Evidence: OBS `02-capture-plan-schedule.png`.
- Effort: S.

**X39. Subject page: order and dates.** (new; next to item 12)
- What: "Subject created" sorts after the capture of the same minute; a stack
  row's date is its last activity, not its capture (`subject-page.rs:289`,
  `catalog-subjects.rs:1077-1079`), so a stack captured on 23 November reads
  "4 Dec".
- Evidence: OBS `01-subject-weevil.png`. CODE as cited.
- Change: "captured 23 Nov - last touched 4 Dec".
- Effort: S.

**X40. The finished capture's rail still shows planes "to come".** (unverified)
- What: with 96 of 96 planes done, the rail right of the lens marker is still
  the dark "to come" shade.
- Evidence: OBS `02-capture-flight-done.png`, `02-capture-flight-retakes-done.png`.
  Possibly the fixture; not traced in code.
- Effort: S if real.

## D. Smoothness risks

By code reading only. No timing below is mine; nothing was built or run for
this section. The list is the audit agent's, strongest first. "CODE" means I
re-read the cited lines and the call chain named; "AGENT" means I did not.
"Grows with" is the point of each: the owner's stacks run to 1,444 planes and
the catalog holds one source record per plane, twice (8,358 in runs and 6,571
in stack drafts today, in a 3.0 MB `projects.json`).

| Id | Where | When | What it does on the UI thread | Grows with | Label |
| --- | --- | --- | --- | --- | --- |
| X41 | `source_identities`, `workspace-history.rs:42-56`; reached from a Stack recipe control through `studio-shell.rs:1026-1047`, `app-workspace.rs:331-348`, `537-548`, `studio-shell.rs:425-429`, `workspace-history.rs:161-170` | Each frame in which a recipe control changed; at render start (`app.rs:806`; a second pass there is AGENT) | One `std::fs::metadata` per plane | Planes | CODE |
| X42 | `Catalog::save`, `workspace-history.rs:315-387` | Render started and finished, export batch done, capture scan, the edit debounce, many clicks | Validate, read the whole catalog back and compare, serialise all of it pretty, write, `sync_all`, rename | (Runs + stacks) x planes; cap 32 MiB | CODE (body); AGENT (call sites) |
| X43 | `reset_document` and `flush`, `edit-workspace.rs:270-330` | Render start, opening another photograph | Blocks on the pending save's channel, then writes the recipe; drops the master and the tiles | Recipe and master size | CODE |
| X44 | `verify_completed`, `capture-client.rs:945-1024`, from `capture-workspace.rs:2118-2121` | Once when a followed capture finishes, on any station | Parses the receipts file; per RAW, two `canonicalize` calls and a `metadata` | Planes x shots, plus retakes | CODE |
| X45 | `Connection::snapshot`, `capture-client.rs:500-506` | Each Capture surface takes its own copy every frame (`capture-station.rs:818`, `849`, `1082`, `1108`, `1312`, `1376`, `1492`, `2068`), plus the polls at `capture-workspace.rs:670`, `2055`, `2851` | Locks the client's mutex and deep-clones the snapshot, including the host's whole JSON state | Host state size, completed and stopped captures | CODE |
| X46 | `save`, `activity-queue.rs:425-457` | Any queue or history change | Clones the queue, serialises, write, `sync_all` | Queued stacks x planes (AGENT for the per-plane part) | CODE (body) |
| X47 | `publish_overview`, `photo-viewport.rs:812-828` | Every finished Develop preview, so continuously in a slider drag | Clears every tile, uploads a new overview texture | Overview size, tile count | CODE |
| X48 | `apply_develop`, `edit-workspace.rs:1246-1259` | Straighten, Backdrop and scale-bar drags | Validates and serialises the whole recipe, then discards the bytes; an undo entry per step | Recipe size | AGENT |
| X49 | `with_develop_view_and_rail` and `with_export_view`, `app-develop.rs:254`, `392`, `1293`, `1300`, `1323`, `1330` | Several times a frame on Develop and Export | Rebuilds the station's view model per caller | Versions, exports, recipe size | CODE (call sites); AGENT (bodies) |
| X50 | `paint_layer_clipped`, `hdr-display.rs:797-823` | Per photo layer per frame | Creates a GPU buffer and a bind group | Visible tiles | CODE |
| X51 | Presenter poll, `hdr-display.rs:296-324` | Every 750 ms, on every station, forever | Spawns a thread to query the monitor and requests a repaint | Constant; the app never idles | CODE |
| X52 | `stack_checks`, `app-station-stack.rs:845`, `916`, `1072-1194`; `stack_renders_body`, `1208-1219` | Twice a frame on Stack | Formats every row, two scans over the planes, clones the revisions | Planes, renders | CODE |
| X53 | `capture_exposure`, `app-reshoot.rs:39-45`, from `reshoot_window`, `158-170`; `LensMemory::load` in `pass_view`, `capture-workspace.rs:602-606`, called from the inspector at `capture-station.rs:1400` | Every frame while the re-shoot panel is open; every frame of the Plan inspector once a subject is named | Reads and parses a JSON file | Manifest and lens-memory size | CODE |
| X54 | `sync_agent_revision`, `app-agent.rs:67-84`, called at `151`; `station_mark`, `studio-shell-bars.rs:1016-1047` | Every frame, with or without an agent attached | Builds a JSON value of the workspace, stringifies and hashes it; scans versions and exports per station mark | Settings size; versions and exports | CODE |
| X55 | `SourcesCheck::refresh`, `library-station.rs:488-510`; activity drawer and projects drawer | Once per catalog revision while the Library shows; drawers per frame | Clones every stack draft with its per-plane sources (the listing itself is off-thread) | Stacks x planes | CODE (first); AGENT (drawers) |

Notes on the table.
- X41 to X44 line up with the recorded spike at the start of a long render
  (the largest Alignment frame is the first one in both stored traces under
  `experiments/desktop-studio-2-impl/perf/p3-round3/`): two per-plane stat
  passes and a catalog save sit in that frame's path. That attribution is the
  agent's inference from the traces and the code; nobody measured it.
- X45 is my own reading as well as the agent's. Publishing one shared snapshot
  and taking it once a frame removes about ten clones a frame, each taken
  under the client's lock, on the station the owner watches during a capture.
  `poll_follow` and `poll_background` run on every station
  (`app-station-capture.rs:85-89`), so three of the clones, and X44, are not
  limited to Capture.
- The agent could not attribute the recorded 14-28 ms frames in the zoomed
  plane view or the 33-48 ms frames after a large export; its candidates are
  uploads under the renderer's write lock, and they are guesses.
- Ruled out by the agent as cached, keyed or off-thread, so not worth a second
  look: the depth rail's series and mesh, the core sample's strips, the
  process network and participation, render event ingest (64 events a frame),
  preview decode and resize, reopen replay, the Library grid and its
  previews, the capture rail mesh, the flight feed, export encoding and
  history hashing.
- Why this matters to this owner: smoothness is the stated bar, and five of
  these scale with plane count, which is the dimension the owner keeps
  pushing. The common fix is one design decision: store sources once per
  stack, and write files on a worker from a snapshot.
- Effort: X41, X44, X45, X51, X53, X54: S each. X42, X43, X46, X49: M each.
  X47, X48, X50: S-M each. X52, X55: S each.

## E. Bugs

**X56. A saved run whose log exceeds the replay limit cannot be opened at all,
and the app offers to stack it again.**
- Where: `workspace-history.rs:1038-1062` (`replay_limit`: 512 MiB without
  `evidence.strehl`, 4 GiB with; `reopen` refuses a larger log) and
  `app.rs:898-933` (on that error only `self.error` is set; the result is
  never loaded, though the run's output exists).
- Reproduce: `--open-run C:\Users\chris\Pictures\Strehl\strehl-1794131223145-68328-2
  --route stack` (bug-7: 1,444 planes, `render.log` 1,264.6 MB, with
  `result.tiff`, `master.tiff` and `result-edited.avif` beside it). The same
  with `--route develop` and `--route export`.
- Seen: OBS `03-stack-big.png`: "Not stacked yet", the old theatre, a primary
  "Stack 1444 photos", the error cut in the top bar. OBS `12-develop-bug7.png`:
  "Nothing open". The Library shows bug-7 as exported (`01-library.png`).
- Fix: open the photograph, its versions and exports without the replay; say
  "this render's activity is too large to replay (1.26 GB)"; never offer a
  re-stack as the primary action for a saved render.
- Why: the owner's deepest stack is the one the app refuses, and the button it
  offers instead costs an hour and overwrites nothing useful. Effort: S-M.

**X57. "Shoot again with these settings" does not use that stack's settings.**
(DERIVED; not exercised, it needs a host)
- Where: the button is `subject-page.rs:1789-1801`. The intent passes the
  stack (`app-station-library.rs:323-326`) into `library_capture_target`
  (`439-476`), which uses it once, as a boolean:
  `self.capture.new_capture(from_stack.is_some())`. `new_capture`
  (`capture-station.rs:345-379`) keeps the step calibration when that is true,
  clears the names and the test shot, and tells the host to forget the marks,
  the box and the survey. The field's own comment says "the stack whose
  bounds, step, exposure and light to reuse" (`app-station-library.rs:36`);
  its only reader is marked dead code (`133-136`). The outline that is
  restored comes from the subject's newest capture, not the stack clicked
  (`455-462`).
- Effect: bounds are forgotten, not reused; step, exposure and light are
  whatever the rig holds now.
- Fix: read the clicked stack's `manifest.json` plan and apply it (or rename
  the button until it does). Effort: S-M. The first review's item 43 took this
  button at its word.

**X58. The Highlight groups check drops minus signs and prints underscores.**
- Where: the engine makes a one-word token of the reason
  (`crates/strehl-cli/src/ui-progress.rs:500-517`): spaces become `-`,
  characters outside its list (here `[` and `]`) become `_`, and a real `-` is
  kept. The desktop turns every `-` back into a space (`pipeline.rs:288`; the
  same at `pipeline.rs:234` for the restoration reason).
- Seen: the log has "remainder [-1.81, -4.47] px"; the event line carries
  `remainder-_-1.81,--4.47_-px`; the row reads "remainder _ 1.81, 4.47_ px".
  OBS `03-stack-scarab.png`, `11-stack-hover-highlight-check.png`; the scarab's
  `render.log` lines 1339 and 7471.
- Fix: put the reason last on the line as plain text to the end of the line,
  or percent-encode it. Effort: S.

**X59. Export history: the scroll bar sits on the file names, rows do not
scroll, and "Export again" is cut.** (extends U4 / B4, which was the column
overlap)
- Where: `export-station.rs:1245-1349`. Rows are painted by the outer painter
  at a `y` that starts at a fixed place and ignores the scroll offset; the
  scroll area's content is a one-pixel-wide spacer (`1349`), so its bar is
  drawn at the far left. The last column begins at 925 x k and holds a status
  and three actions.
- Reproduce: `--open-run ...\strehl-1795462016034-76572-0 --route export` (four
  exports).
- Seen: OBS `12-export-weevil4.png`: the header says "4 files", three rows
  show, a thin bar runs through "FILE" and the first letter of each name, and
  each row ends at "COPY PATH" with "Export again" outside the panel at 1680
  px. That the fourth row cannot be scrolled into view is DERIVED from the
  code, not exercised.
- Fix: lay rows in the scroll area's own coordinates; give actions a fixed
  right-hand column. Effort: S.

**X60. Four-shot check: "(1 other reasons)", and the plane is not named.**
- Where: `app-station-stack.rs:1433-1445`: counts are joined with fixed plural
  words; the reason text and the plane index, both in hand
  (`1404-1413`), are dropped.
- Seen: OBS `12-stack-weevil4.png`.
- Fix: "plane 37 from one shot: <the engine's reason>"; list up to three, then
  a count. Effort: S. (With X8.)

**X61. A failed render shows no reason.** See X2 for the flow. Where:
`process-theater.rs:2050`. Reproduce: `--open-run
...\strehl-1795641052866-16852-2 --route stack`. Effort: S for the text alone.

**X62. The Library's rig strip is titled "Capture" for a capture into a new
subject.** (DERIVED, plus the fixture picture)
- Where: `app-station-library.rs:803-816`: the title comes from a catalog
  subject or an imported stack; a subject typed in the plan is neither until
  the capture is imported.
- Seen: OBS `02-capture-flight-on-library.png`, while the top bar of the same
  frame reads "Blue weevil / Dorsal - 2.8x / Capturing" on the Capture station
  (`02-capture-flight.png`).
- Fix: take the plan's names. Effort: S.

## Top ten

1. X56: open a saved run even when its log is too large; never offer a
   re-stack in its place. S-M.
2. X1: store the checks; show them on the card, the subject page and the
   station mark; let a look be answered. M.
3. X57: make "Shoot again with these settings" do what it says. S-M.
4. X3 and X4: an open review and a lens's finding reach pre-flight and the
   Start button. S.
5. X41 to X45: no per-plane file work, catalog save or snapshot clone on the
   UI thread. S to M each; one design decision behind them.
6. X2 with X61: a failure sheet with the reason and "Render again on the
   CPU". S-M.
7. X15: the provenance column in the core sample. M for the rows already in
   the log.
8. X8 with X60 and X26: the capture's events on the Stack rail, by plane and
   by time. M.
9. X9 with X10: a written journal, and renders that know their engine. M.
10. X58 and X59: wrong numbers in a check row; an export table that hides
    rows. S each.

After these: X16 (loss budget) and X21 ("what would improve this picture") are
the two that would make Strehl unlike any other stacker; both need engine-side
definitions first. X17 (rig log) is the cheapest of the three once X1 and X8
exist.

## Screenshots

Folder: `C:\strehl-scratch\opps-2026-12-05\ui\shots\`. Names begin with the
station (01 Library, 02 Capture, 03 Stack, 04 Develop, 05 Export), then 10
(large windows), 11 (hover probes), 12 (two more runs), 13 (three more hover
probes).

Inspected one by one (48): `01-library`, `01-library-empty`,
`01-subject-scarab`, `01-subject-weevil`, `02-capture-idle`, `02-capture-plan`,
`02-capture-plan-calibrated`, `02-capture-plan-calibrated-min`,
`02-capture-plan-calibrated-lightbox`, `02-capture-plan-survey`,
`02-capture-plan-rig`, `02-capture-plan-guide`, `02-capture-plan-proof`,
`02-capture-plan-schedule`, `02-capture-plan-lens-glints`, `02-capture-flight`,
`02-capture-flight-long`, `02-capture-flight-done`, `02-capture-flight-show`,
`02-capture-flight-retakes-done`, `02-capture-flight-on-stack`,
`02-capture-flight-on-library`, `02-capture-glance`, `03-stack-scarab`,
`03-stack-scarab-hold`, `03-stack-scarab-hover-photo`,
`03-stack-scarab-hover-rail`, `03-stack-scarab-activity`,
`03-stack-scarab-palette`, `03-stack-scarab-min`, `03-engine-scarab`,
`03-stack-big`, `03-stack-failed`, `03-stack-old`, `03-stack-dragonfly`,
`04-develop-scarab`, `04-develop-weevil-brush`, `05-export-weevil`,
`10-stack-scarab-2560`, `11-capture-hover-rail`,
`11-stack-hover-highlight-check`, `11-flight-hover-chips`,
`11-library-hover-needs`, `12-export-weevil4`, `12-develop-bug7`,
`12-stack-weevil4`, `13-stack-big-hover-error`, `13-export-weevil4-hover-row3`.

Rendered and not opened (97): the remaining Library overlays and sizes, the
other subject pages, the other plan and flight fixtures, the other Stack
overlays and hover probes, the other Develop and Export states, and the rest
of the 10 and 11 series. They are there for whoever takes an item further.

Runs opened read-only, all under `C:\Users\chris\Pictures\Strehl\`:
`strehl-1796271674418-97020-0` (green-scarab, 182 planes),
`strehl-1795715293316-42828-0` (dragonfly, 151),
`strehl-1795477911678-55588-0` (glitter-weevil, 153),
`strehl-1795462016034-76572-0` (glitter-weevil, 199, four exports),
`strehl-1794131223145-68328-2` (bug-7, 1,444),
`strehl-1793781369068-68052-3` (glitter-weevil, 299),
`strehl-1795641052866-16852-2` (test-slide, failed),
`strehl-1795650207416-25060-0` (slide, 11).
