## Conventions

State inventoried: `main` at `02e55ae4f`, clean tree. Nothing was modified; no cargo or renders were run. All paths are relative to `C:/dev/blog/death-of-software/projects/strehl/`.

Each item reads: **name** — what is open, with the numbers. `[status · evidence level as the doc states it]` Source.

Path aliases:

| Alias | File |
| --- | --- |
| QP | docs/proposals/2026-11-a7cr-four-shot-quality-improvements.md |
| QI | experiments/a7cr-fourshot-impl-2026-11-17/results.md |
| QR1, QR2 | experiments/a7cr-fourshot-quality-2026-11-16/results.md, results-round2.md |
| FP, CAL14, AI14 | experiments/a7cr-full-potential-2026-11-14/results.md, a7cr-calibration-2026-11-14/results.md, a7cr-impl-2026-11-14/results.md |
| P1, P2, P3 | docs/proposals/2026-11-a7cr-stacking-performance-plan.md, -plan-2.md, -plan-3.md |
| GF, ST | docs/proposals/2026-11-gpu-resident-fold-and-planner.md, 2026-11-a7cr-pixel-shift-streaming-plan.md |
| I18, I19 | experiments/a7cr-stacking-performance-2026-11-18/implementation.md, -2026-11-19/implementation.md |
| P4 | docs/proposals/2026-11-a7cr-capture-and-storage-plan-4.md |
| CSPEC, FLOW | docs/proposals/2026-11-capture-calibration-spec.md, 2026-11-capture-planning-flow.md |
| IMPL20, PIPE, STOR | experiments/capture-implementation-2026-11-20/results.md, capture-pipeline-2026-11-20/results.md, stack-storage-2026-11-20/README.md |
| FIX24a, FIX24b, FIX25 | experiments/capture-fixes-2026-11-24/focus-limits.md, stillness-magnifier.md, capture-fixes-2026-11-25/README.md |
| GRND, CAL27 | experiments/capture-planning-flow-2026-11-26/grounding/results.md, capture-calibration-impl-2026-11-27/README.md |
| DS2, DS2P, DS2R | docs/proposals/2026-11-desktop-studio-2.md, -implementation.md, experiments/desktop-studio-2-impl/README.md |
| p1..p8, p7d, h-*, g-*, fb-*, shd-hdr-zoom | the notes of those names in experiments/desktop-studio-2-impl/ |
| SETUP, SR | docs/proposals/2026-11-setup-page-spec.md, experiments/setup-page-2026-11-27/results.md |
| SHD | docs/proposals/2026-11-subject-highlights-and-detail-plan.md |
| RES, CT, SHDI, IR, FUS, CEN, DET, S4R, MASK, PC | in experiments/subject-highlights-detail-2026-11-23/: results.md, results-close-tile.md, impl/README.md, impl/results.md, impl/{fusion,census,detail,s4,mask,planecheck}/results.md |
| CN, ON, CREF | docs/captures-needed.md, docs/OWNER-ACTIONS.md, docs/agents/capture-reference.md |
| LEDGER, EXH, ELED, ARCH | docs/agents/milestone-ledger.md, experiment-history.md, engineering-ledger.md, docs/ARCHITECTURE.md |
| STATUS, SYN | docs/STATUS.md, docs/research/SYNTHESIS.md |
| IQ, SR01, SI02 | experiments/image-quality-2026-11-02/results.md, super-resolution-2026-11-01/results.md, stacking-improvements-2026-11-02/results.md |
| UIR, AUDIT | crates/strehl-ui/README.md, docs/desktop-settings-audit.md |
| MS, MSH | docs/multi-stack.md, docs/multi-stack-handoff.md |
| PI, NAT | docs/pi-capture.md, docs/native-capture.md |
| MC | crates/strehl-cli/src/merge_cmd.rs |

Almost every A7CR quality number rests on one subject (white scarab, 196 four-shot planes), author-run, not independently reviewed. STATUS, SYN, ON and most of CN are September-era and describe the A7C II.

## (a) Stack / image quality

Four-shot quality proposal, the 11 ranked items:

- **A1 Item 1, self-built flat field** — green pattern share 0.288 to 0.093 (one group), 0.485 to 0.134 (four-group merge), rolled placebo 0.409. Map build 124-129 s on the CPU from 784 frames; forces CPU preparation; not applied to a highlight companion's gather. `[built default-off (STREHL_SELF_FLAT) · MEASURED]` QI:57-100; FUS:133.
- **A2 Item 1, stored per-body map and builder** — no fallback under 24 planes (`MIN_PLANES`); the existing 32-frame burst used as a map made the pattern worse (0.488/0.344/0.541 % against 0.249/0.298/0.323 %). Kappa 0.30/0.35/0.40 % is hard-coded for the A7CR. `[not built; awaiting capture (optional 256-frame flats) · MEASURED]` QP:173-201; QR2:109-132; CN:40-48.
- **A3 Item 1, open limits** — shortest stack that can build its own map, transfer above ISO 400, and the planted 0.5 % positive control are unrun. `[open · UNVERIFIED]` QP:166-171, 680-686.
- **A4 Item 2, calibrated depth-guided fusion** — detail 1.09/1.01/1.01 of the election at noise 0.81/0.75/0.84 (SNR power 1.83x/1.81x/1.45x). Missed bars: blue SNR (1.45x against 1.8x) and dark level (3.2-4.5 % darker at 6-100 px, 9 % lighter within 6 px). Two folds, CPU fold only. `[built default-off (STREHL_FUSION=calibrated); awaiting shadow-reference capture · MEASURED]` QI:140-189; CN:49-52.
- **A5 Uncalibrated depth fusion** — 0.82 finest detail, 0.58 noise, about 10 % dark lift, purple rim at bright-on-dark edges. `[built default-off (STREHL_FUSION=depth) · MEASURED]` FP:620-656; ARCH:480-496.
- **A6 `STREHL_FUSION_COARSE=election` defect** — far dark areas 14-35 % brighter than the election's; cause not established. `[known bug · MEASURED]` QP:267-273; QR1:335-349.
- **A7 Fusion follow-ups** — remaining +8-9 % lift within 6 px of bright edges (candidate: per-coefficient robust rejection); restoration equalising the fusion's within-level loss (clamp 0.3-1.15 against the 1.3 needed); wider windows where no detail is present (noise "about a further third", DERIVED). `[not built]` QP:292-302, 338-352.
- **A8 Item 8, lateral colour by component** — fine red 1.026 to 0.077 px rms, blue 0.428 to 0.048. Red mid band 0.181 misses its 0.15 bar. Shares (0.18/0.17) come from one subject and light, one profile only; forces CPU preparation. `[built default-off (STREHL_CA_COMPONENTS) · MEASURED]` QI:102-138; QP:681-794.
- **A9 Default render misregisters fine colour** — fine red sits +425 ppm from green (1.03 px rms, 2.4 px at corners), blue -173 ppm (0.43 px). The 1 px chroma smoothing hides it by keeping only 0.62/0.28/0.08 of a colour signal measured at S/N 60/23/11. `[known defect in the default; fixes are A8 and A10 · MEASURED]` QP:719-732; QR1:134-149.
- **A10 Item 3, measured chroma filter** — error at 0.25-0.40 cycles/px: red 82 % to 12 %, blue 126 % to 19.8 %. Needs A8 on; the low-colour-subject check is not done; a taste control is unbuilt; magenta streaks in smooth bright crops are unexplained. `[built default-off (STREHL_CHROMA_FILTER=measured) · MEASURED]` QI:281-313, 366-377.
- **A11 Item 9, measured per-channel transfer in the restoration** — on the neutral slide blue is 0.78-0.87 of green's contrast where the model assumes 1.04-1.20. Borrowed ratios cut the scarab's rim from +4.12 to +3.10 points (red) and +0.81 to -0.34 (blue). `[not built; awaiting the neutral-slide stack · MEASURED prototype]` QP:798-863; CN:53-60.
- **A12 Item 4, a true finest band** — fusion's SNR gain falls from 2.79x at 0.156 cycles/px to 1.00 at 0.469 and 0.74 at 0.494. Needs per-plane weights inside `strehl_core::pyramid`. `[not built · loss MEASURED, gain DERIVED]` QP:438-494.
- **A13 Item 6, per-channel focus offsets in the depth guide** — red focuses 3-3.5 frames after green, blue 2-2.5; prize about +7 % red, +4 % blue; it is the stated cause of blue's 1.45x miss. `[not built]` QP:527-542.
- **A14 Item 10, frame registration refinement** — green fine detail 0.814 to 0.783, SNR power 33.45 to 30.55. The next version (pairs on tiles sharp in both frames, per-segment rate, planted 40 ppm) is unbuilt. `[built default-off, measured harmful (STREHL_REFINE_FRAMES) · MEASURED]` QI:191-253.
- **A15 Alignment's magnification step about 8 % short** — 10 ppm per plane against a 124 ppm step, changing sign along the stack (+15, +14, -9, -46 ppm by quarter). Costs a 17-frame matched average 6-9 % of fine signal power. `[open question · MEASURED]` QR2:168-195.
- **A16 Item 5, gather kernel in the restoration model** — predicted +3/+12/+35 %, measured -2/+1/+6.5 %, SNR unchanged. `[built default-off, near null (STREHL_OPTICAL_RESTORE_GATHER) · MEASURED]` QI:255-279.
- **A17 Item 7, sub-pixel reconstruction from natural phase spread** — geometry is good (noise amplification under 2 on 80 % of the frame) but the optics pass only 2-7 % at 0.55 cycles/px. `[parked · gain DERIVED]` QP:544-552.
- **A18 Item 11, balance the light (magenta gel)** — red and blue reach 32 % and 27 % of range; predicted shot noise 0.71x/0.65x. `[awaiting capture and owner · DERIVED, UNVERIFIED]` QP:900-916; CN:61-67.

Other four-shot findings:

- **A19 Residual coloured rim and coloured glints** — dark ground 3.5-10 px from bright detail keeps +1.2 to +2.4 points more red and blue; 2-3 px specular specks come out coloured in four-shot renders. Nothing is proposed for the glints. `[open; known bug · MEASURED]` QR2:509-517, 553-563.
- **A20 Election gives smooth bright areas the fewest frames** — 5.6 noise-equivalent frames against 6.9 in texture; 39.6 % of smooth band-0 coefficients go to the plain mean; 9-15 % more noise. The elected planes also carry 10 % more noise power. `[known weakness; fix is A4 · MEASURED]` QR2:235-270; QR1:46-58.
- **A21 Finest band carries more selected noise the more planes there are** — 0.889 (every 2nd plane) and 0.540 (every 4th) of the full stack. `[known property · MEASURED]` PIPE:175-186.
- **A22 Open measurements** — per-band focus disagreement (6 frames before, 0.9 after); image rotation through the stack (1.34 mrad on the coin, about 4 px at corners; cause unknown); highlight walk compensation bounded at 10-15 %; true shadow level unknown to better than about 5 %. `[open]` QR2:272-279; FP:98-115; QP:313-318.
- **A23 Longer gather kernel** — eight-tap Lanczos passes 0.90 at 0.40 cycles/px against Catmull-Rom's 0.743; under 6 % of SNR left. `[not built · DERIVED]` QP:522-525.
- **A24 Axial colour correction** — R-G fringe 0.673 against 0.740 for lateral alone; 148 s against 60 s. Refused with pixel-shift assembly, defect correction, the GPU fold and temporal energy, so it is single-shot and CPU only. `[built default-off (STREHL_AXIAL_CA); awaiting second subject · MEASURED]` FP:341-475; ARCH:456-478.
- **A25 Single-shot stacks get no restoration or carry** — one Bayer frame cannot measure the lens (green cutoff about 0.61 cycles/px); needs `STREHL_OPTICAL_RESTORE_CUTOFF` from a four-shot run. `[not built as a default path · MEASURED]` FP:726-786.
- **A26 Restoration model limits** — unmodelled blur biases the cutoff up to 0.15 cycles/px low; it delivers 0.16-0.19 of a 0.21 target at 0.4 cycles/px; ripples beside the brightest glints. `[known limits]` FP:68, 746-792.
- **A27 Group demotion costs planes** — a locally moved group is demoted whole (a per-tile displacement map is "the natural next form"); demoted groups fold member 1 only (the plan wanted the mean of four); plain subjects are demoted on a residual measured about 0.4 photosite off. The checker demoted 7 and 12 of 13 groups where the capture's retake gate would retake 1 and 4. `[known bug / partially built · MEASURED]` CAL14:205-212; ST:334-335; IMPL20:49-53; GRND:356-391.
- **A28 Gate-floor probe models Malvar noise under assembly** — conservative. `[not built]` ST:328-333; AI14:51.
- **A29 Unshifted burst and longer exposure never compared with pixel shift** — on one still group the two were indistinguishable by eye at N_eff 13-15. `[not tested]` AI14:165-184.
- **A30 Carry, restoration and compensated gate defaults rest on the scarab** — a weevil four-shot stack now exists, but no paired single-shot run and no re-run of the instruments is recorded. `[awaiting capture]` FP:923-928; CN:30-34.

Subject, highlights and detail:

- **A31 Weevil cutoff fit failure** — the fit ran to its ceiling (green 0.900 cycles/px); both planned causes were rejected; only a fallback exists (nearest stored fit within 16,000 focus units, a limit ARGUED from four fits). Fits scatter 5 % (0.740/0.768/0.776) and the scarab's sits on a spectral bump. `[partially built; cause open · DERIVED/UNVERIFIED]` IR:19-61, 108-112.
- **A32 "Restoration always runs" not met** — skipped where every measured tile is near clipping (25 of 27 on the stopped 1 s capture) or no stored fit is in range. `[partially built]` SHDI:77-78; CT:105-106.
- **A33 Speckle and mesh defects** — red-channel 0/65535 speckle at glints (159 samples change by over 30,000); a two-pixel mesh beside a clipped glint; coloured single-pixel speckles at 1/25 s and shorter. Causes not investigated. `[known bugs]` IR:115-117; CT:169-170; IMPL20:159-160.
- **A34 Detail control** — Crisp misses its budget on two of four stacks (0.90 and 0.87 of B); the search uses designed, not delivered, gain (3-7 % under); one target serves three channels (red noise rise 2.0-2.4 at Safe, 4.0-4.7 at Crisp). `[partially built · MEASURED]` DET:17-19, 84-94, 154-157.
- **A35 Highlight guard should follow fusion** — it holds restoration back at 0.95 of the pin; after fusion it should read the still-pinned list. `[not built]` DET:99-110, 161-162.
- **A36 Highlight fusion limits** — on the rig 17 of 21 planes fused every-plane and 12 of 21 every-second; 17 of 21 base groups failed their check and went in as member 1. Only 30-68 % of formerly pinned sites read above 1.02 fused. Fusion leaks up to 6.5 DN within 512 px of glints. Borrowed companions are not gated by the hand-over check; the "no cells" path is unexercised. `[built; limited by sway · MEASURED]` FUS:55-95; CAL27:56-69.
- **A37 Shadow passes are captured and never used** — Re-shoot offers one and the host takes it; the engine records a non-highlight tier and ignores it. `[partially built]` FUS:13-14; `crates/strehl-cli/src/pixel-shift-cmd.rs:73-76`.
- **A38 Fusion alternatives and coverage** — short groups as frames in the election (fallback only, since M54 measured a clip mask in the election as harmful); behaviour through merge, restoration and tone on full stacks only partly retired. `[not built / open · UNVERIFIED]` SHD:363-366, 556-557.
- **A39 Subject tone** — scarab 1.44 stops brighter, weevil 0.38 stops darker; not wired on half-size and session writes; outline mapped without per-plane magnification (about 1 % drift over the weevil's depth). `[built; awaiting owner look]` DET:112-129, 158-160.
- **A40 Under-exposure is the largest software-adjacent loss** — the weevil is 2.4 stops under (SNR power 5 in the finest band); the close tile renders at tone white 0.178. `[open · MEASURED]` RES:204-205; CT:53-54.
- **A41 Region-only depth repair rarely qualifies** — it refuses colour carry, optical restoration, fusion, self flat, axial colour and more, so every A7CR four-shot repair is a full re-stack (15-46 s for 199 planes). A cropped domain cannot be bit-identical. `[partially built · VERIFIED]` p7d-region-repair.md:28-38; SHD:454-456.
- **A42 White level from the measured clip** — data are linear within 0.1 % to 16383; the engine's 15360 treats 6.9 % of the range as clipped; proposed white 16143. `[awaiting owner decision · MEASURED; picture effect DERIVED]` SETUP:86, 797-799, 1858.
- **A43 A7CR noise profile gaps** — read noise +21 % at 8 s and +18 % at 1/8000 s; blue gain reads 0.3757 against green's 0.4040; the shipped profile may be 2-6 % high; gain above ISO 100 assumed proportional; response compression above about 9,500 DN unmodelled. `[not built / open · MEASURED]` SETUP:86, 431-434, 629-631; CAL14:92-157.
- **A44 Dust, hot-pixel and PRNU correction** — built and off. No A7CR dust map can be made (`detect_dust`/`detect_hot` are library code no command calls). September's lane recommended default-on "after the cache-key question is resolved"; the advertised 17x was retracted (depth -2.94 % on flats). `[built default-off (STREHL_DEFECT); awaiting owner decision · MEASURED]` STATUS:122; SETUP:72, 678-680, 1610.
- **A45 Streaming-plan quality leftovers** — margin ring as gather support (A3); Sony focus metadata for the A7CR (`sony-focus.rs` accepts ILCE-7CM2 only); noise model from the green witness (C3); a full-resolution three-plane fold research arm. `[not built]` ST:155-164, 243-246, 343-387.
- **A46 Survey-seeded optical cutoff** — seed the cutoff store from the survey's dense frames; unknown whether the fit works on single-shot frames. `[not built · UNVERIFIED]` FLOW:815, 1128.
- **A47 Temporal-energy guidance** — erases weak detail sharp in one capture; a 5.40-12.43 % variance drop mostly also appeared with the placebo. `[built default-off · MEASURED, independently verified]` docs/temporal-energy.md:3-7, 86-116.

Engine-wide, mostly recorded before the pivot:

- **A48 See-through ghosting at occlusions** — the most visible remaining defect at 1:1 on `bee-3-cpl`. Four archived attempts failed (coarse-consistency gate, depth-ordered prior, streaming rule, opacity cue from light agreement); "any ordering rule needs an opacity estimate". `[open, not built · MEASURED]` IQ:563-633.
- **A49 Plateau regions select instead of averaging** — in a fixed-focus burst coherence fires; a frame-agreement test is the named next step. Multi-pass sessions do not get the ensemble gate. `[not built]` IQ:155-162; ARCH:1157-1159.
- **A50 `SELECTION_INFLATION` is 1.0** — "a known missing term". `[not built]` ARCH:1160-1161.
- **A51 Halo and rim** — "no working fix"; half-width 10.0 px, matching the 13 px focus window. 11 of 26 subjects remain UNSCORED for halo. `[known bug; fix built default-off (STREHL_FIX_HALO erases real hairs) · MEASURED]` CN:339-369; STATUS:118-119, 8771-8775; LEDGER:51, 84.
- **A52 Photometric normalisation absent from the default backend** — whole-frame flux moves 8.2-36.9 % across a bracket; `--photometric` is refused on the pyramid backend. Background patchwork reads 4.337 against a ceiling of 1.284 (1.697 with normalisation). `[not built on the default backend · MEASURED]` ARCH:519-539; CN:274-306.
- **A53 Deep-stack alignment "usable, not solved"** — 6.76 plane px held-out. Discarding spans 1-2 takes maximum per-frame error to 628.1 px and stays default only because no replacement shipped. M103 priced a gain-corrected solve at a 19-32 % sharpness win (lower bound). `[known bug with a stopgap · MEASURED]` ELED:144-184; SYN:4223-4277.
- **A54 Lateral CA scene dependence** — red ranges -215 to -386 ppm across four stacks of one lens; outer annuli 0.80-1.00 have no support; the needed correction differs 23.6-27.3 % between subjects. `[open; per-stack fit required · MEASURED]` SETUP:1545-1550; CN:995-1067.
- **A55 Built and unused stages** — `STREHL_RESTORE` (gains 1.096/1.298 against an ideal 1.60; caps byte-identical); Lanczos-3 resampler (measured better, not promoted); `robust.rs` and `outlier.rs` (never called); soft gate (inert on the pyramid; a 242-line patch withheld at `experiments/BUILD-SOFTGATE/pyramid-softgate.patch`). `[built default-off or not wired · MEASURED]` ARCH:564-580, 1128-1130; LEDGER:81, 86-87; STATUS:8667-8715.
- **A56 Old open defects** — one visible chroma defect "diagnosed, fix specified, not landed"; the CA-on/off green-channel difference (30.9M px) unexplained; source-hull violation 1.030569 % from resampler overshoot; 4.78 % of `foam` pixels won by a moved frame; hot-pixel repair deferred. `[known bugs, A7C II era · MEASURED]` STATUS:121, 8758-8770; ON:435-467; CN:179-240.
- **A57 No depth product** — `--stats` computes per-pixel depth statistics and discards them; nothing per-pixel reaches disk; no depth-map output flag exists in the CLI. `[not built]` STATUS:8885-8896; ON:1419-1486.
- **A58 Glint taming limit** — "small" is a grid cell (about 350 px on a 7000 px frame); after the lit-subject fix the control does little on rutile. `[known limit · MEASURED]` IQ:439-541.
- **A59 Colour accuracy and noise constants** — `bee-3-cpl` has an about 8 % cyan cast with three unseparated causes; `FOCUS_NOISE_SD` is a scalar though response noise varies 4.06x. `[open, A7C II era · MEASURED]` CN:2072-2103, 2631-2670.

## (b) Engine performance and memory

Where the time is now (scarab, 196 four-shot planes, 9950X3D + RTX 5090): later render 17.6-18.0 s, first render 41-45 s, CPU route about 180 s; peak private memory 30.2 GB (21.6 GB even for 8 planes), 14.0 GB device (I19:21; I18:22-23; P3:126-127, 199-200).

- **B1 Group checks on the device (Q13/R5)** — about 16 s of a first render (members 2-4 take 1,555 ms a plane against 375 ms with a journal). Matters for unfollowed and imported stacks. `[not built · MEASURED cost]` I18:101-116; P3:453-456.
- **B2 Receiver runs `follow` for runs nobody watches** — would turn most first renders into later renders. `[not built]` P4:415-419.
- **B3 Resource supervisor / planner (Q11)** — `DECODERS`, `PREFETCHERS`, `GPU_PREP_FOLD_THREADS = 8`, `LADDER_WINDOW_BYTES = 6<<30` are all constants. `[not built]` P2:685-758; GF:102-117.
- **B4 Decoders write straight into upload memory (Q5d/R1)** — the fold thread copies 482 MB a plane (4.86 s of the 10.2 s main fold). A stager-thread version measured null; the mapped-ring form was never built. The in-order 18-plane decode window is the real bound. `[measured null (stager); design unbuilt · MEASURED]` I19:106-115; P3:129-140.
- **B5 Helper thread placement (Q5e)** — decoders sharing a core with helpers run 372 ms a file against 277 ms. `[not built · MEASURED]` P2:309-317.
- **B6 Device kernels (Q16/R7)** — 27.7 ms a plane (gather 9.2, accumulate 4.0, assemble 2.9, hull 2.6); candidates worth about 1 s a fold. Caching each plane's gate-floor result saves about 0.35 s. `[not built · profile MEASURED, gain ARGUED]` P2:818-836; P3:289-292, 465-473.
- **B7 Preview journal (R3)** — the preview pass is 4.3 s of 20.5 s. `[not built · DERIVED]` P3:416-437.
- **B8 Small stacks (R9)** — `--limit 8` renders three passes when depth is unusable; skipping the doomed pass saves 2.0 s of 8.1 s. Stacks under 32 RAWs are folded twice in full. `[not built · MEASURED]` P3:184-198, 490-495.
- **B9 Small serial work** — one stack context per process (0.3 s); blend maps on the CPU (about 0.9 s a render); resident engine (measured small, about 0.7 s); the dropped mosaic and serial `norm` loops (0.2 s). `[not built · MEASURED]` P2:431-455; I19:51-52, 123-132.
- **B10 CPU fold and small devices (Q15, Q14, Q7, R8)** — the CPU fold costs 0.83 s a plane and is what a Mac or any machine without an eligible device runs. A 12 GB card needs single accumulators. The product refuses any non-discrete device; target is an 8-plane stack under 8 GB. `[not built · MEASURED]` P2:606-608, 802-816; P3:199-211, 475-488.
- **B11 Alignment remainder (Q9b-d, Q3d, Q10)** — tile terms once per frame, a schedule without barriers, decode through the readers, reference terms once per group, retaining the preview's 25 decoded groups. The plan's 23.3 s to 3.5 s was never measured. `[partially built]` P2:494-495, 621-657.
- **B12 Residuals of built stages** — Q18 still regathers 10 frames and raised peak memory 3.4 GB; Q8 leaves tile spectra (0.7 s) and the highlight guard (0.2 s) on the CPU. `[partially built · VERIFIED]` I18:48, 75-99.
- **B13 Build options (Q0) and device decode (Q19)** — clang-cl for Zstd's assembly decoder (Zstd is 54 of 123 ms of a format-1 decode), PGO, large pages; device decode of format 2 argued not worth it here. `[not built · UNVERIFIED]` P2:778-793, 885-889.
- **B14 Confidence-map pass** — 50.4 s of a 73.8 s desktop render, on the CPU; moving it to the device was "the next step". `[built default-off · MEASURED]` I18:142-156.
- **B15 Default-off quality features have no fast route** — fusion and temporal energy fall back to the CPU fold; self flat, CA components, defect correction and directional demosaic force CPU preparation; axial colour with GPU preparation is an error. The only costs on record predate the GPU default: 341 s default, 495 s with items 1+8+3+5, 847 s at 26.7 GB with calibrated fusion. `[not built · VERIFIED in code]` MC:5564-5597, 6767-6773, 10809-10813; QI:315-325.
- **B16 Memory ceilings** — wgpu caps a storage binding at 2 GiB, so the 3.77 GB accumulators span two bindings; a larger sensor or one more per-plane accumulator falls back to the CPU. The alignment window is 8.2 GB against a 6 GiB constant; `strehl follow` holds up to 7.7 GB. `[known limits · VERIFIED/DERIVED]` P1:1080-1085; ST:218-224.
- **B17 Every Adjust control restacks in full** — both passes for any change to gate, scales, ramp, exposure, fringing, crop or resampler. `[not built · VERIFIED]` P3:265-267.
- **B18 Desktop polling and re-parsing** — capture-end polls of 250/200/70/50 ms; the journal parsed three times in the desktop and again in the engine. `[not built]` P3:268-271, 445-451.
- **B19 Unmeasured host options** — large pages, power plan, native Linux. `[UNVERIFIED]` P3:175-182.
- **B20 Focus-evidence pass** — 215-319 s after a 9 s render at 299 planes; A7CR projection 7-10 min. Green-only gathering, parallel folds and a one-frame decode window were not tried. `[built default-off · MEASURED (A7C II), DERIVED (A7CR)]` p8-focus-evidence.md:12-44, 202-210.
- **B21 Depth-repair pass on the CPU** — 5.8-6.4 s of a 7.0-7.1 s region rebuild while the GPU folds all 299 frames in 2.6 s. `[not built · MEASURED]` p7d-region-repair.md:50-59.
- **B22 GPU renders write no focus-energy or gate-floor maps**; the evidence fold's cost is unresolved by wall clock at 1,444 planes (18.6-26.2 s). `[not built / unresolved]` p2-evidence.md:199-212, 283-303.
- **B23 Desktop memory and allocation** — plane-view builds peak at 2.2-2.4 GB; a worker freeing 4 x 122 MB stalls other threads up to 28 ms; staged exports hold 12 bytes a pixel, twice with heals; Develop holds up to 384 MiB of tiles, doubled in Split. `[known costs · MEASURED]` h-proof.md:108-159; p7-edit-model.md:92-94; g-zoom.md:204-210.
- **B24 Highlight fusion overhead** — GPU 5.2 + 4.8 s against 3.8 + 3.9 s off; CPU fold 8.4-9.0 + 19.9-21.8 s against 6.3 + 14.1 s. `[built; overhead stated · MEASURED]` FIX25:154-168.
- **B25 Restoration on a one-plane input never finished** — "did not finish in ten minutes ... (not investigated)". `[known bug]` RES:251-252.
- **B26 Small regressions** — `strehl survey` 21.6 s against 15.9 s; subject-mask cold timing unmeasured (4.3-4.7 s under load). `[open · MEASURED]` CAL27:109-112; MASK:86-94.
- **B27 Fold is memory-bandwidth bound; SIMD is patchy** — 0.26/0.22/0.23 s a frame at 8/16/32 threads. AVX-512 exists only in `align.rs`, BMI2 in the format-2 decoder; none in the pyramid, demosaic or merge paths. `[open lever · MEASURED]` ELED:1020-1029; ARCH:1142-1145.
- **B28 Self-flat map build** — 124-129 s on the CPU; the GPU prototype did 392 frames in 40 s. Six segments are 2.9 GB of f32. `[not optimised · MEASURED]` QI:59-60; QP:229-231.

## (c) Capture host, camera driver, Pi

- **C1 Last RAW fetched during the next group's first exposure** — a plane takes 5.65-5.69 s against the lab bridge's 5.09 s. `[not built · MEASURED]` IMPL20:38-39; PIPE:121-124.
- **C2 Single-RAW plane** — 2.25 s at 0.6 s against 1.54 s pipelined in the lab. `[partially built · MEASURED]` IMPL20:77-82.
- **C3 Settle time** — default 500 ms, plus 2000 ms after an approach; 300 and 100 ms were never qualified. The Setup ladder found no trend from 100 ms to 2 s (0.29-0.58 px; detection limit 0.23 px). With people walking, 2000 ms passed 20 of 24 groups against 13 of 24. `[partially built; awaiting owner decision · MEASURED]` IMPL20:58-73; SR:345-357.
- **C4 Single-shot planes outside pixel-shift drive mode; camera's own bracketing** — a ten-minute test was never run; the camera's focus bracketing was never timed. `[not built · UNVERIFIED]` P4:47-52, 335-340.
- **C5 Cadence floor** — below about 1/6 s the camera sets the pace (5.67 s at 0.6 s, 4.44 s at 1/6 s, 4.29 s at 1/25 s). `[known limit · MEASURED]` IMPL20:75-86.
- **C6 Network to the Pi** — Wi-Fi carries 57-58 MB/s; a four-shot plane at ISO 1600 needs 63 MB/s; the Pi's 110 MB/s Ethernet port is unused. A Pi-side format-2 encoder would shrink the transfer. `[awaiting owner decision / not built · MEASURED]` PIPE:54-57; P2:905-908.
- **C7 Unexplained camera faults** — the lens failed to reach a target within 10 s; a magnifier request can leave the Pi in Fault until Recover; the idle controller twice faulted with "USB transaction uncertain"; the A7C II path's reconnect error 0x8402. `[known bugs, causes unknown · MEASURED]` FIX24a:12-18; FIX24b:44-67; CAL14:40-44; PI:291-295.
- **C8 State lost or reset** — the subject box resets on every connect; the magnifier resets after any focus move; error correction and "manage power" reset on a controller restart; the model name is a literal in `ptp.rs:741,1286`. `[known bugs/limits]` FIX24b:69-71; SR:274-275; I18:248-249; SETUP:76.
- **C9 Test runs steal "latest capture"** — after any test shot (and now every calibration proof) a re-shoot or highlight pass into the previous real capture is no longer offered. `[known bug]` GRND:432-433.
- **C10 Light timing** — the host does not report when the light came on; a capture starts 5 s after the light while calibration waits 150 s, and output falls 10.9 % in 140 s. `[partially built / not addressed · MEASURED]` CAL27:193-195; NAT:68-72; GRND:351-353.
- **C11 Managed power and exposure memory** — "manage power" lights every capture (the first dark series read 456 DN high); the camera wakes with its last capture's exposure. Needs a capture kind `setup` with `light: wake|keep|off`. `[not built · MEASURED]` SETUP:91, 582-586, 1622-1637.
- **C12 Missing host commands** — set Start/End to given positions (H1); append planes past an end / extend a stack (H2, D13); `plan.positions` in state (H3, about 390 KB a poll, deliberately skipped); two shutters at one position (C9); `queue_infill` (documented, absent); capabilities block; per-position exposures. `[not built]` FLOW:684, 983-984; p6-capture-model.md:21; CSPEC:367-369; SETUP:1624-1654.
- **C13 Battery never read** — reported by the host, used nowhere, null on this rig. `[not built · VERIFIED]` FLOW:1045-1048.
- **C14 "Tell my phone" and power-down grace** — no host support. `[not built]` DS2R:104.
- **C15 Built, not rig-tested** — `queue_retakes`, `max_retakes`, follow-up runs (an eight-step rig list is unrun); H1/H2 exposure-mode cases; the X5 reactive highlight pass; the whole re-shoot loop (R1-R5 gates); follow-up passes end to end. `[built not rig-tested · UNVERIFIED]` h-retake.md:326-362; p6-capture-model.md:125-138; SHDI:61-64; FUS:127-128.
- **C16 Card captures** — no retakes by hand, no plane view, no proof. `[not built]` h-retake.md:84-89.
- **C17 Durability** — the verdict store is memory only, last four runs; no Pi or card backup, so Pi power loss before acknowledgement loses that exposure; no multi-hour soak has ever been run. `[known limits · UNVERIFIED]` NAT:202-203; PI:204-208, 305-307.
- **C18 Sixteen-shot pixel shift** — the protocol permits writing only 1 or 4; a camera-preset route is untested; no assembly is written. `[not built · VERIFIED (docs)]` experiments/sony-focus-control-2026-11-07/sdk-audit.md:43-47; PI:19; SHD:513-516.
- **C19 Pixel-shift mode cannot be enabled remotely while Off** — the owner must set it on the camera menu. `[camera limit]` experiments/sony-a7cr-2026-11-13/results.md:23-28.
- **C20 Double work** — the checker and the plane view both decode each group; the upload thread re-reads and re-hashes a file the controller already hashed (unchecked). `[not built / unverified]` h-proof.md:158-159; P3:499-502.
- **C21 Live-view limits** — first frame 0.72-0.91 s after a move; it reads vertical motion about twice the RAWs (0.30-0.64 against 0.16-0.20 px, cause unknown); RAW focus sits +29.8 and +29.0 units from the live sweep's peak (cause unknown); lens step granularity unknown. `[open · MEASURED]` SR:242-272; FIX25:79-90; SETUP:1068-1075.
- **C22 Highlight group cost** — 19.0 s a plane with a group against 11.3 s without (plan derived 14.2). `[cost stands · MEASURED]` SHDI:57.
- **C23 Remote control** — web remote unverified on real phone hardware; the away relay is not a service and its focus/capture commands are unverified. `[UNVERIFIED]` experiments/sony-capture-ui-2026-11-07/web-remote-results.md:105-108, away-relay-results.md:142-149.

## (d) Capture workflow and calibration

Calibration spec (F1, F2, sweep, pass, Depth lens, proof plane, lens memory, Run the rest, kept survey and core sample are built and ran four times on the rig, dragonfly only):

- **D1 One exposure model, one adviser** — `guide::advise`, `exposure_rows`, `exposure_line` and `advice_rows` are all still drawn together; two rows say "Suggested". `[not built · VERIFIED in code]` CSPEC:316-322; `crates/strehl-ui/src/capture-guide.rs:193,249,387`.
- **D2 Advice applied at the wrong ISO** — `UseAdvice` sends the survey's shutter with the camera's current ISO. `[known bug · VERIFIED by reading]` FLOW:45, 725.
- **D3 Treatment table and body median** — Body/Glints/Noise/Stack columns; the dragonfly's top 0.1 % sets exposure while half the subject sits seven stops under. `[not built]` CSPEC:326-329.
- **D4 Proof plane reports less than specified** — missing: measured ratio, pins in the base group, whether the highlight group holds them, body level against prediction, bytes a RAW. `[partially built]` CSPEC:373-376.
- **D5 Staleness and Verify** — two of seven causes built (outline changed; light settling). Not built: aperture, light power, marks moved, camera power cycle, age, and the Verify test shot. `[partially built]` CAL27:243; FLOW:381-394.
- **D6 Missing calibration actions** — exposure-only recalibration; retaking short frames three stops shorter when they pin; "Search the whole travel (about 6 min)". `[not built]` CSPEC:140-166, 472-475.
- **D7 Built, never run on the rig** — Search further, the Captured panel's highlight line, per-value markers and "Use", staleness rings, memory by subject, light across restarts, the Cover/Light/Glints lenses. `[built not rig-tested]` CAL27:199-246.
- **D8 One subject** — all rig runs are the dragonfly; the sweep's near end is fragile (31,627 and 31,444 against a true 32,355 before the neighbour rule); F3's rig gate was not run as written. `[awaiting capture · MEASURED]` GRND:412-413; CAL27:133-191.
- **D9 Step and depth rules** — self-stopping capture would save 4-18 planes; per-subject retention spreads more than the curve's steps; sharp depth read at the median or narrowest tenth; 64 px tiles read 5-21 % wider than 16 px; the dense cluster is too short at close focus (90 of 98, 68 of 88). `[not built / open · MEASURED]` CSPEC:641-647; GRND:403-408.
- **D10 Proposed and dropped from the spec** — final frame shown before capture (the dragonfly kept 0.9862 of the field); a calibration record beside the manifest; light steadiness, drift and link rate in the readout; tilt advice; pin count for any exposure; glint census spacing of at most 1.5 sharp depths. `[not built]` FLOW:680-682, 814-820.
- **D11 Automatic run** — recipe, "Start as it is", ask-first limits, Mend, Finish with export preset. Excluded on purpose: the owner meant the calibration. `[withdrawn by design]` FLOW:831-1130; CSPEC:656-659.

Subject, highlights, re-shoot:

- **D12 Subject outline tools** — add/subtract brush and depth limit unbuilt (the limit is blocked because `Evidence` keeps only the focus maximum). Auto is untested on textured or light backdrops and on frame-filling subjects; the live-view outline is loose (45 % of the frame against 35 %, IoU 0.85); the sensitivity slider saturates with 13 planes. `[not built / awaiting capture · MEASURED]` SHDI:50-51, 82; MASK:73-130.
- **D13 Bounds and census limits** — depth extremes are fragile ("start/end" saves 33 planes, robust "core" 66); survey depth ignores the live sweep; the one-stop census margin is the weevil's only. `[built with limits; awaiting capture]` S4R:124-146; CEN:242-243; SHD:268-272.
- **D14 Re-shoot loop remainder** — probe group, infill planes, RAW evidence record kinds, X5 pause/resume of highlight groups. `[not built]` SHDI:64, 83-84; LEDGER:749.
- **D15 Plane check open points** — retake load under the slip rule unmeasured (40 of 95 groups at 1 s were slips); the 0.3 x blur-width tolerance is argued; plane 147 newly fails (0.76 px); registration does not read the subject; "backdrop only" unproven on a real capture. `[built not rig-tested / open]` PC:30-32, 76-108; S4R:83-122.
- **D16 Retakes** — a manual retake takes 47-73 s and lands 0.1-2.5 px away; landing error is 3-6 focus units; retakes after a capture are not stacked automatically; a single-shot retake adds a frame instead of replacing one; the one-shot-run warning threshold is argued. `[known limits; awaiting owner decision · MEASURED]` CT:107-108; SETUP:1030-1035; h-retake.md:28, 113-148, 363-374.
- **D17 Single-shot highlight frames** — 1.7 s instead of 3.8 s a group; a pair was captured and never compared. `[measured, not compared]` RES:290-291.
- **D18 Exposure metering pinned to the wrong white** — the census predicted 1,488 pinned sites against 1,018 observed. `[awaiting owner decision (see A42)]` CEN:222-229.
- **D19 Catalog and run housekeeping** — test-shot runs stay on disk (125-500 MB each); old-format receipts make runs invisible (46 of 54 list); scheduled stacks do not snapshot names; collection of a new subject undecided. `[awaiting owner decision / known limits]` p6-capture-model.md:88, 142-152; h-subjects.md:168-173.
- **D20 Guidance rests on two stacks** — the detail-kept curve is from the scarab and one dark stack; a test shot's highlight prediction was never checked against a second shot. `[awaiting capture · MEASURED/DERIVED/ARGUED]` fb-plan.md:75-91, 135-137.

Streaming plan and environment:

- **D21 Unbuilt streaming stages** — provisional preview or a stored quarter-size draft tier (about 23 MB a plane); coverage and stop advice ("the largest disk saving available"); loupe; lag-committed fold. Admission still uses the worst case (an 1801-plane plan refused at 1,209 GB against a likely 250-400 GB). `[not built / awaiting owner decision]` ST:415-479; P3:546-556; I18:292-293.
- **D22 Environment** — walking in adjacent rooms passes 2 of 6 groups; lamp drift 0.3-1.2 % frame to frame. `[constraint, no mitigation · MEASURED]` CAL14:134-140, 194-203.
- **D23 Auto-stack and persistence** — a finished capture is queued only if a stack is rendering; "Stack while capturing" switches reset at every start. `[partially built]` UIR:171-180.
- **D24 Studio 2 "Beyond"** — re-shoot planner from a finished stack; light sequences through the managed outlets. `[not built]` DS2:649-651.

## (e) Desktop UI/UX

Shell and activities:

- **E1 Legacy remnants** — legacy panes unthemed on Lightbox; `Sidebar`, `process_view` and the route adapter not deleted; notices wrap about 70 legacy string sites; dead `edit_panel`/`export_panel`. `[partially built]` p1-shell.md:133-183; DS2P:387-392.
- **E2 Station-scoped undo** — undo is global. `[not built]` DS2:269-271.
- **E3 Typeface and egui 0.37** — egui 0.33.3 cannot select a variable font's weight; upgrading means rebasing the vendored `egui-wgpu` patch. `[not built; awaiting owner decision]` DS2P:478-495.
- **E4 Unattributed frame spikes** — about ten 25-44 ms frames at the start of a 1,444-plane render; 14-28 ms in the plane view while zoomed (5-6 of 1,178 frames); 33-48 ms after a large export. `[known bugs, causes not found · MEASURED]` p3-stack.md:407-414; h-proof.md:112-146; g-zoom.md:189-193.
- **E5 Activity gaps** — no estimate for a waiting stack of another subject; one render at a time; compaction has no Stop; Quiet mode with a borderless game unverified; no taskbar flash or sound. `[not built / unverified]` p5-activities.md:35-38, 101-104, 161-163, 210-212; FLOW:1041-1044.

Library:

- **E6 Trim sources (D9)** — numbers-only until the owner lifts the 2026-11-20 decision. `[awaiting owner decision]` DS2P:65.
- **E7 Storage review** — proposed: stacks by size with compact, trim and delete-sources; delivered: free space and a link to Capture. On disk shows source bytes only. `[partially built]` DS2:427-439; p4-catalog.md:180-182.
- **E8 Management gaps** — drag stacks between subjects, delete collections, agent commands for delete/move/merge, "By view" order; undo restores library entries only; deletion never exercised in the live window; shared or multi-folder stacks are refused; Locate refuses multi-folder sessions. `[not built / known limits]` fb-library.md:48-70, 118-143; p4-catalog.md:61-65, 178-179.
- **E9 Owner's catalog needs tidying** — 21 subjects, not 20: `bug-3` is split, one subject is named `macro`, 11 stacks' sources are missing. `[awaiting owner action · MEASURED]` p4-catalog.md:100-121.

Capture:

- **E10 Plan column** — the pre-flight strip is unchanged (so "green means measured" is open); the Keeps column and target picker are missing and the removed overlap diagram is still drawn; the inspector overflows by about 60 px at 1680 x 1050 and Depth is below the fold at 1366 x 768; four fixtures are missing. `[not built / known bug]` CSPEC:290-293, 478-479, 613-617; fb-plan.md:138-140.
- **E11 Rail evidence** — bars are built; the in-focus bracket, survey marks, dashed highlight line and sharp-depth ruler are not. `[partially built]` CSPEC:437-448.
- **E12 Plane view** — a 4K window at fit always reads RAWs and meets the stall (untested on the owner's display); display gain is set by the first RAW built; the Sharp map comes from about 1024 px previews; not weighted by the subject. `[known bugs / not built · UNVERIFIED on 4K]` h-proof.md:212-223; S4R:174-183.
- **E13 Unverified on the rig or by the owner** — rail zoom and focus trace; in-flight retake clock and eased time-left; the S3/S4 gates (pixel landing at three zooms, a 6,000-plane End drag, planted half-pixel proof); the proof's cost beside the checker. `[built not rig-tested]` fb-live.md:102-107; g-flight.md:186-188; CSPEC:621-635.
- **E14 Smaller gaps** — LIVE VIEW panel has no collapse; the schedule shows a UTC offset; the completed list shows 8 of the last 32 runs; Glance still shows the stack-so-far proof; sharp share and banner are not subject-scoped. `[not built / awaiting owner decision]` fb-live.md:39, 110-114; fb-plan.md:62-63; NAT:174-175; h-proof.md:214-215.

Stack:

- **E15 Depth lens** — the engine half (focus evidence) costs 24-35x the render and yields 3.8 % usable pixels on the weevil, 0.04 % on the 1,444-plane bracket; the evidence policy "needs its own look". The desktop never requests the field. `[not built (lens); built default-off (engine) · MEASURED]` p8-focus-evidence.md:29-44, 233-243.
- **E16 Dead controls** — Soft spots, Alignment and "Detail kept" lenses are disabled or absent; "Compare two renders" is a placeholder with a hover; neither is in the implementation log's not-done list. `[not built · code-checked]` `crates/strehl-ui/src/app-station-stack.rs:42-51, 231, 303-305`.
- **E17 Recipe intents** — Balanced/Draft and "N changes from the defaults" unbuilt; "Maximum detail" and "Cleaner" wait on a measured study. `[not built]` DS2P:779-780.
- **E18 Checks without validated thresholds** — "Empty planes at the ends", "Range covers the subject", the 3 % no-detail bracket. `[partially built · DERIVED/UNVERIFIED]` DS2:350-364; p3-stack.md:49-50.
- **E19 Engine room** — at 6,000 planes it costs 1.33-1.5x its 130-plane figure against a 1.25x budget; nine duplicate views were to be consolidated. `[over budget · MEASURED]` p3-stack.md:386-398; DS2:371-376.
- **E20 Smaller gaps** — peek saturation unapplied; no scale rule (D12); rig card with power-down grace; a sweep is blank for three or four steps after opening a long stack; restoration checks and the Detail control never exercised live; an unknown camera's guessed noise is silent in the desktop. `[not built / unverified]` p3-stack.md:185-192, 292, 335-336; IR:113-114; SETUP:68.

Develop and Export:

- **E21 Zoom latency** — slider drag to overview: median 36.6, p95 86.1, max 114.6 ms. Release-to-sharp slowed from 149 to 240 ms at 7032 px and is 431 ms on the 9504 px four-shot render; 43-45 of 300 frames are not sharp while panning at 100 %. No target is stated. `[measured, accepted without a record · MEASURED]` p7-edit-model.md:316-328; g-zoom.md:153-187; shd-hdr-zoom.md:109-115.
- **E22 Clipping views** — the overlay is a 1024 px mask; the RAW-referred clipping view is unbuilt. `[not built]` g-zoom.md:247-248; SHDI:83.
- **E23 Develop scope limits** — no hand-off to an external editor (D8); white-balance pick clamped to 2x; Magic lasso cannot represent holes; thumbnails ignore crop; standalone TIFFs sit in a separate group. `[not built / design limits]` DS2:462-464; DS2P:963-967; docs/development-and-hdr.md:93-122.
- **E24 Learned "AI Adaptive" profile** — the native runtime exists and is not enabled; the first independent blind review preferred unchanged photographs; HDR is unsupported for it. `[built, not enabled · MEASURED]` docs/development/adaptive-v4-development.md:3-7; docs/development/learned-profile-runtime.md:3-6, 145-173.
- **E25 Export gaps** — "Compare with full size"; Archive outputs missing from the export history; HDR presets, transparency and outputs over 40 Mi pixels unpreviewed, codec loss unsimulated; AVIF size and time models fitted on one photograph; the view shows the preset's 2560 px, argued to be why the owner twice reported soft zoom. `[not built / awaiting owner decision]` p7-edit-model.md:234, 341; g-zoom.md:94-96; g-develop.md:161-201; shd-hdr-zoom.md:34-39.
- **E26 Never tried in the owner's window** — rounds 1-3 of feedback, Develop/Export fixes and HDR zoom were exercised offscreen only; Export and Save version once did nothing while a unit test passed. `[testing gap · UNVERIFIED]` DS2R:118-173; g-develop.md:17-31.
- **E27 Studio 2 "Beyond"** — plate composer; focus-through clip; agent as reviewer with Apply/Dismiss. `[not built]` DS2:642-653.

Agent interface and display:

- **E28 Agent interface** — no commands for test shot, stopped imports, cancels, manual retakes or the plan's subject; the snapshot lacks black share and focus reading; `import_stack` ignores `name` with `parent_id`; JPEG without a colour space gets Rec.2020; the newer handshake-free MCP era is unimplemented. `[not built / known bugs]` p6-capture-model.md:153-156; DS2R:106-107; docs/agent-interface.md:79-82.
- **E29 Display** — no ICC soft proofing; no HDR on Linux; HDR-monitor appearance unverified on this machine. `[not built / UNVERIFIED]` docs/development-and-hdr.md:206-215; docs/development/progressive-display-verification.md:240-243.
- **E30 No end-to-end smoothness measure** — CPU paint timings exclude GPU presentation, decoding and input; no scrub latency is recorded anywhere. `[testing gap]` UIR:399-401.

## (f) Storage, formats, export

- **F1 `strehl thin` / `stack --every N`** — numbers only: every second plane of the scarab saves 25.6 GB at detail energy 0.998-1.000. `[awaiting owner decision; not built · MEASURED]` IMPL20:97-114.
- **F2 Superseded groups left on disk** — 250 MB a retake, never read. `[not built]` P4:378-381.
- **F3 Embedded JPEGs recompressed exactly** — 1.8 % a file with libjxl. `[not built · MEASURED]` P4:371-376.
- **F4 Better lossless predictor** — 22 cross-colour taps: -4.2 to -12.4 % against format 2; decode speed unmeasured. Lossless headroom overall is 8-19 %. `[not built · MEASURED estimate]` P4:383-390; STOR:38-76.
- **F5 Format 2 missed its gate** — 4.32 % smaller but 95.6 ms against 88.0 ms to decode. `[built, gate missed · MEASURED]` I18:259-281.
- **F6 Calibrated compact** — 51.2 to 18.6 GB in 2 min 28 s on one stack at ISO 100; open: second subject, other ISOs, the owner's eye; the table is not per colour; the render speed-up was not shown; it refuses a camera without a profile. `[built, explicit action · MEASURED]` IMPL20:116-126; P4:404-413.
- **F7 Archive housekeeping** — `strehl archive upgrade` unbuilt by owner decision; a damaged format-1 file can decode wrong silently under the default verification; a lossy tier (54 to 23 MB a frame) was considered and not proposed. `[not built / accepted risk]` P2:556-560, 909-911; ST:493-496.
- **F8 Hot captures on the fastest drive** — C: reads 14.6 GB/s against 5.7 GB/s for 19.4-19.8 s against 20.1-20.5 s. `[awaiting owner decision · MEASURED]` P3:142-151.
- **F9 Output compression unconfirmed** — 361 MB photograph and 722 MB master per render. `[unverified]` ST:491.
- **F10 Disk admission ignores compression.** `[known limit]` NAT:124-129.
- **F11 Catalog cap** — one 6,000-plane stack with five renders adds 6.5 MB against a 32 MiB cap; the per-run sidecar is unbuilt. `[not built · MEASURED]` p4-catalog.md:123-130.
- **F12 Export options off or missing** — output sharpening is built and in no preset (owner must judge native crops); no version in the Strehl stamp; AVIF carries Exif only; no C2PA. `[built default-off / not built; awaiting owner decision]` p7-edit-model.md:105-111; h-develop.md:154-169, 266-267.
- **F13 Colour and HDR formats** — general ICC conversion "not implemented yet"; HDR delivery is 10-bit lossy AVIF only; a textured fixture failed its 15-nit error bound (21.9 nits). `[not built / known limit · MEASURED]` docs/export-formats.md:14-36, 61-80.
- **F14 Evidence and replay limits** — float evidence maps kept for at most 384 planes; hex-only runs replay to 512 MiB; older builds refuse newer recipes. `[design limits]` p2-evidence.md:32-33, 285-287; p7-edit-model.md:68-73.
- **F15 Print soft-proofing** — ran against web offset only (25.1-34.1 % out of gamut); needs the owner's printer profile. `[awaiting owner action · MEASURED]` CN:3599-3674.

## (g) Multi-camera, setup, portability

The Setup page is a spec with nothing implemented (no `Station::Setup`, no `setup.rs`; LEDGER:783-796 all "unassigned").

- **G1 Setup station** — a sixth station with four parts (camera, lens, rig, light), six sittings and three ways to a number. `[not built]` SETUP:101-179.
- **G2 Profiles as files (E1)** — the camera noise model and lens colour are compiled two-entry tables ("stopgap ... owed before v1"). `[not built · VERIFIED]` SETUP:68-71, 1499-1537; `crates/strehl-core/src/profile.rs:9-11`.
- **G3 Other makers' RAW (E2)** — only `.arw` is accepted and only RGGB decodes. Of 24 public files the decoder reads 22 (18 Bayer). No stack from another maker has been rendered end to end. `[not built; awaiting capture · MEASURED]` SETUP:1418-1495; SR:24-65.
- **G4 Levels** — in 13 of 18 files data exceed the declared white; `CONTAINER_MAX_DN` is the constant 16383 in about ten places; per-colour black is dropped. `[not built · MEASURED]` SETUP:84, 1453-1462.
- **G5 Dark and Bright in the engine (E3)** — prototype: 40 single shots in 2 min 40 s reproduce the hand-made gain 0.4040 DN/e-. A new body currently costs "an agent's evening". `[not built · MEASURED]` SETUP:77, 87, 601-829.
- **G6 Sittings** — Dark (2 min 52 s), Bright (4 min 40 s), Bright with a white card (never run), Scale (nothing measures scale today; 0.4 % between regions), Detail, Motion Return and Settle, Warm-up (inside 1.05 % from 167 s; one series), "Measure the rig" (20 min 37 s). By-hand Motion and Warm-up never ran. `[not built · MEASURED times]` SETUP:601-1211; SR:192-430.
- **G7 Lens colour with no profile (E4)** — an unknown lens gets no correction today; two passes from zero land within 3.2-36.2 ppm of the shipped profile's result. `[not built; default "yes" · MEASURED]` SETUP:1539-1571.
- **G8 Hard-coded per-rig knowledge** — the cutoff store is keyed by Sony's lens code; lens memory is keyed by focus position only; per-model tables in four desktop files; the self-flat prior is two compiled cases. `[not built]` SETUP:73, 475-480, 1530-1531, 1709-1710.
- **G9 Further readings (P10)** — colour focus, stage level (never measured: the slide stack is too shallow) and live-view offset. `[not built; decision 7]` SETUP:932-952, 1068-1075.
- **G10 Setup infrastructure** — modes with signatures (two A7CR modes share one yet differ 17-18 % in read noise), several setups with import/export, provenance marks, staleness rings, lines in other stations, 12 new UI files, 13 agent requests, 14 fixtures. `[not built]` SETUP:384-398, 520-558, 1385-1397, 1664-1745.
- **G11 Tethering other makers** — out of scope until a body is on the bench; libgphoto2 licence needs an `AGENTS.md` entry first; relative-step focus bodies are UNVERIFIED. `[deferred; awaiting owner decision]` SETUP:300-306, 1786-1819.
- **G12 Excluded by design** — JPEG/TIFF input, a downloadable profile library, chart colour calibration, other makers' pixel shift, flash (no series ever shot), rails driven by Strehl. `[parked]` SETUP:1774, 1782, 1823-1841.
- **G13 GPU and platform portability** — the fast route is Vulkan and discrete-GPU only; bit-identity holds per C runtime (blend maps use the platform `ln`); only Windows has been exercised with real photographs; fonts, Quiet and thread priorities are Windows-only. `[known limits]` P3:326-329; README.md:239-242; p1-shell.md:17.
- **G14 Gear guard and pluggability** — the CA gear guard has never declined a real file; only focus measures have a trait seam, refused on the default backend. `[untested / not built]` CN:2468-2482; STATUS:126; ARCH:1146-1149.
- **G15 Event-driven sequencing seen on one body, firmware and lens**; the focus-metadata reader covers ILCE-7CM2 firmware 2.00/2.01 only. `[untested elsewhere]` P4:471-472; docs/sony-focus-metadata.md:3, 56.
- **G16 Rig profiles (Studio 2 "Beyond")** — per lens and magnification: step, settle, warm-up, micrometres per pixel. `[not built; absorbed by the Setup spec]` DS2:647-648.

## (h) Rig hardware

- **H1 Sway** — 0.46-0.62 px rms vertical at closest focus (0.18 px at life size), about 2.6 Hz or an alias; the close tile keeps 0.32 of vertical fine detail against 0.86. A shorter exposure does not help until about 1/30 s. Frequency and source are unmeasured. `[open · MEASURED; frequency ARGUED]` CT:114-168.
- **H2 Not still between shots** — 7 of 26 four-shot groups clean, 19 at 0.14-0.50 px, no better with nobody walking. `[open, owner's rig work · MEASURED]` GRND:389-395; CSPEC:377-386.
- **H3 Thermal drift** — 6 px in 250 s after the light comes on, then about 0.1 px a minute. `[open · MEASURED; cause ARGUED]` GRND:354-355, 396-397.
- **H4 Light** — falls 8-10.9 % from cold; 5-7 % between groups; a +4 % step at six and a half minutes; colour still moving at 3 min 24 s. `[open · MEASURED]` SETUP:89; SR:216-218.
- **H5 More light or a strobe** — each 0.1 s off the shutter is 0.4 s a plane; flat areas reach only about 10 % of full scale at 0.6 s ISO 100. `[not built; awaiting owner decision · UNVERIFIED]` P3:505-507; IMPL20:136-163.
- **H6 No way to move the subject by a known amount** — blocks tiled capture. `[deferred]` SHD:507-508, 629-633.
- **H7 Objectives** — the lens at closest focus is NA about 0.12, near a 5x objective; objectives pay from 10x. `[parked · DERIVED]` SHD:648-660.
- **H8 Rail capture** — deferred since v1 for lack of hardware; "never silently apply the breathing model to rail data". `[deferred]` CREF:43-51; ARCH:1164-1165.

Outside the repository: the session memory index records a macro-rail research note (2026-11-25) and a rigid-frame design v3 not yet confirmed by the owner; neither is in the repo docs.

## (i) Testing, tooling, process debt

- **I1 Failing checks** — 8-13 `strehl-cli` research-control tests fail without private data; the `Command::Stack` doctest fails; clippy `-D warnings` fails on core and CLI (33-118 findings); `cargo fmt --check` fails in several files. `[known debt · MEASURED]` DS2R:167-171; FUS:99-111; CONTRIBUTING.md:32-40.
- **I2 Switch ratchet failing** — `python scripts/check-defaults.py` exits 1: 129 of 218 switches undeclared, `STREHL_RESTORE` flagged dark, 120 CLI flags unaudited; the five positive four-shot switches are declared `control`, so the audit does not flag them. `[known debt; run during this inventory]` scripts/check-defaults.py:48-49, 1113-1168.
- **I3 Milestone ledger has no close-out** — about twenty M-rows read "live"; the `cpf-*` rows have no state; performance rounds and capture round 4 were never allocated rows. `[process debt]` LEDGER:49-103, 767-774; P4:14-15.
- **I4 Independent review backlog** — every A7CR quality, capture and setup measurement is author-run. `[UNVERIFIED]` LEDGER:703-708, 782.
- **I5 Second-subject rule has no harness** — every bar was run by hand with scripts on one run. `[not built]` QI:13-14.
- **I6 Instrument blind spots** — half-stack signal counts sensor pattern, election-made detail and copied channels; `halo-distance.py` reads 3.85 from geometry on a refined arm; exposure comparisons must be clip-matched (unmatched 0.51-0.61, matched 0.91-1.00). `[method debt]` QP:574-621; QI:239-243; CT:64-67.
- **I7 Byte-freeze rows** — `coffee-bean-20-gate2-unaligned` is stale; the three sidecar rows do not run (their maps are refused); there is no aligned pyramid row. `[known debt · MEASURED]` IQ:871-885; STATUS:8851-8853.
- **I8 Isolation and identity** — `STREHL_WARPMAP` isolation is unusable for four-shot captures; base and new binaries report one build id on a dirty tree; cross-build byte comparisons must force `STREHL_BUILD_ID`. `[known gaps]` PC:39-41; DET:53-54; p2-evidence.md:375-381.
- **I9 Evidence outside the repository** — `outputs/a7cr-perf*`, `C:/strehl-scratch/...` (13 GB), the R1 patch, F1's fixtures gone from disk. `[process debt]` P1:1134-1159; FIX25:10-13; CAL27:42-44.
- **I10 Tooling** — `build-pi.sh` breaks on a CRLF checkout and needs `wsl -u root`; the capture replayer has no fault cases; offscreen runs share the owner's thumbnail caches; `survey-cmd.rs` and `highlight-fusion.rs` duplicate code. `[known debt]` h-retake.md:283; IMPL20:220-221; ST:431-434; CEN:31-34.
- **I11 Stale documents** — README and ARCHITECTURE describe the pre-A7CR product ("GPU is entirely unused"); `pi-capture.md` contradicts itself (lines 116-126 against 135-148); `native-capture.md` describes on-the-spot retakes; the desktop README says the lenses work; the settings audit says the confidence map is on; `capture-reference.md` names the A7C II; ON stops at 2026-09-07. `[docs debt · code-checked]`
- **I12 Release** — no Windows or Apple signing; `package-desktop.ps1` does not vendor dependencies; the pinned native renderer is missing from a clean checkout. `[known debt]` docs/public-release.md:56-57; docs/native-rendering.md:13.
- **I13 Outstanding A7CR captures** — second four-shot subject (with single-shot); coin re-shot quiet (19 of 107 groups smeared); neutral slide stack under the stack lights (30-40 planes); shadow reference; optional 256-frame flats; light-balance pair; razor-blade edge; white card; flat target through focus; ruler with the slide; a second maker's stack. `[awaiting capture]` CN:10-67; SETUP:1770-1777.
- **I14 Old scorecard asks** — Zerene email and $289 licence, 1,092 + 1,215-frame sessions, tilted ruler, M4 flats, IBIS/OSS confirmation, quiet-host timing. `[awaiting owner action, pre-pivot; none marked retired]` ON:8-129, 548-732, 1257-1634.

## (j) Older parked research ideas

- **J1 Breathing super-resolution** — rejected: C arm gains 19-28 % MSE in realistic synthetic rows but nothing visible over sharpness-selected fusion. "What would change this": two-dimensional sub-pixel diversity at equal focus, where synthetic rows show about 50 % error reduction. The rejection depended on one-dimensional diversity, so pixel shift changes the premise. `[rejected (measured) · DERIVED]` SR01:63-124.
- **J2 Joint focus-and-shift reconstruction, visibility-aware support** — a latent colour image fitted from all observations with measured PSF and noise; layer-aware handling of depth boundaries. `[proposed, never commissioned · ARGUED]` experiments/sony-upgrade-2026-11-07/results.md:223-256.
- **J3 Sixteen-shot and bare-lens route** — bare lens N_eff about 6.5, green cutoff about 285 cycles/mm against 133 sampled by four shots. `[not built · DERIVED]` FP:195-203.
- **J4 Per-channel focus offset for longitudinal CA** — the offset is real (R-G -1.92 frames on the flat slide) but folding red and blue from another frame raised fringing (red 2.965 % to 10.341 %) because of inter-frame placement error. `[rejected (measured)]` IQ:635-688.
- **J5 RGB fusion instead of re-mosaic** — chroma rose 1.48-1.57x on the old Bayer path. Colour carry under pixel shift later did this with measured colour. `[rejected on Bayer input · MEASURED]` IQ:543-561.
- **J6 Deconvolution** — M115: `R_SNR` 1.0014, CI [0.965, 1.038]. Open questions remain on the guarded arm D' and whether the diffraction term is safe once aligned. `[measured null; two questions unscored]` LEDGER:78; SYN §10 q117, q121.
- **J7 Novelty bets never tried** — monocular depth prior as an ordinal regulariser; diffraction-plus-defocus PSF modelling. `[UNVERIFIED]` SYN:4120-4122.
- **J8 Multi-stack sessions** — compiled only with the `multi-stack` feature since 2026-11-04 and paused. Open: the automatic best-result workflow; close-up insertion; cross-ISO pooling; wider mosaic (603 nominations, zero qualified cells); original-CFA reconstruction (0.468 % coverage, no gain); exposure-range benefit unproved. `[built default-off, paused · MEASURED]` MS:7-11, 35-38; MSH:84-105, 223-224, 291-319.
- **J9 Tiled capture** — deferred by the owner 2026-11-23. The close tile at 2.83x shows about twice the real detail with a third of the vertical detail missing; storage is 120-300 GB a subject. "Remove the sway before planning tiles." `[deferred · MEASURED/DERIVED]` SHD:595-665; CT:29-54.
- **J10 Plugin architecture** — one seam of five; out-of-tree plugins inherit an unsolved dependency-typing problem. `[parked]` SYN:4204-4210; STATUS:126.
- **J11 SOTA scorecard** — 0 of 12 axes passed; no admissible detail instrument after six candidate families; comparator licences unbought. `[paused, pre-pivot]` STATUS:35-107, 8561-8657.
- **J12 September quality queue** — `ordered-focus-support` was "the next implementation" and is unverified; "glare, ghosting and occlusion defects remain unresolved". `[paused]` docs/proposals/2026-09-quality-path.md:28-40.
- **J13 October paused scopes** — two briefs deferred and never dispatched (`marigold-far-correspondence`, `iteration-build-profile`); the final CFA colour pilot "SOURCE READY, UNEXECUTED"; the membership-pyramid review unfinished. `[paused]` EXH:1256-1336; LEDGER:565.
- **J14 Unresolved ledger rows** — M130 crop-early build, M128/M129 aperture ladders, M119 gear identity ("287 passing tests and zero consumers"). `[unresolved]` LEDGER:82, 94-96.
- **J15 Old lens captures never delivered** — bare lens against the 2x converter, aperture ladder f/11-f/22, pupil-diameter bench measurement, bright-on-dark halo subject, clipped saturated subject. These characterise the lens, so they transfer to the A7CR. `[awaiting capture]` CN:2419-2557, 3148-3243, 3867-3987.
- **J16 SYNTHESIS open questions still relevant** — PRNU measurement (q155); clip mask before the focus volume (q134); `--target-n-eff` as a product feature (q135); excluding censored contributors (q160). `[open]` SYN §10.

## List 1: switches gating features that are off by default

The desktop strips every inherited `STREHL_*` variable from a render (`crates/strehl-ui/src/jobs.rs:972-1011`), so an env-only switch cannot reach a desktop render without a code change.

| Switch | What it does | Why still off |
| --- | --- | --- |
| `STREHL_PIXEL_SHIFT=remosaic` | Assembles four-shot groups | CLI default is off; the desktop and `follow --out` set it. A bare `strehl stack` treats 784 RAWs as ordinary frames |
| `STREHL_SELF_FLAT=on` | Flat field from the stack's own frames | One subject; +125 s; forces CPU preparation |
| `STREHL_CA_COMPONENTS=on` | Red and blue registered by component | One subject and light; red mid band misses its bar; CPU preparation |
| `STREHL_CHROMA_FILTER=measured` | Wiener filter of colour differences | Needs CA components on; low-colour check not done; streaks unexplained |
| `STREHL_OPTICAL_RESTORE_GATHER=on` | Gather kernel in the restoration model | Near null |
| `STREHL_FUSION=calibrated` / `depth` | Depth-guided fusion | Blue SNR and dark-level bars missed; no shadow reference; CPU fold only; 2.5x time |
| `STREHL_FUSION_COARSE=election`, `STREHL_FUSION_WIDTH` | Experiment knobs | The first is measured defective |
| `STREHL_REFINE_FRAMES=on` | Per-plane registration rate | Measured harmful |
| `STREHL_AXIAL_CA=on` | Red and blue from their own focus frame | One subject; 2.5x time; refused with pixel shift, defect, GPU fold |
| `STREHL_CARRY_RGB`, `STREHL_OPTICAL_RESTORE` | Colour carry, optical restoration | On under pixel-shift assembly only; off for single-shot stacks |
| `STREHL_OPTICAL_RESTORE_CUTOFF=r,g,b` | Lets a single-shot stack be restored | No automatic source of cutoffs |
| `STREHL_DETAIL=crisp` (`--detail`) | Stronger restoration (B = 3.3) | Default is `safe` (1.7) by owner decision; Crisp misses on two stacks |
| `STREHL_DEFECT=on`, `STREHL_DEFECT_MAP`, `_ARM`, `_HOT_FLOOR` | Dust and hot-pixel correction | A stale map manufactures the defect; no A7CR map; hot arm a measured null (1.5 DN) |
| `STREHL_RESTORE=<cap>` | Wiener restore of the gather kernel | "A finished stage nobody switched on"; inert at calibrated noise |
| `STREHL_TEMPORAL_ENERGY=on` | Neighbour-guided finest bands | Erases single-frame detail; placebo reproduces the gain |
| `STREHL_FIX_HALO=1` | Halo correction | Estimator path only; erases real hairs |
| `STREHL_SOFT_GATE` | Soft admission kernel | Estimator only; byte-inert on the pyramid default |
| `STREHL_ROBUST_ELECTION` | Robust election arm | Never wired into the render path |
| `STREHL_VEIL` | Veiling stage | Estimator path only |
| `STREHL_PHOTOMETRIC` | Per-frame gain | Registry says "on", backend `estimator`; refused on the pyramid default |
| `STREHL_DEMOSAIC` | Directional demosaic arm | Default `malvar`; the directional arm was rejected on real captures |
| `--resampler lanczos3` | Sharper resampler | Measured better on the old corpus, not promoted; on the A7CR detail and noise both x1.11 |
| `--focus-evidence` / `STREHL_FOCUS_EVIDENCE` | Focus ordinals and ambiguity for ordinary stacks | 24-35x render time; 3.8 % usable coverage |
| `--confidence-map` / `STREHL_CONFIDENCE_MAP` | Observation-balance map | A second CPU decode and warp of every frame (50.4 s) |
| `--sensor-master` | Exact merged CFA export | Opt-in by design |
| Cargo features `multi-stack`, `direct-cfa-gather`, `research-lens-warp` | Sessions and research consumers | Experimental; sessions paused by the owner |
| Host `error_correction`, `manage_power` | Retakes; switched light and power | Default false in `crates/strehl-capture/src/worker.rs:126-129` |
| Plan `highlight` | Highlight exposure groups | Only when the Exposure step chooses them (default every 2nd plane) |
| `strehl compact` | Calibrated lossy archive | Explicit, irreversible, qualified on one stack |
| Output sharpening; `embed_recipe` | Export options | No preset uses sharpening; recipe embedding leaked notes |

Named in documents and absent from code: `STREHL_SUPERVISOR`, `STREHL_PLAN`, `STREHL_PREVIEW_CHECK`, `STREHL_SETUP_DIR`, `STREHL_CA_ZERO_PROFILE`, `STREHL_OCCLUSION_STREAM`, `STREHL_OCCLUSION_OPACITY`, `STREHL_LOCA_DELAY` (the last three exist only as archived patches).

On by default with a kill switch, listed so they are not mistaken for open: `STREHL_GPU_FOLD=auto`, `STREHL_GPU_PREP`, `STREHL_DEVICE_FINISH`, `STREHL_DEPTH_PASS=fused`, `STREHL_HIGHLIGHT_FUSION`, `STREHL_PIXEL_SHIFT_RESIDUAL=compensate`, `STREHL_FIX_CA` (gear-matched), `STREHL_SMOOTH` (lambda 1.0), `STREHL_GATE_FLOOR`, `STREHL_FULLRES_GATHER`, `STREHL_GROUP_JOURNAL`, `STREHL_EDGE_JOURNAL`.

## List 2: pending owner decisions

A7CR quality:
1. Default-on, per item, for self flat, CA components, chroma filter, gather kernel and calibrated fusion, "after the second subject" (QP:662-665).
2. Confirm carry and restoration as the four-shot default on a second subject (FP:925-926).
3. Shoot the captures in I13; buy and try a magenta gel (QP:60, 900-916).
4. Election-with-switches against calibrated fusion on smooth areas (QI:374-377); a taste control on the chroma shrinkage (QP:433-434).
5. A look at native crops: base, fused, fused with Tame glints; the Detail strengths; the tone shoulder (0.80) and target (0.85); the darker weevil (SHDI:74-75; DET:124-129, 163-164).
6. When to revisit tiled capture (SHD:550).

Setup page (SETUP:1850-1862), each with a default:
7. Names. 8. Files first or a tethering driver now. 9. Engine white from the measured clip. 10. Measure lens colour per stack with no profile. 11. Dust map and fixed pattern drawn only or applied. 12. Own measurement or shipped profile. 13. Three further readings, and when.
14. Driver licence entry in `AGENTS.md`; later decisions on long-exposure noise and per-colour gain (SETUP:431-434, 1776, 1816-1819).

Performance and storage:
15. D1 CA residual under default settings so Adjust restacks skip the preview; D2 hot captures on C:; D3 draft tier (all "pocketed", P3:536-556).
16. CLI default for `STREHL_PIXEL_SHIFT`; amending the no-aligned-volume invariant for a prepared-frame cache (GF:139-142); unmeasurable-depth stacks rendering twice (P1:1068-1070).
17. Thin stacks already on disk (P4:451-452); more light and an Ethernet cable to the Pi (P4:464-465); 2000 ms settle on every plane (IMPL20:72-73); the K6 single-shot test (P4:335-340).
18. Compact beyond one stack; calibrated compression on the Pi; archive retention and a lossy tier (P4:409-410, 440-442; ST:493-521).

Capture workflow:
19. Sharp depth at the median or the narrowest tenth (FLOW:705); self-stopping capture and per-subject retention (CSPEC:641-650); re-render the dragonfly with its highlight groups (CSPEC:680).
20. Delete test-shot runs; auto re-stack after late retakes; the one-shot-run threshold; Glance content; collection for a new subject (p6-capture-model.md:142-144; h-retake.md:363-374; h-proof.md:214-215; h-subjects.md:171-173).

Desktop:
21. Trim sources (D9); extending a stack (D13); the depth lens and its evidence policy (D6); typeface or egui upgrade; the Export view showing file pixels.
22. Separate copyright and description switches; a version in the stamp; output sharpening in a preset; tidying the catalog (h-develop.md:264-267; p7-edit-model.md:109-111; p4-catalog.md:100-118).
23. No recorded acceptance of the 6,000-plane engine-room miss or the slower release-to-sharp, though the plan requires one (DS2P:264-265).

Older:
24. Whether to resume multi-stack work and the October deferred scopes (MSH:179-183; EXH:1305-1308).
25. Scorecard-era decisions: Zerene and Helicon purchases, rule 4, nine unratified additions, M4 flats option (ON:331-362, 587-591, 1396-1415, 1849-2068).

## List 3: measured harmful or null

Merge, fusion, restoration:
- Frame refinement v1: fine detail 0.814 to 0.783 (QI:191-253).
- Fusion gated on agreement with the election: removes the gain (QR1:314-319). Calibrated fusion with bands per site plane: detail stuck at 0.92 (QI:146-150).
- Joint three-channel filter to borrow detail: 1.00-1.07x. Locally adaptive restoration: 1-2 %. Wider or signed weights across focus: ceiling 7.6 best frames (QR2:54, 219-226, 281-297).
- Gather kernel on its own: SNR unchanged (QI:255-279). Sharper resampler: detail and noise both x1.11. `hard-max`: detail x1.13, noise x1.85 (FP:613-615).
- Member-residual compensation at N_eff 12: neutral against uncompensated assembly; the 1.43x gain came from rescuing demoted groups (FP:885-904).
- Axial colour, first version: fine detail -5 to -7 % (FP:295-318). Chroma smoothing at 2 px: colour edges smear (FP:702-708). Linear restoration on a specular subject: -259 DN beside a glint (FP:68).
- Pixel shift as resolution at this aperture: indistinguishable from four averaged exposures on a still group (AI14:147-152).
- Defect map for four-shot stacks: no photosite more than 5 % off (QR2:495-501). A stiffer rig for member scatter: already at the static floor of 0.05-0.08 px (QR2:484-493).
- Cutoff-fit repairs: subtracting the noise spectrum, dropping near-pinned tiles, selecting sub-ceiling tiles (IR:28-44). The fixed 0.70 px target: amplitude 0.83/0.66 (RES:236-245).
- A finer focus step and merge changes for detail: the stack already keeps 1.13-1.59 of its sharpest plane's signal power (SHD:511-519).
- A clip mask in the election (M54); an outlier mask (fires on 29.55 % of a stationary subject); a soft gate (cuts a textured patch 30.5 %); a fitted shrinkage correction (0 of 18 cross-scene pairs, worst 83.4x worse); `GAIN_ONLY` PRNU (8.89 % against 8.22 %); deconvolution; crop-early; blur-equalised edges (LEDGER:41, 54, 75, 78, 86; ELED:134-139; CN:192-240, 528-589).
- Occlusion rules without an opacity estimate; per-channel focus offset; RGB fusion on Bayer input; fade ranges and a size test for glint taming (IQ:475-496, 543-688).
- Breathing super-resolution; the held-out raw-sample metric as a detail discriminator (SR01:53-61, 112-118).
- Multi-stack: lighting-group blends, original-CFA reconstruction, close-ups, mosaic models (MSH:96-118, 148-149, 224, 294-297).
- Deep-stack softening: absent at HEAD on bug-4 (0.986-1.035 across deciles) (SI02:202-217).

Performance:
- WSL2 (52-54 s against 36 s); a faster drive (0.7 s); the R1 stager; deeper read-ahead (22.8 s, 37.9 GB); an integrated GPU (99.8 s against 36.5 s CPU); a 16-thread fold pool; more decoders; twelve reference slots; file-sized decode jobs; `target-cpu=native` (4 %); memory-mapped reads (P3:36-52, 142-151; I18:53-73; I19:106-139).
- Format-2 tuning and group-aware compression (0.27-3.98 %); cross-frame lossless coding (2.8-3.8 %); JPEG-LS or JPEG XL for sensor data (10-15x slower decode) (I18:276-279; STOR:59-97).
- Depth-sparse fold and fold-at-arrival as exact changes; a fold checkpoint (P3:274-288, 318-321, 524-526).
- Session look-ahead (579 s against 550 s, 20.6 GB) and parallel sampler extraction (SI02:184-227).
- Focus evidence as a default (E15). Higher AVIF effort: 172.5 s against 39.0 s for 2.6 % (g-develop.md:120-124).

Capture:
- Settle time: no effect from 100 ms to 2 s; the 200 ms pause before full press (5.58 against 5.42 s) (SR:345-357; PIPE:74-75).
- ISO in place of exposure (SNR 12.1 against 11.0); finer steps for noise (-21 to +19 %, no direction); every fourth plane (detail 0.943-0.967) (IMPL20:153-193).
- A 1 s exposure at closest focus (keeps 0.65-0.82 of fine signal); a shorter exposure as the cure for a moved group (CT:69-79; GRND:321-327).
- Highlight groups only where the glints are (pins at every one of 76 positions); skipping the dense cluster; the half-height sweep rule; energy-against-noise and band-ratio focus measures; the engine's "core" bounds (GRND:72-126, 204-250).
- Subject-weighted plane check and `focus-step --subject` on dark backdrops: no change (S4R:58-81). Level difference as a mask seed (MASK:101-106). A census without long-frame confirmation: 7,811 false highlights (CEN:165-174).
- A cap with a switched light (within 0.5 %); live view for settle timing; stage level from the slide stack (SR:393-430).
- Sony AF metadata as a focus prior: no improvement (docs/sony-focus-metadata.md:62-64).
- Proof from camera previews as an acceptance metric; raw per-pixel sharpest-frame depth (speckle 34.4 % against 0.868 %) (DS2:323-325, 403-409).

## Disagreements settled against the code

- STATUS and ARCHITECTURE say the GPU is unused; the GPU fold is the default (`default = ["gpu"]`, `STREHL_GPU_FOLD=auto`).
- The four-shot proposal and logs say "uncommitted"; the code is on main (`ace830def`), all switches default off.
- `STREHL_PHOTOMETRIC`: CN says off, the registry says on. It is on for the estimator path and refused on the pyramid default.
- CN's "six of seven switches off" is stale: CA is on for matched gear and alignment smoothing has a built-in default; only `STREHL_FIX_HALO` is still off.
- The subject plan says stages Q, S, X, R and D are built; the brush, depth limit, RAW-referred clipping view, probe group, infill and X5 pause are absent from code.
- The calibration spec says the old advice functions are deleted; all four are still present. Its status line says nothing is built; nearly all of it is.
- The Studio 2 plan implies the Soft spots lens and compare-two-renders exist; code has disabled placeholders.
- A "Depth lens" was added on 2026-11-27, but in the Capture live view from the calibration sweep; the Stack station's lens is still unbuilt.
- The settings audit says the confidence map is on; code has `confidence_map: false`.
- The memory note "not installed, Pi not deployed" for 2026-11-23 is superseded: the impl log records Pi deploys and rig gates on 2026-11-24.
- Plan 3 says the USB link is still USB 2.0; resolved 2026-11-20.

## Unwritten gaps noticed (not in any document)

1. **Default-off quality work cannot be promoted as things stand.** The five measured-positive four-shot switches are unreachable from the desktop, force the CPU route, and have no timing against the GPU default, which the shipping-performance rule requires.
2. **The second-subject capture gates about eight defaults and is not scheduled.** A weevil four-shot stack already exists, and nobody has re-run the instruments on it.
3. **A capture starts 5 s after the light while calibration waits 150 s.** The first minutes of a managed-power capture are shot during the 11 % fall and the 4-6 px drift.
4. **Four-shot yield is never counted.** The demote verdict is far stricter than the retake gate, so many planes stack from one shot, with no figure before Start or after the render. The tool also offers a shadow pass the engine ignores.
5. **Stored rig knowledge has no optics identity.** Lens memory, `lens-travel.json` and the cutoff store carry no lens, converter, aperture or camera key; changing optics silently reuses them.
6. **A bare `strehl stack` on a four-shot folder stacks 784 ordinary frames.** No document records the trap or proposes detection.
7. **The white-level decision blocks three shipped things** (the census's pin prediction, the plane checker's pinned cue, the highlight guard) and no document orders the fix.
8. **Smoothness has three unattributed spike classes and no end-to-end capture.** The owner's 4K window always takes the plane view's RAW path at fit, which may make the stalled case the default.
9. **No current owner-actions or capture list exists after the pivot**, the ledger has no close-out, and the switch ratchet has been failing unrecorded.
10. **Lens-level questions were never re-asked for the A7CR.** The old bare-lens, aperture-ladder and pupil captures transfer; the second base ISO at 400 (read noise 1.386 e- against 3.30 e-) is never considered for highlight or shadow groups; no sitting measures the sway's frequency or source.

## Coverage

Eight slices were read in full by parallel readers (four-shot quality, performance, capture and storage, Studio 2 proposals, Studio 2 phase notes, setup and subject plans, owner actions and captures, reference docs and ledgers). STATUS.md, SYNTHESIS.md, the September proposals, the early-November Sony experiments and docs/development were read directly, by heading map and targeted grep, not end to end. LEDGER lines 200-656 and EXH lines 19-940 were filtered for non-done states only. Line numbers come from those readings; I re-checked switch defaults against `scripts/check-defaults.py` and the definition sites, not every cited line.