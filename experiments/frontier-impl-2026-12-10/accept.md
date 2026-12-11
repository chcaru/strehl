# Lane accept: the integration branch against the build the owner runs

Brief: the root's message of 2026-12-11 (part A untimed; part B timed, when the root says the machine is quiet).
"After" is `impl/accept` at **71a2ada52** (= `impl/integration`'s candidate head). "Before" is `impl/accept-base`
at **main fa2262834** (main has had only documents since the installed build). Scripts are in `accept/` beside
this file. Scratch: `C:\strehl-scratch\impl\accept\`.

## Part A (untimed)

### 1. Builds

The route of `scripts/rebuild-desktop.ps1` (release, `-p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui`,
`RUSTFLAGS` empty, NASM from `%LOCALAPPDATA%\bin\NASM`), `--locked`, `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`,
toolchain 1.98.0, each tree's own `target/` (`accept/build.sh`). Copied to `C:\strehl-scratch\impl\accept\bin\`.
MEASURED:

| Tree | Exit | "Compiling strehl-cli / strehl-ui" seen | `strehl --version` | sha256 `strehl.exe` / `strehl-ui.exe` |
| --- | --- | --- | --- | --- |
| before (fa2262834) | 0 (12 min 02 s) | yes, both | `0.1.0-alpha.6 (fa2262834756)` | `0b76cd28...` / `02cec071...` |
| after (71a2ada52) | 0 (13 min 27 s) | yes, both | `0.1.0-alpha.6 (71a2ada529cd)` | `b4cfa186...` / `18a64f9d...` |

Also built for the desktop exercise, after tree: `cargo build --locked --release -p strehl-capture --bin
strehl-capture-headless`, exit 0, 57 crates compiled.

The build stamp is "development" in both (no `desktop-source.json` in a worktree, so no `STREHL_BUILD_ID`); the
TIFF `Software` tag carries the commit, which is why file hashes of the photograph differ even where pixels do not
(rule 50). Pixels are compared decoded.

### 2. Default pixels

**Method.** `accept/render.py` runs `strehl stack <capture> --merge pyramid --srgb --out result.tiff
--linear-master master.tiff` with the environment the desktop gives a render at `RenderSettings::default()`
(`strehl-ui/src/jobs.rs` `render_command` and `configure_render_environment`, unchanged between the two commits:
`git diff fa2262834 71a2ada52 -- crates/strehl-ui/src/jobs.rs` is empty): every inherited `STREHL_*`/`RAYON_*`
removed, then `STREHL_UI_PROGRESS=1`, `STREHL_GPU_FOLD=auto` (CPU fold: `off`), `STREHL_TEMPORAL_ENERGY=off`,
`STREHL_TIFF_COMPRESS=deflate`, `STREHL_DEPTH_MAP=on`, `STREHL_HIGHLIGHT_REPORT=<out>/highlight-report.jsonl`,
`STREHL_ALIGN_TILES=infocus`, `STREHL_HIGHLIGHT_SHIFT=fallback`, `STREHL_TONE_GROUND=key`,
`STREHL_GROUND_REGION=robust`, and for four-shot captures `STREHL_PIXEL_SHIFT=remosaic`,
`STREHL_PIXEL_SHIFT_ASSEMBLY=refused`, `STREHL_RESTORE_GLINTS=carry`. (Integration's `render.py` omitted
`STREHL_TIFF_COMPRESS` and `STREHL_GROUND_REGION`; the desktop sets both.) Every new switch of the round is
therefore at its default. Worker count: the engine's default (all 32 logical processors; `RAYON_NUM_THREADS` unset,
as the desktop leaves it). Alignment isolation: a fresh `STREHL_CACHE_DIR` per arm, where `stack` solves and keeps
its warp map; `STREHL_WARPMAP` was not usable for this because it must name an existing map (`merge_cmd.rs`
`WARPMAP_ENV`: "nothing is written anywhere", the map is loaded or the run refuses), so each arm solved its own map
in its own cache, deleted after the arm. The capture folder's listing (names, sizes, mtimes) was compared before
and after every render. GPU lock through the queue for every arm, CPU arms included.

`accept/compare.py` decodes both TIFFs (`tifffile` 2026.5.2 with `imagecodecs`, numpy 2.4.4) and reports: master
pixels equal or not; the photograph's changed pixels; and whether each changed pixel is one D1 can change. D1's
only arithmetic change (the only change to the develop code in the merge range: `git log fa2262834..71a2ada52 --
crates/strehl-cli/src/image_out.rs crates/strehl-edit/src` is the D1 commit and its test harness) replaces the
tone gain's norm `luma709(v)` by `max(luma709(v), 0.0722 * max channel)`, and the gamut map's grey target the same
way only when a channel is negative. For a colour without a negative channel the two are equal bit for bit (d1's
grid test). So a pixel D1 can change has a negative channel in the master **and** `luma709 < 0.0722 * max
channel` ("D1-eligible"); any changed pixel outside that set fails the gate. The changed pixels are then split
into the two kinds D1 makes: a **hole** (luminance <= 0: the old norm gave no light, the pixel was black) and a
**floor** pixel (luminance positive but under blue's weight times the largest channel: the norm rises, so the
gain falls a little). `accept/logdiff.py` lists the log lines only one build writes (digits and paths masked).

**Stacks.**

- (a) the kept product stack `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919` (52 four-shot planes,
  highlight groups);
- (b) typical: the butterfly `D:\StrehlCaptures\stack-1796648455445-2293` (2026-12-07, f/8, 99 four-shot planes, 1 s
  base with 1/10 s and 1/100 s highlight tiers on odd planes; the audit of 2026-12-08's first product stack; a
  normal recent capture of the owner's: every recent library stack has highlight groups);
- (c) heavy everywhere: the green scarab `D:\StrehlCaptures\stack-1796268703331-23913` (2026-12-02, 182 four-shot
  planes, 91 highlight groups, a glossy metallic subject: the glint layer's own test subject (night-2026-12-07
  glints.md), the most clipped picture in d1's census (10,255 holes by its definition). It reaches the highlight
  fusion, the glint layer and D1 harder than any other stack in the library, at the largest plane count. (It turned out to have no refused
  group: see below.)

**Results.** MEASURED; every render exit 0; every capture folder's listing unchanged.

| Stack, fold | Master (decoded; SHA-256 both builds) | Photograph pixels changed (of 60,217,344) | Outside D1-eligible / without a negative channel | Holes: luminance <= 0, black before, black after | Floor pixels: count, largest / median change (codes of 65,535), darker | `*.four-shot-groups.json` |
| --- | --- | --- | --- | --- | --- | --- |
| (a) product, GPU | equal, `8a3fde3a...` | 1,096 | 0 / 0 | 921, 921, 0 | 175 (sizes not split on this stack) | 134,152 B |
| (a) product, CPU | equal, `8a3fde3a...` | 1,096 | 0 / 0 | 921, 921, 0 | 175 | 134,152 B |
| (b) butterfly, GPU | equal, `3b5c42fe...` | 5,704 | 0 / 0 | 2,085, 2,085, 0 (median change 63,863) | 3,619, 21 / 8, 3,460 darker | 264,263 B |
| (b) butterfly, CPU | equal, `3b5c42fe...` | 5,704 | 0 / 0 | 2,085, 2,085, 0 | 3,619, 21 / 8, 3,460 darker | 264,263 B |
| (c) scarab, GPU | equal, `7b7dcaf4...` | 67,128 | 0 / 0 | 67,128, 67,128, 0 (median 1,266, p99 51,968) | 0 | 482,135 B |
| (c) scarab, CPU | equal, `7b7dcaf4...` | 67,128 | 0 / 0 | 67,128, 67,128, 0 | 0 | 482,135 B |

The product stack's numbers equal integration round 2's (1,096 changed, 921 black before, none after), which used a
different render environment (no `TIFF_COMPRESS`, no `GROUND_REGION`); its master hash is the same `8a3fde3a...`.
Full comparisons: `accept/results/*.json`; master and photograph SHA-256 of every arm: `accept/results/sha256.txt`.

What the three stacks exercised (from the after logs): (a) 52 groups, 22 refused and rebuilt from measured
positions, highlight groups on 52 of 52 planes; (b) 99 groups, 35 refused and rebuilt, highlight tiers; (c) 182
groups, **none refused** (so the rebuild is exercised by (a) and (b), not (c)), highlight companions on 182 of 182
planes (80 with a demoted highlight member), the glint layer over 16.2 % of the picture (76,972 core samples,
2,141,278 carried around the development), 67,128 D1 holes.

GPU fold against CPU fold within each build: masters equal and photographs byte-identical on every stack (both
builds), as `auto` promises; `evidence.strehl` and `live.strehl` differ between folds in both builds alike
(they record the fold), equal between builds on the same fold.

`highlight-report.jsonl` differs between builds on every arm only in two timing fields (`seconds`,
`seconds_load_shift_bright_ratio_sites_gather`); every other field of every line is equal (field-level comparison
of all lines). `result.depth.tif` and `result.depth.json` are byte-identical.

**Verdict: PASS on all three stacks, both folds.** The masters are pixel-identical (and byte-identical: the master
carries no build stamp). Every changed pixel of the photograph is D1-eligible; no pixel without a negative channel
changed. The holes are all filled (black before, none black after). The floor pixels are a second, smaller effect of
the same D1 arithmetic that the brief's one-line description does not name: see "For the root" below.

### 3. What a default run now writes or does that it did not

From the output folders' listings, the log comparison and the child's I/O counters (`psutil` `io_counters`, last
reading before exit), MEASURED on the arms above:

- **A new file beside the output: `<out stem>.four-shot-groups.json`** (P4 step 1, p4a/p4b, record version 2),
  for every four-shot render: 134,152 B (52 groups), 264,263 B (99), 482,135 B (182), about 2.6 KB a group. No
  other new file; no file is gone (output folders compared by name).
  In a **desktop** render the output is `result.partial.tiff` (renamed to `result.tiff` afterwards), so the file is
  `result.partial.four-shot-groups.json` and keeps that name: see the desktop section for what that breaks.
- **New log lines:** `four-shot groups : ...` (one for the render, one for the lateral-colour preview pass), `four-shot
  record: <path>`, `gpu memory : ... free ... the fold needs about ... MB` (GPU fold only, X1's room check, two per
  render), and `STREHL_UI_PROGRESS event=heartbeat cpu_s=...` (X1: a thread wakes every 10 s and prints when the
  process used at least 1 s of CPU since: 6 to 9 lines on a GPU render, 14 to 27 on a CPU render). No log line of "before" is missing in "after" apart from
  the build line.
- **New work, not files:** a heartbeat thread (10 s period); the GPU room check loads `nvml.dll` and asks the card's
  free memory before each fold (`strehl-gpu/src/room.rs`); the four-shot record reads the capture's journal events
  for each member's capture time (`write_records(&opts.dir, ...)`). The I/O counters show no measurable extra read
  (bytes read, before -> after; the run-to-run spread on the same build is of the same size): product GPU 24,051 ->
  24,053 MB, CPU 38,748 -> 38,943 MB; butterfly GPU 65,551 -> 65,358 MB, CPU 111,970 -> 112,642 MB; scarab GPU
  59,823 -> 59,866 MB, CPU 98,737 -> 98,743 MB. (Last reading before the process exits; indicative, not a
  file-level trace.)
- **The progress-silence rule (X1).** The desktop now calls a running render "Stalled" after 60 s without a
  `STREHL_UI_PROGRESS` line. The largest silence in any default render here (stamped as each line arrived,
  `render.py`): before 12.0 to 13.8 s, after 5.1 to 10.0 s (the heartbeat fills the quiet phases). No false
  stall on these stacks. Its margin on slower hardware or bigger stacks is not measured.
- Capture side, by design of C6 and not a render: the receiver now writes `receiver.stored-sizes.json` beside its
  `receiver.json` (on the owner's install `%LOCALAPPDATA%\StrehlCaptureReceiver\`) after each RAW, and the host
  sends two new headers with each RAW. Not exercised here (the demo host saves no RAW to a PC).

### 4. The desktop (after build)

Driven only through `scripts/strehl-control.py` (`accept/ctl.py` wraps it; `accept/shots.py` takes the offscreen
screenshots under the GPU lock; `accept/desk_stack.py` runs a stack, an edit and an export under the GPU lock).
Instances were my own, headless, from the after build; the owner's `Strehl` window was not touched. Every Capture
instance had `--capture-settings C:\strehl-scratch\impl\accept\desk\settings\capture.json`. Screenshots are in
`C:\strehl-scratch\impl\accept\shots\` (not committed; described below).

**The demo host.** `strehl-capture-headless.exe --config <scratch>/host/headless.json --demo`, bind
127.0.0.1:53606, its own pairing key, an empty host `holds.json` (`watchdog: timer`, so it starts no helper);
the desktop's receiver config in scratch (127.0.0.1:53607, folder in scratch), started from the desktop with
`start_capture_receiver`. (A LAN of `127.0.0.0/8` is refused by the host: "Only a private local IPv4 subnet is
allowed"; `10.0.0.0/24` with a loopback controller works, as `desktop-control.md` says.) `accept/desk_setup.py`.

**What was done, and what happened** (VERIFIED from snapshots and the host's state):

1. Connect; four-shot; marks 60,627 and 60,687 (61 planes); then 61,026 (400 planes).
2. **A hold made the way the form makes it**: `capture_command` `hold_define {name: Fan, route: ask, line: "Is the
   fan off?", settle_s: 30}` (the form's own command; the form's fields cannot be typed through the control
   interface and Computer Use is not allowed). The host lists it `defined: ui`; the plan column shows "Holds - Is
   the fan off? tick before Start".
3. **Start without the tick is refused** by the host: "Not started - Fan: "Is the fan off?" was not ticked before
   the start; the capture did not start". Correct. But the plan screen of a fresh instance then shows no trace of
   the refusal (phase `stopped`, nothing in the plan column or the strip); only the instance that pressed Start
   has the command's answer. Minor.
4. `hold_confirm [Fan]`, Start: "Holding Fan - settling 30 s before the first exposure", then the flight; 61 planes
   and later 400 planes completed on the simulated card.
5. **Lamp check** (`check_lamp`) against the demo host: fails cleanly, "The lamp check's frames did not reach this
   PC", and puts four-shot back (`shots_per_plane` 4 after). So the **lamp chip never appears against the demo
   host** (it appears only after a check that measured; seen only in integration's fixtures).
6. **Disk rows.** The footer's disk row shows "211 GB free - needs up to 66.1 GB - 268 MB a RAW" (and "191 GB free -
   needs up to 430.1 GB - 268 MB a RAW" for 400 planes). The "does not fit" row and its remedies **cannot appear
   against the demo host**: `capacity_error` returns `None` when `host.demo` (pre-existing design; the demo saves
   to a simulated card). So a 430 GB plan on a 191 GB disk shows a green Disk chip and an enabled Start in the
   demo; the "does not fit" rows are seen only in fixtures (integration, round 1-2).
7. **Stack, develop, export** (`desk_stack.py`, LOCALAPPDATA redirected into scratch because the desktop's engine
   cache is always `%LOCALAPPDATA%\strehl\warpmaps`, by design and before this round): `launch --source <product
   stack>`, `start_stack` (Alignment, Merge, Rendering, "Stack saved" in 43 to 62 s), `set_adjustments` (exposure
   +0.3), `export` JPEG (defaults: Rec.2020, quality 100): all succeeded; `accept-export.jpg` 11.8 MB. The
   desktop's render is **byte-identical** to the CLI default render of section 2 (master `8a3fde3a...`, photograph
   `4b5714e2...`, both instances): the emulated environment of section 2 is the desktop's. **The desktop's own
   develop, before against after:** the same exercise with the before build and the after build, no edit, export
   16-bit sRGB TIFF (`ACCEPT_EXPORT=tiff`): masters equal (`8a3fde3a...`); the exports differ in 1,096 pixels, all
   D1-eligible (0 outside, 0 without a negative channel): 921 holes (black before, none after) and 175 floor
   pixels (largest change 83 codes, median 26, 171 darker). MEASURED (`accept/results/desktop-export.json`). So
   the desktop's copy of D1 (`strehl-edit`) moves the same pixels as the engine's.
8. **The four-shot record in a desktop render is `result.partial.four-shot-groups.json`** beside `result.tiff` (two
   desktop renders, VERIFIED by listing). The desktop renders to `result.partial.tiff` and renames only the TIFFs
   (`jobs.rs` 704 and `publish_*`; jobs.rs is unchanged this round). c8b's stillness trace on the Stack station
   looks for `record_path(run.output)` = `result.four-shot-groups.json` (`app-station-stack-capture.rs` 253,
   `run.output` is `result.tiff`, `jobs.rs` 779). **So in a real desktop render the trace never finds its record**
   (ARGUED from the code and the listing; c8b tested on kept records named by the CLI). The p4a review named the
   misleading name as "harmless" before c8b came to read it; it is no longer harmless. The depth map files keep
   their `.partial.` names too (pre-existing).
9. **The Checks tab and the new four-shot line disagree** on the same render: Checks "52 of 52 planes from four
   shots - 19 of them rebuilt", the line "22 rebuilt from measured positions (18 from 4 shots, 3 from 3, 1 from 2)".
   The p4a review's item 8, still open; the owner sees both.
10. **Nothing written in the owner's folders.** An instance started with the real `LOCALAPPDATA`
    (`C:\Users\chris\AppData\Local`) and `--capture-settings` in scratch, catalog and output in scratch: connected,
    made and removed a hold (`hold_define` Door / `hold_remove`), ran the lamp check, watched a flight, shut down.
    `accept/mtimes.py` listings (name, size, mtime) of `%LOCALAPPDATA%\Strehl` (976 entries) and
    `%LOCALAPPDATA%\StrehlCaptureReceiver` (25 entries) before and after: **no entry added, removed or changed**
    (VERIFIED). The instances with a redirected `LOCALAPPDATA` wrote nothing under it either during Capture
    work, and nothing was written beside `capture.json` (no `holds.json`: none needed).

**Screenshots** (live demo state; after build, and the before build at the same moment for comparison), 1440x940,
1060x720 and 1440x2000:

- **1060, plan:** after, the strip wraps: "Pre-flight Rig ... Subject" on one row and the Subject blocker on a ruled
  row of its own; before, the blocker is cut to "Name..." at the panel edge. The wrap works and keeps the ruled,
  square look. Plan column, footer and Start fit.
- **1440, plan (tall):** Holds row with its tick, "While it runs, and after" below; "Check lamp" under Calibrate;
  footer disk row. Nothing overlaps or leaves its panel.
- **1440 and 1060, flight:** "In flight" with Transfer, Checks, Disk, Rig rows, then **"Fan: you can put it back
  now - Done" during a flight that is holding Fan** (see below), "When it finishes", Pause, Stop, Glance pinned at
  the foot. Fits at both sizes.
- **A defect seen in the flight: a stale hold reminder.** After flight 1 the host keeps `reminders: ["Fan"]`. Flight
  2 takes the same ask hold again (`active: [Fan, state held]`) and the reminder is still there, so the flight panel
  tells the owner to put the fan back while the capture that needs it off is running (VERIFIED: host state and
  `flight-1440.png`, `flight-1060.png`). A new hold of a name should retire that name's old reminder (or the
  reminder should end with its capture). c8a/c8b scope; a decision for the root.
- **Pre-existing, the same in the before build, not this round's:** the depth rail's Start and End labels drawn on
  top of each other at the rail's right edge when the marks are outside the rail's view ("STAЯD"), and the rail's
  view lands far from the lens on each fresh instance (46,400..48,400 against marks at 60,6xx); at 1060 the "Live
  - preview" label overlaps the subject box caption, the rail header's "+1 +16" overlaps "SCALE", the key strip
  overlaps the status text, and the flight's plane placeholder text is cut on the left.

Smoothness was not measured (part B).

### 5. Each built item: default, and where it is proven

"Kept" = kept frames or kept stacks, no new capture. "Demo" = the host's `--demo` simulator or its in-process
simulator (saves no RAW to a PC). "Accept" = shown in this lane's part A. Sources: each lane's record and review,
`integration.md` "What is proven where", and part A here.

| Item (lane) | Default | Proven | Unproven |
| --- | --- | --- | --- |
| D1 holes in saturated lights (d1) | **on** (bug fix) | unit tests; kept masters (d1's census, 9 pictures); accept: 3 stacks, both folds, every changed pixel D1-eligible; the desktop's own export, before against after, the same 1,096 pixels | HDR and P3/Rec.2020 exports before against after (d1's census covers HDR and the identity knee); the floor pixels (see root list) |
| X1 lost graphics device, room check, stall notice, heartbeat (x1) | **on**: `STREHL_GPU_LOST=retry`, `STREHL_GPU_ROOM_WAIT=30` | unit and GPU tests; Windows; an injected loss (`STREHL_GPU_LOSE_AT`) and a one-plane render (integration); accept: masters unchanged with it on, no false stall on 3 stacks | a real device loss or TDR; NVML on a card other than this one; a render whose quietest phase exceeds 60 s |
| C6 storage admission (c6) | **on** (bug fix) | unit tests over HTTP; Windows | the headers and history with the real camera and Pi; the "does not fit" rows live (the demo host is exempt from the capacity check by design: `capacity_error` returns `None` for `host.demo`), so only in fixtures |
| g1 a run is read or removed only by its caller (g1) | **on** (bug fix) | unit tests, mutation control; demo host | the rig |
| C5 lamp: check, history, rung rule (c5) | check by hand on; automatic check and rung rule **off** (`capture-lamp.json`) | unit tests; kept lamp series; accept: the check against the demo host fails cleanly ("The lamp check's frames did not reach this PC") and puts four-shot back | a real check on the rig; the rung rule; the power record |
| C3 stillness probe/series, C2 step from coherent width (c3c2, rr-lanes) | probe **off** (`plan.stillness_probe`), step **off** (`plan.step`) | unit tests; kept stacks; the probe's two runs on the demo host and the host simulator | the probe on real four-shot frames from the camera; the survey's width on a real calibration survey |
| C1 exposure rule (c1) | **off** (`plan.exposure`) | unit tests; kept surveys, synthetic probes | the rig |
| C8 holds (c8a, c8b, linux) | on but inert without a configured hold | unit tests; Windows process tests (kills, jobs, WMI); demo host; Linux cross-build, host tests on the Pi; accept: an ask hold made through `hold_define` refuses an unticked Start and holds a ticked one | systemd units on the Pi; a real `command` hold; a reboot sweep; Measure this hold on the rig |
| Stillness trace on the Stack station (c8b step 7) | on (reads the render's record) | unit tests on kept records | **broken in a real desktop render** (record name, see desktop section) |
| P4 step 1 report line and record (p4a) | **on** (no pixel change) | unit tests; kept stacks; accept: masters unchanged | |
| P4 offsets from windows (p4a) | **off** (`STREHL_PIXEL_SHIFT_OFFSETS=witness`) | kept stacks | the rig |
| P4 exact assembly (p4b) | **off** (`STREHL_PIXEL_SHIFT_ASSEMBLY` default `refused`; the desktop never offers `exact`) | kept stacks, both folds agree | a process-wide colour-scale map never cleared (integration, for the root); the rig |
| P6 filled rows (p6) | **off** (`STREHL_FILLED_SITES=off`) | kept flats; both folds | the rig |
| Camera data profile in TOML (integration) | on (compiled in) | unit tests | |
| Pre-flight strip wraps; flight rows scroll; Tab focus (integration) | on | unit tests; fixtures; accept: the wrap on the live demo plan at 1060 | smoothness (part B) |
| Capture settings follow `--capture-settings` (integration) | on | unit test with control; accept: nothing written under the redirected `LOCALAPPDATA` | |
| Linux deploy and watchdog units (linux) | for the Pi | WSL fake root; aarch64 build; tests on the Pi | systemd on the Pi |

## For the root

1. **D1 moves more than holes.** Besides filling every hole, D1 changes colours of *positive* luminance that have a
   negative channel and a luminance under 0.0722 x their largest channel: the norm floor raises the gain's norm,
   so these get slightly darker. 175 pixels on the product stack (desktop export: up to 83 codes, median 26), 3,619
   on the butterfly (up to 21 codes, median 8, 3,460 darker), none on the scarab. This is D1's specified arithmetic
   (steps 1 and 2), not another merge's, and every such pixel is D1-eligible; but it is not "non-positive luminance
   turning black". Accept as part of the fix, or not.
2. **The stillness trace cannot find its record in a desktop render** (desktop item 8): the engine names it after
   `--out` (`result.partial.four-shot-groups.json`); the desktop looks for `result.four-shot-groups.json`. Fix in
   either place (rename with the TIFFs in `publish_*`, or have the engine name it after the final output, or have
   the trace look for both). It changes no pixel; until fixed, step 7 of C8 does nothing in the product.
3. **A stale hold reminder** during the next capture that takes the same hold (desktop, "a defect seen in the
   flight"). The owner would be told to put the fan back mid-capture.
4. **Two counts of rebuilt groups** on the same render (Checks 19, the four-shot line 22): p4a review item 8, still
   open.
5. Not a blocker, for the record: against the demo host the lamp chip and the "does not fit" disk rows cannot be
   seen live (the lamp check needs frames on the PC; the demo is exempt from the capacity check). Both are proven
   only in fixtures and unit tests until the rig.
6. The default render now loads `nvml.dll` (X1's room check) and runs a 10 s heartbeat thread; both cheap by
   construction, timed in part B with everything else.

Default pixels: no failure; nothing to bisect.

## D1 beyond holes

The root accepted the floor pixels as the rule (a colour outside the gamut is brought in at its own luminance; the
old path's clip of the negative channel added light) and asked what a viewer sees.

**Method.** The product stack and the butterfly re-rendered at defaults, GPU fold, before and after (the arms of
section 2 again, exit 0 each). `accept/d1_beyond_holes.py`: a **floor pixel** is a changed photograph pixel whose
master luminance is positive (holes, luminance <= 0, are excluded). Patches are 8-connected components of the
floor mask. Crops (`accept/d1-crops/`): 160 x 160 native pixels around the floor pixels of largest change (at
least 400 px apart), plus one around the butterfly's largest patch; the name `<stack>-engine-<n>-x<X>-y<Y>` gives
the origin. One display transform for before and after: the photograph's 16-bit sRGB codes / 257, rounded, to 8
bits (nothing else; the file is already display-encoded). `-diff.png` is a map: filled holes dark red (90, 0, 0),
floor pixels grey scaled so the stack's largest floor change is white, unchanged black. MEASURED (numbers,
`accept/results/d1crops-*.json`); VERIFIED by eye (crops at 100 % and at x2 nearest neighbour).

| | Product stack | Butterfly |
| --- | --- | --- |
| Floor pixels | 175 | 3,619 |
| Change, 16-bit codes: largest / median | 83 / 26 | 21 / 8 |
| Change in 8-bit codes (the displayed and exported unit) | 144 none, 31 by 1 | 3,359 none, 260 by 1 |
| Direction | 171 darker, 4 brighter | 3,460 darker, 159 brighter |
| Isolated pixels / pixels in patches of 2 or more | 63 / 112 (41 patches) | 226 / 3,393 (424 patches) |
| Largest patch | 7 px (x 8291..8293, y 4697..4701) | 110 px (x 3932..3943, y 3571..3589) |
| In one connected piece with a filled hole / apart from any hole | 119 / 56 | 2,244 / 1,375 |

Crops (largest change first): product `prod-engine-1-x8127-y4787` (the cluster of holes on the blue-green scales;
the pixel of largest change, 83 codes, reads (0, 117, 202) in 8 bits before and after) and
`prod-engine-2-x7802-y5586` (violet-blue glints beside the dark wing); butterfly `bfly-engine-1-x8210-y142`,
`-2-x6240-y1685`, `-3-x4374-y1726`, `-4-x5133-y1732` (each pixel of largest change: 21 codes, 0 in 8 bits) and
`bfly-engine-patch-x3857-y3500` (the 110-pixel patch: 202 floor pixels in the crop, 12 change by one 8-bit code).

**What a viewer sees.** In every crop the visible difference is the holes: black pits in saturated blue and violet
glints are gone, filled with the glint's colour. **The floor pixels are not visible at 100 %**: none changes by
more than one 8-bit code, and at the pixel of largest change on each stack the 8-bit value is the same before and
after. They are not specks that were too bright, and they do not darken visibly. They are the rims of the same
saturated blue and violet glints (most lie in one piece with a filled hole; the rest are on the edges of other
such glints), whose 16-bit value drops by a fraction of an 8-bit step. The 16-bit TIFF carries the change; no
display or 8-bit export shows more than one code of it.

**The d1 review's claim** ("pixels that were never holes ... each by exactly 1 code", `reviews/d1.md` section 5)
and mine agree; the units differ. The review counted 8-bit codes in the desktop's SDR export with the ground key
off: 31 on prod and 241 on bfly8, each by 1 code. Here, in the 16-bit photograph, the same kind of pixel moves by up
to 83 (prod) and 21 (butterfly) 16-bit codes, which is 0.32 and 0.08 of an 8-bit code. Rounded to 8 bits, 31 on prod
change by exactly 1 (the review's number exactly), and 260 on the butterfly (the review: 241; its arm was the
desktop's export with the key off, mine the engine's photograph with the key on, so the sets differ a little).
"At most one code" is true in 8 bits and not in 16 bits; both measurements are right.

## The final head (80907831b)

**Merge.** `impl/integration` at 80907831b (code 951ef6072) merged into `impl/accept` (no fast-forward: this branch
has its own record commits): 653a267d6. `git diff --stat 80907831b -- crates scripts tools Cargo.lock Cargo.toml`:
empty (VERIFIED).

**The install payload** (staged first, for the rig lane): `C:\strehl-scratch\impl\accept\payload`, made by
`scripts/package-desktop.ps1 -Destination <payload>` (the install notes' route; pwsh 7, rustc 1.98.0, NASM,
`CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`), exit 0, "Compiling" strehl-capture, strehl-cli, strehl-ui; the
script's own `--version` probes passed. **Build identity `desktop-cf60f1419c3aadf9`** (`strehl-cli.exe --version`:
`strehl 0.1.0-alpha.6 (desktop-cf60f1419c3aadf9)`). Plus `strehl-raw-archive.exe` for the receiver folder (not
in the package script; built from the same tree). Hashes and notes: `accept/payload-identity.txt` (also beside the
payload). The "after" binaries of the comparison below are the payload's own `strehl-cli.exe` and `Strehl.exe`.

**Default pixels, before (fa2262834) against the payload.** The same method, stacks and folds as section 2.
MEASURED, every render exit 0, every capture listing unchanged (12 of 12):

| Stack | Fold | Master | Photograph changed | Outside D1-eligible | Holes (black after) | Floor |
| --- | --- | --- | --- | --- | --- | --- |
| product | GPU, CPU | equal, `8a3fde3a...` | 1,096 | 0 | 921 (0) | 175 |
| butterfly | GPU, CPU | equal, `3b5c42fe...` | 5,704 | 0 | 2,085 (0) | 3,619 |
| scarab | GPU, CPU | equal, `7b7dcaf4...` | 67,128 | 0 | 67,128 (0) | 0 |

The counts are exactly those of 71a2ada52. GPU fold = CPU fold (masters equal, photographs byte-identical) in both
builds. Highlight reports equal without timings on all six pairs; the only new file is still
`result.four-shot-groups.json` (same sizes). **The refused-group rebuild's state moved** from a process-wide map
keyed by frame index to the run (7d72cc605): the product stack (22 rebuilt) and the butterfly (35 rebuilt) exercise
that path, and their masters are unchanged on both folds, so on these stacks the old map never leaked between the
lateral-colour preview pass and the render (the same frames, or the same scales, in both). The log differences are
the build line, the four-shot lines and record path, `gpu memory`, heartbeats, and one more per-frame "assembled
from measured positions" / "demoted" line for a few frames (each pass now reports its own refused groups).
Comparisons: `accept/results-final/`, `accept/runs-final/`.

**The three findings, on the payload's desktop** (VERIFIED):

- **Record name:** a desktop render of the product stack now leaves `result.four-shot-groups.json` beside
  `result.tiff` (no `.partial.` record; the depth files keep theirs, pre-existing), which is the path the trace
  reads. The engine still writes `result.partial.four-shot-groups.json` and the desktop renames it.
- **Checks against the line:** Checks "30 of 52 planes assembled from four shots - 22 rebuilt from where their shots
  landed (18 from 4 shots, 3 from 3 shots, 1 from 2 shots)"; the line "52 groups: 30 assembled ..., 22 rebuilt
  ... (18 from 4 shots, 3 from 3 shots, 1 from 2 shots)". They agree. The desktop's master is `8a3fde3a...` again.
- **Stale reminder:** two demo flights in a row with the same ask hold (final host and desktop): after flight 1
  `reminders: [Fan]`; during flight 2 `active: [(Fan, held)]`, `reminders: []`; after flight 2 `[Fan]` again.
  Gone while the hold is applied again.
- **Owner's folders:** that instance ran with the real `LOCALAPPDATA` (`--capture-settings`, catalog and output in
  scratch); `%LOCALAPPDATA%\Strehl` (976 entries) and `%LOCALAPPDATA%\StrehlCaptureReceiver` (25) unchanged, no
  entry added, removed or changed.

No process of mine left running (demo host stopped by PID; instances shut down through the helper).

## Part B (timed)

Not started: waiting for the root's word that the machine is quiet. The smoothness method to use is U63's
input-to-frame-out trace (`docs/desktop-control.md` "Measure smoothness", `scripts/check-smoothness.py run` /
`compare`, ABBA order, A/A runs first to calibrate the tolerance).

## Files

`accept/`: `build.sh`, `render.py`, `batch.sh`, `compare.py`, `logdiff.py`, `jsonl_fields.py` (the highlight
reports compared as multisets of lines without timing fields: equal on all six pairs; GPU and CPU folds write
different line counts, 123/149, 216/238, in both builds alike), `mtimes.py`, `desk_setup.py`, `ctl.py`,
`shots.py`, `desk_stack.py`; `results/` (every comparison, log difference and SHA-256); `runs/` (each arm's
environment, command, exit, wall, I/O counters, output listing, largest progress gap; wall times are untimed
part A and are not evidence of speed); `shots/` (`plan-1060.png` and `before-plan-1060.png`: the strip's wrap;
`flight-1060.png`: the stale reminder). The other screenshots and all TIFFs were deleted from scratch after
reading. The built binaries stay in `C:\strehl-scratch\impl\accept\bin\` for part B.

No process of mine is left running (the demo host and the scratch receiver were stopped by PID; the headless
instances shut down through the helper). The five `strehl-capture-headless.exe` of the earlier review were left
alone.
