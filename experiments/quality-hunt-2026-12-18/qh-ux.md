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

**Corrected after review (pass 2).** The review (`reviews/qh-ux.md` on `impl/qh-review-ux`)
lowered this entry to a gain of low to medium. The checks are shown, one click away: the Stack
station opens on its Checks tab with a badge, and Export prints the tally with "Show the checks"
before any file leaves (both seen again in pass 2, section 9). What is true is narrower: nothing
pushes a Look while the specimen is on the stage, and the two pushed signals (the green Stack mark,
"Stacked X" opening Develop) read "fine". `Need::Checking` belongs to an unused enum and is not
evidence. The 6 of 8 count was of old builds; replayed under c19 the owner's newest render has 0
Looks. The corrected fix is the review's: on completion a Warning
notice naming the Look rows that opens the Stack station, the Stack mark Look, and the finished
capture's highlight line widened to the tally. No retake action, no delay of the power-down. Pass 2
adds a related defect: the Library's "To check" counts only failed renders (qh-ux-11).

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

**Corrected after review (pass 2).** Lowered to low gain. The five flagged runs are close-up tests,
not the owner's pictures; no ordinary owner stack in the corpus is cut. The end ratio below had a false
alarm on a dense last layer and missed sparse tails; the review's measure (share of subject tiles
sharpest at the end plane, from the render's depth map, flag at 0.5 %) caught 32 of 36 real losses with
no false alarm on 53 cuts. The pass-1 fix below is replaced by the review's: feed the in-focus line's
Warn to the Bounds chip before the shot, and mark "Range covers the subject" from the depth map after
the render. Pass 2 found why that row is unreliable today (qh-ux-08). The scarab named below is the
butterfly in the owner's catalog.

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

**Corrected after review (pass 2).** Lowered: step 7 against the calibration's 6 costs no detail by
the tool's own width / 5 rule, so the headline example is a plan difference, not a loss. The one
quality-bearing part is the in-focus line's Warn (the marks leave part of the subject out), which should
feed the Bounds chip as a non-blocking Look. The review card's amber step line should follow the
width / 5 rule. Do not light a chip for differences the tool calls harmless.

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

**Settled further by the review (pass 2).** One active display (a QD-OLED panel, 3440 x 1440, 96 dpi);
advanced colour supported but not active, HDR off, automatic colour management off, SDR, 8 bits; the
display's profile describes the native wide gamut. The desktop presents FP16 scRGB without a colour
space call and reads no profile, so today its view and every colour-managed application disagree; the
size if the panel runs native is about CIEDE2000 6 to 7 on saturated greens. The first fix is the
owner's switch (automatic colour management, which the desktop's FP16 output then follows with no
code). The desktop line is designed in pass 2 (qh-ux-14).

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

**Shown on real pictures in pass 2:** qh-ux-09 measures it on three c19 renders and replaces this
entry's ARGUED with MEASURED and DERIVED numbers.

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
- Pass 2: `qh-ux/p2-*.png` (crops of c19 offscreen screenshots of the scratch library and one
  fixture, origins in the entries), `p2-clip-histogram.jsonl`, `p2-develop-100-vs-tiff.txt`,
  `p2-ggs-checks-headless.tsv`, `p2-depthmap-ends.tsv`, `p2-member-gains.tsv`, and the scripts
  `lib.py` (the scratch library), `shots2.py`, `head.py`, `clip.py`, `pix.py`.

## 9. Pass 2: the views on real pictures, and the guidance side of tonight's findings

### 9.1 What was run, and on what

- Pictures: qh-atlas's c19 renders at the desktop's defaults, copied (photograph, master, log, evidence,
  depth map, group record) into a scratch library: `ggs` (green-gold scarab,
  `stack-1796516720085-650`, 135 planes), `gs` (green scarab, 182), `dfly` (dragonfly, 151),
  `bfly7-decode8` (butterfly, 99) and `n11-decode8` (tonight's close-up, 64). The catalog lists the five
  runs only; the desktop's own migration made the subjects. Run records take their source lists from
  the scratch copy of the owner's `projects.json`; the copied presets are the owner's
  `develop-presets.json` and `export-presets.json` with export destinations and names emptied. The
  "Source bracket differs from this saved run" banner in the screenshots comes from this hand-made
  catalog, not from the product.
- Instances, all from the c19 package, scratch `LOCALAPPDATA`, every `STREHL_*` stripped, a
  `--capture-settings` file written by the lane (dead local port, dummy key): 15 offscreen screenshot
  launches (`shots2.py`; four refused the lane's first hand-made catalogs) and 3 headless sessions
  (`head.py`). Two were shut down through the helper; the first had loaded an unreadable hand-made
  catalog and refused shutdown, so it was stopped by its own process id (77968) and seen gone. No
  instance reached a host, a receiver or the owner's files; nothing was exported.
- Read only: the owner's render logs for the build line of each exported picture (one line each).
- Not run: the GPU lock was taken for each screenshot only; no render.

### 9.2 Views walked on real pictures

| View | What it really shows (measured or seen) | Silent or misleading |
| --- | --- | --- |
| Library | cards with "1 check needs a look" on four of five subjects | "Needs you · To check 0"; those cards' next step reads "develop next" (qh-ux-11) |
| Stack, Checks | the default tab; "1 of 6 checks needs a look" | "Range covers the subject" depends on the rail having been painted (qh-ux-08); "Light steady" is fixed text (qh-ux-12) |
| Develop, fit | 1600 px overview, then tiles; histogram caption "SHADOWS 76 % BELOW 1 %" on the green-gold scarab | the caption and the blue mark describe the keyed ground (qh-ux-09) |
| Develop, 100 % | the engine's own pixels: a 160 px patch of the screenshot against `result.tiff` reduced to 8 bits, correlation 1.0000, 96.3 % of values equal, 99.9 % within one code, largest difference 5 (`p2-develop-100-vs-tiff.txt`) | nothing: a negative |
| Export, owner's Web preset | header "2546 x 1697 · Rec.2020 PQ"; "Actual pixels" shows the 9504 px development | the file's pixels are never shown for an HDR preset, and nothing says so (qh-ux-10) |
| Capture, calibrating | "Survey: 62 single RAWs, then read on this PC" | no count, no time left, a fixed deadline behind it (qh-ux-18) |

### qh-ux-08: "Range covers the subject" is computed from whatever the rail last painted

- Where: desktop (Stack Checks, agent interface)
- What is lost today: the one row about the subject's ends says nothing reliable. Headless (the agent
  interface the documents call "the machine-readable account") it always reads "No recorded detail to
  place", and "Empty planes at the ends" then reads "No run of near-empty planes at either end" for the
  same empty reason. Painted, on subjects whose depth maps show no cell sharpest at an end, it reads
  "Detail begins at plane 1 and ends at 135".
- Evidence:
  - VERIFIED (code). The live row reads `stack_station.rail` (`app-station-stack.rs:1341-1347`,
    `run-record.rs:398-433`). That rail is filled only inside `stack_rail`, the painted rail
    (`app-station-stack.rs:433`), at the lens's current detail size (`station.lens.level()`), and the
    inspector is laid out before the central panel in each frame, so the Checks read the previous
    frame's rail. The Library's stored record builds its own rail first (`depth-signature.rs:121-135`)
    and is not affected.
  - MEASURED (c19, run `ggs`). Headless after `select_run`: "No recorded detail to place"
    (`p2-ggs-checks-headless.tsv`). Offscreen-painted Stack station, same run: "Detail begins at plane 1
    and ends at 135"; close-up `n11`: "Detail begins at plane 1 and ends at 64"
    (`p2-n11-checks-light-range.png`, origin 1335,1010, 345 x 150).
  - MEASURED (`ends.py` on the five renders' depth maps, `p2-depthmap-ends.tsv`): no measured cell is
    sharpest at the first or last plane on any of them except one cell of the close-up's 63,062; the
    sharpest plane spans 2.3 to 125.4 of 0 to 134 on `ggs`. So the painted row's "plane 1 to 135" is the
    unvalidated 3 % kept-share threshold (`depth-rail.rs:42-46`) reading the ends' low kept shares, not
    the subject.
- Cause: VERIFIED for the headless value (the rail is never painted); the reviewer's painted "No
  recorded detail" is the frame-order case, ARGUED.
- Proposed fix: compute the row once per render from the depth map the render already writes
  (`result.depth.tif`, the review's measure: share of subject cells sharpest at an end plane, flag over
  0.5 %), in the record the Library builds, and stop reading the painted rail for any check. "Empty
  planes at the ends" moves to the same source or is dropped. No setting.
- Expected gain: an honest ends row on every surface; the review's measure caught 32 of 36 simulated
  cuts with no false alarm in 53.
- Cost and risks: one 594 x 396 float read per render, off the paint path.
- Control: headless and painted must agree on `ggs`; a depth map with cells planted at plane 0 must
  flag. Not run.
- Known ground: the review's "what the lane missed" 2 (observed, cause unverified). New: the cause.
- Confidence: high.

### qh-ux-09: the clip marks and the histogram, measured on three pictures over a keyed ground

- Where: desktop (Develop)
- What is lost today: the owner cannot see clipped colour on the subject, and the histogram describes
  the ground.
- Evidence (`clip.py`, `p2-clip-histogram.jsonl`; `result.tiff` of each c19 render, which equals the
  Develop view at the default recipe to within one code, measured above; subject = 32 px blocks under
  90 % pure black):
  - MEASURED. The subject covers 26 % (`ggs`), 32 % (`gs`) and 89 % (butterfly) of the frame; the
    ground is 99.8 to 99.96 % pure black, so the blue "pure black" mark covers the whole ground. The
    histogram caption on `ggs` reads "SHADOWS 76 % BELOW 1 %" in the app
    (`p2-develop-histogram-ground.png`,
    origin 1340,120, 320 x 75; the script gives 75.65 %); on the subject alone it is 7.3 %.
  - MEASURED. Pixels with a channel at 254 or more (the white mark's rule) at native scale: 137,091 on
    `ggs`, 222,518 on `gs`, 434,027 on the butterfly. The highlights caption needs 0.1 % of luma at
    white and reads none of it (0.06 %, 0, 0): the caption never mentions them.
  - DERIVED (the 1024 px mask emulated as a linear box mean of 10 x 10 pixels, then the same rule; the
    desktop develops a box mean of the master, which is close but not identical): the mask keeps 659,
    38 and 26 marked cells, about 65,900, 3,800 and 2,600 pixels' worth: 48 %, 1.7 % and 0.6 % of the
    native count.
  - MEASURED at the owner's adjustments (the desktop's own sRGB TIFF export, headless, of `ggs` at the
    default recipe and again after `set_adjustments` with the owner's "GlitterWeevil" preset values:
    contrast 20, highlights 30, vibrance 50, saturation 10; its adaptive look was not applied;
    `p2-clip-owner-adjustments.jsonl`). The default export's counts equal `result.tiff`'s exactly
    (137,091). With the owner's values: 178,102 subject pixels at a channel's limit (+30 %), the
    subject's share below 1 % from 7.4 % to 8.2 %, the caption still "shadows 76 %", and the emulated
    mask at 748 cells (about 42 % of the native count).
- Cause: VERIFIED (code, `edit-workspace.rs:874-881, 1294-1327`; `develop-station.rs:347-390`).
- Proposed fix: the review's (leave keyed ground out of the blue mark and the caption; take the mask from
  the view's own tiles so it is exact at the zoom shown), plus: the caption counts the subject only
  ("subject: 7 % below 1 %, 0.2 % of samples at a channel's limit") and the white rule stays per
  channel, as the mark's. Keep both on a task, off the paint path (rule 51).
- Expected gain: saturated greens and glints that the SDR file clips become visible before export; on
  the butterfly 434,027 pixels, of which the mark shows 0.6 % today.
- Known ground: S1 U32, S2 X33, qh-ux-06 (now shown).
- Confidence: high on the measured shares; medium on the mask figure (emulated).

### qh-ux-10: the Export view cannot proof the owner's Web file

- Where: desktop (Export)
- What is lost today: the owner's Web preset is an HDR AVIF at 2546 px with Screen sharpening (the
  owner's `export-presets.json`). Its preview is the full development: "Actual pixels" shows the
  9504 px master's pixels, 3.7 times the file's, unsharpened, under the header "2546 x 1697". What the
  site receives is never seen.
- Evidence: VERIFIED (code). `unsupported` returns "HDR exports show the development" for any HDR
  preset (`photo-export.rs:268-273`); the strip says "view shows this file's pixels" only for SDR
  resizing presets (`export-station.rs:1299-1316`), and nothing is shown in the HDR case. VERIFIED
  (offscreen, `ggs`, preset Web, `--photo-scale 1`): "Actual pixels" lit, the inset at 8.2x, the
  view at one master pixel per screen pixel (`p2-export-web-actual-pixels.png`, origin 0,44,
  1330 x 40; `p2-export-web-actual-inset.png`, origin 1110,760, 150 x 110; the preset row
  `p2-export-web-preset.png`, origin 1340,195, 320 x 60).
- Cause: VERIFIED. The preview pipeline was built for SDR presets.
- Proposed fix: preview an HDR preset through the export's own pipeline up to its resized, sharpened
  linear buffer (the stages before PQ coding), shown through the view's ordinary presenter; label it
  "file's pixels, shown in SDR" (and in HDR when the display is). Until then, one line under the
  header: "HDR preset: the view shows the photograph, not this file (2546 px, sharpened)".
- Expected gain: the owner can judge the delivered size and its sharpening; with qh-ux-16 this is where
  a weaker HDR sharpening would have been seen.
- Cost and risks: the SDR preview of a Web-size preset took about 0.3 s on the weevil
  (`photo-export.rs:24`); same order here, on the existing worker.
- Control: with the line, an HDR preset at Actual pixels must show 2546 px across, not 9504.
- Known ground: the display guide documents "HDR presets show the development"; not logged as a loss.
- Confidence: high.

### qh-ux-11: the Library's "To check" never counts a render whose checks need a look

- Where: desktop (Library)
- What is lost today: four of five subjects carry "1 check needs a look" on their cards, the side list
  reads "To check 0", and each card's next step reads "develop next". The Library routes a picture with
  a Look straight to Develop.
- Evidence: VERIFIED (offscreen, `p2-library-tocheck-0.png`, origin 0,55, 820 x 290) and code: a
  stack's step is `NeedsLook` only when its newest render's status is not Saved
  (`catalog-subjects.rs:1039-1046`); the card's looks come from another source
  (`library-station.rs:1512, 2109-2121`).
- Proposed fix: a stack whose newest saved render has Look rows counts under "To check" and its next
  step reads "check, then develop". No setting.
- Confidence: high on the defect; gain low (the card shows the looks).

### qh-ux-12: light steadiness is measured for every group and reported nowhere

- Where: desktop (in flight, Stack Checks); capture
- What is lost today: a lamp that flickers or sags during a capture (tonight's close-up; two of the
  owner's stacks per another lane) changes a group's shots by several per cent; the gate compensates the
  gains, so the planes pass and nothing is said while the specimen can be shot again.
- Evidence:
  - MEASURED (`p2-member-gains.tsv`, the render's `result.four-shot-groups.json`, member gains against
    member 1): close-up `n11`: 11 of 64 groups over 2 %, largest 10.1 % (plane 26), plane 23 at +9.2 %,
    plane 32 at -7.9 %; the owner's four subjects: 0 to 1 group over 2 % (largest 2.4 %). The same
    render refused plane 7's highlight ratio (+0.34 EV against a 0.25 EV bound;
    `p2-n11-checks-highlight-restore.png`, origin 1335,470, 345 x 190), consistent with light that moved.
  - VERIFIED (code and screenshot): the "Light steady" row is the fixed text "Not measured (four-shot
    gains only)" (`run-record.rs:439-443`), beside a group record that holds those gains.
- Proposed design (no new setting):
  - Stack report: fill "Light steady" from the group record: "Steady: members within 0.7 % (95th
    percentile)" or, marked Look past a validated threshold, "Light moved: 11 of 64 groups had a shot
    2 % or more off, worst 10 % at plane 26". Planes-to-plane drift needs member 1's level on a fixed
    region, which the checker decodes anyway; it joins the row when measured.
  - In flight: the plane list's row gains "light -8 %" in the existing fact slot when a group's member
    gain passes the threshold, and the Checks panel's head gains one "Light" line beside Transfer and
    Checks. A run of such planes offers "Check lamp" (the calibration's lamp check, which exists and is
    off by default) rather than a retake: a retake under the same lamp repeats the fault.
  - Calibration: when the stack's own gains say the light moved, the next pass runs its lamp check
    whatever the option says, and says why.
- Cost: none new at capture (gains are measured); a small table read per render.
- Control: the four owner renders must read Steady; `n11` must read Look.
- Known ground: frontier C5 (lamp check, built, off in calibration); README "Light steady" row.
- Confidence: high that the data exists and is not shown; the threshold needs the owner's stacks.

### qh-ux-13: stale pictures: what a render or an export predates, and how the tool knows

- Where: desktop (Library, Export)
- What is lost today: all of the owner's exports (32 in the catalog copy, 2026-10-22 to 2026-12-07) come
  from renders of 13 different builds, the newest `desktop-6daa4aee588b7990`; fixes installed since
  (per tonight's reviewed findings, the black pits and the zipper among them) are in none of them, and
  nothing says so.
- Evidence: MEASURED (the catalog copy's `photo_exports` joined to `photo_versions` and each source
  render's `build :` line, one line read per log). VERIFIED: every desktop render log names its build
  on line 10 ("build : strehl 0.1.0-alpha.6 (desktop-...)"), and each engine stage names the switch it
  ran under ("STREHL_SITE_LIFT", "STREHL_GROUND_REGION", ...); below their headers, the c19 render of
  the green-gold scarab names five engine switches that the 2026-12-07 butterfly render never names
  (`STREHL_RESTORE_NOISE_GATE`, `STREHL_PIXEL_SHIFT_OFFSETS`, `STREHL_REFERENCE_PREDICT`,
  `STREHL_HIGHLIGHT_PLAN_JOURNAL`, `STREHL_CA_PREVIEW_MEASURE`; the lane's trace switch left out).
- How the tool knows (design): the build carries a small table, generated from the defaults registry
  (`scripts/check-defaults.py`) and the milestone ledger: for each picture-changing default, its switch,
  the date it became default, a predicate on what a render records (four-shot, ground keyed,
  restoration ran, highlight groups present) and one plain line ("pits on the ground stay black").
  A render predates a fix when its log's date is earlier and the predicate holds; an export inherits
  its render's list. No guessing from names alone: a switch absent from a log can mean "did not act".
- What it looks like, in the instrument style:
  - Library card: in the existing state line, a ruled tag "OLDER ENGINE · 3 FIXES" in ink, not a
    colour fill; the subject page lists them under the render with "Render again".
  - Export: one line above the presets, as the checks line is: "Render 1 is from 2026-12-07; since
    then: pits stay black, no zipper on four-shot greens, ... Render again (about 2 min)". The export
    history table marks rows whose render is older than the newest render of that stack, or than a fix
    that applies, with a hollow mark and "older render".
- Cost: one table lookup per render record, computed with the record the Library already builds.
- Risk: a long list on every old picture teaches the owner to ignore it; only fixes that change pixels
  and apply to that picture are listed, newest first, at most three named.
- Confidence: high that the data needed exists; the design is untested.

### qh-ux-14: one line that says the view is not colour managed

- Where: desktop (status bar, Develop, Preferences)
- The fact: today the status bar says "SDR display" (`studio-shell-bars.rs:1264-1269`;
  `p2-status-sdr-display.png`, origin 1320,1028, 360 x 22) on a panel wider than Display P3 with
  Windows colour management off (qh-ux-05, settled by the review).
- What the desktop can read, in the poll it already runs every 750 ms off the paint thread
  (`hdr-display.rs:251-306`): `IDXGIOutput6::GetDesc1` is already called (`hdr-display-windows.rs:64`)
  and carries the output's red, green and blue primaries; `DisplayConfigGetDeviceInfo` with the
  advanced colour info gives the active colour mode (SDR, wide colour, HDR) and whether automatic colour
  management is on.
- The line: the status fact becomes "SDR display · not colour managed" with the warn mark when the
  primaries enclose more than sRGB by a margin (the green primary outside sRGB's triangle is enough) and
  the mode is plain SDR; hover: "Colours here are shown on the panel's own primaries and look stronger
  than in your files. Turn on Automatically manage colour for apps in Windows display settings, turn on
  HDR, or set the monitor to its sRGB mode." The same words once in Develop's Display row. With
  management or HDR on, the fact reads "colour managed" and the mark goes. No setting.
- Cost: one more system call in the existing worker per poll; nothing on the paint path.
- Confidence: high on what can be read (the review read the same structures); the line is a design.

### qh-ux-15: an "export size" zoom stop in Develop

- Where: desktop (Develop)
- The problem (another lane's reviewed finding): below 100 % Develop develops a box mean of the linear
  master, while an export develops at full size and then resizes; the two differ wherever the tone
  curve bends. Changing the view's order would cost every redraw.
- Design: Develop's view gets three stops in a ruled segmented control beside After, Before and Split:
  "Fit · 2546 · 100 %". The middle stop is the long edge of the first ticked preset that resizes, named
  by it on hover ("Web · 2546 px: the file's own pixels"). At that stop the view shows that preset's
  pixels at one file pixel per screen pixel, made by the Export station's existing preview
  (`export-preview.rs`), with qh-ux-10's HDR path. Fit and 100 % keep today's fast paths. With no
  resizing preset ticked, the stop is absent. Keyboard: the existing zoom keys step through the three.
- Cost: one export preview per recipe rest (about 0.3 s measured on the weevil for the Web size), on
  the existing worker; dragging a slider shows the overview as today and the stop refreshes on rest.
- Confidence: medium; the design reuses a measured pipeline; its smoothness must be timed (rule 51).

### qh-ux-16: HDR sharpening strength: convert, do not show two numbers

- The finding (another lane, reviewed): the same Screen preset sharpens an HDR file less than an SDR one
  because the threshold is applied to PQ-coded luminance (`sharpen.rs:1-9, 134`); the reviewed remedy is
  a threshold of 0.009 for HDR presets.
- DERIVED here (slopes of the PQ and sRGB codings with SDR white at 203 cd/m2): the threshold equivalent
  to 0.016 in sRGB coding is 0.0148 at 2 cd/m2, 0.0100 at 10, 0.0069 at 37, 0.0049 at 102 and 0.0038 at
  203. A single HDR constant matches one level only; 0.009 matches about 12 cd/m2, and is still about
  twice the equivalent on the body's mid-tones and lights.
- Design: the preset keeps one number, in the unit the owner tuned (sRGB coding); the HDR path converts
  it per pixel by the slope ratio at that pixel's level (a 1-D table, one multiply). The preset row says
  "same strength on SDR and HDR files". Showing an "effective strength" would ask the owner to do the
  conversion the engine can do exactly. No new setting.
- Control: the export pipeline's flat-region control (rule 9) must stay quiet on HDR at the converted
  threshold; an SDR and an HDR export of one crop must show the same cored edge share.
- Confidence: medium (the slopes are exact; the visual equivalence is untested).

### qh-ux-17: gamut: what Develop and Export should say

- The facts: the knee brought 19.4 % of the butterfly's samples into sRGB (13.2 % on the green-gold
  scarab, 13.0 % on the close-up, seen in the Checks); the HDR rendition keeps more of that colour than
  the SDR one (another lane); the view is sRGB and, on this PC, unmanaged.
- Design:
  - Develop: the Clipping control gains a second mark, "Gamut": samples the knee moved by more than a
    visible amount, ruled in a fine hatch (no fill), drawn from the knee's own per-pixel distance on the
    same task as the clip mask. The Display row's fact reads "13 % of samples compressed into sRGB here".
  - Export: each preset row gains its colour fact in the existing summary line: "sRGB: 13 % compressed
    into sRGB" or "Rec.2020: keeps them; this display cannot show them". The "Colour outside sRGB" check
    stays a fact.
  - Nothing is offered that the display cannot show; with qh-ux-14's line the owner knows why.
- Cost: one more comparison in the clip task.
- Confidence: medium (design on measured facts).

### qh-ux-18: a long survey outlives the calibration's fixed wait

- Where: desktop (Capture, calibration)
- The finding (rig lane, reviewed): at the close-up the pass failed with "The survey did not finish in
  time"; the host's survey was 300 frames and 13.6 minutes.
- Evidence: VERIFIED (code). The capture deadline is `SURVEY_TIMEOUT` (360 s, sized in its comment for
  "25 single RAWs") plus the light's warm-up, doubled for a two-shutter survey
  (`capture-tools.rs:391-395`, `capture-workspace.rs:1055-1059, 1409-1415`): about 12 minutes whatever
  the survey's size. The running pass shows "Survey: 62 single RAWs, then read on this PC" with no
  count or time left (fixture `plan+calibrating`, `p2-calibrating-survey-line.png`, origin 0,120 of the
  card crop, 345 x 80).
- Design: the wait follows the host, not a clock. The pass gives up only when no frame has arrived for
  the larger of 60 s and five median frame intervals, or when the host reports a failure. The line
  reads "Survey: 142 of 300 RAWs · about 7 min left · read on this PC as they arrive", the time from the
  frames so far. Before the pass starts, a survey priced over 5 minutes says so beside Calibrate ("a
  deep subject at this magnification: about 14 min"). No setting.
- Confidence: high on the cause (fixed deadline against a variable survey); the design is untested.

### 9.3 Also found

- The green-gold scarab's c19 render restores from a stored cutoff of another subject at another focus
  (the harlequin, focus 16120 against this stack's 23023), because its own fits sat at the fit's 0.900
  limit in all three colours (`render.log` lines 6004-6008); the row says "could not measure its own"
  but not why, and a fit from another magnification may not hold (`p2-ggs-restoration-stored.png`,
  origin 1340,445, 340 x 90). For qh-compute; guidance: the row should say "own fits reached the limit".
- The close-up's restoration is marked Fine on 9 of 75 tiles measured (66 near clipping): a fit from
  nine tiles is shown as a clean pass.

### 9.4 Negatives of pass 2

- Develop at 100 % is the engine's photograph: MEASURED above, on a real master.
- The Export station names the Looks before export ("Render 1 ...: 1 of 6 checks needs a look (optical
  restoration)", seen on `ggs`).
- The Stack station opens on Checks with the verdict numeral.

### 9.5 Not reached in pass 2

- The owner's develop looks were applied only in part: the "GlitterWeevil" preset's adjustments were
  set headless for one measurement (qh-ux-09); its adaptive look, and the "Giga" preset, were not
  (the interface's adaptive operation measures a look rather than taking stored parameters). The
  screenshots are at the default recipe.
- A live render (the notice path), the phone page in a browser, smoothness timings.
