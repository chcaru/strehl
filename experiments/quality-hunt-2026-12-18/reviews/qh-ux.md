# Review of qh-ux (quality hunt, 2026-12-18)

Independent review of `experiments/quality-hunt-2026-12-18/qh-ux.md` at a5095f595. Branch
`impl/qh-review-ux`. The lane's files are not edited. Evidence is under `reviews/qh-ux/`.

## What was run, and on what

- Build: the c19 package, `C:\strehl-scratch\impl\integration\c19\package\Strehl.exe` and
  `strehl-cli.exe` (`desktop-ba170de2daa14c26`), run in place.
- Desktops: two headless instances and four offscreen screenshots, every one through
  `scripts/strehl-control.py` with a scratch `LOCALAPPDATA` (`C:\strehl-scratch\impl\qh-review-ux\local`),
  every `STREHL_*` stripped, a scratch `--capture-settings` pointing at `127.0.0.1:59931` (nothing
  listens there) with a dummy key, and a one-run scratch catalog (`fixture.py`, `ctl.py`). The two
  saved renders were copied into scratch first (photograph, log, edits, evidence; no master, no RAW).
  No instance reached a camera host, a receiver or the owner's settings. The headless instances were
  shut down through the helper and their processes were seen to exit.
- The owner's catalog was read only as a scratch copy of `projects.json`. No other file under
  `%LOCALAPPDATA%\strehl` and nothing under `%LOCALAPPDATA%\StrehlCaptureReceiver` was opened.
- `strehl-cli subject --json` on 8 of the owner's captures in `D:\StrehlCaptures` (read only; stdout
  only; cache, warp map and `LOCALAPPDATA` in scratch): about 260 readings, 1 to 3 s each.
- One web page read: Microsoft Learn, "Use DirectX with Advanced Color on high/standard dynamic range
  displays" (no detail of the owner or the project sent).
- Display state read through `QueryDisplayConfig` and `DisplayConfigGetDeviceInfo` (GET types only),
  `GetDpiForMonitor`, the registry's per-user profile association, and the monitor's ICC file.
  No display setting was changed.
- No render was started and the GPU lock was not taken (screenshots only; 14 GB of the card was free).

## Verdicts

| Entry | Verdict | Gain for this owner | Confidence |
| --- | --- | --- | --- |
| qh-ux-01 verdict never reaches the owner | lowered | low to medium | high on the mechanism, low on frequency |
| qh-ux-02 subject past an end | lowered (gap confirmed, measure replaced, frequency refuted) | low | medium on the corrected measure |
| qh-ux-03 pre-flight checks readiness | lowered (its headline example is not a loss) | low; tidiness | high on the code |
| qh-ux-04 phone page says less | confirmed (code), not exercised | low; tidiness | high on the code |
| qh-ux-05 wide-gamut monitor | confirmed and settled further | high, every colour decision | high that the views disagree |
| qh-ux-06 clip view and histogram | confirmed (code), not shown | low until shown | medium on the mechanism |
| qh-ux-07 Stack "100 %" | confirmed (code); no effect here | none today | high |

### qh-ux-01: the fresh stack's checks: lowered

Lane: the render-done path says "Stacked X" and opens Develop whatever the checks say; the Stack mark
reads Fine; "Stack it, then show the checks" is not kept; `Need::Checking` is dead; Glance says
"Nothing needs you"; 6 of 8 owner renders carry a Look.

Reviewer's evidence:

- VERIFIED (code, re-read). `studio-shell.rs:516-526` pushes `Severity::Done` "Stacked {name}" with
  `OpenStation(Develop)` on any completion. `studio-shell-bars.rs:1016-1029` gives the Stack station
  `Mark::Fine` whenever the render completed. `capture_finished` (`app-station-capture.rs:266-336`)
  imports the capture and starts the render; it never routes to the Stack station, so the switch's
  words "Stack it, then show the checks" (`capture-flight.rs:2388`) are not kept. Glance after a
  capture reads the host's "Finished: N planes, M RAWs." (`capture-glance.rs:56-59`); it has no stack
  row.
- VERIFIED (offscreen, c19, scratch copy of the owner's render `strehl-1795715293316-42828-0`). The
  top bar shows a green Stack mark while the same render has 2 Looks
  (`reviews/qh-ux/r01-topbar-stack-mark-green.png`, Export screenshot, origin 460,0, 600 x 44).
- The path that does show them exists and the lane did not name it:
  - The Stack station opens on its Checks tab by default (`app-station-stack.rs:109`), with a tab
    badge and a large amber numeral: "2 of 6 checks need a look"
    (`r01-stack-checks-verdict.png`, origin 1095,95, 345 x 360).
  - The Export station shows the tally before any file leaves, with "Show the checks"
    (`export-station.rs:583-607`; `r01-export-checks-line.png`, origin 1095,85, 345 x 70: "Render 1
    of stack-1795713444768-14989: 2 of 6 checks need a look (alignment, optical restoration)").
  - The finished capture's own panel already carries one check: "Highlight groups: ..." in the warn
    colour when the stack did not use them all (`capture-station.rs:1480-1488`,
    `app-station-capture.rs:98-103`, `capture-flight.rs:2372-2382`).
  So the checks are one click away (Stack) and are put in front of the owner before export. What is
  true is narrower: nothing pushes them while the specimen is still on the stage, and the two pushed
  signals (green Stack mark, "Stacked X" opening Develop) actively read "fine".
- `Need::Checking` is one variant of an unused `Need` enum that also holds `Stacking` and
  `Developing` (`studio-route.rs:64-75`, Library views never built). It is not a dropped promise of
  its own; it should not be cited as evidence.
- Frequency, re-measured. The lane's 6 of 8 counts renders from builds whose causes have since been
  fixed or changed: restoration `off` on 5 to 11-plane test stacks ("a depth map needs at least 7"),
  `off` because colour carry was off, `stored` three times; highlight groups refused by the exposure
  ratio before the ladder rebuild. Replayed under c19 (headless, `diagnostics.checks`):
  `strehl-1795715293316` (2026-11-26) gives 2 Looks, alignment 6.5 px and the stored restoration,
  and no highlight row at all (the lane counted it as "unused highlight groups"); the newest owner
  render, `strehl-1796662060204` (2026-12-07), gives 0 Looks (`r01-checks-replayed-1.tsv`, `-2.tsv`).
  The 2026-12-06 render's log reads the same as 12-07 (restoration measured, highlights 99 of 99).
  DERIVED: on the owner's two newest renders today's build marks nothing; the share of Looks for a
  capture taken today is not known and is probably well under the lane's 6 of 8.

Corrected gain: low to medium. A Look that matters (stand-in restoration, refused frames, one-shot
planes, highlight groups unused) can still be missed while a re-shoot is cheap, but it is shown on the
default tab of the next station and again before export.

Corrected proposed change (the smallest that keeps the promise):

1. On completion, compute the record once (`RunRecord::of`, as the Library does). With any Look or
   Failed row: `Severity::Warning` "Stacked {name}: N of M checks need a look ({titles})" whose action
   opens the Stack station (its Checks tab is the default). With none: today's Done notice, unchanged.
2. `station_mark`: Stack shows Look, not Fine, when the completed render has a Look.
3. The finished capture's panel: widen the existing "Highlight groups" line to the same one-line
   tally, in the slot it already has.

What it must not do: no modal, no sound, no new setting, no notice for Fine or Fact rows (no nagging
on a clean stack), no delay of "Power the rig down" (the camera-never-left-on rule) and no retake
action once the host has let the run go. Cost: one record per completed render, off the paint path
(rule 51 is not touched). Drop the lane's "Retake planes A to B" from this item; it needs a host
continuation that does not exist.

### qh-ux-02: subject past an end: lowered

Lane: no ends check is shown; the engine's `reaches_*` over-calls; its end ratio (subject tiles in
focus at the end sample over the peak, 13 samples) read 0.14 to 0.88 on 5 of 19 runs; proposed
threshold 0.10.

Reviewer's evidence:

- VERIFIED (code): the gap is real. "Range covers the subject" has no mark (`run-record.rs:416-433`)
  and nothing in the desktop reads `reaches_run_*`.
- The plan-time half is stronger than the lane says. The calibration's sweep grows its window until the
  subject's ends are found, the in-focus line warns "the marks leave part of it out" with Use, and
  "Still in focus at the survey's last frame ... the subject may go on" with "Search further"
  (`capture-plan.rs:2422-2531`). The owner's wish "find the subject's ends" is met before the shot;
  an after-capture check is a backstop.
- The 5 runs the lane flagged are not the owner's pictures. MEASURED (manifests and the catalog copy,
  `who.py`): all 5 sit at the close-up end of the lens (focus 56870 to 62895; the owner's ordinary
  stacks run from 15718 to 33262): the glitter-weevil close-tile test of 2026-11-23 (153 planes), a
  24-plane stopped run of the same afternoon, two rig-session runs of 2026-11-28 and 11-29, and a rig
  test of 2026-12-09. The other 4 are not in the owner's catalog. Of the 8 catalog stacks at ordinary
  magnification, none is cut by either measure below. The lane also calls
  `stack-1796648455445-2293` the scarab; the catalog files it under "butterfly".
- The measure was attacked with simulated cuts (`endcut.py`, `endcut2.py`, `confusion.py`;
  `r02-endcut-ratio-13.tsv`, `r02-endcut-dense.tsv`, `r02-scores.txt`). For each of 8 owner stacks
  (butterfly, green-gold scarab x2, harlequin, lycorma, glitter weevil, dragonfly, green scarab), the
  run read as if it had ended (or begun) 2 to 40 planes early, 112 cut readings. Truth: the full run
  read every second plane; a cut loses the subject tiles whose sharpest plane lies past it. "Real
  loss": over 0.5 % of subject tiles sharpest more than 3 planes past the cut (36 cuts). "No loss":
  no tile sharpest past the cut (53 cuts).

| Measure | Threshold | Real losses caught | False alarms |
| --- | --- | --- | --- |
| Lane's end ratio, 13 spread samples | 0.10 | 25 of 36 | 2 of 53 |
| Lane's end ratio, 13 spread samples | 0.05 | 29 of 36 | 3 of 53 |
| Share of subject tiles sharpest AT the end plane, end planes read densely | 0.005 | 32 of 36 | 0 of 53 |
| Same | 0.01 | 28 of 36 | 0 of 53 |

  - False alarm of the lane's ratio: green-gold scarab (`stack-1795300522964-6430`) cut at plane 181
    reads 0.64 with nothing lost: its most tile-rich layer is also its last, still sharp at the cut.
    A ratio of tiles in focus cannot tell "dense layer at the end" from "goes on".
  - Misses: the green scarab (`stack-1796268703331-23913`) loses 1.6 to 3.5 % of its subject tiles at
    far cuts 171 to 161 while the ratio reads 0.05 to 0.065; its tails are long and sparse. The
    share-at-the-end measure reads 0.014 to 0.019 there and catches them.
  - The remaining misses of the share measure at 0.005 are losses of 0.5 to 0.9 % on sparse near ends.
  - Full runs (no truth exists past a run's own end): 12 of 16 ends read 0.0000; the green scarab's
    far end reads 0.0054 and its near end 0.0030. At 0.005 the far end would be flagged; whether
    something there (a leg, the pedestal) runs on is not known.
- Direction it can be fooled, beyond the lane's: the truth and both measures use the same 64 px tile
  detector and the same subject mask, so a thin structure (an antenna, a seta) that never makes a
  tile sharp is invisible to all three; these controls cannot show misses of that kind. Cuts are
  subsets of real runs, not real truncated captures.

Corrected measure and threshold: the share of subject tiles whose sharpest plane is the end plane,
with the planes near that end read densely. The render's depth map (`result.partial.depth.tif`, focus
index per cell, written by default) gives exactly this after a render, at no cost. In flight, the
first planes arrive consecutively, so the near end could be judged after about 10 planes (ARGUED; the
checker's per-plane maps were not read). A threshold of
0.5 to 1 % of subject tiles had no false alarm on 53 no-loss cuts; DERIVED on 8 runs only.

Corrected gain: low. The calibration already finds the ends; no ordinary owner stack in the corpus
was cut. The check guards a hand-narrowed range or a calibration that was skipped.

Corrected proposed change: (a) the higher-value half is before the shot: the in-focus line's Warn
("the marks leave part of it out", "the subject may go on") should reach the pre-flight strip (see
qh-ux-03); (b) after the render, a "Range covers the subject" mark Look when over 0.5 % of subject
tiles in the depth map are sharpest at an end plane, with the words "N % of the subject is sharpest at
the last plane: it may go on past End". (c) The in-flight near-end reading only after the
depth-map version has run on real stacks. No setting.

### qh-ux-03: pre-flight checks readiness, not quality: lowered

- VERIFIED (code, `capture-preflight.rs:300-340, 405-475`): chips come only from blockers; Step's are
  unapplied edits and a pending move.
- VERIFIED (offscreen, fixture `plan+calibrated`): all chips green and "Ready" beside the amber review
  card line "Step: the plan holds 7, the calibration gives 6" (`r03-strip-ready.png`, origin 0,44,
  1090 x 34; `r03-review-card-and-step-table.png`, origin 1100,405, 340 x 600).
- But the same screenshot shows the step table: steps 5 to 9 plain, only 10 and 16 amber, and the
  line "Steps up to 9 keep the detail (width / 5)". By the tool's own rule step 7 against 6 costs no
  detail. The lane's headline example is a plan difference, not a quality loss. A step of 10 or more
  is coloured amber in the table, where the step is chosen.

Corrected gain: low; for this owner mostly tidiness (calibration then Accept all fills the plan).
The one quality-bearing part is the in-focus line's Warn (marks leave part of the subject out), which
should feed the Bounds chip as a non-blocking Look. Do not light a chip for differences the tool itself
calls harmless (the review card's step line under width / 5): a chip that is often amber teaches the
owner to ignore it.

### qh-ux-04: the phone page says less than the host knows: confirmed (code), low gain

- VERIFIED (code): `crates/strehl-capture/web/app.js` reads no exposure problem, shows a cap release
  as "{name} released" (`holdWord`, line 96), shows `retakes.off` only (line 100); the step field takes
  any value from 1 (`index.html:23`). Not exercised against the demo host.
- Bearing on quality: indirect. Every item is a monitoring line; the desktop shows each of them. How
  often the owner watches from the phone is not known. Tidiness unless the owner says the phone is
  where he watches long captures. Proposed change as the lane's; it is page weight only.

### qh-ux-05: a wide-gamut monitor the desktop does not know about: confirmed, settled further

Settled now (MEASURED, read only, `display.py`, `r05-display-state.txt`):

- One active display: Dell AW3423DW (QD-OLED), 3440 x 1440 at 175 Hz, effective 96 dpi.
- `DISPLAYCONFIG_GET_ADVANCED_COLOR_INFO_2`: advanced colour supported, not active; HDR supported,
  user-enabled 0; wide colour (automatic colour management) supported, user-enabled 0; 8 bits per
  channel, RGB; `activeColorMode` SDR. The lane's conflicting `HDREnabled` store entries are resolved:
  HDR is off and automatic colour management is off.
- The per-user profile for this display is `AW3423DW.icm` (Dell's), and it describes a native wide
  gamut: colourants (D50-adapted) R 0.692,0.304, G 0.261,0.699, B 0.149,0.065 (`r05-monitor-profile.txt`),
  in line with the lane's EDID reading.

The desktop's output (VERIFIED, code): on Windows it asks for an `Rgba16Float` swapchain on DX12
(`hdr-display.rs:145-172`, `extended_linear_surface`; `third-party/egui-wgpu/src/lib.rs:246-262`).
wgpu-hal 27 makes no `SetColorSpace1` call, so DXGI reads the buffer as its default for FP16, scRGB
(linear, BT.709 primaries). The photograph is drawn sRGB-coded in SDR. No ICC profile is read.

What the panel shows, from Microsoft's documentation (read in this review; the panel itself was not
measured). The page states that an FP16 swapchain is treated as scRGB by default; that with Advanced
Color off the OS "supported only 8-bit integer with implicit sRGB and no system color management";
that an FP16 scRGB swapchain on such a display has everything outside [0, 1] clipped; and that with HDR
or automatic colour management on, DWM converts each app to its scRGB composition space and the display
kernel converts that to the display's colour space, so that colours "appear accurately ... on every
supported display". Automatic colour management on an SDR display needs a provisioned profile; Windows
reports it as supported for this display (`wideColorSupported` 1).

| Windows state | What happens to the desktop's SDR pixels |
| --- | --- |
| HDR on | DWM converts scRGB to the HDR signal: sRGB colours shown as sRGB |
| HDR off, automatic colour management on | DWM maps scRGB (and any sRGB app) into the panel's gamut: correct |
| HDR off, colour management off (today) | sRGB-coded values go to the panel unmanaged: native primaries |

So today Strehl's Develop and any application that colour-manages through the display profile
(Chromium browsers, Photoshop and the like) must disagree on this PC. Which one is right depends only
on the monitor's own mode: in a native mode Strehl is oversaturated; in an sRGB-clamped mode the
colour-managed applications are undersaturated, because the profile describes the native gamut.
DERIVED size if the panel is in a native mode (`gamut.py`, `r05-unmanaged-shift-de00.tsv`, EDID
primaries, sRGB tone curve assumed): CIEDE2000 7.2 for pure sRGB green, 5.4 for red, 6.4 for a scarab
green (40,150,70), 4.5 for gold (190,150,60), 3.4 for a muted green, 0 for neutrals. These are well
over a visible difference.

Unknown: the monitor's on-screen preset and colour space setting; the panel's real tone curve.
One-minute check for the owner (no tool, nothing changed by an agent): open the monitor's menu and read
the preset mode and colour space; or open one exported sRGB JPEG of a green subject in Strehl's Export
preview and in Edge side by side. If Strehl's green is visibly stronger, every colour decision so far
was made on oversaturated colour.

Corrected proposed change: first an owner decision, not code: turn on "Automatically manage colour
for apps" for this display (or an sRGB preset on the monitor). Because the desktop already presents
FP16 scRGB, that alone makes its view correct, with no change to Strehl. Then the desktop line the lane
proposes, read where the desktop already polls DXGI off the paint thread every 750 ms
(`hdr-display.rs:251-306`): add `activeColorMode` from `DisplayConfigGetDeviceInfo` and the output's
primaries from `GetDesc1`; when the panel is wider than sRGB and the mode is SDR, one line in
Preferences and Develop's display row. No setting. Cost: one more call in the existing worker.

Gain: every colour judgement. Confidence: high that the two views disagree today; medium that Strehl
is the one that is off (depends on the monitor's preset, unread).

### qh-ux-06: clip view and histogram: confirmed (code), not shown

VERIFIED by reading: the clip mask is a 1024 px SDR development, white at 254 or more in any channel,
blue at 1 or less in all three, nearest (`edit-workspace.rs:1294-1327`); the histogram is a 256 px
development (`edit-workspace.rs:874-881`). A downsampled development averages a native-scale glint
below 254, so the white mark under-reports small clipped highlights; the keyed ground is blue by
design. ARGUED: not shown on a picture (no master was opened; a render was not allowed). Quality
bearing only once shown. The fix the lane proposes (leave the keyed ground out of the shadow mark,
build the mask from the view's tiles) must keep the mask off the paint path: it is computed on a task
today and should stay so (rule 51). Confidence medium on the mechanism, low on the loss.

### qh-ux-07: Stack station "100 %": confirmed, no effect here

VERIFIED (code, `app-station-stack.rs:386-407` against `app-station-develop.rs:86-90`) and MEASURED
(`GetDpiForMonitor`: 96 dpi, scale 1.0). Tidiness for this owner. The one-line fix stands.

## What the lane missed

1. The checks' existing paths (qh-ux-01): the Stack station's default Checks tab with its badge, the
   Export station's checks line, and the finished capture's highlight line. The fix is to the push
   signals, not a missing display.
2. The one ends fact the desktop has is empty on reopened renders. On both renders replayed under c19,
   "Range covers the subject" reads "No recorded detail to place" while the depth rail beside it
   draws detail for every plane (`r01-range-row-empty.png`, origin 1095,655, 345 x 40, and the full
   screenshot's rail). OBSERVED twice; the cause (the row reads `rail.share`, fed by live diagnostic
   packets) is UNVERIFIED and a live render was not checked.
3. The engine already knows how much colour the sRGB view throws away: the 2026-12-07 butterfly
   reports "19.41 % of samples brought into sRGB by the knee" as a fact row. On a panel wider than
   P3, a colour-managed wide view could show those colours; today the owner sees the knee's sRGB
   output, on unmanaged primaries. This joins qh-ux-05 to the export choice (Print in Display P3, HDR
   AVIF): the owner cannot judge either on this desktop. For qh-export.
4. The restoration's census on the two newest renders reads 147 and 137 of 200 candidate tiles "near
   clipping"; the cutoff was fitted on 53 and 63 tiles. Shown in the fact text, never marked. Whether
   that weakens the fit is for qh-compute or qh-raw; it is a computed, quality-bearing fact the
   desktop does not draw attention to.
5. The review card's step line is amber for a step the tool's own table calls safe (qh-ux-03): the
   card's tone should follow the width / 5 rule, or it will train the owner to accept all by habit.

Looked at and found clean: the plan view's exposure advice gives its gain in numbers ("+5.1 dB SNR,
+0.5 s a plane") with Apply; the proof plane and stillness lines state their limits.

## Not checked

- No live render, so the "Stacked X" notice was read in code, not seen; the live render's "Range
  covers the subject" row was not seen.
- Develop and the clip view on a real master (qh-ux-06); the phone page in a browser (qh-ux-04); the
  monitor's on-screen preset (qh-ux-05).
- Real truncated captures and thin structures for qh-ux-02 (simulated cuts only, 8 runs).
- Smoothness of any proposed change.

## Files

`reviews/qh-ux/`: `r01-*` (crops of c19 offscreen screenshots, no resampling, origins above; the
replayed checks), `r02-*` (cut readings and scores; the dense table's per-plane window is 9 spread
planes plus the 10 nearest the cut; the script's `peak_within2` column read 0 everywhere from a
float-matching fault and was dropped from the table; no score uses it), `r03-*` (crops of fixture `plan+calibrated`), `r05-*` (display
state, monitor profile, colour shifts), and the scripts that made them.
