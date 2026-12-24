# The engine's stages, one by one

Read in the code at commit 8ef00bada (VERIFIED by reading unless marked). It belongs to
`docs/proposals/agent-toolbox-3/engine-ports.md`. What follows the master (Develop, export, the control
interface, capture) is in [outer-map.md](outer-map.md). Every switch is in [switches.md](switches.md).

**merge** is `crates/strehl-cli/src/merge_cmd.rs`, **gpu** is `crates/strehl-gpu/src/lib.rs` with its
kernels in `fold.wgsl`, **core** is `crates/strehl-core/src/pyramid.rs`. A path in `merge_cmd/` lies beside
`merge_cmd.rs`. A **merge px** is one 2 x 2 colour quad: 2 finished px wide. The A7CR's merge grid is
4752 x 3168. **DN** is the sensor's number with black taken off.

## The order of a default four-shot render

`merge::run` calls `run_pyramid`, then `run_pyramid_final`, `run_pyramid_once`, `run_pyramid_attempt`. That
one calls `ca_refine::run_refined`, which folds a preview of every few planes to measure the lens's side
colour and then makes the real pass. Both passes are `run_pyramid_prepared_with_sensor`.

| # | Stage | Function | In | Out, and its size at 61 MP |
| --- | --- | --- | --- | --- |
| 1 | Decode | `strehl_raw::decode_serial`; order kept by `decode_ahead::DecodeAhead` | one RAW | `Frame`: u16 colour mosaic, 122 MB |
| 2 | Alignment | `align_cmd.rs`; in-focus tiles in `align-infocus.rs` | the greens of all planes | `WarpMap`: one similarity (scale, turn, shift) a plane, as text |
| 3 | Four-shot check | `pixel-shift-cmd.rs`, `measured-assembly.rs`; gpu `group-check.rs` | four shots | `MeasuredGroup`: offsets, exposure gains, leftover shifts |
| 4 | Light ladder, planned | `highlight-fusion.rs::plan_device` | the plane and its short exposure | a companion for the device |
| 5 | Upload | gpu `stage_fused` | the shots, u16 | two frame slots on the card |
| 6 | Place | gpu `record_gather` (`mhc` or `assemble`, then `gather`) | a slot and its pulls (placement times lens colour, by channel) | 12 f32 planes at merge size, 723 MB, in `plane_lv[c][0]` |
| 7 | Light ladder, blended | gpu `record_fusion` (`hl_bright` to `hl_blend`) | those 12 planes and the companion | the same 12, clipped places replaced |
| 8 | Noise probe | gpu `probe_submit`, `probe_collect`; `gatefloor` | the plane's warp | this plane's noise by band (`beta`) |
| 9 | Luma and noise | gpu `luma`, `variance`, `hl_variance` | the two greens | luma and its variance, 60 MB each |
| 10 | Depth energies | gpu `record_depth`; `merge_cmd/depth-guide.rs` | luma | two energies a plane in cells of 8 merge px (594 x 396) |
| 11 | Glint layer | gpu `gl_var`, `gl_cells`, `gl_accum`; `merge_cmd/glint-layer.rs` | the 12 planes, the energies | a second sum beside the fold, 13 planes |
| 12 | Split into bands | gpu `reduce_*`, `expand_*`, `site_haar` | luma, variance, 12 planes | 7 detail bands and a base |
| 13 | Evidence and weight | gpu `smooth_*`, `level`; core `level_scalars`, `select_weight` | a band's luma, its variance | one weight a place, shared by the 12 planes |
| 14 | Sum | gpu `accum` | weight, coefficients | `num`, `usum`, `den`, the ensemble's sums, the range each site was seen in |
| 15 | Finish | core `finish_plan`; gpu `resolve`, `expand_add_v`, `clamp_hull` | the sums | 12 f32 planes; two half-stacks first |
| 16 | Region repair | `merge_cmd/region-repair.rs`, `region-only.rs` | a mask, a range of planes | that region folded again and laid in |
| 17 | Restoration | `merge_cmd/optical-restore.rs::restore` | the picture, halves, crops of single planes | the lens's softness measured and undone |
| 18 | Colour smoothing, glints laid in | `colour_carry::smooth_chroma`, `glint_layer::blend` | RGB, 9504 x 6336 | RGB |
| 19 | Write | `image_out::write_rgb_full` | RGB | the photograph, and `--linear-master`: f32 RGB, 723 MB, before tone |

**Where the processor and the card differ.** Steps 5 to 15 run on the card by default. The processor's
fold (`STREHL_GPU_FOLD=off`) does the same in `load_frame_impl_observed`, `BandMerge::add_frame_with_gain`
and `finish_with_report`, to the same bits. Steps 1 to 4 and 16 to 19 are the processor's on both paths.
Four choices exist on the processor's fold only: depth-guided fusion, the weight dump, per-level range
clamping and the significance floor.

**Where the time goes.** On the Sternocera stack (131 planes of four shots, with short exposures for the lamp) the
whole render took 60.5 s: 48.4 s for the fold, 0.37 s a plane, nearly all of it reading and decoding, and
11.9 s for the finish and the write (from that lane's log, on a busy PC). The kernels need about a
fortieth of the fold. **The card waits for the disk.** That is the most important fact for any port: work
added on the card is almost free, and a second reading of the stack is not.

**Memory.** The card holds 5.1 GB for the fold and 8.7 GB with the two half-stacks. The process peaked at
32 GB on the host.

## What an agent can do at each stage today

| # | Tap | Replace | Insert |
| --- | --- | --- | --- |
| 1 | decode a copy | write its own RAW? no | no |
| 2 | `STREHL_WARPMAP`'s file, `STREHL_ALIGN_EDGES_OUT`, `STREHL_ALIGN_INFOCUS_REPORT` | **yes**: write that file | no: one similarity a plane, no local flow |
| 3 | `result.four-shot-groups.json` | switches | no |
| 4 | `STREHL_HIGHLIGHT_REPORT` | switches | no |
| 6, 7 | **no** (`STREHL_AXIAL_DUMP`: three planes, processor preparation only) | no | no |
| 8 | log lines | `STREHL_GATE_FLOOR` | no |
| 10 | `STREHL_DEPTH_MAP=on`: `<out>.depth.tif` (focus, contrast) and `.json` | no | no |
| 11 | `STREHL_GLINT_LAYER_DUMP` | switches | no |
| 13 | `STREHL_PYRAMID_WEIGHT_DUMP`, processor fold only | about twenty switches; a new rule needs Rust and WGSL | no |
| 14, 15 | `STREHL_HALVES_DUMP`; the desktop's `evidence.strehl` (one bit a place) | no | no |
| 16 | no | a recipe region's `source_range` | no; refused beside colour carry, restoration or a depth guide |
| 17 | `STREHL_OPTICAL_RESTORE_DUMP` (its spectra) | `STREHL_DETAIL`, `_CUTOFF`, `_SIGMA` | no |
| 19 | the master | **yes**: any program may write an f32 RGB TIFF with the master's description | no |

The plug-in crate `strehl-plugin` (`FocusMeasure`, a measured noise scale for every operator) reaches the
old estimator merge only. The default merge refuses `--focus-op`.

**Traps met in the reading.** `STREHL_HALVES_DUMP` writes nothing and says nothing without half-stacks.
`STREHL_AXIAL_DUMP` does the same when the card prepares the planes, which is the default.
`STREHL_ENERGY_LOO` is ignored by the card's fold without a word. The desktop clears every `STREHL_*`
variable before a render, so switches reach the engine from the command line only.
