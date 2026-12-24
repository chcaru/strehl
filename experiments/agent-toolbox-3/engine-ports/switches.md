# `STREHL_*` switches read by the engine

Read from the source on 2026-12-23, commit d0e37a01d, without building or running anything.

How to read it:

- Paths are relative to `crates/`, unless they start with `experiments/` (then relative to the repository root).
- "Default" is what the parsing code does when the variable is unset. For most switches an empty value means the same.
- "error" on a bad value is the usual rule. Where a bad value is ignored or warned about instead, the row says so.
- "plane px" is one value per 2 x 2 colour quad: half the sensor's width and height. "Analysis grid" is the plane grid after the coverage crop.
- A command-line flag beats its switch where the row names a flag.
- Kinds: choice (changes the picture), dump (writes an intermediate field), check (compares or tests, changes nothing), trace (prints or logs), resource (threads, memory, device, files, speed).
- Switches that plant a known error, or that only tests read, are counted as check.

## Raw and archive reading

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_ARCHIVE_FORMAT | 2 | 1; anything else is 2 | Storage format of newly written RAW archives; same samples | resource | strehl-raw-codec/src/archive.rs:42 |
| STREHL_ARCHIVE_VERIFY | recorded | always; anything else is recorded | Hash every full archive decode, or trust recorded receipts | check | strehl-raw/src/trust.rs:38 |
| STREHL_COLOUR_MATRIX | daylight | daylight, interpolate; unknown warns, daylight | Camera colour matrix: daylight one, or interpolated for the light | choice | strehl-raw/src/lib.rs:363 |
| STREHL_RAW_DECODER | native | rawler; anything else is native | Use the linked decoder instead of the engine's own; same samples | resource | strehl-raw/src/lib.rs:782 |
| STREHL_READ_AHEAD_MB | 3072 | whole MB over 0; bad value gives default | Most file bytes read ahead and not yet decoded | resource | strehl-raw-codec/src/preload.rs:49 |
| STREHL_READ_MODE | auto | auto, buffered, unbuffered; unknown gives auto | How RAW files are read from disk | resource | strehl-raw-codec/src/preload.rs:46 |
| STREHL_SONY_FOCUS_AUDIT | on | exactly 0 turns it off; anything else on | Prints a summary of the Sony focus metadata before a stack | trace | strehl-cli/src/sony-focus-cmd.rs:591 |

## Four-shot groups (pixel shift)

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_PIXEL_SHIFT | off | off, remosaic, remosaic-ungated, member1 | Assemble four-shot groups; ungated ignores tolerances; member1 folds first shots only | choice | strehl-cli/src/pixel-shift-cmd.rs:794 |
| STREHL_PIXEL_SHIFT_ASSEMBLY | refused | gated, refused, measured, negate, measured-unscaled, exact, exact-unscaled | Which groups are rebuilt from measured positions; negate is a placebo | choice | strehl-cli/src/measured-assembly.rs:94 |
| STREHL_PIXEL_SHIFT_OFFSETS | windows-first | witness, windows, windows-first | Where a group's member offsets are measured from | choice | strehl-cli/src/pixel-shift-offsets.rs:30 |
| STREHL_PIXEL_SHIFT_RESIDUAL | compensate | off, compensate, negate | Correct members' leftover subpixel displacement at the gather; negate is a placebo | choice | strehl-cli/src/pixel-shift-cmd.rs:711 |
| STREHL_GROUP_CHECK_GAIN | on | on/1, off/0 | Fit an exposure gain term when members are registered | choice | strehl-cli/src/pixel-shift-cmd.rs:1795 |
| STREHL_GROUP_CHECK_DEVICE | auto | auto, off | Measure groups on the GPU; same bits; off when STREHL_GPU_FOLD=off | resource | strehl-cli/src/pixel-shift-cmd.rs:1944 |
| STREHL_GROUP_CHECK_VERIFY | off | 1 | Repeat the GPU group measurement on the CPU; stop on any difference | check | strehl-cli/src/pixel-shift-cmd.rs:1948 |
| STREHL_GROUP_CHECK_PROFILE | unset | any value, even empty (doc says =1) | Prints step times of the GPU group measurement | trace | strehl-gpu/src/group-check.rs:53 |
| STREHL_GROUP_JOURNAL | on | on/1, off/0 | Keep group measurements in the cache folder's `groups/` | resource | strehl-cli/src/pixel-shift-cmd.rs:856 |
| STREHL_DEMOTED_MEMBERS | off | off/0, fold, negate | Fold a refused group's other shots as single-shot light; negate is a placebo | choice | strehl-cli/src/demoted-members.rs:48 |
| STREHL_DEMOTED_NOISE | off | off/0, model, relative, placebo:I,J,... | Gate assembled and single-shot planes each at their own noise | choice | strehl-cli/src/demoted-noise.rs:41 |
| STREHL_FILLED_SITES | off | off/0, noise; assemble is refused (not built) | Put the body's filled-in sites map into the noise model | choice | strehl-cli/src/filled-sites.rs:24 |
| STREHL_FOLLOW_RETAKE_PLANES | none | comma list of plane numbers | `strehl follow` reports these planes for retaking, to test that path | check | strehl-cli/src/follow-cmd.rs:106 |
| STREHL_FOLLOW_SMEAR | auto | auto, on, off; unknown warns | Measure and report frame movement during `strehl follow` | trace | strehl-cli/src/follow-smear.rs:53 |
| STREHL_CAPTURE_CHECKS | unset | path to a capture-checks.json | The capture's stored verdicts, read for a render's wording | trace | strehl-cli/src/follow-smear.rs:997 |

## Alignment and warp

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_ALIGN | on | 0/off/false/no; zoom; anything else on | Register the frames; zoom keeps only the coverage enlargement (control) | choice | strehl-cli/src/align_cmd.rs:1909 |
| STREHL_WARPMAP | unset | path to a warp map file | Use this alignment map, write nothing; any mismatch is an error | choice | strehl-cli/src/merge_cmd.rs:2488 |
| STREHL_COVER | scale | scale/1/on/true/yes, crop, 0/off/false/no | Fill edges by enlarging or cropping; off leaves bad edges (`--cover`) | choice | strehl-cli/src/align_cmd.rs:1920 |
| STREHL_SMOOTH | 1.0 | off, number 0 or more; bad value warns, default | Strength of the smooth-track prior in the global solve | choice | strehl-cli/src/align_cmd.rs:1526 |
| STREHL_SMOOTH_HUBER | 1.0 px | off, number over 0; bad value means none | Robust limit of that prior, plane px | choice | strehl-cli/src/align_cmd.rs:1544 |
| STREHL_ALIGN_ROTATION | free | free/off, zero, linear, drift=W, drift:W (W 0 or more) | Constrain rotation in the global solve | choice | strehl-cli/src/align-rotation.rs:25 |
| STREHL_ALIGN_EDGES_OUT | unset | file path | `strehl align` only: writes the solve's edges and placements as JSON | dump | strehl-cli/src/align-rotation.rs:26 |
| STREHL_ALIGN_TILES | infocus | infocus/in-focus/on, ladder/off | Solve from in-focus tiles, or the older whole-frame ladder | choice | strehl-cli/src/align-infocus.rs:82 |
| STREHL_ALIGN_CAP | from the stack's data | fraction of full scale, over 0 to 1 | Cap bright light before registration | choice | strehl-cli/src/align-infocus.rs:83 |
| STREHL_ALIGN_GLINTS | mask | mask, keep | Leave glints out of the registration tiles | choice | strehl-cli/src/align-infocus.rs:84 |
| STREHL_ALIGN_INFOCUS | 0.30 | 0 up to but not 1 | How near its best focus a cell must be to count | choice | strehl-cli/src/align-infocus.rs:85 |
| STREHL_ALIGN_INFOCUS_ROTATION | zero | zero, free | Whether the in-focus solve may rotate frames | choice | strehl-cli/src/align-infocus.rs:86 |
| STREHL_ALIGN_SCALE | auto | auto, track, poly | Model of scale through focus in the in-focus solve | choice | strehl-cli/src/align-infocus.rs:87 |
| STREHL_ALIGN_CHOICE | census | census, infocus, ladder | Which of the two solves is kept; census compares them | choice | strehl-cli/src/align-infocus.rs:88 |
| STREHL_ALIGN_CENSUS_PLANT | none | frame:dx:dy, plane px | Plants an error in the census measurement alone | check | strehl-cli/src/align-infocus.rs:89 |
| STREHL_ALIGN_INFOCUS_REPORT | unset | folder | Writes the in-focus solve's outcome, tiles and tracks | dump | strehl-cli/src/align-infocus.rs:90 |
| STREHL_ALIGN_INFOCUS_STOP | unset | any non-empty value | Stops the render with an error after the in-focus solve | check | strehl-cli/src/align-infocus.rs:92 |
| STREHL_ALIGN_INFOCUS_FLOOR | 4.0 | number 0 or more | Least tile content, as a multiple of the band's noise energy | choice | strehl-cli/src/align-infocus.rs:94 |
| STREHL_ALIGN_INFOCUS_MASK | shifted | shifted, same | Whether the in-focus mask moves with the frame's shift | choice | strehl-cli/src/align-infocus.rs:102 |
| STREHL_ALIGN_INFOCUS_PASSES | 1 | 1, 2 | Passes of the in-focus solve | choice | strehl-cli/src/align-infocus.rs:112 |
| STREHL_EDGE_JOURNAL | on | on/1, off/0 | Keep measured alignment edges on disk for later solves | resource | strehl-cli/src/align-edge-journal.rs:39 |
| STREHL_FOLLOW_ALIGN_MB | 10240 | whole MB; 0 is off | Memory for live alignment planes in `strehl follow` | resource | strehl-cli/src/align_cmd.rs:795 |
| STREHL_WARP_WRITEBACK | parallel | parallel, serial | How warped rows are written back; same pixels | resource | strehl-cli/src/align_cmd.rs:3749 |
| STREHL_NO_WIDE_VECTORS | unset | any value, even empty | Do not use the AVX-512 copy of the registration code | resource | strehl-core/src/align.rs:1164 |
| STREHL_GUIDE_FRAMES | `<stack>/guide/guide.json` if there | path to guide.json or its folder | Names the stopped-down guide frames for alignment | choice | strehl-cli/src/guide-frames.rs:31 |
| STREHL_GUIDE_ALIGN | off | on/1, off/0 | Add direct edges from planes to guide frames in the solve | choice | strehl-cli/src/guide-align.rs:77 |
| STREHL_GUIDE_SWEEP | both | both, before, after | Which guide sweep is used for alignment | choice | strehl-cli/src/guide-align.rs:78 |
| STREHL_GUIDE_WINDOW | 600 | focus units over 0 | How far from a guide frame's focus a plane may be | choice | strehl-cli/src/guide-align.rs:79 |
| STREHL_GUIDE_SHARP | 0.5 | ratio 0 or more; 0 uses every tile | How near its best focus a guide edge's tile must be | choice | strehl-cli/src/guide-align.rs:80 |
| STREHL_GUIDE_GRID | 24x16 | columns x rows, each 2 to 64 | Tile grid of the guide edges | choice | strehl-cli/src/guide-align.rs:84 |
| STREHL_GUIDE_REPORT | unset | file path | `strehl align` only: measures guide edges, writes a comparison as JSON | dump | strehl-cli/src/guide-align.rs:81 |
| STREHL_GUIDE_PLACEBO | off | off, offset:UNITS | Records every guide frame at a wrong focus position (control) | check | strehl-cli/src/guide-align.rs:82 |
| STREHL_GUIDE_PLANT | none | ppm:mrad:dx:dy | Measures guide edges again against frames warped by a known amount | check | strehl-cli/src/guide-align.rs:83 |
| STREHL_REFINE_FRAMES | off | off/0, on/1, placebo | Refine frame placement by frame pairs after the solve | choice | strehl-cli/src/merge_cmd/frame-refine.rs:44 |
| STREHL_REFINE_FRAMES_DUMP | unset | file path | Writes the pair measurements as JSON, when STREHL_REFINE_FRAMES runs | dump | strehl-cli/src/merge_cmd/frame-refine.rs:47 |
| STREHL_PLACEMENT_CHECK | off | off/0, on/1, self | Registers each frame against the finished merge; writes `<stem>.placement.json` | check | strehl-cli/src/merge_cmd/placement-check.rs:75 |
| STREHL_PLACEMENT_CHECK_PLANT | none | frame:dx:dy, several split by comma or semicolon | Plants known shifts in the placement check's own gather | check | strehl-cli/src/merge_cmd/placement-check.rs:76 |
| STREHL_PLACEMENT_CHECK_GLINTS | keep | keep, exclude | Leave tiles near glints out of the placement check | check | strehl-cli/src/merge_cmd/placement-check.rs:77 |

## Per-plane light, sites and defects

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_ONLY_FRAME | unset | frame index; bad value panics | Render one frame alone, with no selection (diagnostic, both backends) | choice | strehl-cli/src/merge_cmd.rs:1914 |
| STREHL_SELF_FLAT | off | off/0, on/1, placebo | Flat field measured from the stack; puts frame preparation on the CPU | choice | strehl-cli/src/merge_cmd/self-flat.rs:45 |
| STREHL_HOT_SITES | off | off/0, stack | Find hot photosites from the stack's four-shot groups and repair them | choice | strehl-cli/src/hot-sites.rs:37 |
| STREHL_SITE_HITS | off | off/0, reject | Replace specks that only one shot of a four-shot group shows | choice | strehl-cli/src/site-hits.rs:34 |
| STREHL_DEFECT | off | on, off | Correct mapped sensor defects; pyramid only; CPU frame preparation | choice | strehl-cli/src/stack.rs:869 |
| STREHL_DEFECT_MAP | embedded map | file path | Use this defect map; turns the correction on unless STREHL_DEFECT=off | choice | strehl-cli/src/stack.rs:882 |
| STREHL_DEFECT_ARM | dust | none, hot, dust, both | Which kinds of defect are corrected | choice | strehl-cli/src/stack.rs:896 |
| STREHL_DEFECT_HOT_FLOOR | 8 | electrons | Least strength of a hot site that is corrected | choice | strehl-cli/src/stack.rs:900 |
| STREHL_GUIDE_TONE | off | off/0, on/1, before, after, far, shift:DX,DY | Coarse bands and base from stopped-down guide frames; last two placebos | choice | strehl-cli/src/guide-tone.rs:73 |
| STREHL_GUIDE_TONE_LEVEL | 4 | 1 to 7 | Finest band the guide frames replace | choice | strehl-cli/src/guide-tone.rs:75 |
| STREHL_GUIDE_TONE_SOURCE | `<stack>/guide/guide.json` | guide.json, its folder, or one RAW | Where the guide frames for tone come from | choice | strehl-cli/src/guide-tone.rs:77 |
| STREHL_GUIDE_TONE_DEBUG | unset | folder | Writes the merge, matched guide, correction, weight and trust | dump | strehl-cli/src/guide-tone.rs:79 |

## Highlight ladder

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_HIGHLIGHT_FUSION | on | on/1, off/0 | Fuse a capture's shorter highlight exposures into each plane | choice | strehl-cli/src/highlight-fusion.rs:71 |
| STREHL_HIGHLIGHT_LADDER | on | on/1, off/0 | Use every highlight exposure of a plane, or only the last | choice | strehl-cli/src/highlight-fusion.rs:80 |
| STREHL_HIGHLIGHT_SHIFT | fallback (doc says refuse) | refuse/off, fallback/on; unknown warns, fallback | Use a poorly measured highlight shift, or refuse the plane's highlights | choice | strehl-cli/src/highlight-fusion.rs:89 |
| STREHL_HIGHLIGHT_ROW_TERM | off | off/0, refused/on/1, rows, translation, negate | Place highlight shots with a per-row term; translation, negate are controls | choice | strehl-cli/src/highlight-fusion.rs:127 |
| STREHL_HIGHLIGHT_ROW_TERM_TRACE | unset | any value | Prints the measured row terms | trace | strehl-cli/src/highlight-fusion.rs:1437 |
| STREHL_HIGHLIGHT_REBUILD_FIELDS | unset | measure; anything else ignored | Measure local displacement fields when a refused highlight group is rebuilt | choice | strehl-cli/src/highlight-fusion.rs:1665 |
| STREHL_HIGHLIGHT_HANDOVER | window | window, site | How the exposure hand-over is tested before a plane is fused | choice | strehl-cli/src/highlight-fusion.rs:229 |
| STREHL_HIGHLIGHT_PINNED_HUE | auto | off, lift, auto | Lift the colour of glints clipped even in the shortest exposure | choice | strehl-cli/src/highlight-fusion.rs:1928 |
| STREHL_HIGHLIGHT_CEILING | image | image, guarded; unknown warns, image | Develop ceiling raised always, or only when every plane fused | choice | strehl-cli/src/highlight-fusion.rs:5419 |
| STREHL_HIGHLIGHT_RATIO_PLANT | 1.0 | positive number | Plants an error in the starting exposure ratio | check | strehl-cli/src/highlight-fusion.rs:74 |
| STREHL_HIGHLIGHT_REPORT | unset | file path | Appends one JSON line for each fused or refused plane | trace | strehl-cli/src/highlight-fusion.rs:76 |
| STREHL_HIGHLIGHT_LOADERS | 3 | 1 to 16 | Threads that load highlight files; bad value warns, default | resource | strehl-cli/src/highlight-fusion.rs:4645 |
| STREHL_HIGHLIGHT_LOAD_AHEAD | 0 | 0 to 64 | Highlight groups loaded ahead of need | resource | strehl-cli/src/highlight-fusion.rs:4651 |
| STREHL_HIGHLIGHT_WARM | pool | pool, one-thread | Plan highlights on the shared pool, or one thread per decoder | resource | strehl-cli/src/highlight-fusion.rs:4793 |
| STREHL_HIGHLIGHT_PLAN_JOURNAL | on | on/1, off/0 | Keep the highlight plan on disk for later renders | resource | strehl-cli/src/highlight-plan-journal.rs:36 |

## Gather

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_FULLRES_GATHER | on | 1/on/true/yes, 0/off/false/no; else panics | Demosaic once at full size and gather, or gather each plane | choice | strehl-cli/src/align_cmd.rs:2156 |
| STREHL_GATHER_BANDS | on | on/1, off/0 | Gather in bands of rows; same bytes | resource | strehl-cli/src/align_cmd.rs:4331 |
| STREHL_CARRY_RGB | on for assembled four-shot stacks | off/0, on/1, raw | Carry twelve planes of full colour through the fold, not four | choice | strehl-cli/src/merge_cmd/colour-carry.rs:41 |
| STREHL_DEMOSAIC | malvar | directional; anything else is malvar | Demosaic used at the gather | choice | strehl-core/src/demosaic.rs:434 |
| STREHL_RESTORE | off | off/0, gain cap over 1.0; 1 is a no-op | Undo the gather's interpolation blur; turns optical restoration and carry off | choice | strehl-core/src/restore.rs:1299 |
| STREHL_RESTORE_SIGMA | 1.0 | positive number; else panics | Scales the noise variance STREHL_RESTORE uses; measurement only | choice | strehl-core/src/restore.rs:1352 |
| STREHL_PROBE_GATHER | green | green, rgb | What the noise probe gathers; same green result | resource | strehl-cli/src/merge_cmd/gatefloor.rs:105 |
| STREHL_PROBE_FILL | parallel | parallel, serial | How the probe's noise frame is filled; same values | resource | strehl-cli/src/merge_cmd/gatefloor.rs:832 |
| STREHL_DIRECT_CFA | off | off, on | Gather straight from the original mosaic (feature direct-cfa-gather) | choice | strehl-cli/src/direct-cfa-gather.rs:5 |
| STREHL_DIRECT_PLANES | off | off, rounded, float | Write fold planes straight from the gather (feature native-direct-planes) | choice | experiments/native-direct-planes/implementation.rs:6 |
| STREHL_LOCAL_PLACEMENT_FILE | unset | path to a JSON file | Shift listed frames inside one rectangle (feature native-direct-planes) | choice | experiments/full-context-placement/implementation.rs:8 |
| STREHL_CA_BEFORE_MHC | off | off, before, staged-after | Correct lateral colour before the demosaic (features native-gpu-gather, native-direct-planes) | choice | experiments/ca-before-mhc/integration.rs:15 |
| STREHL_SIGNED_BLACK | 0 | 0, 1, 2 | Keep values under black; 2 keeps decisions clamped (feature native-signed-black) | choice | experiments/native-signed-black/implementation.rs:2 |

## Noise floor and gate

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_GATE_FLOOR | measured | white, debug; anything else measured | Noise floor per band: measured, plain white, or measured with a report | choice | strehl-cli/src/merge_cmd/gatefloor.rs:91 |
| STREHL_GATE_FLOOR_SCALE | none | comma list of positive numbers | Multiplies each band's noise floor | choice | strehl-cli/src/merge_cmd/gatefloor.rs:142 |
| STREHL_NOISE_UNIT_MIN | 1.0 (as off) | off, on (1e-6), positive DN squared | Least noise unit the gates divide by | choice | strehl-core/src/pyramid.rs:5727 |
| STREHL_BAND_NOISE_SCALE | none | off, comma list of positive numbers | Scales each band's expected noise in the gates | choice | strehl-core/src/pyramid.rs:5780 |
| STREHL_SPATIAL_NOISE_FLOOR | off | off/0, on/1, shift, smooth; else panics | Noise floor that varies over the frame; no GPU fold (feature spatial-noise-floor) | choice | strehl-core/src/spatial-noise-floor.rs:27 |

## Fold and pyramid (default backend)

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_MERGE | pyramid | pyramid/bands/blend, estimator/merge/legacy | Which merge backend runs (`--merge`) (error text says estimator is the default) | choice | strehl-cli/src/merge_cmd.rs:649 |
| STREHL_FRAME_PARITY | all frames | even, odd, A-B | Fold only every second frame, or frames A to B | choice | strehl-cli/src/merge_cmd.rs:8167 |
| STREHL_PYRAMID_COARSE_EVIDENCE | off | off, relative | Judge coarse bands by relative evidence across planes | choice | strehl-core/src/pyramid-relative-evidence.rs:38 |
| STREHL_PYRAMID_ENSEMBLE | on | 1/on/true, 0/off/false | Fall back to the plain mean where no frame stands out | choice | strehl-core/src/pyramid.rs:5554 |
| STREHL_PYRAMID_ENSEMBLE_Q | 0.99,0.999 | lo,hi between 0 and 1, lo under hi | Null quantiles between which that gate opens | choice | strehl-core/src/pyramid.rs:2400 |
| STREHL_ENSEMBLE_N_REF | 17 | on, off/0, number 2 or more | Frame count the ensemble gate's scale refers to | choice | strehl-core/src/pyramid.rs:5828 |
| STREHL_PYRAMID_MEAN_COARSE | 0 | 0 to 16 | How many coarsest bands are a plain mean | choice | strehl-core/src/pyramid.rs:1417 |
| STREHL_PYRAMID_POOLED_EVIDENCE | on | 1/on/true, 0/off/false | Finer bands' focus evidence helps coarser bands; off refuses the GPU fold | choice | strehl-core/src/pyramid.rs:5481 |
| STREHL_PYRAMID_POOLED_RATIO | 2.0 | number 1 or more | Strength of that pooled evidence | choice | strehl-core/src/pyramid.rs:5484 |
| STREHL_PYRAMID_SIGNIFICANCE | 0 (off) | 0/off/false, 1/on/true, number 0 or more | Subtract a noise significance floor from weights; on refuses the GPU fold | choice | strehl-core/src/pyramid.rs:2089 |
| STREHL_ENERGY_LOO | off | off/0, on/1 | Leave a sample out of its own energy; the GPU fold ignores it silently | choice | strehl-core/src/pyramid.rs:5745 |
| STREHL_HULL | input-range | input-range, per-level, unclamped | How the result is held in range; per-level refuses the GPU fold | choice | strehl-core/src/pyramid.rs:1586 |
| STREHL_SITE_LIFT | on | on, off | Even out a colour's site planes, twelve-plane folds (fixes zipper) | choice | strehl-core/src/pyramid.rs:758 |
| STREHL_GREEN_PAIR_LIFT | on | on, off | The same for the two greens of four-plane folds | choice | strehl-core/src/pyramid.rs:816 |
| STREHL_WEIGHT_MATH | portable | portable, platform | Weight arithmetic; platform uses the system's functions, refuses the GPU fold | choice | strehl-core/src/pyramid.rs:6390 |
| STREHL_TEMPORAL_ENERGY | off | off, on, shift | Smooth energies across frames; CPU fold only (feature temporal-energy) | choice | strehl-cli/src/merge_cmd/temporal-cpu.rs:8 |
| STREHL_PYRAMID_WEIGHT_DUMP | unset | path prefix; empty is an error | Writes each band's winner, weight share, frame count and blend | dump | strehl-core/src/pyramid.rs:1437 |
| STREHL_HALVES_DUMP | unset | folder | Writes the two half-stacks as they leave the merge | dump | strehl-cli/src/merge_cmd.rs:10862 |
| STREHL_CONFIDENCE_MAP | unset | file path | Writes the merged value's rank among all frames (`--confidence-map`) | dump | strehl-cli/src/merge_cmd.rs:9279 |
| STREHL_CONFIDENCE_DEBUG | unset | folder | Writes five more confidence maps, only beside STREHL_CONFIDENCE_MAP | dump | strehl-cli/src/merge_cmd.rs:12319 |

## GPU

Every row here gives the same pixels as the CPU fold.

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_GPU_FOLD | auto | off/0, auto, on/1 | Fold on the GPU; auto falls back, on stops when impossible | resource | strehl-cli/src/merge_cmd.rs:5855 |
| STREHL_GPU_PREP | on | on/1, off | Prepare frames on the GPU too | resource | strehl-cli/src/merge_cmd.rs:5847 |
| STREHL_DEVICE_FINISH | on | on/1, off | Finish the pyramid on the GPU | resource | strehl-cli/src/merge_cmd.rs:5578 |
| STREHL_FINISH_CHECK | off | 1, off/0 | Also finish on the CPU; stop on any difference | check | strehl-cli/src/merge_cmd.rs:5583 |
| STREHL_DEPTH_DEVICE | on | off; anything else on | Measure depth energies on the GPU during the fold | resource | strehl-cli/src/merge_cmd.rs:5535 |
| STREHL_DEPTH_CHECK | off | 1; anything else off | Also measure them on the CPU; stop on any difference | check | strehl-cli/src/merge_cmd.rs:5539 |
| STREHL_FOLD_POOL_THREADS | 8 | 1 to 256; bad value ignored | CPU threads beside the fold while the GPU prepares frames | resource | strehl-cli/src/merge_cmd.rs:5530 |
| STREHL_GPU_LOST | retry | retry, cpu, fail | What to do when the graphics device is lost | resource | strehl-cli/src/merge_cmd/gpu-lost.rs:27 |
| STREHL_GPU_ROOM_WAIT | 30 | whole seconds | How long to wait for free graphics memory | resource | strehl-cli/src/merge_cmd/gpu-lost.rs:28 |
| STREHL_GPU_LOSE_AT | none | comma list of frame counts; 0 at creation | Pretends the device is lost there, to test recovery | check | strehl-gpu/src/lost.rs:161 |
| STREHL_GPU_PROFILE | unset | any value, even empty | Times every GPU step; slows the fold | trace | strehl-gpu/src/lib.rs:707 |
| STREHL_GPU_SYNC | unset | any value | Wait for the device after each frame | resource | strehl-gpu/src/lib.rs:2215 |
| STREHL_GPU_GATHER | off | off, on | Older research gather on the GPU (feature native-gpu-gather) | resource | experiments/native-gpu-gather/integration.rs:43 |
| STREHL_GPU_GATHER_LOG | off | off, on, placebo | Prints that gather's sizes and times (feature native-gpu-gather) | trace | experiments/native-gpu-gather/integration.rs:20 |
| STREHL_GPU_SCHEDULE | parallel | parallel, serial, device | Where that gather's coordinates are made (feature native-gpu-gather) | resource | experiments/native-gpu-gather/integration.rs:31 |

## Depth and depth-guided fusion

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_FUSION | off | off/0/election, depth, prior, surface, calibrated | Weight frames by a measured depth map; its fold is CPU only | choice | strehl-cli/src/merge_cmd/depth-guide.rs:67 |
| STREHL_FUSION_WIDTH | 1.0 | positive number | Scales the measured focus width | choice | strehl-cli/src/merge_cmd/depth-guide.rs:69 |
| STREHL_FUSION_PRIOR_CAP | 6 | 1 to 30 frames | Widest prior for prior and surface fusion | choice | strehl-cli/src/merge_cmd/depth-guide.rs:199 |
| STREHL_FUSION_COARSE | guide | guide, election | Whether coarse bands follow the depth map or the ordinary choice | choice | strehl-cli/src/merge_cmd/depth-guide.rs:223 |
| STREHL_FUSION_DUMP | unset | file path | Writes the fusion's depth maps and confidence | dump | strehl-cli/src/merge_cmd/depth-guide.rs:1065 |
| STREHL_DEPTH_MAP | off | off/0, on/1 | Writes the restoration's depth map beside the picture | dump | strehl-cli/src/merge_cmd/depth-guide.rs:1606 |
| STREHL_DEPTH_PASS | fused | fused, prepass | Measure depth during the fold or before it; same bytes | resource | strehl-cli/src/merge_cmd/depth-guide.rs:1173 |
| STREHL_DEPTH_PEAK_FOCUS | off | off, on | Test focus peaks in lens distance, not frames, for coarse steps | choice | strehl-cli/src/merge_cmd/depth-guide.rs:89 |
| STREHL_DEPTH_PEAK_WIDTHS | unset | file path | Writes the width of every cell's focus peak | dump | strehl-cli/src/merge_cmd/depth-guide.rs:775 |
| STREHL_FOCUS_EVIDENCE | off | off/0, on/1, placebo | Adds a per-area focus field to the evidence file (`--focus-evidence`) | dump | strehl-cli/src/merge_cmd/focus-evidence.rs:47 |
| STREHL_FOCUS_EVIDENCE_MEMORY_GIB | 16 | 1 to 4096 | Memory limit of that pass | resource | strehl-cli/src/merge_cmd/focus-evidence.rs:50 |

## Glint layer

The layer needs the depth energies the optical restoration measures; without that restoration it stays off.

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_GLINT_LAYER | on | off/0, on/1/depth | Draw glints from the frames where they are sharp | choice | strehl-cli/src/merge_cmd/glint-layer.rs:84 |
| STREHL_GLINT_LAYER_POWER | 4 | 1 to 4 | Power of the frame weight | choice | strehl-cli/src/merge_cmd/glint-layer.rs:86 |
| STREHL_GLINT_LAYER_CORE | 8 | 2 to 64 | How many times the body level counts as glint | choice | strehl-cli/src/merge_cmd/glint-layer.rs:88 |
| STREHL_GLINT_LAYER_RADIUS | 4 | 0 to 16 plane px | How far the glint mask grows | choice | strehl-cli/src/merge_cmd/glint-layer.rs:90 |
| STREHL_GLINT_LAYER_RING | lowpass | lowpass, min, layer | What the grown ring round a glint takes | choice | strehl-cli/src/merge_cmd/glint-layer.rs:94 |
| STREHL_GLINT_LAYER_RING_SIGMA | 0.6 | 0.5 to 8 output px | Low-pass width of that ring | choice | strehl-cli/src/merge_cmd/glint-layer.rs:96 |
| STREHL_GLINT_LAYER_WEIGHT | excess | excess, snr, energy | What the frame weight is made of | choice | strehl-cli/src/merge_cmd/glint-layer.rs:100 |
| STREHL_GLINT_LAYER_BRIGHT | 0 (off) | 0 to 4, fraction of white | Extra brightness test for glint cores | choice | strehl-cli/src/merge_cmd/glint-layer.rs:103 |
| STREHL_GLINT_LAYER_CONSERVE | 2 | 0 (off), or 1 to 8 | Limit on how much light the layer may add | choice | strehl-cli/src/merge_cmd/glint-layer.rs:105 |
| STREHL_GLINT_LAYER_CORE_TEST | held | held, election, either | Which green value the core test reads | choice | strehl-cli/src/merge_cmd/glint-layer.rs:110 |
| STREHL_GLINT_LAYER_RESTORE | split | on, off, ring, split | How the layer meets the optical restoration | choice | strehl-cli/src/merge_cmd/glint-layer.rs:117 |
| STREHL_GLINT_LAYER_SPLIT_CAP | 4 | 1 to 64 | Cap for split, times the local body level | choice | strehl-cli/src/merge_cmd/glint-layer.rs:121 |
| STREHL_GLINT_LAYER_CUT | on | on, off | Do the layer's work only where it is read; same bits | resource | strehl-cli/src/merge_cmd/glint-layer.rs:130 |
| STREHL_GLINT_LAYER_DUMP | unset | path prefix | Writes the mask, layer, core, picture and body level | dump | strehl-cli/src/merge_cmd/glint-layer.rs:947 |

## Lateral and axial colour

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_FIX_CA | profile matching the camera and lens, if any | a profile's name, off/0/false; 1/on/true is an error | Lateral colour profile (`--fix-ca`) (one doc comment says off by default) | choice | strehl-core/src/optics.rs:778 |
| STREHL_REFINE_CA | on | on/1, off/0; empty is off | Refine that profile from a preview fold first | choice | strehl-cli/src/merge_cmd.rs:10374 |
| STREHL_REUSE_CA_FROM | unset | path to an earlier render's log | Take the refinement from that log; no preview fold | choice | strehl-cli/src/merge_cmd.rs:10376 |
| STREHL_CA_COMPONENTS | off | off/0, on/1, placebo | Register colour by component; puts frame preparation on the CPU | choice | strehl-cli/src/merge_cmd/colour-components.rs:34 |
| STREHL_CA_PREVIEW_MEASURE | band for windows-first four-shot, else mosaic | mosaic, rgb, band | How the preview fold measures lateral colour | choice | strehl-cli/src/merge_cmd.rs:10494 |
| STREHL_CA_PREVIEW_GROUPS | unset | member1; anything else ignored | Preview folds only each group's first shot | choice | strehl-cli/src/pixel-shift-cmd.rs:2587 |
| STREHL_CA_PREVIEW_DUMP | unset | file path | Writes the preview's mosaic or colour picture | dump | strehl-cli/src/merge_cmd.rs:10464 |
| STREHL_AXIAL_CA | off | off/0, on/1, unregistered, placebo | Red and blue from frames where they focus; CPU frame preparation | choice | strehl-cli/src/merge_cmd/axial-colour.rs:87 |
| STREHL_AXIAL_DUMP | unset | folder | Writes each placed frame's red, green and blue planes | dump | strehl-cli/src/merge_cmd/axial-colour.rs:103 |

## Optical restoration

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_OPTICAL_RESTORE | on for four-shot stacks with colour carry | off/0, on/1 | Undo the lens's measured blur after the fold | choice | strehl-cli/src/merge_cmd/optical-restore.rs:69 |
| STREHL_OPTICAL_RESTORE_SIGMA | unset | 0.3 to 3.0 px | Fixes the target sharpness by hand | choice | strehl-cli/src/merge_cmd/optical-restore.rs:73 |
| STREHL_DETAIL | safe | natural, safe, crisp, or 1.0 to 6.0 | How much noise rise the restoration may spend (`--detail`) | choice | strehl-cli/src/merge_cmd/optical-restore.rs:76 |
| STREHL_OPTICAL_RESTORE_CUTOFF | measured | R,G,B each 0.2 to 1.0 cycles/px | Fixes the lens cutoffs by hand | choice | strehl-cli/src/merge_cmd/optical-restore.rs:141 |
| STREHL_OPTICAL_RESTORE_GATHER | off | off/0, on/1 | Put the gather's interpolation into the blur model | choice | strehl-cli/src/merge_cmd/optical-restore.rs:164 |
| STREHL_CHROMA_FILTER | smooth | smooth, measured | Colour noise filter: fixed smoothing or measured from the halves | choice | strehl-cli/src/merge_cmd/optical-restore.rs:168 |
| STREHL_RESTORE_CLIP | step | step, fused, base | At which light level a tile counts as clipped | choice | strehl-cli/src/merge_cmd/optical-restore.rs:193 |
| STREHL_RESTORE_MEMBER_FALLBACK | on | on, off | Judge clipping on the merge when first shots leave few tiles | choice | strehl-cli/src/merge_cmd/optical-restore.rs:206 |
| STREHL_RESTORE_TILES | whole | whole, capped | Capped also measures tiles with a few masked glints | choice | strehl-cli/src/merge_cmd/optical-restore.rs:361 |
| STREHL_RESTORE_GLINTS | carry | carry/on, guard/off | Carry glints round the filter, or leave their surround unrestored | choice | strehl-cli/src/merge_cmd/optical-restore.rs:382 |
| STREHL_RESTORE_GLINTS_CAP | 4.0 | 1 to 64 | Where carrying starts, times the local body level | choice | strehl-cli/src/merge_cmd/optical-restore.rs:391 |
| STREHL_RESTORE_NOISE_GATE | on (1) | off/0, on/1, 0.25 to 16 | Restore only where detail stands above noise | choice | strehl-cli/src/merge_cmd/optical-restore.rs:408 |
| STREHL_RESTORE_NOISE_GATE_SIGMA | 2.0 | 0.5 to 8 px | Window of that noise gate | choice | strehl-cli/src/merge_cmd/optical-restore.rs:410 |
| STREHL_RESTORE_STORED_WHEN_SHORT | on | on, off | Use a stored cutoff when too few tiles can be measured | choice | strehl-cli/src/merge_cmd/restore-gear.rs:36 |
| STREHL_RESTORE_BLEND | measured | measured, one, floor | Fusion blur in the model: measured, none, or at least 0.95 | choice | strehl-cli/src/merge_cmd/restore-gear.rs:37 |
| STREHL_RESTORE_BLEND_PIN | unset | r,g,b over 0 to 4, or a JSON file | Fixes the fusion blur by hand; used as given | choice | strehl-cli/src/merge_cmd/restore-gear-probe.rs:24 |
| STREHL_RESTORE_MIN_TILES | 8 | 1 to 8 | Fewest usable tiles the restoration accepts | choice | strehl-cli/src/merge_cmd/restore-gear-probe.rs:23 |
| STREHL_RESTORE_SHORT_STAND_IN | off | on, off | Lets a short stack use an unscreened stored fit; marked unsafe | choice | strehl-cli/src/merge_cmd/restore-short.rs:29 |
| STREHL_RESTORE_STEADY_CUTOFF | off | on, off | Steadier choice between measured and screened stored cutoffs | choice | strehl-cli/src/merge_cmd/restore-steady.rs:35 |
| STREHL_RESTORE_CUTOFF_CHECK | off | on, off | Two checks on the cutoff used, in the log and report | check | strehl-cli/src/merge_cmd/restore-gear.rs:38 |
| STREHL_RESTORE_SAY_WHY | on | on, off | Says in plain words why a stack was not restored | trace | strehl-cli/src/merge_cmd/restore-short.rs:28 |
| STREHL_RESTORE_PLAN_LOG | off | 1 | Prints how the measuring tiles were planned | trace | strehl-cli/src/merge_cmd/optical-restore.rs:1785 |
| STREHL_OPTICAL_RESTORE_DUMP | unset | file path | Writes the measured spectra and tile records as JSON | dump | strehl-cli/src/merge_cmd/optical-restore.rs:156 |
| STREHL_RESTORE_GEAR_PROBE | unset | file path | Writes tiles' spectra, camera and lens, and the design as JSON | dump | strehl-cli/src/merge_cmd/restore-gear-probe.rs:22 |
| STREHL_REFERENCE_CAPTURE | on | on/1, off/0 | Keep reference tiles while folding, not by reading frames again | resource | strehl-cli/src/merge_cmd/optical-restore.rs:1467 |
| STREHL_REFERENCE_PREDICT | cool | cool, confident | Which tiles are guessed ahead for that | resource | strehl-cli/src/merge_cmd/optical-restore.rs:1500 |
| STREHL_CAPTURE_CHECK | off | 1 | Compares kept reference tiles with fresh ones; stops on any difference | check | strehl-cli/src/merge_cmd/optical-restore.rs:1471 |
| STREHL_REFERENCE_CHECK | off | 1; anything else off | Compares part-width reference frames with whole ones | check | strehl-cli/src/merge_cmd.rs:8561 |
| STREHL_RESTORE_DEVICE | on | on/1, off | Run the restoration's filters on the GPU; same bits | resource | strehl-cli/src/merge_cmd/optical-restore.rs:2063 |
| STREHL_RESTORE_CHECK | off | 1 | Also filter on the CPU; stops on any difference | check | strehl-cli/src/merge_cmd/optical-restore.rs:2067 |

## Write, tone and colour

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_HIGHLIGHT_KNEE | 0.60 | off/0, number between 0 and 1; bad value warns, default | Where bright colours start to fade towards grey | choice | strehl-core/src/highlight.rs:113 |
| STREHL_GAMUT_KNEE | on | on, off | Soft knee for colours outside the output gamut | choice | strehl-cli/src/image_out.rs:1761 |
| STREHL_SUBJECT | the capture manifest's subject, if any | off, path to a JSON file | Subject outline the tone is measured on (`--subject`) | choice | strehl-cli/src/tone-subject.rs:67 |
| STREHL_TONE_PIN | base | base, step | Which light level counts as clipped when tone is measured | choice | strehl-cli/src/tone-subject.rs:111 |
| STREHL_TONE_BODY | off | off, on | Lift the subject's body tones | choice | strehl-cli/src/tone-subject.rs:210 |
| STREHL_TONE_GROUND | on | key/on, off | Bring a dark ground down to black | choice | strehl-cli/src/tone-ground.rs:30 |
| STREHL_TIFF_COMPRESS | off | off, deflate | Compress the written TIFF; same pixels | resource | strehl-cli/src/image_out.rs:722 |

## Develop and export (strehl-edit)

A bad value here is reported once and read as the default.

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_GROUND_REGION | on | robust/on, off | Find the ground despite rims and separate pockets | choice | strehl-edit/src/finish-switches.rs:36 |
| STREHL_DITHER | off | tpdf/on, off | Dither the 8-bit view and JPEG export | choice | strehl-edit/src/finish-switches.rs:37 |
| STREHL_HDR_GAMUT | on | blend/on, off | HDR export blends out-of-range colour to grey, not clamped | choice | strehl-edit/src/finish-switches.rs:38 |
| STREHL_LANCZOS_CLAMP | on | on, off | Hold the export resize inside its neighbours' range | choice | strehl-edit/src/finish-switches.rs:39 |
| STREHL_GAIN_MAP | on | on, off | Offer the gain-map AVIF export; writes nothing by itself | choice | strehl-edit/src/finish-switches.rs:40 |
| STREHL_AVIF_EXIF | on | one-extent/on, off | Store AVIF Exif in one piece; same pixels | resource | strehl-edit/src/finish-switches.rs:41 |

## Estimator backend only

This backend folds on the CPU. The first row is also accepted by the pyramid, which ignores it.

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_PHOTOMETRIC | on | on/1/yes/true, off/0/no/false, auto | Even out exposure drift between frames (`--photometric`) | choice | strehl-cli/src/merge_cmd.rs:2711 |
| STREHL_EDGE_AWARE | acuity | 1/on/true/acuity, 0/off/false, layer; else panics | Window size that adapts at depth edges (doc partly says it ships off) | choice | strehl-cli/src/merge_cmd.rs:1897 |
| STREHL_EDGE_TAU | an eighth of the guide's span, at least 4 | positive number of frames | Depth difference that counts as an edge | choice | strehl-cli/src/merge_cmd.rs:1899 |
| STREHL_EDGE_CONF | 2.0 | number | Guide strength needed before a pixel is treated | choice | strehl-cli/src/merge_cmd.rs:1902 |
| STREHL_EDGE_FEATHER | 1.25 | number over 1 | Softens the border of treated areas | choice | strehl-core/src/edgeaware.rs:872 |
| STREHL_ACUITY | on | 0/off/no/false; anything else on | Shrink the window where noise allows | choice | strehl-cli/src/merge_cmd.rs:2099 |
| STREHL_FIX_HALO | off | 0/off/false/no; anything else on | Repair halos round the subject | choice | strehl-cli/src/merge_cmd/halo.rs:83 |
| STREHL_FIX_HALO_DELTA | 40 | whole frames over 0 | Depth difference the halo repair looks for | choice | strehl-cli/src/merge_cmd/halo.rs:85 |
| STREHL_WINDOW_RADIUS | 13 | 1 to 64 px; else panics | Focus window radius; sessions' focus passes use it too | choice | strehl-core/src/focus.rs:101 |
| STREHL_SOFT_GATE | off | off/0/false, gaussian, exponential | Soft noise gate instead of a hard one | choice | strehl-core/src/merge.rs:530 |
| STREHL_ROBUST_ELECTION | off | off/0/false, soft/on/1/true, hard, ungated | Robust choice of the winning frame | choice | strehl-core/src/merge.rs:706 |
| STREHL_VEIL | off | off/0, any positive number is on | Remove veiling light from defocused frames | choice | strehl-cli/src/merge_cmd.rs:2913 |
| STREHL_VEIL_MARGIN | 3.0 | number 0 or more; bad value warns, default | Noise sigmas needed before the veil is believed | choice | strehl-cli/src/merge_cmd.rs:2946 |
| STREHL_VEIL_FLOOR | 0.5 | 0 to 1; bad value warns, default | No pixel darker than this share of the backdrop is raised | choice | strehl-cli/src/merge_cmd.rs:2967 |
| STREHL_VEIL_DISPERSION | off | any non-empty value except 0 | Diagnostic: correct the veil by the observed spread | choice | strehl-cli/src/merge_cmd.rs:4335 |
| STREHL_BIMODAL_DUMP | unset | folder | Writes maps of pixels with two focus peaks | dump | strehl-cli/src/merge_cmd.rs:2154 |
| STREHL_DUMP_ELECTION | unset | file path | Writes the winning frame per pixel (`--index-map`) | dump | strehl-cli/src/merge_cmd.rs:2628 |
| STREHL_DUMP_NEFF | unset | file path | Writes how many frames were averaged (`--n-eff-map`) | dump | strehl-cli/src/merge_cmd.rs:2708 |
| STREHL_DUMP_MERGE_STATE | unset | folder | Writes winner, focus score and frame counts as npy | dump | strehl-cli/src/merge_cmd/dump.rs:42 |

## Sessions and lighting

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_LIGHTING_DUMP | unset | folder | Writes each lighting group's merged planes (feature multi-stack) | dump | strehl-cli/src/session-consumer.rs:1409 |
| STREHL_LIGHTING_FROM_DUMP | unset | folder | Start from such a dump, not a new merge (feature multi-stack) | choice | strehl-cli/src/session-consumer.rs:1201 |
| STREHL_LIGHTING_DUMP_GROUPS | all | whole number; bad value ignored | Use only that dump's first groups (feature multi-stack) | choice | strehl-cli/src/session-consumer.rs:1205 |

## Research and tests

The first row is read by the engine. All others are read only by code compiled for tests; the names ending in an underscore are prefixes for a family of required test inputs.

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_RESEARCH_LENS_MAP | unset | path | `strehl stack` with a lens distortion map (feature research-lens-warp) | choice | strehl-cli/src/lens-research.rs:24 |
| STREHL_DETACHED_ANCHOR | unset | folder | Test input: anchor planes for a detached layer (feature multi-stack) | check | strehl-cli/src/session-lighting-fusion.rs:2198 |
| STREHL_DETACHED_LAYER | unset | folders split by semicolons | Test input: the detached layers (feature multi-stack) | check | strehl-cli/src/session-lighting-fusion.rs:2199 |
| STREHL_DETACHED_AS_LIGHTING | unset | any value | Test: treat the detached layer as lighting (feature multi-stack) | check | strehl-cli/src/session-lighting-fusion.rs:2214 |
| STREHL_DETACHED_PLACED_OUT | unset | folder | Test output: the placed layer (feature multi-stack) | check | strehl-cli/src/session-lighting-fusion.rs:2222 |
| STREHL_FUSION_STRUCTURE | the engine's own | four numbers: sigma,radius,reject,accept | Test: structure limits of the lighting fusion (feature multi-stack) | check | strehl-cli/src/session-lighting-fusion.rs:2226 |
| STREHL_DETACHED_OUT | unset | folder | Test output: the fused result (feature multi-stack) | check | strehl-cli/src/session-lighting-fusion.rs:2242 |
| STREHL_LIGHTING_DUMP_IN | unset | folder | Test input: a lighting dump (feature multi-stack) | check | strehl-cli/src/session-lighting-fusion.rs:2258 |
| STREHL_LIGHTING_DUMP_OUT | unset | folder | Test output: its fused planes (feature multi-stack) | check | strehl-cli/src/session-lighting-fusion.rs:2259 |
| STREHL_FUSION_BENCH | unset | stack folder | Test input: highlight fusion timing | check | strehl-cli/src/highlight-fusion.rs:6971 |
| STREHL_FUSION_BENCH_PLANE | 0 | plane number | Test: which plane that timing uses | check | strehl-cli/src/highlight-fusion.rs:7155 |
| STREHL_FUSION_BENCH_DUMP | unset | folder | Test output: that plane's fused samples | check | strehl-cli/src/highlight-fusion.rs:7348 |
| STREHL_LENS_TEST_CHILD | unset | set by the test itself | Marks a child process of a lens research test | check | strehl-cli/src/lens-research.rs:1601 |
| STREHL_PAIR_TRACE_DIR | unset | folder | Test output: session pair registration trace (feature multi-stack) | check | strehl-cli/src/session-align.rs:2502 |
| STREHL_PLANECHECK_FIXTURES | unset | folder | Test input: real groups for the plane check | check | strehl-cli/src/pixel-shift-cmd.rs:5360 |
| STREHL_S4_FIXTURES | unset | folder | Test input: subject mask fixtures | check | strehl-cli/src/subject-use.rs:577 |
| STREHL_SONY_FOCUS_RAW | unset | RAW path | Test input: a Sony file with focus metadata | check | strehl-raw/src/sony-focus.rs:694 |
| STREHL_TEST_FOCUS_REFUSAL | unset | set by the test itself | Marks a child process of a refusal test | check | strehl-cli/src/lib.rs:1985 |
| STREHL_TEST_TMP | unset | folder | Where session tests put temporary files (feature multi-stack) | check | strehl-cli/src/session-cmd.rs:609 |
| STREHL_M194B_ | none | prefix; names in the test | Known-scene benchmark inputs | check | strehl-cli/src/merge_cmd/known-scene-benchmark.rs:17 |
| STREHL_M194D_ADMISSION | none | hard-floor, floor-pedestal-v1 | Band admission arm in that benchmark | check | strehl-cli/src/merge_cmd/band-admission-benchmark.rs:3 |
| STREHL_M194F_ | none | prefix; names in the test | Joint pupil benchmark inputs | check | strehl-cli/src/merge_cmd/joint-pupil-bridge.rs:4 |
| STREHL_M194G_BRIDGE_ | none | prefix; names in the test | Noise pupil benchmark inputs | check | strehl-cli/src/merge_cmd/noise-pupil-bridge.rs:4 |

## Runtime, cache and trace

| Name | Default | Values | What it does | Kind | File:line |
| --- | --- | --- | --- | --- | --- |
| STREHL_BUILD_ID | git commit | set while building only | Build name put into the program; not read when it runs | trace | strehl-cli/build.rs:105 |
| STREHL_CACHE_DIR | %LOCALAPPDATA%\strehl\warpmaps, then XDG or temp | folder | Where warp maps and journals are kept | resource | strehl-cli/src/align_cmd.rs:2437 |
| STREHL_PYRAMID_WORKERS | every core | 1 or more, at most the frame count | Threads of the pyramid fold; same bytes | resource | strehl-cli/src/merge_cmd.rs:9275 |
| STREHL_PYRAMID_LOOKAHEAD | from memory (4 GiB), 1 to 8 | 1 or more | Frames prepared at once on the CPU; same bytes | resource | strehl-cli/src/merge_cmd.rs:9830 |
| STREHL_DECODE_THREADS | half the cores, 4 to 16; 4 without GPU preparation | 1 to 64 | Threads that decode RAW files ahead | resource | strehl-cli/src/merge_cmd/decode-ahead.rs:48 |
| STREHL_DECODE_PIN | on | off; anything else on | Keep decoder threads on set cores | resource | strehl-cli/src/merge_cmd/decode-ahead.rs:76 |
| STREHL_FOLD_TRACE | off | 1, off/0 | Prints where a GPU fold's time goes | trace | strehl-cli/src/merge_cmd/fold-trace.rs:7 |
| STREHL_UI_PROGRESS | off | 1; anything else off | Prints progress events for the desktop, with preview files | trace | strehl-cli/src/ui-progress.rs:41 |
| STREHL_MEMBER_PLAN_CHECK | off | 1 | Checks the kept first-shot plan against a fresh one | check | strehl-cli/src/merge_cmd/member-plan.rs:173 |
| STREHL_PYRAMID_PROFILE | off | off, on, placebo | Times the fold's seven phases (feature native-pyramid-profile) | trace | experiments/native-pyramid-profile/implementation.rs:9 |
| STREHL_PYRAMID_PROFILE_OUTPUT | unset; required when profiling | new file path | Where those times go, as JSON (feature native-pyramid-profile) | trace | experiments/native-pyramid-profile/implementation.rs:10 |

## Names in the source that are not switches of these crates

- `STREHL_PERF_OUT`: only in a list of names the highlight plan journal ignores (`strehl-cli/src/highlight-plan-journal.rs:55`). Its readers are Python scripts in `experiments/a7cr-stacking-performance-2026-11-18/`.
- `STREHL_UI_VIEW`: a prefix on lines the engine prints for the desktop (`strehl-cli/src/session-independent-views.rs:362`), not a variable.
- `STREHL_PYRAMID_PROFILE_DELAY`: read by one test in `experiments/native-pyramid-profile/implementation.rs:232`.
- Test files pulled in from `experiments/` read more names of their own (`STREHL_*_CONFIG`, `STREHL_*_OUT` and the like). They are compiled only for tests and are not listed.

## Dumps in detail

All raw arrays are little-endian, row by row, with no header, unless the text says otherwise. DN means sensor counts with black subtracted.

"GPU fold: yes" means the dump is written whether the fold runs on the GPU or the CPU. This was read from the code, not tested.

### Alignment

**STREHL_ALIGN_EDGES_OUT** (`strehl align` only)
- File: the named path, one JSON object.
- Holds: stack, frames, reference, rotation, plane size, `corner_radius_px`, cycle rank, `placements` (per frame: `scale_ppm`, `rotation_mrad`, `tx_px`, `ty_px`), `edges` (i, j, span, used, `rms_px`, the measured scale, rotation and shift, and errors), and the held-out rows.
- Units: plane px, ppm, milliradians.
- GPU fold: does not apply; no fold runs.

**STREHL_GUIDE_REPORT** (`strehl align` only)
- File: the named path, one JSON object. Holds guide energies, plane-to-guide edges, guide-to-guide edges, a string of 0 and 1 per tile for each pair, the comparison arms and the plant.
- Units: plane px, ppm, milliradians. Measures the guide edges even when STREHL_GUIDE_ALIGN is off.
- GPU fold: does not apply.

**STREHL_ALIGN_INFOCUS_REPORT**
- Files in the folder: `infocus-outcome.json`; `infocus-tiles.csv` (i, j, tx, ty, px, py, dx, dy, a11, a12, a22, wsum, resid, cover, last_step, start_dx, start_dy, kept, scored); `infocus-tracks.csv` (frame, g, rot, tx, ty, ladder_g, ladder_rot, ladder_tx, ladder_ty).
- Units: plane px on the reference plane.
- Written only when the in-focus solve really runs, so not when a kept warp map is reused.
- GPU fold: yes; the solve comes before the fold.

**STREHL_REFINE_FRAMES_DUMP** (only while STREHL_REFINE_FRAMES is on)
- File: the named path, a JSON list of `[earlier, later, scale - 1, tx, ty, weight]`.
- Units: frame indices and plane px.
- GPU fold: yes; measured before the fold.

### Light

**STREHL_GUIDE_TONE_DEBUG** (only while STREHL_GUIDE_TONE is on)
- Files in the folder: `merged-C.f32`, `matched-C.f32`, `correction-C.f32` for C = 0, 1, 2 (red, green, blue), and `weight.f32`: f32 `[height, width]` on the analysis grid. `trust-cells.f32`: f32, one value per cell of 32 x 32 plane px. `meta.json` gives every size, the origin, each guide frame's fit, the flux match and a table per band.
- Units: colours and correction in DN; weight and trust 0 to 1.
- GPU fold: yes; it works on the finished planes. Not written in the lateral colour preview.

### Fold

**STREHL_PYRAMID_WEIGHT_DUMP**
- Files, for each level k from the finest (0) to the base:
  - `PREFIX-bK-conc.f32`: f32 `[h_k, w_k]`, the largest frame's share of the summed weight; NaN where no frame was admitted.
  - `PREFIX-bK-arg.i32`: i32 `[h_k, w_k]`, that frame's number in fold order.
  - `PREFIX-bK-neff.f32`: f32 `[h_k, w_k]`, how many frames really contribute; NaN as above.
  - `PREFIX-bK-blend.f32`: f32 `[h_k, w_k]`, 1 keeps the selection and 0 takes the plain mean; only on levels the ensemble gate judges.
  - `PREFIX-bK-ztile.f32`: f32 `[frames, tiles down, tiles across]`, mean band energy in noise units; only levels 0 to 3. Tiles are 128 coefficients wide at level 0 and half that at each next level.
- `PREFIX-dims.json`: frame count, `labels` (fold number to stack index, or null) and each level's w, h, exponent and tiles.
- Grid: level k of the analysis grid, so level 0 is the plane grid and each next level is half.
- GPU fold: no. With STREHL_GPU_FOLD=auto the render uses the CPU fold; with `on` it stops with an error.
- With half-stacks (optical restoration on) the merge finishes three times under the same prefix; the last one written is the whole stack.

**STREHL_HALVES_DUMP**
- Files in the folder: `even-P.f32` and `odd-P.f32` for each fold plane P, f32 `[height, width]`; `halves.json` with `width`, `height`, `planes`.
- P runs over 4 planes, or 12 with colour carry. Even and odd are every second folded frame.
- Units: DN, before restoration and colour. Grid: analysis grid.
- Needs half-stacks: optical restoration, or STREHL_FUSION=calibrated. Otherwise nothing is written and nothing is said.
- GPU fold: yes, with the finish on the GPU or the CPU. With calibrated fusion each fold writes over the one before.

**STREHL_CONFIDENCE_MAP** (`--confidence-map`)
- File: one grey u16 TIFF `[height, width]` on the analysis grid.
- Units: thousandths, 0 to 1000. 1000 means as many frames above the merged value as below; 0 means at an extreme. 65535 means no frame seen.
- Reads and warps every frame again on the CPU after the fold, so it costs about one more pass.
- GPU fold: yes. Not written in the lateral colour preview.

**STREHL_CONFIDENCE_DEBUG** (only together with a confidence map)
- Files in the folder: `dmin.tiff`, `dsharp.tiff`, `spread.tiff` (noise sigmas x 1000), `centrality.tiff`, `withinfrac.tiff` (fractions x 1000). Grey u16 TIFF, analysis grid, held at 65535.
- GPU fold: yes; same pass as above.

### Depth

**STREHL_FUSION_DUMP** (only while STREHL_FUSION builds a depth guide)
- `PATH`: f32 `[4, ch, cw]`: focus depth of the three finest bands, in fractional frames, then the finest band's peak confidence.
- `PATH.txt`: the text `cw ch 8 4`.
- With `surface`, also `PATH.surface`: f32 `[3, ch, cw]`: depth and its uncertainty in frames, and ground as 0 or 1.
- Grid: cells of 8 x 8 plane px on the analysis grid.
- GPU fold: no; an active depth guide uses the CPU fold (`auto`) or stops (`on`).

**STREHL_DEPTH_MAP**
- `<stem>.depth.tif` beside the output: two f32 pages `[ch, cw]`. Page 1 is focus in fractional frames. Page 2 is the peak's contrast, 0 where the cell was filled from its neighbours.
- `<stem>.depth.json`: cell counts, cell size (8 plane px), origin, analysis size, frame names, and how the coverage crop or enlargement maps back.
- Needs the optical restoration's depth measurement and an output path. Without them nothing is written.
- GPU fold: yes; the depth energies may come from the GPU or the CPU, with the same bits.

**STREHL_DEPTH_PEAK_WIDTHS**
- `PATH`: f32 `[ch, cw]`: the width in frames of the finest band's smoothed focus curve over 30 % of its peak; NaN where there is no peak. `PATH.json`: cell counts, cell size, frames, planes, focus step.
- Grid: cells of 8 x 8 plane px on the analysis grid. Written wherever a depth map is measured.
- GPU fold: yes for the restoration's own measurement; it reads the energies after they come back.

**STREHL_FOCUS_EVIDENCE** (`--focus-evidence`)
- File: records added to the run's `evidence.strehl`, which is made if missing. Kind 7: focus depth, u8 per area, 0 to 254 over the frame order, 255 for none. Kind 8: share of usable pixels, u8, 0 to 255. Kind 9: a summary saying whether the field can be used.
- Grid: the evidence file's own coarse grid, laid evenly over the analysis grid.
- Reads all RAW files again after the picture is written. `placebo` does the work and writes nothing.
- GPU fold: yes; it is a separate CPU pass. Pyramid backend only.

### Glints and colour

**STREHL_GLINT_LAYER_DUMP** (only while the glint layer runs)
- `PREFIX-mask.f32` (0 to 1), `PREFIX-g.f32` (the layer's green), `PREFIX-core.f32` (core weight, 0 to 1), `PREFIX-e.f32` (the merge's green), `PREFIX-body.f32` (local body level): f32 `[h, w]` on the analysis grid. `PREFIX.json`: `w`, `h`, `subject`, `white`, `frames`.
- Units: greens and body level in DN.
- GPU fold: yes; the layer's totals come back from the device first.

**STREHL_CA_PREVIEW_DUMP**
- When measuring on the mosaic: `PATH`, f32 `[height, width]` in sensor px, a colour mosaic of the preview fold, with its size in the same name ending `.json`.
- When measuring `rgb` or `band`: `PATH.rgb`, f32 `[height, width, 3]`, with a `.json` of its size.
- Units: DN.
- Written only if a preview fold runs: STREHL_REFINE_CA on, a matching profile, and no STREHL_REUSE_CA_FROM.
- GPU fold: yes; written from the finished preview.

**STREHL_AXIAL_DUMP**
- Files in the folder: `fNNN.f32` for each frame, f32 `[3, h, w]`: red, the first green, blue, before any axial correction. `geom.txt`: `w h x y`, the analysis size and origin.
- Units: DN. Grid: analysis grid, after alignment.
- GPU: written only for frames the CPU prepares. With GPU frame preparation, which is the usual default, it writes nothing and does not say so. Set STREHL_GPU_PREP=off (the fold may stay on the GPU) or STREHL_GPU_FOLD=off. STREHL_AXIAL_CA=on also moves preparation to the CPU.

### Optical restoration

**STREHL_OPTICAL_RESTORE_DUMP**
- File: the named path, one JSON object: `centres` (frequency bins, cycles per output px), `tiles` (count), `channels` (red, green, blue: signal and noise of the output halves and of the references, the count, and the fitted cutoffs), `tile_records` (place in plane px, frames, whether too bright, peaks, each tile's own spectra, and the reference spectra in four directions).
- Written before the restoration can be refused, and again after the design with the same content. Turns off the early dropping of bright tiles, so the measurement takes longer.
- GPU fold: yes; made from the finished half-stacks.

**STREHL_RESTORE_GEAR_PROBE**
- File: the named path, one JSON object: a record per usable tile (`x0`, `y0`, `frames`, `share`, `focus_p10_p50_p90`, own and reference spectra per channel), the camera and lens, and, if the restoration was designed, `result` with the cutoffs, sigma, blur and log lines.
- Written before the tile limit is tested, so a short stack is recorded too.
- GPU fold: yes.

### Estimator backend

All of these need STREHL_MERGE=estimator, which has no GPU fold. Grid: the full plane grid.

**STREHL_BIMODAL_DUMP**
- With STREHL_EDGE_AWARE=acuity (default): raw u16 `[h, w]`: `second_mode_z.raw` and `first_mode_z.raw` (full scale 6), `radius.raw` (full scale 13), `guide.raw` (full scale is the last frame).
- With `layer`: grey u16 TIFF: `bimodal-second-mode-z.tif` and `bimodal-first-mode-z.tif` (x 6553.5), `bimodal-mode-balance.tif` (x 65535), `bimodal-separation.tif` (x 256), `edge-aware-blend.tif` (x 65535), `guide-winner.tif` (frame x 64).
- With `off`: nothing.

**STREHL_DUMP_ELECTION** (`--index-map`)
- File: grey u16 TIFF `[h, w]`, the winning frame's index from 0.

**STREHL_DUMP_NEFF** (`--n-eff-map`)
- File: grey u16 TIFF `[h, w]`, frames averaged at each pixel, 1 to the frame count. Needs exactly one gate value.

**STREHL_DUMP_MERGE_STATE**
- Files in the folder: `best_index.npy` (u16), `best_focus.npy` (f32), and `n_eff_gateG.npy` (u16) for each gate G, written with two decimals. Shape `(h, w)`.

### Sessions

**STREHL_LIGHTING_DUMP** (feature multi-stack)
- Files in the folder: `meta.json` (`width`, `height`, `ceilings`, `kinds`); `group-K.f32`, f32 `[4, height, width]`, the group's four merged colour planes; `group-K.valid`, u8 `[height, width]`, 0 or 1.
- Layers in another pose also go into `detached-N/`, in the same form on their own grid, before they are placed.
- Units: merged plane values, with each group's own ceiling in `meta.json`. Grid: the session's canvas in plane px.
- Written only when a session has two or more lighting groups or a detached layer.
- GPU fold: does not apply; sessions merge through their own path.

## Names used by strehl-ui and strehl-capture only

One line each, not studied. The build and test helpers are among them.

- STREHL_BENCH_KEEP_TEXTURES
- STREHL_BENCH_NORMAL_PRIORITY
- STREHL_BENCH_NO_BUILD
- STREHL_BENCH_NO_DECK
- STREHL_BENCH_NO_UPLOAD
- STREHL_C5_RPC_LOG
- STREHL_CAPTURE_EVIDENCE
- STREHL_CAPTURE_RUNS
- STREHL_CAP_WORDS
- STREHL_CHROME
- STREHL_DISPLAY_ROUNDS
- STREHL_EXPERIMENT
- STREHL_FIXTURE_JOURNAL
- STREHL_FIXTURE_REPLAY_MS
- STREHL_FIXTURE_RUN
- STREHL_FIXTURE_SHOW
- STREHL_FIXTURE_SIZE
- STREHL_FIXTURE_ZOOM
- STREHL_FOLLOW_TEST_OVERRIDE
- STREHL_FRAME_TRACE_DELAY_MS
- STREHL_HOLD_CLOSE
- STREHL_HOLD_LEAVING
- STREHL_HOLD_TEST_REFUSE_WMI
- STREHL_HOLD_TOKEN
- STREHL_HOLD_WATCHDOG_EVERY_MS
- STREHL_MAGIC_TRACE
- STREHL_PLAN_BYTES
- STREHL_PROOF_OUT
- STREHL_PROOF_PACE_MS
- STREHL_PROOF_RUN
- STREHL_RC
- STREHL_REGION_RECIPE
- STREHL_REQUEST_QUEUE
- STREHL_RIG_STILL
- STREHL_RIG_STOPPED
- STREHL_RIG_SWEEP
- STREHL_SOURCE_PREVIEW_CACHE
- STREHL_SWEEP_EXTEND
- STREHL_SWEEP_FRAMES
- STREHL_TEST_CAMERA_WEDGE
- STREHL_TEST_CAPTURE_MS
- STREHL_TEST_DEFAULT_OUTPUT_RECEIPT
- STREHL_TEST_PLUG_PROXY
- STREHL_UI
- STREHL_UI_BENCH_CACHE
- STREHL_UI_BENCH_EXPORT
- STREHL_UI_BENCH_OUT
- STREHL_UI_BENCH_PAN_REPEAT
- STREHL_UI_BENCH_REPORT
- STREHL_UI_BENCH_RUN
- STREHL_UI_BENCH_SOURCE
- STREHL_UI_BENCH_SYNTH_FROM
- STREHL_UI_BENCH_SYNTH_TO
- STREHL_UI_CHROME_TRACE
- STREHL_UI_E2E_ENGINE
- STREHL_UI_E2E_OUT
- STREHL_UI_E2E_STACK
- STREHL_UI_GEOMETRY_LOG
- STREHL_UI_GEOMETRY_TIFF
- STREHL_UI_TEST_CHILD
- STREHL_UI_TEST_READY
