# Status of the November survey's items, as of 2026-12-05

A read-only inventory of every numbered item in
`docs/proposals/2026-11-improvement-opportunities.md` (251 rows: the survey's "about 250",
counting W8b, H22b and P3b) against the working tree on 2026-12-05. Nothing was built,
rendered or captured for it, and no cargo command was run. `python scripts/check-defaults.py`
was run once (it only reads sources). Author-run; not independently reviewed.

## How to read it

- **Tree.** `main` at `f4d89cf15` (2026-12-04) plus the uncommitted work of the
  specular-subject lane (another agent, still in progress). **WT** marks anything that exists
  only in that uncommitted working tree: not committed, not installed, and it may still change.
- **Installed.** Desktop `desktop-4c24c220cf1a732c` (the package manifest in
  `%LOCALAPPDATA%\Programs\Strehl`, written 2026-12-04 16:24, after the last product commit
  `30bf93f5e`). No repository document records that install. The Pi host is `fb685b6c...` of
  2026-11-29, which predates the ladder host (`df88c0001`).
- **Status** is one of: `built, default on`, `built, default off (switch or option)`,
  `partly built (what is missing)`, `measured and rejected`, `not built`,
  `owner decision pending`, `unclear`. For fixes, tools and documents that have no switch,
  `built, default on` means it is on main and in effect without a switch.
- **Evidence shorthand.** IL = `experiments/improvements-impl-2026-11-28/README.md`;
  LR = `experiments/exposure-ladder-2026-12-04/README.md`;
  HP = `experiments/highlight-rebuild-perf-2026-12-04/README.md`;
  SR = `experiments/specular-subject-impl-2026-12-04/README.md` (WT);
  GS = `experiments/green-scarab-quality-2026-12-04/README.md` (WT);
  plan = `docs/proposals/2026-12-specular-subject-quality-plan.md` (WT).
  "No change" means: no commit in `ba03d60e4..HEAD` names the item, no record claims it, and
  the files it would touch are unchanged; "(grep)" means the code was also searched today.
- **Basis for "no change".** Since the survey commit, `strehl-capture` has six commits
  (`beb1009df`, `54b03cae7`, `9a193fcda`, `fa4fe316e`, `207a38fce`, `df88c0001`);
  `strehl-gpu` has one (13 lines, `15adc0df5`); `strehl-raw`, `strehl-edit`, `strehl-plugin`
  and `strehl-inference` have none; in `strehl-ui` no commit touches `develop*`, `edit-*`,
  `library*`, `engine-room*`, `export-presets.rs` or `app-export.rs`.

## Counts

| Status | Q | N | R | W | H | U | O | P | S | T | All |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| built, default on | 8 | 2 | 0 | 4 | 7 | 14 | 0 | 0 | 0 | 4 | 39 |
| built, default off | 7 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 9 |
| partly built | 7 | 4 | 0 | 3 | 7 | 4 | 0 | 1 | 1 | 2 | 29 |
| measured and rejected | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| not built | 24 | 9 | 14 | 11 | 30 | 45 | 9 | 12 | 5 | 4 | 163 |
| owner decision pending | 0 | 1 | 3 | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 7 |
| unclear | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| Rows | 47 | 18 | 17 | 19 | 46 | 63 | 10 | 14 | 7 | 10 | 251 |

Three of the `built, default on` rows (Q7, Q8, Q10) and two of the `built, default off` rows
(Q17, Q44) exist only in the uncommitted working tree. Counted from the tables below by
script after writing.

## 1. Status by item

### Q. Stack quality inside the engine

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| Q1 | The noise gate's model does not know about four-shot assembly | measured and rejected | Survey 3.9: halving the floor was worse. The per-plane-kind mismatch was later MEASURED (`q26-demoted-noise-2026-11-28`: a single-shot plane reads 2.6 to 3.2 x an assembled one) and is corrected only behind `STREHL_DEMOTED_NOISE` (off) and for rebuilt groups (N11). |
| Q2 | Alignment reports itself unusable and nobody is told | built, default on | Checks row "Alignment" against the engine's 4 px line (`beb1009df`; IL "Q29, Q2 (Checks)"). Rotation arms behind `STREHL_ALIGN_ROTATION` measured, none adopted (`q2-rotation-2026-11-28`). The alignment itself: Q7 to Q10. |
| Q3 | The lateral-colour preview folds four times fewer planes than promised | not built | IL second batch, "Not built": a byte-stability choice that waits for the harness. |
| Q4 | Coloured specks, a two-pixel mesh and blotches at glints | partly built (dark rings from restoration removed by GR1, WT; blotches traced to collapse overshoot that the hull clamp hides, not fixed; the mesh is unattributed and GR3's bisect is not run) | GS findings 3 and 6; SR "Item 4. GR1", "Not built". |
| Q5 | Restoration can vanish silently or cost a second full fold | partly built (the state is shown in Checks "Optical restoration", a stand-in fit marked for a look; feasibility from the preview's depth tap and the second fold are unchanged, see P5) | `app-station-stack.rs` `stack_checks`; the row dates from 2026-11-23 (`bb27b1ab0`), before the survey. No commit names Q5. |
| Q6 | Score placement where the merge consumes it, per frame | built, default off (`STREHL_PLACEMENT_CHECK=on` or `self`) | `16c0e874f`, `q6-placement-2026-11-28`: in-focus tiles read only 0.01 to 0.22 of a real misplacement, so it cannot replace the corner figure. Used as GA's second gate. WT adds `STREHL_PLACEMENT_CHECK_GLINTS=exclude` and GA's held-out census, which the render prints. |
| Q7 | Weight registration by where each pair is sharp | built, default on | WT only: GA, `STREHL_ALIGN_TILES=infocus` (in-focus mask, glint mask, information weights), kept only when it beats the ordinary map on a held-out census. SR "GA"; `align-infocus.rs` `enabled()`. |
| Q8 | Gradient-based sub-pixel refinement | built, default on | WT only, inside GA: weighted Lucas-Kanade per 192 px tile. The ordinary solve's ZNCC plus parabola is unchanged. SR "GA". |
| Q9 | The magnification step is about 8 % short | partly built (GA refits scale on in-focus tiles with information weights and a degree-3 model, WT; no independent truth: GA5's breathing sweep is written and not run; the ordinary solve is unchanged) | SR "GA", "Items 6, 7 and 10"; GS finding 1, "Not established". |
| Q10 | Use the commanded focus positions | built, default on | WT only, inside GA's solve (second-difference priors in commanded focus position). No remembered magnification prior (S4). SR "GA" step 4. |
| Q11 | Align on four-shot data | not built | Plan GA1: "Q11, four-shot data, is a later step". |
| Q12 | Look for a non-similarity term (journal tile residuals) | not built | No change. `q2-rotation-2026-11-28` "Left open" asks for the same tile-level look. |
| Q13 | Refused frames leave a silent focus gap | not built | No change (grep `follow-cmd.rs`, `align_cmd.rs`). |
| Q14 | Sub-gate coefficients are averaged over every frame | not built | GS2 as built keeps averaged levels a plain mean (SR "GS2"). |
| Q15 | Elect on full-resolution green | not built | No change. |
| Q16 | Clamp and report per pixel, not per plane | not built | `clamped_fraction` still has no caller outside a test and an example (grep). GS finding 3 shows what the clamp hides. |
| Q17 | A depth prior on the election | built, default off (`STREHL_FUSION=prior` or `surface`) | WT only. Gates failed on three depth maps (elytra p99 at most 3.44 against 4.0; haze up beside the legs; wing flat noise +3 to 28 %); CPU fold only. SR "GS2", "Item 3". |
| Q18 | Occlusion edges and see-through ghosting | not built | No change. |
| Q19 | Pinned samples vote like ordinary values | partly built (with highlight groups, GH1 fuses every plane so pins are replaced before the election, WT default; no censoring in the energy; nothing changes for a stack without highlight groups) | Plan section 5; SR "GH1". |
| Q20 | Glint-aware focus | not built | No change. GS finding 2 measured the glint tracks; the plan chose a surface prior instead. |
| Q21 | Per-plane flux gain | not built | The photometric gain exists on the estimator backend only (`check-defaults.py`, `STREHL_PHOTOMETRIC`). |
| Q22 | Calibrated depth-guided fusion | built, default off (`STREHL_FUSION=calibrated` or `depth`) | Unchanged since the survey. GS arms `fdepth`, `fcal`: beads drawn right, dark legs hazed, body driven below zero, CPU fold only (270 s against 34 s). |
| Q23 | Use the subject outline in the merge | not built | Premise weakened: SR "GT1" found the capture outlines are not mattes (claws and setae left out; the wing's is a region of interest). |
| Q24 | Re-commission gate 2.0 and the exponent ladder on four-shot data | not built | The harness exists (T2); no such run is recorded. |
| Q25 | Election on green only | not built | No change. |
| Q26 | Demotion is all-or-nothing | built, default on | N11 `refused` is the default (`902017bd0`). The first steps (`STREHL_DEMOTED_MEMBERS=fold`, `STREHL_DEMOTED_NOISE`) stay off and unwired: N11 did better on both measures (IL sixth batch). |
| Q27 | Groups whose members slipped a whole photosite are demoted | built, default on | N11 rebuilds them; since `15adc0df5` the capture does not retake them either (LR section 1: 42 of 67 retake requests on the 2026-11-28 wing). |
| Q28 | Residual compensation is first order on the mixed channel | partly built (refused groups are rebuilt per member at measured positions by default; passing groups keep the first-order compensation; the per-member assembly for every group, `measured`, gave no gain on a clean stack and is not offered) | `n11-measured-assembly-2026-11-29`; IL sixth batch. |
| Q29 | Count the four-shot yield | built, default on | Checks "Four-shot planes" (`beb1009df`); rebuilt planes counted since `334c37db8`. No figure before Start. |
| Q30 | Colour detail thrown away to hide a registration error | built, default off (`STREHL_CA_COMPONENTS`, `STREHL_CHROMA_FILTER=measured`) | Switches unchanged. Harness on the 2026-11-26 dragonfly: the default already holds red and blue within 0.03 px of green and the switch is worse toward the corners (IL fourth batch). One stack; no device kernel. |
| Q31 | Sensor fixed pattern | built, default off (`STREHL_SELF_FLAT`) | Unchanged: no stored per-body flat, no device multiply. Not supported together with N11 (`n11-measured-assembly-2026-11-29` "Limits"). |
| Q32 | Axial colour | not built | No change (still refused with assembly). |
| Q33 | Dust has no route on four-shot stacks | not built | No change. The f/22 guide frames now exist and nothing reads them for dust. |
| Q34 | The green pair as a per-site outlier test | not built | No change. |
| Q35 | The cutoff fit fails on glinting and dark subjects | not built | GR2 (`STREHL_RESTORE_TILES=capped`, WT) was MEASURED and failed; the scarab still runs on another stack's stored fit (36 of 200 tiles). No per-lens response. SR "GR2", "Item 4". |
| Q36 | One global kernel per channel | not built | No change. |
| Q37 | One target serves three channels | not built | No change. |
| Q38 | Measured per-channel transfer | not built | No change. |
| Q39 | Under-exposure is the largest software-adjacent loss | partly built (highlight groups now fuse on every plane: GH1, WT; the calibration's base exposure still meters the body's diffuse top, not its median, and the body sits 6.8 stops under white on the scarab: W5, N14) | `survey-cmd.rs` (`body_top` is the p99.9); GS finding 5; LR "N14". |
| Q40 | A render receipt | partly built (no receipt file, by decision; every fallback is a Checks row and `diagnostics.checks`, replayed from `render.log`) | IL fourth batch "Q40, U23"; `docs/a7cr-status.md` "The render hides what it gave up". |
| Q41 | Per-frame exposure consistency is not checked | not built | IL second batch, "Not built". |
| Q42 | A bare `strehl stack` on a four-shot folder | built, default on | `0a4659840`: prints "pixel shift : NOT ASSEMBLED". |
| Q43 | Highlight neutralisation is baked into the master | not built | No change. |
| Q44 | One decoder matrix and frame 0's white balance | built, default off (`STREHL_COLOUR_MATRIX=interpolate`) | WT, a control: the daylight matrix is about an eighth of the out-of-gamut blue; the glints' hue turns 13 degrees; a colour target decides. SR "GT3's matrix check". |
| Q45 | No noise reduction and no per-pixel variance | not built | No change. |
| Q46 | No dithering on 8-bit export | not built | No dither in `strehl-edit` or `image_out.rs` (grep); `strehl-edit` has no commit since the survey. |
| Q47 | The default tone hides the subject | built, default off (`STREHL_TONE_BODY=on`) | `b46ac58bb`, `680f52502`. The owner's look: not a default, and the ground must be black. Not wired to Develop (IL "Q47 desktop"). The ground alone is handled by GT1 (WT, default on). |

### N. New things the camera can do for the picture

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| N1 | Proof picture | built, default on | `5869d0961`; rig-verified (IL fourth batch). A button after calibration; `proof_picture` for agents. |
| N2 | Subject outline and depth prior from one frame | not built | No change. |
| N3 | Guide frames as an anchor for alignment | built, default off (`STREHL_GUIDE_ALIGN`; desktop "Align to guide frames"; capture option "Guide frames before and after") | `207a38fce`, `9557d9ab6`, `b0f5d843e`. Mixed: cross-sweep 2.95 -> 1.84 px, long-span holdout 3.63 -> 5.35 px, crops unchanged; +13.5 s on a first render (`timings-2026-11-29`). |
| N4 | Low-frequency truth from guide frames | measured and rejected | `STREHL_GUIDE_TONE` (`642299899`; off, not wired): no less glow at f/22, a haze on small bright features. Untried: f/11 to f/16, the base band alone (IL "Owed"). |
| N5 | An opacity cue for occlusion | not built | No change. |
| N6 | The dust frame | not built | No change. |
| N7 | A glint census at every depth at once | not built | No change. |
| N8 | A stopped-down guide stack | not built | No change. |
| N9 | Aperture as a plan variable | not built | The `aperture` command exists (H24) and is refused mid-run. |
| N10 | Sixteen-shot pixel shift | partly built (the host selects 16 and refuses the capture; N11 assembles a sixteen-shot lab group on member 1's grid; no bare-lens stack was shot and the refusal is not lifted) | `54b03cae7`; `worker.rs` "Sixteen-shot groups cannot be stacked yet"; `n11-measured-assembly-2026-11-29` "Loose lab groups". |
| N11 | Place every member where it was measured | built, default on | `STREHL_PIXEL_SHIFT_ASSEMBLY` unset is `refused` (`902017bd0`); desktop "Rebuild refused four-shot groups" on. `measured` (every group) is not offered. Refused highlight groups too since `15adc0df5`. |
| N12 | Lucky members | not built | No change. |
| N13 | Three tiers, not two | partly built (host, engine and desktop code are on main and the desktop is installed; the Pi host with `highlight_ladder` is not deployed and no ladder has been captured: simulator and unit tests only) | `df88c0001`, `15adc0df5`, `334c37db8`; LR "Owed". |
| N14 | A long tier for the body | owner decision pending | LR "N14 ... Not built": roughly three times the capture time, "not without the owner's choice of that cost". |
| N15 | Choose the ladder from the survey's histogram | partly built (the advice `ladder` and the desktop's histogram are built; never run on a real survey) | `15adc0df5`, `334c37db8`; LR "Owed". |
| N16 | React when a short group still pins | partly built (`highlight.react` is built and on from the desktop where the host takes it and error correction is on; never run on the rig; Pi host not deployed) | `df88c0001`; LR "N16", "Owed". |
| N17 | Read the camera's real shutter times | not built | No change; each ladder rung's ratio is measured per pair. |
| N18 | The second gain stage | not built | No change. |

### R. The rig: light, stillness, motion

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| R1 | Flash-lit pixel-shift groups | owner decision pending | Survey 14.1 ("more light or a strobe"). Nothing in the repository; H27 not built. |
| R2 | Light pulse as a global shutter | not built | No record. |
| R3 | More continuous light | owner decision pending | Survey 14.1. |
| R4 | Per-frame light meter | not built | No record. |
| R5 | Switched polarisation banks | not built | Plan GL2 proposes a by-hand circular-polariser test; not run. |
| R6 | Cross-polarised group as highlight recovery | not built | No record. |
| R7 | Direction channels | not built | No record. |
| R8 | Wing mode | not built | No record. |
| R9 | UV-induced fluorescence | not built | No record. |
| R10 | Diffusion | not built | Plan GL1 names the by-hand dome test; SR "GC, GL: owner at the rig". Not run. |
| R11 | The rigid frame | owner decision pending | Survey 14.1 ("v3 not yet confirmed"); nothing in the repository since. |
| R12 | Find the source before building | not built | SteadyShot cannot be read: no property found (`docs/pi-capture.md`). H26's A/B ruled out the pixel-shift interval. Fan, column and geophone untested. |
| R13 | Use the stillness you have | not built | None of its four parts (settle gate, lucky members, phase gate, stillness log). Nearest: slips are rebuilt, not retaken (Q27). |
| R14 | XY stage for tiles | not built | Deferred by the owner (survey 6.4). |
| R15 | Stage metrology by image | not built | Nearest: GA5's `breathing-sweep.py`, written and not run. |
| R16 | A rotation axis | not built | No record. |
| R17 | The body (A7R VI) | not built | A fact to weigh; nothing recorded. |

### W. Capture workflow and calibration

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| W1 | "Find the subject" must not depend on history | built, default on | `beb1009df`; rig-checked (IL "W1"). |
| W2 | Held values can contradict measured ones, silently | built, default on | `beb1009df`: measured ends used, mark moves sent headless, Start blocked when the marks miss the subject; review card `edc1160f5`. |
| W3 | Stopping a pass leaves the camera in single-shot mode | built, default on | `beb1009df` (`four_owed`); rig-checked. |
| W4 | The pass took 8 min 42 s against "about 5 minutes" | partly built (the button's time is honest and H1 is fixed; no estimate from the sweep's range, no time left; H3 not built) | IL "U12", "H3"; `capture-measure.rs` `doing()`. |
| W5 | The exposure advice meters the top 0.1 % | partly built (N15 adds middle shutters for sites over the clip, itself unrun on the rig; the body's median is still not metered: N14) | LR "N15", "N14". |
| W6 | Tilt advice | not built | No change (grep). |
| W7 | A draft stack before the real one | not built | No change. |
| W8 | Effort where the picture is | not built | No change. |
| W8b | The calibration's survey is stacked as if it were a capture | built, default on | `beb1009df`: `capture_kind: "survey"`; rig-checked. |
| W9 | Remember the staging | not built | W1 compares sharp tiles at the lens's position, not a kept frame. |
| W10 | One exposure adviser | not built | The advice is now offered three ways (LR "N15"); `UseAdvice` still carries no ISO (`capture-plan.rs`). |
| W11 | The proof plane reports less than specified | not built | `ProofResult`'s fields are unchanged (`capture-measure.rs`). |
| W12 | Staleness causes | not built | Still two causes, outline changed and light settling (`capture-workspace.rs`). |
| W13 | Missing calibration actions | partly built ("Search the whole travel" is built and rig-checked; exposure-only recalibration is not; a shorter group for pinned short frames exists only at capture time, N16) | IL "W13". |
| W14 | Self-stopping capture and coverage advice | not built | No change. |
| W15 | The re-shoot loop's remainder | not built | No change. |
| W16 | Test runs steal "latest capture" and stay on disk | not built | No change. |
| W17 | Subject outline tools | not built | No change. SR "GT1" documents how far today's outlines are from the subject. |
| W18 | The calibration has met two stagings of one subject | unclear | W1, W13, W2 and W3 were rig-checked on the wing only (IL). A green scarab was captured in December (GS), but no record says how its calibration went or which of the spec's remaining gates were run. |

### H. Camera driver, capture host and transfer

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| H1 | Every shutter change waits for the upload queue | built, default on | `beb1009df`; ABBA on the rig: 0.27 s against 1.0 to 1.4 s (IL sixth batch). |
| H2 | Pre-move the lens during the highlight group | built, default on | `beb1009df`; same ABBA: runs 5.5 to 7.0 % shorter. |
| H3 | Survey in two passes, not alternating shutters | not built | IL "H3": about 20 s per calibration, "Small beside its cost." |
| H4 | Fetch the last RAW during the next group's first exposure | not built | No change. |
| H5 | Verdict polling, journal fsyncs and hashing off the path to the shutter | not built | No change (`journal.rs` still syncs per event). |
| H6 | Live view is capped by three stacked polling loops | not built | The 120, 160 and 200 ms loops are still there (`worker.rs`, `remote.rs`). |
| H7 | Wired Ethernet to the Pi | owner decision pending | Survey 14.1; `docs/a7cr-status.md` still says Wi-Fi. |
| H8 | 16 KiB command limit | not built | `remote.rs`: `DefaultBodyLimit::max(16 * 1024)`. |
| H9 | A stale plan is not guarded | partly built (the desktop blocks Start when the marks miss a measured subject or the lens stands far from them; there is no look at Start, and the host still accepts any plan from another client) | `beb1009df` (`marks_blocker`); IL "W2". |
| H10 | The lens position is lost at every camera power cycle | built, default on | `beb1009df` (`lens-position.json`); rig: back at 58,000 in 8.9 s. |
| H11 | Continue an interrupted stack | not built | No change. |
| H12 | A stalled pre-move becomes an uncertain-exposure fault | not built | No change. |
| H13 | A network blip aborts the run | not built | No change. |
| H14 | One missed verdict turns error correction off for the run | not built | No change (`VERDICT_WAIT` 15 s; the desktop README documents the behaviour). |
| H15 | Stopping the service kills the bridge mid-operation | not built | No change; no unit file was touched. |
| H16 | The controller should own the exposure and the shot mode | partly built (base shutter restored on every exit of a run with highlight groups; four-shot restored after a stopped pass; file type and drive mode set at connect, H30; the host still does not keep or re-apply the intended ISO, shutter, aperture and shot count) | `beb1009df` (IL "C5", "W3"), `54b03cae7`. |
| H17 | Persist controller settings | not built | `docs/a7cr-status.md`: error correction "not persisted on the Pi"; no change since. |
| H18 | Stop should stop | partly built (stopping a calibration stops the host's survey in about 2 s; Stop and Pause in a stack still wait for the whole group; no camera cancel) | `beb1009df`; IL "W3, H18". |
| H19 | Automatic reconnect when idle; a watchdog | not built | No change. |
| H20 | An in-app way out of lost-RAW intents | not built | No change. |
| H21 | Connect without the PC | not built | No change. |
| H22 | Say why the receiver refused; admit stacks by observed size | not built | Refusals still answer 503 (`receiver.rs`). |
| H22b | Commands accepted and not carried out | partly built (hardening only: the worker carries out the command it was sent; the drops were not reproduced and their cause is open) | IL "H22b", "Owed". |
| H23 | Possible races reported by the review | not built | Not investigated. One neighbouring fix: a highlight group's verdict no longer makes the receiver refuse a batch (`334c37db8`). |
| H24 | Aperture over the tether | built, default on | `54b03cae7`; rig-checked (f/8, f/5.6 read back; f/12 refused). |
| H25 | Sixteen-shot accepted over the tether | built, default on | `54b03cae7`: selectable in bridge and controller; a capture at sixteen is refused (N10). |
| H26 | Pixel-shift interval | measured and rejected | `fa4fe316e`: the `pixel_shift_interval` command exists; a 3 s interval was no better (0 and 0 of 24 groups passed) and 64 % slower; shortest stays. Open from the same runs: yield fell over 25 minutes. |
| H27 | Flash mode and compensation | not built | No change (grep `ptp.rs`). |
| H28 | In-camera focus bracket | not built | No change. |
| H29 | Read and record what is never read | partly built (body firmware and lens name in every status, Pi stores keyed by lens; serial not done; no property found for SteadyShot or shutter type; white balance not done; the desktop's lens memory and the cutoff store are unkeyed) | `fa4fe316e`; IL fourth batch. |
| H30 | Set file type, compression and drive mode at connect | built, default on | `54b03cae7`. Not exercised on the rig (the body already had the values). |
| H31 | A `dump` command in the product bridge | built, default on | `54b03cae7`: `GET /api/camera-properties`, 428 properties. |
| H32 | Host-plus-card destination | not built | No change. |
| H33 | Sony's notice on PTP 2 commands | not built | No record of the check. |
| H34 | Warm-up by measurement; say when the light came on | not built | No `on_since` (grep); host default 5 s, desktop waits a fixed 150 s. |
| H35 | Keep the light warm between captures | partly built (`start` takes `keep_power_on`, used around guide frames only; no keep-warm between captures and no `wake / keep / off` choice) | `207a38fce`. |
| H36 | Optional and other plugs; a by-hand light | not built | `power.rs` unchanged. |
| H37 | The Pi's 40-pin header is unused | not built | No change. |
| H38 | Write the bridge protocol down; a capabilities object | not built | Capability flags were added one by one (`aperture`, `sixteen_shot`, `survey_kind`, `start_keep_power`, `highlight_ladder`); no document, no object. |
| H39 | A focuser seam | not built | No change. |
| H40 | Tile index, light set and flash power as manifest fields | not built | No change; the ladder's rungs are still shutter tiers. |
| H41 | Build identity over HTTP, a health block, a diagnostics bundle | not built | No build identity in the host's API (grep `remote.rs`, `backend.rs`). |
| H42 | One tracked deploy for both sides | not built | Deploys still run from experiment scripts (`rig/deploy.py`, backup and rollback). |
| H43 | A scripted-camera test of a whole run; `--self-test` | not built | Simulator unit tests grew (ladder, reaction, survey kind); no whole-run script with stalls and partial groups, no `--self-test` (grep). |
| H44 | Security | not built | `docs/pi-capture.md` still has plug authentication disabled; no change. |
| H45 | Stale capture documents | partly built (the statements the survey named were fixed; `docs/native-capture.md` is untouched since 2026-11-24 and the desktop README still describes on-the-spot retakes; nothing describes guide frames, the ladder or the reaction for the owner) | `d29b72f18`, `fa4fe316e`; `git log -- docs/native-capture.md`. |

### U. Desktop

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| U1 | In-flight "started HH:MM" shows the current time | built, default on | `beb1009df`. |
| U2 | Start is live during the calibration pass; bare Enter starts | built, default on | `beb1009df`: blocked during pass and proof; Ctrl+Enter. |
| U3 | A dead control and three dead lenses on Stack | built, default on | `beb1009df`: compare control removed, lenses without evidence drawn disabled, check count fixed. Keys 3 to 5 stay bound and the desktop README still lists five lenses. |
| U4 | Export history table overlaps | built, default on | `beb1009df`. |
| U5 | Collisions at 1280 x 800 | not built | Not in IL's lists; no commit names it. |
| U6 | The Live View panel covers the subject box's handle | not built | Not in IL's lists; no commit names it. |
| U7 | Offline Calibrate note blames the host | built, default on | `beb1009df`. |
| U8 | The calibrated inspector overflows | built, default on | `edc1160f5`: the readout rows fold under the review card. |
| U9 | AVIF exports show blank tiles | built, default on | `beb1009df`: tiles show their version. |
| U10 | Wrong or stale words | built, default on | `beb1009df`; host words `fa4fe316e`. |
| U11 | One review-and-accept card after calibration | built, default on | `edc1160f5`; `accept_calibration`. Verified offscreen on a fixture. |
| U12 | Calibration progress with named stages and time left | partly built (stages named and the idle note says 8 to 10 minutes; no time left and no value shown as each stage ends) | `0a4659840`; `capture-measure.rs` `doing()`. IL: "Compiles; not screenshotted". |
| U13 | A real Connect control and a by-hand line | not built | The plain "Connect" button predates the survey (blame `543561c95`); only the LAN placeholder changed (U10). |
| U14 | A finished capture says what happened next | built, default on | `21028fe1b` (the Next line). Not listed in IL's tables. |
| U15 | Focus units only | not built | No micrometre in `capture-*.rs` (grep). |
| U16 | The lens toolbar is one flat row | not built | No change. |
| U17 | Tell me when it is done | partly built (taskbar flash when a render or a stack capture ends in the background; no toast, taskbar progress, chime, webhook or phone notice) | `42a0e73bd` (`attention.rs`). Not listed in IL's tables. |
| U18 | Glance should use the window | not built | No change. |
| U19 | Capture presets and a views checklist | not built | No change. |
| U20 | Ghost of the last hero; a Dust lens | not built | No change. |
| U21 | Caps links look like caps labels | not built | No change. |
| U22 | Checks that act | not built | Rows carry marks; none acts (`app-station-stack.rs`). |
| U23 | Show what the engine quietly gave up | built, default on | `beb1009df`, `edc1160f5`, `334c37db8`. The restoration and highlight rows predate the survey (2026-11-23, 2026-11-27). GU1's new facts are engine-side only (WT). |
| U24 | Compare two renders | not built | The dead compare control was removed (U3). |
| U25 | Leave planes out | not built | No change. |
| U26 | Quick look | not built | No change. |
| U27 | Recipe panel | partly built (two engine options added, each with its cost in the hover: "Rebuild refused four-shot groups" and "Align to guide frames"; the section 4 switches are still unreachable from the desktop and the panel is not rebuilt) | `f837bf1b4`, `99c488562`, `b0f5d843e`. |
| U28 | Filmstrip | not built | No change. |
| U29 | Activity log is empty for a saved render | built, default on | `edc1160f5`. |
| U30 | Engine room | not built | No commit touches `engine-room*`. |
| U31 | Tool keys and sliders | not built | No commit touches `develop*` since the survey. |
| U32 | Histogram and clipping | not built | Same. |
| U33 | Detail by size | not built | Same. |
| U34 | Tone and colour for iridescent subjects | not built | Same. |
| U35 | Depth-aware retouch | not built | Same; O1's map is not read by the desktop. |
| U36 | Find dust | not built | Same. |
| U37 | Backdrop to a clean ground | partly built (Develop's Backdrop gains a measured ground key to black, seeded on first open, WT; white, grey and gradient grounds and the defringe are not built; the capture outline proved unusable as a matte) | `experiments/specular-subject-impl-2026-12-04/gt1-develop.md` (WT). |
| U38 | Crop: aspect, rotate, flip, straighten | not built | Same as U31. |
| U39 | Versions | not built | Same. |
| U40 | Measure and annotate | not built | Same. |
| U41 | Match the views | not built | Same. |
| U42 | Destination below the fold; size as a drag-number | not built | `export-station.rs` changed for U4 and U9 only. |
| U43 | Encoder effort hides its price | not built | No change. |
| U44 | Name tokens | not built | Tokens are still `{subject} {view} {preset} {date}` (`export-presets.rs`). |
| U45 | Capture facts in metadata | not built | No change. |
| U46 | Batch export from a Library selection | not built | No change. |
| U47 | New outputs | not built | See O1 to O8. |
| U48 | Print targets | not built | No change. |
| U49 | Empty states | not built | No commit touches `library*`. |
| U50 | Stack rows cannot be told apart | not built | Same. |
| U51 | Optics profiles and specimen metadata | not built | Same. |
| U52 | Storage sheet | not built | Same. |
| U53 | Picks, marks, sorting, a light table | not built | Same. |
| U54 | Back up or move the library; "Missing files" | not built | Same. |
| U55 | Window state is not kept | built, default on | `edc1160f5`: place, size, maximised. Zoom per station is not kept; not exercised in a real window. |
| U56 | Keys | not built | No Ctrl+1 to 5 and no `?` sheet (grep). |
| U57 | Preferences holds six settings | not built | No change beyond U55's saved place. |
| U58 | About and diagnostics; a panic hook | not built | No `set_hook`, no About (grep). |
| U59 | One vocabulary | not built | Single words were fixed under U10; no glossary, no sweep. |
| U60 | Try the studio without a rig | not built | No change. |
| U61 | Station-scoped undo; undo for the capture plan | not built | No change. |
| U62 | Agent interface | not built | The named gaps remain. Commands were added: `accept_calibration`, `proof_picture`, `search_whole_travel`, `start_capture` with `guide_frames`, `set_settings` `rebuild_refused_groups` and `guide_align`, `diagnostics.checks`. |
| U63 | Smoothness has no end-to-end measure | built, default on | `34c3df1ca`, `69ead9e31`; ABBA, Stack station and real-window runs pass (`timings-2026-11-29`). The three known spike classes are not reproduced. |

### O. New products of a stack

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| O1 | Depth map with confidence, as a first-class output | built, default off (`STREHL_DEPTH_MAP=on`) | `0a4659840`: writes the map a restored render already measures (8 plane px cells) as TIFF and JSON. CLI only (the desktop strips `STREHL_*`); nothing reads it; no in-fold depth and spread sums. |
| O2 | Calibrated depth | not built | No change. |
| O3 | Stereo, anaglyph and rocking views | not built | No change (grep). |
| O4 | Focus-through and stack-build clips | not built | No change. |
| O5 | Two-layer output for membranes | not built | No change. SR "GS2" shows the wing's two layers breaking a one-depth prior. |
| O6 | Deep-zoom publishing | not built | No change. |
| O7 | HDR stills that travel (gain-map JPEG) | not built | No change (grep). |
| O8 | A plate | not built | No change. |
| O9 | The capture recipe as provenance | not built | No change. |
| O10 | Print sizing from measured sharpness | not built | No change. |

### P. Engine performance and memory

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| P1 | The quality switches have no fast route | not built | `strehl-gpu` has one 13-line commit since the survey (the ladder's variance). |
| P2 | Group checks on the device | not built | No change. Nearest: member fields are journalled (`cad5d4a57`). |
| P3 | The receiver runs `follow` for runs nobody watches | not built | No change (`receiver.rs`). |
| P3b | Highlight fusion is the largest stage of a fused render | partly built (the timer is explained; each companion is decoded once and planning moved off the fold thread: s29 46.6 -> 34.2 s; decoding only the tiles near pins, or a stored highlight patch, is not built; rebuilding refused highlight groups later added about 15 s, accepted by the owner) | `1b065720f`, `67c82896e`, `fusion-perf-2026-11-29`, HP. |
| P4 | Cache the lateral-colour residual | not built | `--reuse-ca-from` exists since 2026-11-21 for region-only repair only; an ordinary render still runs the preview pass. |
| P5 | A second full fold when restoration finds no depth | not built | No change. |
| P6 | A draft tier | not built | No change. |
| P7 | Region re-render as a general tool | not built | No change. |
| P8 | Memory | not built | No change. |
| P9 | Device robustness | not built | No change in `strehl-gpu`. |
| P10 | The fold is memory-bandwidth bound and SIMD is patchy | not built | AVX-512 copies were added to N11's assembly only (`902017bd0`). |
| P11 | Confidence-map and focus-evidence passes | not built | No change. |
| P12 | Unmeasured host options | not built | No change. |
| P13 | Storage | owner decision pending | Survey 14.1 (thinning, trimming, compact). New cache users since: the group fields journal (`cad5d4a57`) and the in-focus survey journal (WT). |

### S. Other cameras, lenses and rigs

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| S1 | Profiles as files, then Dark and Bright in the engine | not built | The Setup page is not started; the witness's photon-transfer bins are still "for reports only" (`pixel-shift-cmd.rs`). |
| S2 | White level from the measured clip | owner decision pending | Survey 14.1 (Setup decision 3); `strehl-raw` has no commit since. |
| S3 | Optics identity everywhere | partly built (the Pi's `lens-travel.json` and `lens-position.json` are keyed by lens name; the desktop's lens memory and the engine's cutoff store are not; no aperture or body key) | `fa4fe316e`; `docs/a7cr-status.md` "Optics identity". |
| S4 | Scale as a measured property | not built | No change. |
| S5 | Other makers' RAW | not built | `strehl-raw` unchanged. |
| S6 | A second base ISO | not built | No change. |
| S7 | GPU and platform portability | not built | No change. |

### T. Tests, tooling and process

| id | Title | Status | Evidence |
| --- | --- | --- | --- |
| T1 | CI does not test the engine | built, default on | `9a193fcda`: core and capture suites and an examples build. READ, not run: the example `native-cfa-develop` builds `Tone` without the `body` field that `b46ac58bb` added the same day, so the examples job cannot pass at HEAD (SR "Checks run" says the same). IL: "not yet run on GitHub". |
| T2 | A second-subject harness | built, default on | `0a4659840`, `9cc086829`: `scripts/second-subject.py`; run on the 2026-11-26 dragonfly and both wings. |
| T3 | The leaking test | built, default on | `beb1009df`. Today: 44 `independent-input-*` folders, all holding tracked files. |
| T4 | The switch ratchet is failing unrecorded | built, default on | `1a54b6c5d`. Run today: 267 switches, 0 undeclared, exit 1 on `STREHL_RESTORE` alone (kept open by its own note). |
| T5 | Stale documents | partly built (`docs/a7cr-status.md` written and README and ARCHITECTURE corrected on 2026-11-28; the status page was last touched that day and is behind again; STATUS, OWNER-ACTIONS, the ledger's close-out and a captures-needed list are untouched) | `d29b72f18`, `5364f1af0`. |
| T6 | Evidence outside the repository | partly built (records since 2026-11-28 keep their scripts, `arms.jsonl` and result text in the experiment folder; older evidence in `outputs/` and `C:/strehl-scratch/` was not moved) | `git ls-files experiments/timings-2026-11-29`, `experiments/exposure-ladder-2026-12-04`. |
| T7 | Independent review backlog | not built | Every record since still says author-run, not independently reviewed. |
| T8 | Process-global render state; an experimental device tier | not built | No change. |
| T9 | Unreachable code to decide about | not built | `strehl-inference` and `strehl-plugin` have no commit since. |
| T10 | Release | not built | No change. |

## 2. Most consequential items still open

My judgement, ranked by what each would change for a finished picture or an evening at the
rig. "Depends on" names what blocks it.

1. **R11 and R1 or R3 (rigid frame; flash or more light).** Still the measured limits: on the
   2026-11-29 wing 106 of 216 groups were refused, and in the H26 runs at one lens position
   the shortest-interval arm passed 8 of 24 groups in the first run and 0 of 24 in the next
   ("both arms got worse over the 25 minutes (cause not found)"). N11 now salvages the
   groups; it does not stop the sway or add light. Depends on: the owner (purchases, the
   frame's build), then H27, Q21 and H40 for flash.
2. **R10 (a dome), with the plan's GL1 and GL2.** The specular plan puts the cause of the
   scarab's defects upstream of software: two small lamps on a mirror-like cuticle. A paper
   dome is ten minutes by hand and has not been tried. Depends on: the owner at the rig.
3. **N13, N15, N16 on the rig.** The ladder and the reaction are built and installed on the
   PC and have never met a camera; the iridescent bands they are for are the picture on the
   wing. Depends on: the Pi switched on, the host `df88c0001` deployed, one calibration and
   one short stack, rule 51 arms.
4. **Q39, W5, N14 (the body's exposure).** The scarab's body sits 6.8 stops under white (GS)
   and the wing's median site at half a per cent of full scale at 2.5 s (survey N14). The
   advice still meters the top. Depends on: the owner's choice of a long tier's cost, or
   item 1.
5. **Q47 and the plan's GT2 (tone that shows the body; a Glints dial).** The default
   photograph of both subjects is still glare on black; the owner refused the global lift
   because of the ground, and the ground is now keyed. No body placement exists in Develop.
   Depends on: the body curve in the edit recipe, the owner's look.
6. **Q17, Q14, Q20 (a surface-aware merge).** Glints are drawn at the wrong depth (21 % of
   wing-case pixels more than 7 planes off the surface). The prior failed its gates on three
   depth maps. Depends on: a different use of the map (plan GS3, GS4) and a second specular
   subject.
7. **Q16 and Q4's mesh.** The collapse overshoots around glints and the per-plane clamp
   hides it; the two-pixel mesh survives every switch tried. Depends on: GR3's bisect (one
   tile, no rig).
8. **Q35 (the lens's response measured once).** The scarab still restores from another
   stack's cutoffs with 36 of 200 tiles usable, and GR2 failed. Depends on: a slide sitting
   per lens (the Setup page's "Detail"), a store keyed by lens (S3).
9. **Q9 with GA5 (an independent magnification truth).** GA's gates pass and its scale track
   reads 79 to 92 ppm a plane where the ordinary map runs -31 to +135 (SR), but both are
   fits to the same stack: nothing independent says what the lens does. Depends on: the
   breathing sweep on the rig (script written, not run).
10. **P1 (device kernels) with Q22, Q30, Q31.** Three measured quality levers remain
    command-line only; under rule 51 none can ship from the CPU route. Q30's premise also
    needs a verdict: on the dragonfly the default already registers red and blue. Depends
    on: harness runs on the scarab, then the kernels.
11. **O1 as a product (O2, O3, U35, P11).** The depth map is written only by a CLI switch
    the desktop strips; nothing downstream exists. Depends on: in-fold sums or the existing
    map wired to the desktop.
12. **U24, U25, U22 (compare renders, leave planes out, checks that act).** The survey's
    top desktop requests; none built, and every new default (N11, GA, GH1, GR1) makes
    "compare with the render before" more needed. Depends on: nothing.
13. **U51, S4, U15, U40 (optics profiles, measured scale, micrometres, scale bar).** None
    built. Depends on: the Setup decisions, a slide sitting.
14. **The Setup page (S1, S2, S5).** Specified, nothing built, seven owner decisions open.
    Depends on: the owner.
15. **H11, H14, H17, H19 (long-capture robustness).** A fault still ends a 48-minute run, a
    missed verdict still turns error correction off silently, settings still reset on a
    host restart. Depends on: nothing.
16. **H6 (live view at 5.6 to 6.0 frames a second through the host).** Bounds the sweep, the
    stillness check and any settle gate (R13). Depends on: nothing.
17. **W7, P6, U26 (a draft before the long capture and the long render).** Not built; with
    the working tree's defaults a later render is about 37 s (scarab) and 61 s (wing) on
    the GPU fold and a closing render 11 to 13 s more (SR). Depends on: a proxy fold.
18. **W14 and W8 (stop when the subject is covered; effort where the picture is).** The
    largest capture-time and disk saving on record; not built. Depends on: variable-step
    plans keeping highlight groups.
19. **H22b (commands accepted and not carried out).** Cause unknown; the fix on record is
    hardening only. Depends on: a reproduction with two clients.
20. **T7 (independent review) and a second specular subject.** Every default flipped since
    the survey (N11, highlight rebuild, GA, GH1, GT1, GR1) rests on author-run measurements
    of a handful of stacks (the dragonfly, the wing, one scarab). Depends on: a reviewer; a
    capture.
21. **T1 and T5 (CI and the status page).** By reading, the examples job cannot compile at
    HEAD, and the one-page status is a week behind the default changes above. Depends on:
    nothing.
22. **N10 (sixteen shots on the bare lens).** The engine side exists for a lab group; the
    host refuses the capture; one stack with the converter off decides "tiling without a
    stage". Depends on: the owner removing the converter; lifting the refusal.
23. **H44 (security).** The plugs still run with authentication disabled
    (`docs/pi-capture.md`). Depends on: nothing.
24. **P9 and P8 (device errors; memory).** `.expect(...)` on device results and the survey's
    21 to 30 GB peak remain (SR records a process peak working set of 22.3 to 22.7 GB)
    while more work moves onto the render. Depends on: nothing.
25. **Q33 and N6 (dust).** No route on four-shot stacks, and the f/22 guide frames that
    make dust visible are already being captured. Depends on: a consumer for the guide
    frames.

## 3. Things built since 2026-11-28 that were not in the November list

### Committed on main

| What | State | Open issues as recorded |
| --- | --- | --- |
| Guide-frame capture: "Guide frames before and after", `guide/guide.json` (`strehl-guide-v1`), host `start` with `keep_power_on` (`207a38fce`, `e4f361c75`) | Built, option off; rig-verified; a 216-plane dataset with 14 guide frames kept on D: | Only N3 (off) reads them; N4 failed at f/22. |
| Slips the assembly rebuilds are not retaken (`assembly_rebuilds`, `Verdict::Rebuilt`; `15adc0df5`, `334c37db8`) | Built, default on with N11's default; installed | A slipped group has no witness, so motion inside a slipped member is not seen at capture (LR section 1). Measured on recorded groups, not on a live capture. |
| Refused highlight groups rebuilt (`rebuild_companion`; `15adc0df5`) | Built, default on; installed; +15 s a GPU render on s28 and s29, accepted by the owner 2026-12-04 | Judged by crops only: "an instrument for the rebuilt highlight groups beyond the crops" is owed (LR "Owed"). |
| Assembly and fusion speed-ups: parallel strips, row plans, AVX-512 copies (`STREHL_NO_WIDE_VECTORS`), group fields journal, companion cache by need, `STREHL_HIGHLIGHT_WARM`, strip stencil memo and lanes (`cbc14ce56` to `902017bd0`, `67c82896e`, `30bf93f5e`) | Built; pixels identical on every arm | What remains is in section 4 (fusion, rebuild cost). A rebuild pool of its own deadlocked and was dropped (HP). |
| Per-frame noise for demoted planes (`STREHL_DEMOTED_NOISE`) and the extended `STREHL_PYRAMID_WEIGHT_DUMP` (`484d25294`) | Built, default off, not wired | Costs 10 to 35 % S/N where a demoted plane is in focus; does not combine with `STREHL_DEMOTED_MEMBERS`; superseded by N11. |
| `strehl align` aligns member 1 per plane on a four-shot folder; `STREHL_ALIGN_EDGES_OUT` (`1d5b13df1`) | Built | `strehl align` does not run the in-focus solve (SR "Not built"). |
| Harness: red and blue against green (`9cc086829`) | Built | Reads small values about 14 % low; one stack. |
| Ground placed at black under `STREHL_TONE_BODY` (`680f52502`) | Built, default off | Only with the body switch; superseded for the default by GT1 (WT). |
| Highlight verdict relay fix: a tier name as a verdict made the receiver refuse a whole batch (`334c37db8`) | Built; installed | "no capture shows it having happened" (LR). |
| Offscreen readiness for a reopened render (`69ead9e31`); `--input-script`, `--frame-trace` | Built | None recorded. |
| `docs/a7cr-status.md` (`d29b72f18`) | Written 2026-11-28 | Not updated since (section 5). |

### Uncommitted working tree (the specular-subject lane; read from its record, not verified by running)

| What | State | Open issues as recorded |
| --- | --- | --- |
| GA: alignment on in-focus tiles with a held-out census (`STREHL_ALIGN_TILES`), survey journal written by `strehl follow` | Built, default on; gates met on the scarab and the 2026-11-28 wing (census span 4: 0.29 against 0.45 px; 0.17 against 0.30) | Closing render +11 s (scarab), +13 s (wing), accepted "for now"; GA5 not run; frame 14 reads 3.6 to 5.0 px rms in every arm; one scarab and one wing. |
| GH1: a shift for every highlight plane (`STREHL_HIGHLIGHT_SHIFT`) | Built, default on; 182 of 182 planes fused (was 94); +4.6 s scarab, +1.0 s wing | The placement rise was shown to be the instrument (glints in its tiles). The hand-over gate on borrowed pairs is not built. |
| GH3: a warning and `STREHL_HIGHLIGHT_CEILING=guarded` | Built, control | A per-pixel ceiling is not built: no stack exercises it. GH2 not built: its premise was refuted (about 8 % more noise, not 16 x). |
| GT1: the ground keyed to black in the writer (`STREHL_TONE_GROUND`) | Built, default on for a dark ground covering 10 % or more of the frame | Isolated dust and hot specks above the key stay; flare beside the subject is not keyed. |
| GT1 in Develop: a measured, editable ground key (`BackdropKey::Ground`) | Built; seeded when a master has no sidecar | Three owner decisions (seeding scope, persist on open, feather); settle time and a real-window run not measured; an unexplained 3.4 to 4.1 ms GPU stage in the key-off drag (`gt1-develop.md`). |
| GR1: glints carried around restoration (`STREHL_RESTORE_GLINTS`, cap 4) | Built, default on since the third round; about +0.3 s | Cap chosen on one scarab and one wing; the scarab's cutoff is still another stack's fit. |
| GR2: glinting tiles in the response (`STREHL_RESTORE_TILES=capped`) | Built; gates failed; "do not use" | The wing loses its own cutoff fit. |
| GS1 and GS2: surface map and prior (`STREHL_FUSION=surface`, `prior`, `STREHL_FUSION_PRIOR_CAP`) | Built; gates failed; controls only; CPU fold | See Q17. GS3, GS4 and GR3 not built. |
| GT3's matrix check (`STREHL_COLOUR_MATRIX=interpolate`) | Built, control, off | A colour target under the rig's lamps decides. |
| `STREHL_PLACEMENT_CHECK_GLINTS=exclude`; `STREHL_ALIGN_CENSUS_PLANT`; `STREHL_ALIGN_INFOCUS_FLOOR` | Built, diagnostics | None recorded. |
| GU1, engine side: new `STREHL_UI_PROGRESS` facts (census, restoration tiles and glints, highlight ceiling) | Built | The desktop rows are not built (no change in `pipeline.rs`, `app-station-stack.rs`). |
| Develop targets for the smoothness harness (`--route develop`) | Built | None recorded. |

## 4. Open issues and owed work recorded in the logs

**Improvements log (IL "Owed" and its batch notes)**

- N11's own owed items: the 2026-11-28 harness arm, the clean-stack half-stack difference, a
  second subject. (The field plausibility cap was tried on 2026-12-04 and dropped: LR.)
- Highlight fusion's cost: "companion uploads and the reference stage remain".
- N4 at f/22 "does not do what it was for"; a sweep at f/11 to f/16 or the base band alone
  are the next trials.
- Q47 in the desktop "needs the body curve in the edit recipe, and the owner's look".
- H22b's real cause: "no path was found that accepts a command and drops it".
- "Why four-shot yield fell over 25 minutes at one position (H26 runs)."
- T1: "The workflow parses; not yet run on GitHub."
- H30: "The connect-time settings were not exercised." U55: "Not exercised in a real
  window." U12: "Compiles; not screenshotted."
- Q26 step 1: "One subject; CPU fold and timings not run." 13 `strehl-cli` lib tests (M194f,
  M194g) fail without root-supplied fixtures.
- U63 (`experiments/u63-smoothness-harness-2026-11-28/README.md`): "The three known spike
  classes are not yet reproduced" (start of a long render, the
  zoomed plane view on real RAWs, after a large export).

**Exposure ladder and highlight rebuild (LR, HP)**

- "The rig. A calibration with the ladder advice on a real survey; a short stack with a two-
  or three-shutter ladder and the reaction on; its render with the ladder against
  `STREHL_HIGHLIGHT_LADDER=off`, rule 51's arms on it, and the noise of the sites just over
  the base's clip each way. Then install the Pi host (the ladder, the reaction) and the
  desktop."
- "An instrument for the rebuilt highlight groups beyond the crops (a half-stack read on
  glint tiles)." "Independent review."
- ARGUED only: a shorter rung's variance is underestimated by the rungs' ratio, "harmless at
  glints".
- Rebuild cost, not done by the owner's decision: keep the preview pass's rebuilt companions
  (about 6 GB), keep rebuilt groups on disk (about 480 MB a group), rebuild on the GPU.
- `cargo test -p strehl-cli --lib`: 8 failures that need private harness variables;
  `cargo clippy --all-targets -D warnings` fails at HEAD on other files; fmt drift in other
  files (HP "Checks").

**N11, fusion, Q2, Q6 records**

- N11 "Limits and open items": swayed members carry up to 1.2 x an assembled plane's noise
  (a flatter near weight is worth testing); the per-frame variance scale is a scalar that
  cannot carry the stencils' spectral shape; pinned areas grow by up to about two photosites
  before fusion; `STREHL_SELF_FLAT` with N11 "is not supported (not refused either)";
  multi-pass sessions stay gated.
- Fusion (`fusion-perf-2026-11-29` "What remains"): companion decodes are irreducible while
  the blend reads assembled companions; not done: uploading only the companion rows near
  bright tiles, a planner off the decoders' critical path, the preview pass's 27 companions.
- Q2 "Left open": score per-frame placement for the free and constrained maps; find what
  makes the measured rotation rate turn (a tile-level look, Q7 and Q12); give the wing a
  long-span held-out figure.
- Q6: the in-focus residual against the merged result reads short by self-inclusion; "a
  reference without the frame (half-stacks, leave-one-out) is the next step".

**Specular lane (SR, WT), after its third round**

- Owner's decisions of 2026-12-05: GA's tile-pass cost accepted for now; GT1 measured in
  Develop, not baked; "install only once this list is done". Nothing is committed.
- Not done: GA5 (the rig controller did not answer on 2026-12-05); GA's tile pass at capture
  time (deferred); a second specular subject; GC and GL (owner at the rig); GS3, GS4, GR3;
  GT2 and the rest of GT3 (soft knee, the CLI's wide-gamut output); the desktop side of GU.
- Unexplained: frame 14 at 3.6 to 5.0 px rms in every arm; with fusion off, 5.8 M
  dark-ground pixels of a one-plane render differ by about 1.7 % of their level; the
  two-pixel mesh on bright defocused glare.
- The scarab's cutoff is still another stack's stored fit, 36 of 200 tiles usable (SR line
  499).
- The investigation's controls not run (GS): no synthetic plant, no flat-ROI control, no
  second subject, no null for the glint tracker.
- The plan's six decisions for the owner (section 13): build order, body-placed tone as the
  default, a short group on every plane for specular subjects, the dome and the 3-D glasses,
  wide-gamut defaults, an optional stopped-down sweep.

**Standing from the status page (`docs/a7cr-status.md`)**

- The host's default warm-up is 5 s; the lamp needs about 150 to 167 s to settle (H34).
- The desktop's lens memory and the engine's cutoff store carry no lens, converter, aperture
  or body key (S3).

## 5. Document claims the code or tree contradicts

1. **CI examples (T1).** IL third batch: "Four examples that stopped compiling build again";
   CI builds every CLI example. `native-cfa-develop.rs` builds `image_out::Tone` with four
   fields; `Tone` has had a fifth, `body`, since `b46ac58bb` (same day). READ, not compiled.
2. **Installed desktop.** LR "Owed" still lists installing the desktop, and IL's last
   recorded install is `desktop-12d12ac35e727f88`; the machine's package manifest reads
   `desktop-4c24c220cf1a732c`, 2026-12-04 16:24. No repository document records it.
3. **The plan's status table** (2026-12-04) is behind SR's third round: it lists GH1's
   placement rise as open (explained as the instrument), GT1 as "not yet the desktop's
   Develop" (built), and "Others: not built" (GR1 is built and the default; GS1, GH3 and the
   matrix control are built).
4. **SR points to `gt2-gt3-gu.md`**, which is not in the folder. No Glints dial, soft knee
   or census row exists in the working tree (grep `strehl-edit`, `develop-station.rs`,
   `pipeline.rs`).
5. **"Display P3 / Rec.2020 export" is listed as unbuilt (plan GT3, SR next work 8).** The
   desktop's Export has had Display P3 and Rec.2020 output spaces with ICC profiles since
   2026-10-21 (`strehl-edit/src/color.rs`, `icc.rs`; `export-presets.rs`: Print is TIFF in
   Display P3, HDR is Rec.2020). What is missing is the CLI writer's own wide-gamut output
   and the sRGB soft knee.
6. **`docs/a7cr-status.md`** says the engine "still refuses groups whose offsets are not the
   ideal four" (N11 `refused` is the default since 2026-11-29), that what the highlight
   timer measures "is not yet established" (established, P3b), names
   `desktop-f88d128f907bcfba` as installed and lists the H1/H2 timings and the installs as
   owed (done 2026-11-29).
7. **The desktop README** says a failed group "is taken again on the spot, without moving
   focus, up to twice" and that the camera holds focus until the PC has checked the group;
   `docs/pi-capture.md` and the status page say the controller does not wait and retakes
   later in the run. The README also lists Stack lenses 1 to 5 as usable (U3 disabled three).
8. **Survey 1.1 item 4** said a restoration run from another capture's fit and refused
   highlight planes were on stderr and "none in the UI". The Checks rows "Optical
   restoration" and "Highlight groups" date from `bb27b1ab0` (2026-11-23) and `0681ccd48`
   (2026-11-27).
9. **Plan GT1's gate** reads "(the 8-bit export dithers, Q46)". Nothing dithers (grep).
10. **Milestone ledger.** No row for the exposure ladder, the highlight-rebuild cost, N4,
    N11's speed round, the fusion speed-up, guide-frame capture or U63, although each has a
    record; the Q47 row still reads "dispatched 2026-11-28"; the N3 and N11 rows still list
    rule 51 timings as owed (done in `timings-2026-11-29`, `n11-perf-2026-11-29`).
11. **`docs/desktop-control.md`** does not name `rebuild_refused_groups`, `guide_align`, the
    ladder or the reaction (grep), though the commits that added them cite agent commands.
