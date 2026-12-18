# qh-ux: where the desktop and the phone page let quality slip (2026-12-18)

Lane `qh-ux` of the quality hunt. Territory: the tool's guidance, from the plan to the exported file,
on the desktop and the phone page. Research only: nothing was changed in product code.

## 1. What was looked at, and how

- Build: the c19 package, `C:\strehl-scratch\impl\integration\c19\package\Strehl.exe` and
  `strehl-cli.exe` (`desktop-ba170de2daa14c26`, equal to main e7a794dee), run in place.
- Offscreen screenshots through `scripts/strehl-control.py screenshot` (lane script
  `C:\strehl-scratch\impl\qh-ux\shots.py`): every instance had a scratch `LOCALAPPDATA`
  (`C:\strehl-scratch\impl\qh-ux\local`), scratch `--capture-settings` pointing at `127.0.0.1:59917`
  (no host there), a scratch catalog per shot, every `STREHL_*` stripped, the GPU lock held. Only
  Capture fixtures were drawn (`plan`, `plan+calibrated`, `plan+readout`, `plan+survey`, `plan+proof`,
  `plan+taken`, `flight`, `flight+retakes-done`, `flight+done`, `flight+capped`, `glance`). No
  instance reached a camera host, a receiver or the owner's settings.
- Code read for every view, with three read-only code surveys (capture guidance, viewers and
  develop/export, phone page); every citation used below was re-read by the lane.
- Measurements: `strehl-cli subject --json` over the 19 plan captures of 30 planes or more in
  `D:\StrehlCaptures` (read only; stdout only, no `--out`; cache, warp map and `LOCALAPPDATA` in
  scratch; about 7 s each); the owner's saved render logs and one render depth map under
  `%USERPROFILE%\Pictures\Strehl`, read in place and summarised (nothing copied); the monitor's EDID
  and Windows colour flags from the registry (read only).
- Not done: no render. A waiter (`qh-ux/render.py`: 11-plane owner capture, headless c19 desktop,
  all scratch) watched from 01:50 to 02:36; available memory stayed between 19.1 and 32.9 GB with other
  lanes' work running (the brief asks 33 GB), and it gave up without launching anything or taking the
  GPU lock. Develop, Export, the Library and the Stack station were judged from code, not from
  screenshots of a real picture (section 7).

## 2. The flow: what is measured, what is shown, what is silent

| Step | Measured | Shown | Silent (or shown where the owner will not look) |
| --- | --- | --- | --- |
| Connect, rig | camera, USB link, light watts, warm-up | pre-flight Rig, Light warm, Camera warming | nothing quality-bearing found |
| Live view, framing | camera live JPEG (1024 x 680 on the A7CR, docs/pi-capture.md:583), its histogram, focus trace in the box, magnifier | "Live view · estimate, not the RAW", black and clipped shares, "76 % of the best" | honest labels; the JPEG cannot show focus at RAW scale (the magnifier and RAW tiles exist) |
| Calibration and review | range, sharp width, exposure advice, aperture compare, stillness, proof plane | review card, step table rows amber past width / 5, in-focus line | the review card's amber ("Step: the plan holds 7, the calibration gives 6") never reaches the strip, which reads Ready (qh-ux-03) |
| Plan (step, ends, exposure, ladder, holds, size, time) | test shot read from the RAW (brightest colour %, shadows %), advice | Note lines; chips | the Exposure chip tests only M mode, fixed ISO and a timed shutter; the Step chip only unapplied edits (qh-ux-03) |
| In flight | each group checked; one-shot runs against width / 2; smear from 16 planes; hold cap | plane list, risk banner with Retake, counts, cap words with the plane | per plane, nothing marks a subject still sharp at the first or last plane (qh-ux-02) |
| Stack report after the capture | every Checks row (refused frames, four-shot planes, restoration source, highlight groups, moved while shooting, alignment, coverage) | Stack station Checks tab, tab badge, Library card count | the render-done notice says "Stacked X" and opens Develop; the station mark reads Fine; Glance and the capture note never get the verdict (qh-ux-01). "Range covers the subject" has no mark; "Soft spots" and "Light steady" always read "Not measured" |
| Library, subject page | the stored render record's looks | count on the card, "needs a look" | as above, only once the owner goes there |
| Develop | the master, developed per tile; 64-bin luma histogram; clip mask | 1:1 tiles exact (VERIFIED by reading); histogram; Clipping | clipping and histogram are display-referred at 1024 px and 1600 px; the keyed ground is marked as crushed black everywhere (qh-ux-06); view always sRGB, monitor profile never read (qh-ux-05) |
| Export | export pixels for resizing presets | "view shows this file's pixels"; actual pixels | codec loss not simulated; HDR presets show the development; Print (Display P3) is viewed in sRGB |
| Phone page | the host's exposure problem, retake queue, follow-ups, cap reason | focus, marks, step, progress line, hold rows | none of the exposure state, one-shot planes, or "released by its cap at plane N"; a step change is taken silently (qh-ux-04) |

## 3. Entries, ranked by the picture quality each could save

### qh-ux-01: the fresh stack's verdict never reaches the owner while the specimen is on the stage

- Where: desktop
- What is lost today: a render that skipped or borrowed its restoration, left highlight groups unused,
  refused frames, or moved while shooting reads exactly like a clean one at the moment the specimen
  can still be shot again. The owner learns it later in the Stack station's Checks tab, if at all.
- Evidence:
  - VERIFIED (code). On a render's end, `studio-shell.rs:516-526` pushes `Severity::Done` "Stacked
    {name}" with the action `OpenStation(Develop)`, whatever the checks say. The top bar's Stack mark is
    `Mark::Fine` whenever a render completed (`studio-shell-bars.rs:1016-1029`). `attention::request`
    flashes the taskbar on any outcome (`attention.rs:9-15`). Nothing on these paths reads
    `run_record::checks_of` or the record's looks. `Need::Checking` ("A render with checks that need a
    look") is declared and never used (`studio-route.rs:66-75`, `#[allow(dead_code)]`).
  - VERIFIED (code and fixture). The flight switch promises "Stack it, then show the checks"
    (`capture-flight.rs:2388`); no code routes to the Checks tab on completion. The capture's note
    stays "Stacking {name}." (`app-station-capture.rs:317`). Glance's rows come from the host and the
    capture checker only (`capture-glance.rs:45-88`) and its footer says "Nothing needs you. When it
    finishes, it will be stacked and the rig will power down." (`qh-ux/u03-glance-nothing-needs-you.png`,
    fixture `glance`, crop origin 40,1430, 820 x 60). The finished capture's panel ends at "Next: the
    capture opens in Stack and is stacked" (`qh-ux/u03-next-stacked.png`, fixture `flight+done`,
    origin 1095,60, 345 x 345).
  - DERIVED (owner's render logs, read in place, `grep` of `event=optical-restore state=` and the
    `highlights :` summary). Of the 8 four-shot renders the owner saved from 2026-11-25 to 2026-12-07,
    6 carry a condition that today's `checks_of` marks Look: restoration `stored` (a stand-in fit) on 3
    (`strehl-1795715293316`, `strehl-1796271674418`, `strehl-1796517716087`) or `off` on 3
    (`strehl-1795650207416`, `strehl-1796501579584`, `strehl-1796502948836`); highlight groups unused
    on 151 of 151 planes (`strehl-1795715293316`) and 88 of 182 (`strehl-1796271674418`). Only the
    two newest (`strehl-1796591045375`, `strehl-1796662060204`) measured their own cutoff. These are
    older builds; the share of Looks under c19 is not measured. Looks are common, not rare.
- Cause: VERIFIED. The render-done path predates the Checks rows (X1, Q40) and was never joined to
  them.
- Proposed fix: on a render's completion, read its record's looks (`RunRecord::looks()`, already used
  by the Library card). With any Look or Failed row: a `Severity::Warn` notice "Stacked {name}: N
  checks need a look" whose action opens the Stack station on Checks; the Stack station mark `Look`;
  the capture note and Glance gain one row "Stack: N need a look · {first row's title}"; implement
  `Need::Checking`; make "Stack it, then show the checks" do what it says. Rows that name planes
  (four-shot planes, moved while shooting) carry "Retake planes A to B" where the capture's host still
  holds the run (the in-flight risk banner's path, `capture-flight.rs:1242-1381`). No switch: it is a
  fix to an existing promise.
- Expected gain: every Look found within about 30 s of the capture's end (the stack-while-capturing
  render) instead of after the specimen is unloaded. In picture terms, on 6 of the 8 renders above:
  a restored picture instead of an unrestored or stand-in one where a re-shoot with more planes past
  the subject (the README's own advice) or a highlight pass would have fixed it. Not a number at
  native scale; the gain is the re-shoot the owner did not know to make.
- Cost and risks: one notice and one mark; no render time, no pass. Risk: crying wolf. The Look rows
  include facts the owner may accept (a stand-in fit on a short stack); the notice must say which row,
  so the owner can judge in one glance. With "Then power the rig down" on, the rig is off by the
  verdict; a re-shoot then waits for the camera's warm-up (the warm-up rule exists).
- Control: a replayed render log with a `stored` restoration must raise the notice and the Look mark;
  the log of `strehl-1796662060204` (restoration measured, highlights complete) must not. Not run
  (no build on this lane).
- Known ground: S1 U14 and U17 (a finished capture says what is next; "tell me when it is done"),
  S1 U22 (checks that act), S2 X1 (checks leave the inspector: built for the Library), X6, X21. New:
  the done path sends the owner to Develop past the checks, the flight switch's promise is not kept,
  `Need::Checking` is dead, and the measured frequency of Looks on the owner's renders.
- Confidence: high that the gap exists (code read twice, fixtures); medium on the gain (older builds).
  A c19 render of a short four-shot stack, replayed, would show the notice path in one test.

### qh-ux-02: nothing tells the owner the subject runs past the first or last plane

- Where: desktop (in flight and the stack report)
- What is lost today: a part of the subject beyond an end plane is never in focus; it renders at the
  end plane's focus, soft. Once the specimen is unloaded those planes cannot be added.
- Evidence:
  - VERIFIED (code). The Stack row "Range covers the subject" has `mark: None` and reads "Detail
    begins at plane A and ends at B" (`run-record.rs:416-433`); its threshold `NO_DETAIL_FRACTION` is
    marked "UNVALIDATED ... must not become a check until it is validated on the corpus"
    (`depth-rail.rs:42-46`). In flight the strip draws each plane's sharp share
    (`capture-plane-view.rs:1191-1300`) and no text or mark speaks of the ends (grep of the capture
    views for "first plane", "last plane", "past the end"). The engine's own test exists: `strehl
    subject` reports `reaches_run_start` / `reaches_run_end` and "the subject may go on"
    (`subject-cmd.rs:186-201`, `depth-contrast.rs:114-118`); no desktop code reads it (grep).
  - MEASURED. `strehl-cli subject --json DIR` (c19, defaults: 13 planes spread over the run) on the 19
    plan captures of 30 planes or more in `D:\StrehlCaptures` (`qh-ux/u02-subject-reaches.tsv`,
    `qh-ux/u02-subject-end-profile.tsv`; 2 of the 19 found no subject). The end ratio (subject tiles
    in focus at the first or last sampled plane over the peak) is 0.14 or more on 5 of the 17 runs
    with a subject: `stack-1795476520452-8651` 0.37 / 0.54 (153 planes; the owner rendered it,
    `strehl-1795477911678`), `stack-1795478933629-8651` 0.70 / 0.88 (24 of 46 planned planes),
    `stack-1795947971615-23060` 0.51 / 0.18, `stack-1795860804269-14989` 0.14 / 0.18,
    `stack-1796815577662-6379` 0.00 / 0.18. Twelve runs end at 0.00 to 0.04 on both sides. The last
    four are not in the owner's catalog copy; who shot them, and whether a partial depth was meant, is
    not known to this lane.
  - Control, made to fail (MEASURED). `stack-1796648455445-2293` (99 planes, the scarab the owner
    rendered 2026-12-07) reads 0.00 / 0.00. Cut to planes 1 to 45 (`--planes 1,5,...,45`), the far end
    reads 0.44 (`qh-ux/u02-control-truncated.tsv`): the ratio fires on a cut and stays quiet on a
    covered end. The render's own depth map of the full run (`result.partial.depth.tif`, page 0 the
    focus index, page 1 the peak contrast; `ends.py`) puts the sharpest plane of every measured cell
    between 2.5 and 94.8 of 0 to 98: no cell peaks at an end, which agrees with 0.00. A sweep of the
    cut (12 planes spread over 1 to 37, 45, 53, 61, 69, 77; `qh-ux/u02-cut-sweep.tsv`) reads 0.96,
    0.44, 0.32, 0.22, 0.23, 0.15: every cut short of plane 95, where the depth map says the subject's
    far side still peaks, reads 0.15 or more; the full run reads 0.00. One subject only.
  - The engine's boolean is not the check to show: `reaches_*` is true on 12 of the 17 runs with a
    subject, including runs whose profile ends at 0.01 to 0.03, and on the full scarab run whose depth
    map says covered. It reads "in focus at the end", not "sharpest at the end". Direction it can be
    fooled: a textured pedestal or stage in the subject mask holds the ratio up; a subject that leaves
    the frame holds it down.
- Cause: VERIFIED that no ends check is drawn; the one candidate threshold was left unvalidated.
- Proposed fix: a "Subject past an end" row, `Look` when the end ratio is 0.10 or more (to be
  validated on the corpus: this table is a first pass), computed (a) after the capture by `strehl
  subject` on the finished run (7 s measured here) or from the render's depth map (cells peaking within
  one plane of an end, already written by default), and (b) in flight from the checker's per-plane
  maps on the first planes, so a cut near end is seen within a minute of Start, while Stop and a
  re-mark cost little. The row says how far: "The subject is still sharp at plane 153 (54 % of its
  peak): about N units more past End". An action to shoot only the missing planes needs a host
  continuation (`queue_infill` does not exist, `app-reshoot.rs:8-12`); until then the action is "New
  stack from here" with Start set past the old End. Default on (it only reports); no new setting.
- Expected gain: on the 5 runs above, the parts beyond the ends rendered at one plane's depth of field
  instead of in focus. Not quantified at native scale: the missing planes do not exist.
- Cost and risks: `strehl subject` decodes 13 planes (about 7 s, under 6 GB); the depth-map path is
  free. Risk: a deliberate partial view (a dorsal pass of a deep subject) gets a Look; the row is a
  fact with a number, not a blocker.
- Control: the truncation and the cut sweep above (made to fail six times, quiet once). Still owed:
  a run whose far tail is ground or pedestal only, to show the mask does not hold the ratio up.
- Known ground: S1 U22 ("Range: hold the first and last plane"), the calibration's in-focus line
  (`capture-plan.rs:2422-2531`, warns when the marks leave part of the measured range out, plan time
  only). New: the after-capture and in-flight check, the measured corpus, and that the existing flag
  over-calls.
- Confidence: medium. On one subject the ratio separates seven cuts from the covered run, and the
  corpus values of 0.14 to 0.18 sit in the range those true cuts gave; the threshold needs more
  subjects and the owner's word on which runs were meant to be partial.

### qh-ux-03: pre-flight checks readiness, not quality; the calibration's warnings stop short of it

- Where: desktop (Capture)
- What is lost today: a plan whose step is coarser than the measured sharp width allows, an exposure
  far under the survey's, or marks that leave part of the measured range out still shows every chip
  green and "Ready"; the warnings exist, as amber words further down the inspector.
- Evidence: VERIFIED (code). Chips are made only from Start blockers (`capture-preflight.rs:414-470`).
  Exposure's only blocker is the host's `exposure_problem` (M mode, fixed ISO, timed shutter;
  `strehl-capture/src/worker.rs:4899-4910`); Step's are unapplied edits and a pending move
  (`capture-preflight.rs:317-332`); Bounds blocks marks wholly outside the measured range only
  (`capture-preflight.rs:159-218`). The step table's amber rows (`capture-plan.rs:3808-3847`), the
  advice "Suggested ... longer" (a `Tone::Note`, `capture-guide.rs:445-475`) and the in-focus line's
  "the marks leave part of it out" (`capture-plan.rs:2495-2504`) never feed a chip. Fixture
  `plan+calibrated`: the review card says "Step: the plan holds 7, the calibration gives 6" in amber
  while the strip reads all green and "Ready" (`qh-ux/u01-review-card-step.png`, origin 1100,400,
  340 x 110; `qh-ux/u01-strip-green-step-amber.png`, origin 0,44, 1440 x 40). Fixture `plan`: "green
  brightest at 24 %" (about two stops under) beside a green Exposure chip
  (`qh-ux/u02-exposure-24pct.png`, origin 1100,860, 340 x 120).
- Cause: VERIFIED. By design (spec D4: a mark only where the threshold is validated); the strip was
  built as a gate.
- Proposed fix: one non-blocking "Quality" chip (Mark::Look, never a blocker) that lights when any of
  the guidance lines the plan already computes is Warn: a step row at risk, the in-focus line's "leave
  part of it out" or "may go on", the exposure advice's Clipped or a longer exposure of a stop or more,
  a stale calibration. Its sentence is the first such line; its fix scrolls to it. No new setting.
- Expected gain: ARGUED. The 19 plan captures of 30 planes or more in `D:\StrehlCaptures` were all
  at ISO 100 (`qh-ux/u03-plans.tsv`, `manifests.py`; two 16-plane plan captures of 2026-12-09 ran
  at ISO 3200 and 800) and the calibration fills the survey's full exposure (SYNTHESIS row 2001),
  so the exposure half rarely acts for this owner; the step and ends halves act whenever the plan is
  edited after a calibration.
- Cost and risks: none at capture; a chip that is often amber teaches the owner to ignore it, so only
  Warn lines feed it.
- Control: fixture `plan+calibrated` must light it (step 7 against 6), fixture `plan` with step at
  the calibration's value must not. Not run.
- Known ground: S2 X3 ("an open calibration review is invisible to pre-flight"); SYNTHESIS 2001 (the
  ISO inherited by a survey, open). New: the chips' rule read end to end and the fixture pair.
- Confidence: high on the gap, low on the gain for this owner.

### qh-ux-04: the phone page says less than the host knows

- Where: phone page, host
- What is lost today: from the phone, a capture whose planes fell to one shot, whose hold was released
  by its cap, or whose step was just made coarser looks normal.
- Evidence: VERIFIED (code, `crates/strehl-capture/web/app.js`). No exposure, histogram or
  `exposure.problem` is read (grep; the host publishes it, `session.rs:1190-1223`). Per-plane checks:
  only `retakes.off` (`app.js:98-100`) and the one-line, ellipsised run message; `retakes.queued`,
  `followup` and `capture_requests` (`session.rs:366-379`) are ignored. A hold ended by its cap reads
  "{name} released" (`holdWord`, `app.js:96`): the host's `ended` ("cap") and the plane are not used.
  The step field takes any value from 1 (`index.html:23`; host `model.rs:351-354` checks only step >
  0), and the desktop adopts the host's plan without saying another controller changed it
  (`capture-workspace.rs:4135-4148`).
- Cause: VERIFIED. The page predates the desktop's guidance rounds.
- Proposed fix: on the page, three read-only lines from fields the host already serves: the exposure
  problem; "N planes one shot so far, planes A to B in a row" from the follow-ups; the hold's end
  reason and first plane after it. On the desktop, a line when the plan's revision moves by another
  controller ("Step changed on the phone: 7 to 16; the calibration gives 6").
- Expected gain: ARGUED; it depends on how often the owner watches from the phone, which this lane
  does not know.
- Cost and risks: page weight only; no new host field.
- Control: replay a run with a cap release (`scripts/replay-capture.py`) against the demo host and
  read the page. Not run.
- Known ground: S2 X24 (a glance off the PC, served by the desktop). New: the gaps read in the page.
- Confidence: high on the gap; low on the gain.

### qh-ux-05: a wide-gamut monitor, and nothing in the desktop knows it

- Where: desktop (display)
- What is lost today: if the panel shows the desktop's sRGB values on its native primaries, every
  colour judgement in Develop (the green scarab, iridescence, the gamut knee's effect) is made on
  colours more saturated than any sRGB export shows elsewhere.
- Evidence: MEASURED (registry, read only). The monitor's EDID primaries are R 0.691,0.303,
  G 0.238,0.717, B 0.146,0.057: wider than Display P3 (G 0.265,0.690) and far wider than sRGB
  (G 0.300,0.600). Windows lists `AutoColorManagementSupported` for it and no
  `AutoColorManagementEnabled`; its `HDREnabled` is 0 in one store entry and 1 in another, so which
  mode is live is UNVERIFIED, as is the monitor's own sRGB mode. VERIFIED (code): the desktop never
  reads a monitor profile; DXGI is used only to detect HDR (`hdr-display-windows.rs:64-69`); in SDR
  the photograph is sRGB-coded (`image.rs:492-523`).
- Cause: UNVERIFIED for this machine (depends on Windows ACM, HDR and the monitor mode).
- Proposed fix: the desktop already calls `IDXGIOutput6::GetDesc1`; read its primaries and colour
  space too, and when the panel is wider than sRGB, not in HDR and not colour-managed, say once in
  Preferences and Develop's display row: "This display is wider than sRGB and Windows is not
  managing colour: colours here look stronger than in your files. Turn on Automatically manage colour,
  HDR, or the monitor's sRGB mode." No setting.
- Expected gain: correct colour judgement at every develop session; not measurable from here.
- Cost and risks: one call at start and on display change.
- Control: the owner reads the monitor's mode, or a measured sRGB patch on screen; with ACM on, the
  line must go.
- Known ground: S1 U48 (ICC soft proof for print, open). New: the monitor's measured gamut and the
  colour-management state.
- Confidence: low to medium: the gamut is measured, the live mode is not.

### qh-ux-06: Develop's clip view and histogram are coarse and display-referred; the ground floods them

- Where: desktop (Develop)
- What is lost today: crushed shadows on the subject and clipped glints cannot be told apart from the
  ground and from the overview's averaging.
- Evidence: VERIFIED (code). The clip mask is the developed 8-bit SDR overview at most 1024 px on a
  side (about 9 master pixels a texel on a 9504 px master), white where any channel is 254 or more,
  blue where all three are 1 or less, stretched with nearest (`edit-workspace.rs:1294-1327`,
  `develop-station.rs:2211-2217`). The ground key renders the ground pure black by design, so the
  blue mark covers the whole ground, which is much of the frame on the owner's pictures (the subject
  covers 12 to 99 % of the frame
  in `u02-subject-reaches.tsv`). The histogram is 64 luma bins of the 1600 px overview
  re-rendered at 256 px (`edit-workspace.rs:874-881`, `develop-station.rs:347-390`), and its caption
  then reports the ground as "shadows x % below 1 %". ARGUED that this hides real crushing: no render
  was available to show it.
- Proposed fix: leave keyed ground out of the shadow mark and the caption (the key's mask is known);
  build the clip mask from the view's own tiles so it is exact at 100 %; add the master's linear
  clipping (sites over the base exposure's pin) as a third colour.
- Expected gain: shadow crushing on the body seen before export. Not measured.
- Known ground: S1 U32 and SH X6 (open, never built); S2 X33 (histogram on a black ground). New: the
  mask's size and that the ground key now guarantees the flood.
- Confidence: medium on the mechanism, low on the size of the loss until shown on a render.

### qh-ux-07: Stack station "100 %" is one photograph pixel per logical point, not per screen pixel

- Where: desktop (Stack)
- What is lost today: on a display scaled to 125 or 150 %, the Stack station's 1:1 shows each master
  pixel 1.25 or 1.5 screen pixels wide with nearest filtering, so fine detail is judged on uneven
  pixel doubling.
- Evidence: VERIFIED (code). `stack_zoom` sizes the aperture by `image.width() / width` in egui points
  (`app-station-stack.rs:386-407`); Develop divides by `pixels_per_point` (`app-station-develop.rs:86-
  90`). MEASURED: this PC runs at 96 dpi (100 %), so the owner is not affected today.
- Proposed fix: divide by `pixels_per_point`, as Develop does.
- Expected gain: none for this owner now; honest 1:1 on laptops and other rigs.
- Confidence: high on the defect, gain small.

## 4. Defaults that bear on quality

| Default | Value | Where decided | Records |
| --- | --- | --- | --- |
| Error correction (retake failed groups) | off, host setting, not persisted | `strehl-capture/src/worker.rs:479`; README:223 | no recorded reason; S1 H17 asks to persist it; N11 rebuilds refused groups, and the 2026-12-07 render reads 99 of 99 groups assembled, 0 single-shot, so the cost of off is small now |
| Offer the measured step | off | README:237, `capture-step-offer.json` | built behind the option (frontier c18); no measured verdict to turn it on |
| `plan.step` coherent-width, `plan.exposure` by-capture-time | off (`as-today`) | `capture-plan.json`; SYNTHESIS 2001 | C1 never lengthens; kept off on evidence |
| Body first when a calibration fills the exposure | off | `capture-plan.rs:2761-2775` | milestone ledger fix-exposure-2026-12-09 "Body first off pending E1"; still off |
| Stack while capturing; stack when finished | on, reset on start | README:198-221 | yes |
| Smear report | on from 16 planes | README:206 | frame-blur lane |
| Then power the rig down | the host's power plan | `capture-plan.rs:4078-4088` | the owner's rule (camera never left on); it powers down before the stack's verdict (qh-ux-01) |
| Guide frames | off in each new desktop | desktop-control.md:546 | N3 refuted for placement |
| Aperture | f/8 | decisions 2026-12-07 | C4 closed: f/7.1 no gain |
| Confidence map, temporal smoothing | off | README:408-416, 476-482 | yes |
| Develop look | none applied until chosen | `recipe.rs:171-189` | design |
| Develop sharpening | none | `develop-station.rs:1677` | design: sharpening on export |
| Relief | off | `recipe.rs:163-168` | owner decision per photograph |
| Glints | 1.0 | `recipe.rs:192-196` | yes |
| Ground key | measured on first open | `edit-workspace.rs:1601-1632` | owner: ground pure black |
| Gamut knee | automatic, no control | `gamut.rs:28-39` | GR1 |
| Web export | JPEG q90, long edge 2560, Mitchell, no output sharpening | `export-presets.rs:158-204`, `export.rs:83-99` | for qh-export: a 3.7x reduction with no output sharpening |
| HDR export | AVIF 10-bit Rec.2020 PQ, q100, effort 4 | `export-station.rs:892` | AVIF investigation |
| Print export | TIFF 16-bit Display P3, unticked | `export-presets.rs` | viewed in sRGB only (qh-ux-05) |
| Clipping mask | 1024 px, display-referred | `edit-workspace.rs:1307` | U32 open |

No default above is contradicted by a record; error correction is the one with no recorded decision.

## 5. Negatives (looked at and found clean)

- Develop at 100 % and beyond is the master developed by the export's own functions, tile for tile,
  nearest above 100 % (`photo-viewport.rs:5-10`, `display-region.rs:1-2, 92-96`,
  `export-pipeline.rs:190-192`). VERIFIED by reading; not compared against an exported crop (no render).
- Export shows the export's own pixels for presets that resize, sharpen or burn a scale bar
  (`export-preview.rs:1-10`).
- Capture's live histogram says "estimate, not the RAW"; the test shot is read from the RAW and says
  so (`capture-plan.rs:729-758`). Honest labels.
- In flight: a run of one-shot planes wider than half the sharp width gets a banner with "Retake planes
  A to B" whether or not error correction is on (`capture-flight.rs:1132-1184, 1242-1381`); each
  one-shot row has a Retake link. A cap release on the desktop names the plane.
- The calibration's in-focus line warns when hand marks leave part of the measured range out
  (`capture-plan.rs:2495-2504`): the plan-time half of qh-ux-02 exists.
- The Relief fit-view under-statement is documented in the control's own hover text.
- This PC's display scaling is 100 %, so qh-ux-07 does not touch the owner today.

## 6. Ideas not tested

- "Soft spots" and "Light steady" are permanent "Not measured" rows (`run-record.rs:434-443`). The
  render's depth map already holds each cell's peak contrast: cells inside the subject whose peak is
  far under their neighbours' are soft spots, and the planes behind them are a re-shoot list. Test:
  plant a blurred plane in a copy of a stack and see the cells flag.
- Power-down ordering: with "Then power the rig down" the camera is off about 30 s before the stack's
  verdict. Test: time from the last RAW to the Checks on a replayed run; ask the owner whether a
  30 s hold of the light only (camera off) is acceptable.
- A/B of two renders at the same viewport (S1 U24, open) would let a re-shoot be judged at 1:1.
- Codec loss in the Export preview: JPEG q90 and AVIF are not simulated; an encode-decode of the
  visible tile would make "actual pixels" exact for lossy presets. Test: time one tile's round trip.
- Exposure level on the phone page: one line from `exposure.problem` and the test shot's reading.

## 7. Not reached

- Develop, Export, the Library and the subject page on a real picture: no render could start under
  the memory rule. Every statement about them is from code.
- Live view and the magnifier against the demo host; smoothness timings (none were taken).
- The phone page was read, not loaded in a browser.

## 8. Files

- `qh-ux/u01-*.png`, `u02-*.png`, `u03-*.png`: crops of the c19 offscreen fixtures, origins in the
  entries, no resampling (`crop.py` in the scratch folder).
- `qh-ux/u02-subject-reaches.tsv`, `u02-subject-end-profile.tsv`, `u02-control-truncated.tsv`,
  `u02-cut-sweep.tsv`: the `strehl subject` readings.
- `qh-ux/ends.py` (depth-map end reading), `qh-ux/manifests.py` (plans and exposures from manifests),
  `qh-ux/shots.py` (an offscreen fixture screenshot, all scratch), `qh-ux/crop.py`, `qh-ux/render.py`
  (the render waiter, never started its render).
