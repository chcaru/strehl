# Lane rig, night 7 (2026-12-16, from 02:23): the coarser-step pair on the weevil

Brief: [briefs/rig-night6.md](briefs/rig-night6.md) part 2 and the capture list in
[reviews/step-thin.md](reviews/step-thin.md), "Capture list for rig night 6", as the root's message of 02:23 sets
them for tonight. Procedure: [rig-handover.md](rig-handover.md).

The owner's words (evening of 2026-12-15, through the root):
- The weevil, loaded full body. The owner's Strehl closed; the receiver runs.
- "i'd rather have the tool find the subject's ends. i think it's more precise at this point"
- Polarisers: "at the darkest i could make them by hand, however, some glint still remain, but few". Lights as the
  owner left them.

Builds: candidate 15 installed on the PC (`desktop-5a08dae8bbe8f782`), the candidate 8 host on the Pi (bc2bffff56ac,
bridge fa00af42953c). Nothing installed tonight.

Worktree `C:\strehl-scratch\impl\wt\rig-day2` (`impl/rig-day2`), scripts in [rig-night/](rig-night/) (new tonight:
`n7up.py`, `n7arms.py`, `n7p.py`, `n7render.py`, `n7snap.py`; `day2.py` changed, below), scratch
`C:\strehl-scratch\impl\rig-night7\s`, captures `C:\strehl-scratch\impl\rig\caps\night7\`.

## Part 0: as found (02:23 to 02:26) and safety

- **02:24:** `idle.ps1` gave `idle_s=2,831 wow=0 cpu_load=1`.
- Camera plug off, lamp plug off (02:24:37, read from the plugs). **Thermostat Heat, 21 C, furnace running** (its own
  call), indoor 21 C (02:24:17).
- Host bc2bffff56ac (MainPID 52011), disconnected, no hold, no alert. Its message as found: "The camera is not
  answering, so Strehl switched its power off. Reconnect to switch it on and connect afresh. Camera status failed:
  USB transaction uncertain". When that happened is not known.
- **The owner's settings on the host:** Start 23850, End 25206 (not set while disconnected), step 8, highlight ladder
  every 2 (1/20 s, reactive 1/200 s), subject outline reference 22642, error correction 2, managed power on.
- **PC:** only the owner's receiver (pid 73368, candidate 15). No python, cargo or Wow. No quiet flag, no GPU lock.
  C: 248.7 GB free.
- **`day2.py` changed before the dead-man was armed (VERIFIED by reading its target back):** its restore target was the
  beetle's settings as constants (marks 55760 / 56780). It now takes the target from the session's own `found.json`
  when there is one, so the dead-man and the end restore put back tonight's owner settings (23850 / 25206, step 8, the
  ladder, subject 22642, error correction 2, managed power).
- **Hashes** (backed up to `C:\strehl-scratch\impl\rig-night7\backup-owner\`, 02:24:44; all 20 owner files and the D:
  listing in `C:\strehl-scratch\impl\rig-night7\owner-before.tsv`):

  | File | SHA-256 |
  | --- | --- |
  | `capture.json` | `71d24ac36f880444…` |
  | `capture-lens-memory.json` | `6bd1cfe95685d383…` (changed since day 7: the owner's evening set-up) |
  | `holds.json` | `77ad0fba61a94369…` |
  | `optical-cutoffs.json` | `e5fb843603eee9d1…` |
  | `optical-restore-choices.json` | `c67b6a05ea3015dd…` |

  The Pi's `holds.json` (`886447b0698d0119…`) is copied to `/root/holds.json.owner-before-night7`.
- **Dead-man** `deadman2.py watch 360 06:30`, pid 85460, armed 02:24:50, before the camera was powered. It can cut the
  camera's plug.
- **Loggers:** thermostat every 30 s (pid 84640); host and hold transitions (`d3log.py`, pid 96560).
- **Test desktop** S (pid 62028, 02:26:10) on scratch Capture settings: copies of the owner's `capture.json`,
  `holds.json` and lens memory, plus a scratch `capture-plan.json` with `{"plan": {"step": "coherent-width"}}`
  (`plan.step` on). The owner has no `capture-plan.json`, so his switch stays off. The desktop read the switch
  (`tools.calibration.plan_settings.plan.step` = `coherent-width`). The owner's desktop was not opened.

## Part 1: the stand, the camera, the lamp and the calibration (02:26 to 02:48)

- **Stand 1** (Heating, through test desktop S): applied 02:26:15; the hold program found Heat 21 and read back Heat
  15. The furnace read running at 02:26:18 and idle at 02:26:23: **furnace stop 02:26:2x**. Host settle to 02:41:15,
  cap 03:56:15.
- **Camera** powered through the host 02:26:41, connected 02:26:50 (the lens returned to 25192). Exposure at that
  first connect: **ISO 100, 1 s (655370), f/8, four-shot** (as day 7 left it; the owner shot nothing in the evening:
  the newest file on D: is from 12-09). ISO 100 read back at 02:26:50.
- **Lamp lit 02:26:50** (off since day 7; a cold-lamp start).
- **Calibration**: `search_whole_travel` sent at 02:41:21, after the stand's full settle (indoor 20.5 C, furnace idle
  since 02:26:2x). The search ran under the existing stand (it did not take a hold of its own). Done 02:48:04 ("Exposure
  updated"), 414 s. Its readout (MEASURED, `tools.calibration` in the snapshot, kept in
  `results/night7/calibration.json`):
  - Looked "near 24,236" ("search of the whole travel, 53 positions in 63 s: 199 tiles sharpest there"). Busiest
    position 24419.
  - **In focus 24082 to 24982.** The tool's suggested Start **24053** and End **25011**. The owner's marks: **23850**
    and **25206** (203 and 195 units further out than the tool's).
  - Sharp depth ("width") 57.5 units (p10 48.2, p90 86.8); **the step with `plan.step` off: F = 8** ("Detail stays
    sharp over about 58 focus units; a step of 8 suits it"). Span 21.1 sharp widths.
  - **Coherent width W = 23.1 units** (finest band 0.18 to 0.26 cycles/px, signal over noise 1.73; the bands below:
    29.9 units at 0.12 to 0.18, SNR 20.1; 45.2 at 0.06 to 0.12, SNR 150.4). `step_offered` 10, kappa median 0.97,
    24 tile fits of 87 considered.
  - **The planner's line with `plan.step` on, verbatim:** "set Start and End, Step 12 instead of 8, from how deep the
    finest detail stays sharp here (23 units), held to 12 so the restoration can still find where each surface is
    sharpest; Start and End 60 units further out so the subject's ends are seen in focus; 86 planes instead of 121,
    about 9 minutes less; highlight groups on every plane and the exposure with an exposure ladder". **So C = 12**, the
    installed candidate's own step (floor(0.559 W) would also give 12).
  - Exposure, verbatim: "At 1.3 s the body's diffuse top (green, 99.9th percentile) sits at 0.19 of full scale. The
    short frames measured 0.0314 of the long (0.0312 commanded). Highlights: the brightest subject site reads 22.4 times
    the 1.3 s full scale; with a stop of margin (a sparse survey sees glints off their focus) plan for 44.7. Choices: a
    highlight pass at 5 (code 3276810) with a short group at 1/40 (code 65576); protect highlights with one exposure at
    1/40 (code 65576); or accept specks at 5 (code 3276810), about 13194 pinned subject sites a plane. Suggested: the
    highlight pass."
  - Aperture compared at f/5.6 and f/11; **f/8 kept** (`choice` 800).
  - **What the calibration set on the host** (read 02:48): Start 24023, End 25041, step 12, highlight groups every
    plane at 0.5 s (327690) with a reactive group at 1/40 s (65576); camera 5 s (3276810), ISO 100, f/8, four-shot.
    So B = 5 s and R = 0.5 s.
  - Its survey run (`stack-1797417793498-52011`, 72 files, 2.08 GB) was moved off D: at 02:50 to
    `caps\night7\calibration\`. Its aperture comparison runs were not on D: by then (the product removes them).

## Part 2: the step pair on one band (02:49 onwards)

**The band (the root's acceptance, 02:51):** at the calibration's base of 5 s, full-depth arms need about 64 min
(F1, F2) and 48 min (C1). They could not be shot by 05:30, and one stand caps at 90 min. By the capture list's drop
order ("never drop F2 or C1; the minimum that still decides is F1, C1, F2 on one band") every arm runs on one band:
- **24 023 to 24 503**: 480 units, 20.8 W. It starts at the planner's own Start, 59 units before the subject's near
  in-focus end (24 082); the brief asks at least max(3 C, 1.5 W) = 36 units. Its far end, 24 503, is inside the
  subject (in focus to 24 982). So the band runs past the subject at the near end only.
- **Highlight groups:** four shots at 0.5 s (327690), the calibration's group, right after the plane's base group.
  On every second plane from plane 1 for F (today's rule, every 2) and on every plane for C1 (the planner's "every
  plane", and the capture list's). The calibration's reactive 1/40 s group is not shot in the survey arms: a survey run
  cannot react. ARGUED from the code.
- Survey-kind runs (`rig-night/n7arms.py`): every frame kept, no error correction, f/8, ISO 100, four shots, lamp on.
  A row per group in [results/night7/groups-manifest.tsv](rig-night/results/night7/groups-manifest.tsv).

| Arm | Step | Planes | Groups (highlight) | Frames, GB | Hold | Hold-on to first exposure | Lamp-on to first exposure | First exposure to last group | Thermostat at start / end | Folder (`caps\night7\`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1 | 8 | 61 | 92 (31) | 368, 12.91 | stand 1 | 23.5 min (02:26:15 to 02:49:44) | 22.9 min | 02:49:44 to 03:16:22 | Heat 15, idle, 20.5 C / Heat 15, idle, 20.5 C | `stack-1797418181422-52011` |
| C1 | 12 | 41 | 82 (41) | 328, 11.04 | stand 1 | 50.4 min (02:26:15 to 03:16:39) | 49.8 min | 03:16:39 to 03:36:31 | Heat 15, idle, 20.5 C / Heat 15, idle, 20 C | `stack-1797419796505-52011` |
| F2 | 8 | 61 | 92 (31) | 368, 12.94 | stand 2 | 15.2 min (03:46:47 to 04:01:59) | 95.1 min | 04:01:59 to 04:28:38 | Heat 15, idle, 21 C / Heat 15, idle, 20 C | `stack-1797422515933-52011` |
| P (product Start) | 12 | 41 | 123 (82: 0.5 s and 1/40 s on every plane) | 492, 14.74 | stand 2, adopted | 42.3 min (03:46:47 to 04:29:02) | 122.2 min | 04:29:02 to 04:52:04 | Heat 15, idle, 20 C / Heat 21, running, 19.5 C (released at its end) | `stack-1797424137435-52011` |
| P's retake of plane 1 | | 1 | 2 | 8, 0.29 | none (after the release) | | | 04:52:04 to 04:52:56 | Heat 21, running, 19.5 C | `stack-1797425524828-52011` |

All MEASURED from the drivers' lines (`results/night7/n7*.log`) and the capture journals. Furnace stop before stand
1: 02:26:2x.

**F1 and C1 share stand 1. The null F2 does not:** it is shot under stand 2, after the house heated for 10 minutes
in between (below). Weigh the null with that.

**Between the stands** (`rig-night/n7restand.py`, MEASURED):
- 03:36:44 stand 1 released through test desktop S. The hold program read back Heat 21; the furnace ran on its own
  call (indoor 20 C).
- It ran the full 10 minutes allowed without reaching 21 C (indoor read 20 C throughout).
- 03:46:47 stand 2 applied (the hold program found Heat 21 and read back Heat 15). The furnace read running at
  03:46:54 and idle at 03:46:55: **furnace stop 03:46:5x**. Settle to 04:01:47, cap 05:16:47.

**P, the ordinary product Start** (`rig-night/n7p.py`, MEASURED; its journal's events in `results/night7/n7P.log`):
- Plan set at 03:47:27 during stand 2's settle: marks 24023 then 24503 (lens left at the end mark), step 12, the
  calibration's highlight rule (every plane, 0.5 s, reactive 1/40 s), its subject outline, error correction 2, managed
  power, 5 s, ISO 100, f/8, four-shot. Started from the host API with `keep_power_on`; test desktop S open (hold
  program and checker).
- **Timeline from the Start (04:28:57):** the stand adopted at +2.0 s ("Holding Heating · settling 0 s before the first
  exposure"); approach 24503 to 23895 at +2.0 to +2.8 s; focus to 24023 at +2.8 to +5.1 s; first capture intent at
  +5.1 s (04:29:02); plane 1's base group buffered at +28.4 s, its two highlight groups by +38.0 s.
- "Complete · 41 planes / 164 RAWs on PC" at 04:52:04, wall 1385 s (23.1 min). **No retakes**, every plane `pass`.
  Each plane got both highlight groups (the 0.5 s group and the reactive 1/40 s group), so 123 groups and 492 frames.
- **The stack's end released stand 2** (Heat 21; the furnace ran on its own call, indoor 19.5 C).
- **Retake of plane 1** (2 four-shot groups at 24023, 5 s, survey kind) 3 s after the stack ended: 04:52:04 to
  04:52:56, **with the furnace running**.

### The smear report (replay through the installed checker, `STREHL_FOLLOW_SMEAR=on`, MEASURED)

`rig-night/r5_replay.py` (the frame-blur lane's, taken from git), capture listings unchanged; journals in
`results/night7/replay-*`. Scores include the highlight groups.

| Run | Report | Groups | Flagged members | Score median / p10 | Witness shift rms | Verdicts |
| --- | --- | --- | --- | --- | --- | --- |
| F1 | nothing to report | 92 | 0 | 0.970 / 0.927 | 0.136 px | pass 83, demote 9 |
| C1 | nothing to report | 82 | 0 | 0.972 / 0.935 | 0.121 px | pass 82 |
| F2 | nothing to report | 92 | 0 | 0.973 / 0.940 | 0.124 px | pass 92 |
| P | nothing to report | 123 | 0 | 0.972 / 0.937 | 0.127 px | pass 41, highlight 82 |
| P's retake | nothing to report | 2 | 0 | 0.975 / 0.966 | 0.162 px | pass 2 |

**P's first group, for ring-down (UNVERIFIED, not reviewed):** members 0.961 / 0.972 / 0.970 / 1.000; P's other
groups' members median 0.973, p10 0.937, min 0.885. The retake of plane 1 (furnace running): 1.000 / 0.957 / 0.970 /
0.978, and 0.973 / 0.981 / 0.970 / 0.987. Night 5's ring was member 1 at 0.959 and member 2 at 0.983 against its
retake.

## Part 3: the renders (04:55 to 05:01)

Installed `strehl-cli.exe` (candidate 15), the desktop's render environment for a four-shot capture with every
setting at its default (`rig-night/n7render.py`, from lane restore-short's `render.py`; checked against candidate 15's
`jobs.rs`; TIFF compression, which leaves pixels unchanged, not set), a fresh private cache per render seeded with the
owner's restoration store and choices as found (`e5fb8436…`, `c67b6a05…`), GPU lock taken, capture listing unchanged
on every render. The master kept for the crops.

- **The survey arms cannot be rendered as captured** (MEASURED, F1, C1 and F2 at 04:55 to 04:56, exit 1, 12 s each):
  "Error: the in-focus solve is singular". The engine read each group, highlight groups included, as its own plane
  (`frames=92`).
- So each arm was built as the product writes a plan with highlight groups (`rig-night/n7_arm.py`, from lane
  expose-long's `n5_arm.py`): every group's RAWs **hard-linked** into `C:\strehl-scratch\impl\rig-night7\arms\<arm>\`
  in the product's order, a highlight group placed on its base group's plane with tier `highlight`, the manifest
  `plan.highlight` set from the groups (every 2 for F1 and F2, every 1 for C1). Nothing was written into the capture
  folders. P was rendered from its own capture folder.
- **Memory:** available memory read 34.1 to 34.7 GB before each render, under the copied script's 35 GB floor; the
  floor for these renders was set to 30 GB (`MIN_FREE=30`). Lowest available memory sampled during a render: F1 13.4,
  C1 10.3, F2 12.2 GB; **P 1.1 GB** (the commit limit is 138 GB with a 77 GB page file; the receiver kept responding).
- **Repeatability:** F1 and F2 rendered twice; the masters were identical, bit for bit
  (`24537c2e…` and `61d9663d…`), and so were the lines below.

**The restoration, as each render printed it** (MEASURED; full lines in `results/night7/render-<arm>.txt`):

| Arm | Usable in-focus tiles (pass is 16) | Planned | Refused near clipping | Screened effective tiles | Cutoffs R/G/B | Stored | Target sigma |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F1 | **59** | 88 | 29 | 19.8 | 0.646 / 0.724 / 0.833 | yes | 0.61 px |
| C1 | **56** | 85 | 29 | 17.4 | 0.556 / 0.624 / 0.718 | yes | 0.69 px |
| F2 | **8** | 86 | **78** | 3.8 ("fails the screen") | 0.599 / 0.672 / 0.773 | **no** | 0.67 px |
| P | **59** | 81 | 22 | 19.4 | 0.564 / 0.632 / 0.727 | yes | 0.67 px |

The lines, verbatim:
- F1: "59 in-focus tiles of 256 px (88 planned; 0 missing a reference frame, 29 near clipping): halves' signal and noise,
  reference = the two frames at each tile's focus"; "optical restore : ON (default for pixel-shift stacks) -- target
  Gaussian sigma 0.61 px, Wiener against the measured noise, never below the system's response, gain cap 8, square-root
  domain".
- C1: "56 in-focus tiles of 256 px (85 planned; 0 missing a reference frame, 29 near clipping) …"; "optical restore :
  ON (default for pixel-shift stacks) -- target Gaussian sigma 0.69 px …".
- F2: "8 in-focus tiles of 256 px (86 planned; 0 missing a reference frame, 78 near clipping) …"; "cutoffs R/G/B
  0.599/0.672/0.773: … not stored: it fails the screen (3.8 effective tiles by power (fewer than 8) …"; "optical
  restore : ON (default for pixel-shift stacks) -- target Gaussian sigma 0.67 px …".
- P: "59 in-focus tiles of 256 px (81 planned; 0 missing a reference frame, 22 near clipping) …"; "optical restore : ON
  (default for pixel-shift stacks) -- target Gaussian sigma 0.67 px …".
- Every render: "highlights : … planes fused …, 0 the base exposure alone"; F1 and F2 "61 of 61 four-shot planes
  have a highlight companion (31 their own plane's, 30 the nearest plane's; every 2)", C1 and P "41 of 41 … (41 their
  own plane's …; every 1)". P adds "exposure ladder : 41 planes' highlight groups fused shortest into longest (up to 2
  rungs …)".

F2's 78 tiles near clipping in the merged planes, against F1's 29 on the same plan, is a fact of the F2 capture as
rendered; its cause is not looked into here.

## Part 4: crops for the owner's morning report

`rig-night/n7crops.py`, from the linear masters, places chosen by rule on F1 before looking: texture-1 and texture-2
(the most detailed 384 px windows inside the subject, 1200 px apart or more) and the glint (the window around F1's
brightest isolated green peak; it overlaps texture-1). C1 and F2 are placed on F1 by whole-pixel phase correlation
(shifts of 1 to 2 px, responses 0.92 to 0.97), no resampling. One display transform for every arm: texture crops scale
F1's subject 99.5th-percentile luminance to 0.9, the glint crop scales F1's glint peak to 1.0; sRGB curve, 8 bits;
384 px native. Origins, shifts and gains in `crops.json`.

- [results/night7/crops/texture-1-strip.png](rig-night/results/night7/crops/texture-1-strip.png) (F1 | C1 | F2)
- [results/night7/crops/texture-2-strip.png](rig-night/results/night7/crops/texture-2-strip.png)
- [results/night7/crops/glint-strip.png](rig-night/results/night7/crops/glint-strip.png)
- and each arm's crop alone, `<place>-<arm>.png`.

## Restore and read-back (04:53 to 04:55)

- **04:52:04:** stand 2 released by P's end (`hold_released`). Holds read at 04:53:27: active [], alerts [].
- **04:53:2x:** test desktop S closed (`shutdown_accepted`, pid 62028 gone).
- **04:53:34:** the camera's exposure put back as found at the first connect, **ISO 100, 1 s (655370), f/8,
  four-shot**, and read back. **04:53:36:** the owner's settings sent and read back equal: Start 23850, End 25206,
  step 8, ladder (every 2, 1/20 s, reactive 1/200 s), subject 22642, error correction 2, managed power.
- **Camera off, lamp off:** both through the host, then **both plugs read off, 0 W, at 04:53:37** (and again 04:53:47).
- **Thermostat read at 04:53:38 and 04:53:47: Heat, 21 C**, as found; the furnace running on its own call (indoor
  19.5 C, below the owner's set-point). Read from the thermostat.
- **Host:** disconnected, holds active [], alerts [].
- **Stopped, all mine:** dead-man pid 85460 (04:53:47, after the read-back; it never fired), the thermostat and
  transition loggers, the drivers (ended by themselves), test desktop S. Running: only the owner's receiver (pid 73368).
- **Nothing of tonight is left on D:** every run was moved to `caps\night7\` (0 folders of tonight on D: at 04:54).
- **The Pi's `holds.json`:** byte-equal (`filecmp`, `886447b0698d0119…`).
- The session backups of the owner's files and the scratch copies of his settings were deleted at 05:07 (they hold
  the pairing key). The renders' seed (`render\store\`, the restoration store and choices only) is kept.

### The owner's restoration store was changed by test desktop S, and put back (MEASURED)

- **At 04:54:29 the owner's `%LOCALAPPDATA%\strehl\warpmaps\optical-cutoffs.json` differed from as found**:
  `439d5c19…`, 4551 bytes, written 04:52:38, against `e5fb8436…`, 3860 bytes. 13 other files had appeared in that
  folder: P's follow journal, groups, edges, verified, highlight-plans and warp maps, plus one `ca-refinements`, one
  `member-plans` and one `gpu\selftest2` file. All were written from 04:28:57 to 04:52:38, by test desktop S's follower
  and its render during P. `launch.py` gives the test desktop scratch capture settings, catalog and output folder, but
  not a scratch cache, so the desktop used the owner's.
- **Put back at 04:55:** `optical-cutoffs.json` copied from the session backup (`e5fb8436…`, 3860 bytes, modification
  time 12-12 02:37:01 as found); the changed file kept as evidence; the 13 files moved, with their paths, to
  `C:\strehl-scratch\impl\rig-night7\owner-cache-moved\`. The folder then held 934 files, as before P.
- **Byte-equal to as found at 04:55:07** (all 20 owner files by SHA-256, size and write time, and the D: listing):
  every file **except `hold-programs\heating-hold.log`**, the owner's hold program's own log, which gains a line at
  every hold, release and check (`45c7fa91…` 22284 bytes to `63790d7f…` 23992 bytes).
- **Earlier nights did the same** (MEASURED by listing, not changed): the owner's cache still holds follow, groups,
  edges, verified and warp-map files of night 3's four stacks (`stack-1797077710177…`, `…78314399…`, `…78967033…`,
  `…79348439…`) and night 5's two product Starts (`stack-1797247677323…`, `stack-1797248726810…`). Their stores were
  checked equal at the time. Left for the root.

## Captures (`C:\strehl-scratch\impl\rig\caps\night7\`, every frame kept)

| Run | Folder | Frames | GB |
| --- | --- | --- | --- |
| Calibration survey | `calibration\stack-1797417793498-52011` | 68 | 2.08 |
| F1 | `stack-1797418181422-52011` | 368 | 12.91 |
| C1 | `stack-1797419796505-52011` | 328 | 11.04 |
| F2 | `stack-1797422515933-52011` | 368 | 12.94 |
| P | `stack-1797424137435-52011` | 492 | 14.74 |
| P's retake | `stack-1797425524828-52011` | 8 | 0.29 |

54.0 GB in all. C: 191.2 GB free at 05:02. The built arms (hard links) are in `C:\strehl-scratch\impl\rig-night7\arms\`
and the renders' masters and pictures in `C:\strehl-scratch\impl\rig-night7\render\out\`.

## Not done

- **A1 (f/7.1):** not shot. The four arms ended at 04:52, past the root's 04:30 line.
- **Full-depth arms:** not shot, by the band ruling above.

## Candidate 16 installed (2026-12-16, 05:09 to 05:12), on the Pi and the PC

The owner's word, through the root: asked "Install candidate 16 on the PC (replacing the Strehl desktop and receiver,
with an 18-second receiver restart) and on the Pi (replacing the capture host)?", he answered "yeah" (about 01:30 on
12-16). Install only: no capture, no hold, no camera power. Steps: the "Candidate 16" section of
[integration.md](integration.md) (main c3b2d9804). Candidate 16 is candidate 15 plus the session hold; the engine is
untouched. Scratch `C:\strehl-scratch\impl\c16-install\`.

**Guards (VERIFIED, 05:09):**
- `idle.ps1` gave `idle_s=12,751 wow=0 cpu_load=2`. The only Strehl process was the receiver (pid 73368, no window);
  it used 0.00 s of CPU in 10 s.
- `%LOCALAPPDATA%\Strehl\holds\` was empty (0 files) before and after.
- The host: disconnected, holds active [], alerts []. Camera and lamp plugs off, 0 W (05:09:3x, again 05:10:43 and
  05:12:03). Thermostat Heat 21 C.

**The Pi (VERIFIED):**
- `c16\pi\` against its `SHA256SUMS.txt`: 6 of 6 OK. Host `ed5946aafd4a43d4…f58f`, bridge `fa00af42953c…4501`, as
  named.
- `deploy-pi.py HOST install C:\strehl-scratch\impl\integration\c16\pi` with the rig's SSH options
  (`C:\strehl-scratch\impl\c16-install\deploy.py`, which blanks addresses in what it prints). Dry run first, then the
  install, **05:10:17 to 05:10:36**: "replace /opt/strehl-capture/strehl-capture-headless (bc2bffff56ac ->
  ed5946aafd4a)", the units unchanged, backup **`/root/strehl-before-deploy-1797426617`**, `ok: true`, the watchdog
  heartbeat present.
- **Read back:** host **ed5946aafd4a**, bridge **fa00af42953c**, MainPID 91147, the timer active. Holds active [],
  alerts [], the Heating entry listed. The host's settings files (`headless.json`, `holds.json` `886447b0698d0119…`,
  `holds.json.before-settle-900`): equal by hash, size and modification time.
- **The host's plan did not survive the restart** (as the hand-over notes for every deploy): it reads Start 0, End 0,
  step 1, no ladder, no subject outline, error correction off. Managed power stayed on. Error correction was sent back
  (on, 2) and read back. Step, ladder and outline were refused without the camera ("Connect a ready camera first"),
  and the marks need it too. This job allowed no camera power, so they stay at the host's defaults until the next
  connect. **The owner's values to send again** at the next connect (`day2.settings()` does it with the camera
  connected): Start 23850, End 25206, step 8, ladder every 2 at 1/20 s with a reactive 1/200 s, subject outline
  reference 22642.

**The PC (VERIFIED):**
- Package `C:\strehl-scratch\impl\integration\c16\package\`: 9 of 9 receipt files match. Build
  `desktop-273690463d57a228`; `Strehl.exe` `86dd48a3310f6624f5f30cea71b3c60056cfdb55633e20d9f88197b863729a06`;
  `strehl-cli.exe` `1c7888632a2decdab01167a4a396fb3a267dff21a5954bb673496b6da7faf94f`.
- The owner's files hashed at 05:11:26 (the 21 entries of the candidate 15 install, in
  `C:\strehl-scratch\impl\c16-install\owner-before.tsv`).
- **Backup** `%LOCALAPPDATA%\Programs\Strehl-backup-20261216-pre-c16` (robocopy exit 1, files copied): 10 files,
  110 759 782 bytes, equal to the installed folder; its `Strehl.exe` is candidate 15's `1f0bb7b0…2ef9`. Every earlier
  backup is kept.
- **Receiver stopped 05:11:34** by its own `Stop receiver.ps1` (exit 0; pid 73368 gone, port 8789 free).
- `robocopy C:\strehl-scratch\impl\integration\c16\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source` (exit 1,
  05:11:37). Installed: 9 of 9 receipt files match; `Strehl.exe` `86dd48a3…9a06`; `strehl-cli --version` gives
  `strehl 0.1.0-alpha.6 (desktop-273690463d57a228)`.
- **Receiver started 05:11:44** by `Start receiver automatically.ps1` (exit 0): **pid 32716**, listening on
  0.0.0.0:8789; `/api/status` with its own key (not printed) answered HTTP 200, `ok: true`, at 05:11:50. Its logs are
  empty (no sweep line: there was no hold record). **Down about 11 s.**
- **The owner's files after (05:11:56): all 21 entries equal** (hash, size, write time, and the D: listing). The holds
  folder still empty.
- **Shortcuts unchanged:** `Strehl Capture.lnk` targets the installed `Strehl.exe --capture`; the Startup `Strehl RAW
  Receiver.lnk` runs `Start receiver automatically.ps1`.
- The owner's desktop was not opened; no hold was tested.

**Rollback to candidate 15 and candidate 8's host, together** (first no hold on):
- Pi: `python C:\strehl-scratch\impl\c16-install\deploy.py rollback` (runs c16's `deploy-pi.py HOST rollback
  --latest` with the rig's SSH options; the newest backup is `/root/strehl-before-deploy-1797426617`, host
  bc2bffff56ac).
- PC: `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Stop receiver.ps1"`, then
  `robocopy "%LOCALAPPDATA%\Programs\Strehl-backup-20261216-pre-c16" "%LOCALAPPDATA%\Programs\Strehl" /E`, then
  `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Start receiver automatically.ps1"`.

**Hand-over:** [rig-handover.md](rig-handover.md) section 6 now carries tonight's cache trap and the list of the 43
files nights 3 and 5 left in the owner's `warpmaps` folder (left in place).

The install's two scripts are kept as [rig-night/c16-deploy.py](rig-night/c16-deploy.py) (the deploy wrapper used
for the install and named in the rollback) and [rig-night/c16-pihash.py](rig-night/c16-pihash.py) (the Pi's settings
files by hash).
