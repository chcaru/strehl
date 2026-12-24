# Outer map: the stages after the merged master, and the outer surfaces
Surveyed at commit `d0e37a01d` of `projects/strehl`, by reading the code. Nothing was built, run or rendered.
Every statement is from reading the code unless it is marked DERIVED (worked out from what the code says) or ARGUED.

Short names for paths, all under `crates/`:
- `edit/` is `strehl-edit/src/`. `ui/` is `strehl-ui/src/`. `cli/` is `strehl-cli/src/`.
- `cap/` is `strehl-capture/src/`. `inf/` is `strehl-inference/`.

"UV" means coordinates from 0 to 1 over the whole photograph, x then y, origin at top left.

## 1. Develop, in true order
### 1.0 The facts that shape everything
- All development arithmetic is on the CPU, in rayon threads. `strehl-edit` holds no GPU code. The desktop's GPU only shows the result.
- Development has no plug-in point. Every step is a fixed Rust function. A recipe chooses numbers, never code.
- The recipe is one JSON object. The master is one TIFF. The same crate serves the desktop and `strehl develop`.
- The master is never changed by Develop.

### 1.1 The port in: the linear master
| Item | Value | Where |
| --- | --- | --- |
| File in a run folder | `master.tiff`, renamed from `master.partial.tiff` after a full check | `ui/jobs.rs:1589-1623` |
| Layout | TIFF, RGB, 32-bit float, interleaved, width x height x 3 | `edit/image.rs:571`, `save_linear_tiff` `:666` |
| Colour | linear light, BT.709 primaries, D65, unclipped, negatives kept, 1.0 is sensor reference white | text at `edit/image.rs:31` |
| Size | 12 bytes a pixel. 33 MP is about 396 MB (`edit/image.rs:559`). 9504 x 6336 is about 723 MB (DERIVED) | |
| Limit | 200 MP | `image_samples` `edit/image.rs:526` |
| Identity | `ImageDescription` must start with the exact text of `LINEAR_MASTER_DESCRIPTION` | `edit/image.rs:612` |
| Extra lines in the description | `DisplayBaseline: {json}` and `BakedSourceRecipe: {json}`, both optional when loading | `edit/image.rs:635-646` |

- In memory it is `LinearImage { width: u32, height: u32, pixels: Vec<f32>, origin, baseline: Option<DisplayBaseline>, baked_recipe: Option<DevelopmentRecipe> }` (`edit/image.rs:113`).
- `DisplayBaseline` is `{ black, white, contrast, exposure_gain: f32, shoulder: Option<f32> }`. The engine's tone step writes it. No recipe field can change it.
- `load_tiff` (`edit/image.rs:552`) also takes RGB8 or RGB16 TIFFs in sRGB, P3 or Rec.2020, with Strehl's own ICC profiles only. These are `DisplayReferred`: SDR only.
- **Consequence.** Any program that writes an RGB32F TIFF with that exact description text can hand its own pixels to `strehl develop`. There is no signature and no hash check at load.
- The desktop opens `master.tiff` beside the photograph and checks only that the two sizes match (`ui/edit-workspace.rs:529-544`).

### 1.2 Glint layer mixing is before this port
- The glint layer is prepared and mixed in the engine, before the master is written: `glint_layer::prepare` (`cli/merge_cmd.rs:12220`) and `glint_layer::blend` (`cli/merge_cmd.rs:14281`).
- It is on by default. `STREHL_GLINT_LAYER*` environment variables drive it.
- The layer is not saved as a separate file. Develop cannot fade it, mask it or remove it.
- Develop's own `glints` control is a different thing. It splits bright spots off the finished master again (step 5c below).

### 1.3 The recipe
`DevelopmentRecipe`, `edit/recipe.rs:119`. Unknown fields are refused (`deny_unknown_fields`). Missing fields take their defaults.

| Field | Type and range | Drives |
| --- | --- | --- |
| `version` | u32, must be 1 | |
| `global` | `Adjustments` | step 7 |
| `regions` | up to 128 `RegionAdjustment` | step 7, and depth repair (section 4) |
| `hdr` | `reference_white_nits` 80 to 500 (203), `peak_nits` up to 10000 (1000), `quality` 1 to 100, `speed` 0 to 10 | steps 7 and 9 |
| `spatial` | up to 6 `SpatialTreatment` | step 7 |
| `crop` | `{ min, max: [f32;2], angle_deg ±45 }` or none | step 2, export only |
| `scale_bar` | `{ length_um, corner, style, enabled }` or none | step 8, export only |
| `heals` | up to 256 `{ center, radius (to 0.25), source_offset, enabled }` | step 5a |
| `backdrop` | `{ threshold, softness 0 to 6 stops, key: light, dark or ground, enabled, pedestal }` or none | step 5b |
| `glints` | f32 0 to 1.5, absent is 1, the capture | step 5c |
| `ground_key_seeded` | bool | stops the ground key being offered twice |
| `layers_order` | list of region ids | order of the regions in step 7 |

Three more fields live in the struct but not in the recipe file. Each has a side file beside `X.strehl-edits.json`:

| Field | Side file | Content |
| --- | --- | --- |
| `ground_spots` | `X.strehl-ground-spots.json` (`edit/ground-spots.rs:67`) | up to 256 cleared dust dots as run lengths |
| `relief` | `X.strehl-relief.json` (`edit/relief.rs:102`) | f32, 0 to 1.25 |
| `plate` | `X.strehl-plate.json` (`edit/plate.rs:426`) | `{ min, max: [f64;2], angle_deg, turns }`, may reach past the photograph |

The parts:
- `Adjustments` (`edit/recipe.rs:28`): `exposure` -8 to 8 stops. Then `contrast, highlights, shadows, whites, blacks, vibrance, saturation, temperature, tint`, each -100 to 100. There are no curves, no per-hue controls and no colour matrix.
- `RegionAdjustment` (`edit/recipe.rs:78`): `id, name, note, shape, feather 0..1, enabled, adjustments, source_range`.
- `RegionShape` (`edit/recipe.rs:46`): ellipse, rectangle, polygon (3 to 256 points), or stroke (1 to 1024 points with a radius, 4096 stroke points in all). **There is no raster mask.**
- `SpatialTreatment` (`edit/spatial.rs:103`): a lattice of 2 to 20 by 2 to 20 cells by 2 to 33 luminance levels. Each value is a gain in stops within ±1. It carries an amount, bounds, a colour gain of 1 to 1.2 and an optional target region. The tone curves must be monotone.
- The spatial lattice is the most free-form thing in the recipe. An agent can write its own through `set_develop` or a recipe file. The validator checks shape and range, not where the numbers came from (`edit/spatial.rs:127`).

### 1.4 The steps, from open to exported file
"Pixel" means each output depends on one input pixel. "Neighbourhood" means a bounded area around it. "Whole" means a statistic of the whole picture.

| # | Step | Function | In to out | Reach | Recipe fields |
| --- | --- | --- | --- | --- | --- |
| 0 | Open | `load_tiff` `edit/image.rs:552` | file to `LinearImage` f32 | none | none |
| 0b | Offer the ground key (desktop on open, or CLI flag) | `seed_ground_key` `edit/ground-key.rs:332` | image to `backdrop` in the recipe | whole: dark flat blocks, median pedestal, 99.9th percentile | writes `backdrop`, `ground_key_seeded` |
| 1 | Checks | `export_image_inner` `edit/export.rs:259`, `validate_source_repairs` `edit/image.rs:349` | refuses or passes | none | regions with `source_range` |
| 2 | Layout | `Layout::for_recipe` `edit/export-pipeline.rs:61` | size and geometry | geometry; a turned frame uses Catmull-Rom in linear light | `plate`, else `crop` |
| 3 | Plan the last stages | `Stages::new` `edit/export-pipeline.rs:358` | resize, sharpen and bar plan | none | `scale_bar`, export settings |
| 4 | Measure the gamut knee | `GamutKnee::for_picture` `edit/gamut.rs:105` | image to one limit, f32 | whole: 99.9th percentile of colour excess on about a million lattice samples | none; from the master before heals |
| 5a | Heals | `prepare_heal` `edit/neighbourhood.rs:744`, `healed` `:217` | f32 RGB to f32 RGB | neighbourhood: copies a disc, matched per channel to the ring mean, gain 0.25 to 4 | `heals`, in list order |
| 5b | Ground key or light or dark key | `ground_band` `:591`, `ground_key` `:394`, `backdrop_band` `:633` (same file) | f32 RGB times a mask to black | neighbourhood: Gaussian of 3 px and discs of up to 8 px at a 9504 px long side. The light and dark keys use a mean over 1/3000 of the long side | `backdrop`, `ground_spots` |
| 5c | Glints | `glints_region` `:343` (same file) | f32 RGB to f32 RGB | neighbourhood: 32 px block medians at 9504 px. Scales what lies over 4 times the local body | `glints` |
| 6 | Relief | `relief::relief` `edit/relief.rs:641`, `build` `:801`, `hold` `:907`, `apply` `:235` | f32 RGB times a gain field | whole: a local Laplacian pyramid to the coarsest level, a median pivot, and an exposure hold on the brightest quarter | `relief`, and the current look |
| 7a | Place on the display scale | `DisplayBaseline::place` `edit/image.rs:99` | f32 to f32 | pixel | none |
| 7b | Recipe look | `PreparedRecipe::apply_pixel` `edit/recipe-prepared.rs:324` | f32 RGB plus UV to f32 RGB | pixel: `global`, then regions in `layers_order`, then `spatial` | `global`, `regions`, `spatial` |
| 7c | SDR finish | `highlight_shoulder` `edit/image.rs:65`, `display_finish` `:492` | f32 to coded f32 0..1 | pixel, with the knee of step 4 | none |
| 7c' | HDR finish | `developed_sample` `edit/image.rs:433` | f32 to linear nits | pixel; no shoulder and no knee | `hdr` |
| 8a | Resize | `run_stages` `edit/export-pipeline.rs:470` | linear light, Mitchell or Lanczos3 | neighbourhood | export setting |
| 8b | Sharpen | `edit/sharpen.rs:124` | luminance only, on coded values | neighbourhood: sigma 0.3 to 4 px, amount 0 to 2, threshold 0 to 0.25 | export setting |
| 8c | Scale bar | in `run_stages` | drawn into the pixels | none | `scale_bar`, needs micrometres a pixel |
| 9a | SDR file | `save_sdr` `edit/export.rs:491` | TIFF 16-bit, PNG 16-bit or JPEG 8-bit | pixel; dither is off by default | export setting |
| 9b | AVIF | `color_pass` `edit/avif.rs:141`, `export_avif_job` `:338` | 10-bit 4:4:4, PQ or sRGB, by rav1e | HDR gamut blend per pixel (`hdr_gamut` `:53`); peak and mean light level are whole-picture | `hdr` |
| 9c | Gain map AVIF | `export_gainmap_avif_job` `edit/avif-gainmap.rs:646`, `compute_map` `:228` | SDR base plus a full-size 3-channel 10-bit map | whole: range per channel | export setting |
| 10 | Publish | `new_file_checked` `edit/publish.rs:25` | temporary file, sync, rename, never replace | none | none |

- Steps 5a to 5c work on tiles with an exact halo, so tiles equal a whole pass.
- When no stage of step 8 is wanted, step 7 is fused into the encoder's loop. There is then no developed buffer at all.
- The return is `ExportReport` (`edit/export.rs:148`): size, format, colour space, bit depth, bytes, light levels, and what the stages did.
- `ExportSettings` (`edit/export.rs:41`): format, colour space, hdr, quality, speed, embed_recipe, metadata, resize, sharpen, scale_bar, linear, gain_map. The default is AVIF, Rec.2020, HDR, quality 100, speed 6.
- Finish switches are environment variables read once a process (`edit/finish-switches.rs:36-41`): `STREHL_GROUND_REGION` (robust), `STREHL_DITHER` (off), `STREHL_HDR_GAMUT` (blend), `STREHL_LANCZOS_CLAMP` (on), `STREHL_GAIN_MAP` (on), `STREHL_AVIF_EXIF`.

### 1.5 Adaptive
- `analyze_adaptive_with_parameters` (`edit/adaptive.rs:239`) reads at most 16,384 samples of the picture or of one region.
- It returns an `AdaptiveSuggestion`. `recipe_at(strength)` (`edit/adaptive.rs:80`) turns that into a recipe.
- The "balance" intent makes a `SpatialTreatment`. The "highlights" intent only moves the highlights control.
- It is deterministic. The product says so itself: "no learned model or generated detail" (`ui/app-adaptive.rs:335`).

### 1.6 Where the desktop view and the export differ
- The desktop view uses `render_display_region_mode` (`edit/display-region.rs:39`): patches of at most 8 million pixels, with a stride that is a power of two.
- Zoomed out, the view averages the linear samples first and develops afterwards. Export develops first and resizes afterwards. Small bright glints therefore look different.
- The SDR view is always in sRGB primaries. Colour that only P3 or Rec.2020 holds is not visible there.
- Crop, plate, resize, sharpening and the scale bar exist only in export, and in the Export station's exact preview (`render_export_preview`, `edit/export-preview.rs:32`). Codec loss is not shown.
- The agent's `preview` is a third path: `render_region_sdr8` (`edit/image.rs:247`). It applies heals, keys, glints, Relief and the look. It ignores crop, plate, resize and sharpening.
- When that preview is reduced it takes the **nearest pixel**, with no averaging (`edit/image.rs:288-293`). A whole photograph at 1024 px is therefore aliased. Noise and glints look harsher than they are.

### 1.7 Taps that exist in the library but not in the product
- `gain_map_renditions` (`edit/export.rs:368`), `relief_gain` (`edit/relief.rs:679`), `relief_llf` (`edit/relief.rs:711`), and a gamut census.
- They are Rust functions for tests and experiments. No command line or control action reaches them.

## 2. The control interface
### 2.1 Transport and latency
- It is a local file mailbox (`ui/agent-bridge.rs`). A private folder holds `session.json` with a capability token.
- The client writes `request-<id>.json`. The application answers with a reply file.
- The mailbox thread looks every 30 ms (`ui/agent-bridge.rs:24`). The client looks for its reply every 30 ms.
- The window's thread then takes up to 4 requests a frame (`ui/app-agent.rs:154`) and asks for a repaint every 50 ms (`:230`).
- By design a cheap round trip is therefore tens of milliseconds, up to about 100 (DERIVED). A command-line client adds the start of one process a request.
- A request lives 20 s (`ui/agent-bridge.rs:23`). At most 16 wait at once.
- `probe`, `preview` and `metadata` run on background threads. Only two may run at once (`ui/app-agent.rs:188`).
- A request may be 2 MiB plus 64 KiB. A reply may be 8 MiB (`ui/agent-interface.rs:18-22`).
- There is no push. Long work answers "queued" and the agent must poll `snapshot`.

### 2.2 Doors
| Door | What it offers |
| --- | --- |
| `Strehl --control --session ...` | one JSON request a process, any action |
| `Strehl --mcp --session ...` | six tools: `strehl_snapshot`, `strehl_probe`, `strehl_preview`, `strehl_metadata`, `strehl_shutdown`, `strehl_command` (`ui/agent-mcp.rs:217-223`) |
| `scripts/strehl-control.py` | launch, snapshot, call, shutdown, screenshot, plus short forms for some capture buttons (`:428-515`) |

- The MCP server's advertised schema leaves out every capture action, and `export_ticked_presets`. The decoder itself takes any action (`ui/agent-mcp.rs:298`). An MCP client that trusts the schema cannot see that Strehl can capture.
- The interface "never opens an arbitrary image, executes a shell, or calls a model" (`ui/agent-interface.rs:1-2`).
- Folders are reached only through grants that a person shares, or that the launch names (`ui/app-agent.rs:33`).
- Every changing action needs `expected_revision` from a fresh snapshot. A stale number is refused.

### 2.3 Read actions
| Action | Arguments | Returns |
| --- | --- | --- |
| `snapshot` | none | one JSON object, see 2.6 |
| `metadata` | `frame` | stored autofocus and lens data of one RAW, and paths of the JSON it wrote |
| `probe` | `region`, `max_sources` 1 to 32 | JSON: which frames the merge admitted in the region at each level, mean and largest luminance, confidence |
| `preview` | `target`, `region`, `max_side` 64 to 1024 | JSON plus one PNG |

`probe` reads its pixel numbers from the 1600 px preview, before the display baseline, heals, keys and Relief (`region_statistics`, `ui/app-agent.rs:1622`). They do not describe the picture on the screen.

### 2.4 Pixels
- **Only `preview` returns pixels.** The form is a base64 PNG, 8 bits a channel, at most 1024 px on the long side, at most 5 MB.
- `target` is one of:
  - `final`: the developed photograph, SDR, sRGB. With a region of 1024 px or less it is at native scale.
  - `source { frame }`: the camera's own preview of one RAW, not registered. No region allowed (`ui/app-agent.rs:1426`).
  - `diagnostic { name, level }`: `admission`, `fallback`, `detail` as grey maps of the sampled grid, or `confidence` in colour. `coverage` and `alignment` are accepted names but have no image (`:1474`).
- No arrays. No float. No 16-bit. No HDR. No linear light. No mask in or out.
- Nothing returns an aligned frame, a pyramid band, a weight map or the depth map.
- Screenshots come from a separate process (`strehl-control.py screenshot`, or `--offscreen-screenshot`). It writes a PNG file and needs a GPU.
- **The way round.** `snapshot.photo.source` is the path of the opened master (`ui/app-agent.rs:396`). An agent that can read files can open that float TIFF itself.

### 2.5 Actions that change something
Library:
- `select_stack {id}`, `select_run {stack_id, run_index}`, `select_source {frame}`, `select_session_output {index}`
- `import_stack {grant_id, relative_path, name, parent_id}`, `import_completed_session {grant_id, relative_path, parent_id}`
- `create_project`, `create_subject`, `rename_node`, `move_node`, `set_subject_meta {id, notes, optics, scale, hero_run}`
- `create_session {name, passes, mode, primary_pass, ...}`, only in a build with multi-stack
- `inspect_session_diagnostic {map, opacity, sample_uv}`

Stack:
- `set_settings {patch}`. The complete list of keys (`ui/app-agent.rs:1261-1301`): `exposure_ev, pyramid_gate, pyramid_bands, pyramid_exponent, pyramid_sharpen, frame_limit, workers, binned, correct_lateral_ca, refine_lateral_ca, crop_to_coverage, confidence_map, guide_align, rebuild_refused_groups, auto_exposure, resampler, detail`.
- Settings the desktop has but an agent cannot set: `infocus_alignment, highlight_shift_fallback, carry_glints, ground_key, ground_robust, temporal_energy` (`ui/jobs.rs:346-407`).
- `start_stack`, `queue_stack {id}`, `remove_queued_stack`, `move_queued_stack`, `resume_queue`, `cancel_stack`

Develop:
- `set_develop {recipe}`: replaces the whole recipe.
- `set_adjustments {adjustments, region_id}`, `adaptive_develop {strength, intent}`, `clear_adaptive {region_id}`
- `clear_ground_spot {at, reach_px}`, `restore_ground_spots`, `set_relief {strength}`
- `set_plate {frame: {center, size, turn_deg}}`, `place_plate {other_end, fill, aspect}`
- `import_preset {grant_id, relative_path}` (XMP), `undo`, `redo`, `save_edit_version {name}`, `restore_edit_version {id}`, `set_view {center, zoom 1..8}`

Notes:
- `annotate {id, label, kind, region, note}`, `remove_annotation {id}`, `suggest {title, rationale, region}`
- An annotation is a recipe region with no adjustments (`ui/app-agent.rs:776-787`). Suggestions and the list of agent changes are in memory only: 24 and 64 entries (`:214`, `:1236`).

Export:
- `export {file_name, format, color_space, hdr, quality, speed, gain_map}`. Resize, sharpening, scale bar and metadata cannot be asked for here.
- `export_ticked_presets` runs the presets the person ticked. That is the only control path to resize and sharpening.
- `export_view_bundle {grant_id, relative_parent, folder_name}`, `cancel_view_bundle_export`

Capture (section 5):
- `open_capture`, `start_capture_receiver`, `set_capture_compression {compressed}`, `capture_command {request}`, `import_capture {index}`, `start_capture {guide_frames, subject}`
- `calibrate_step`, `calibrate`, `search_whole_travel`, `accept_calibration`, `resume_calibration`, `stop_calibration`, `proof_picture`, `prove {count 1..10}`, `measure_stillness`, `cancel_stillness_probe`, `check_lamp`, `cancel_lamp_check`
- `hold_measure_open {name}`, `hold_measure_start`, `hold_measure_done`, `hold_measure_stop`, `hold_measure_close`, `capture_hold {button}`
- `use_exposure_rule`, `set_step_offer {enabled}`, `step_offer {answer}`, `set_lamp_setting {...}`, `pin_core_sample {column, row}`, `measure_focus_step {index}`, `compact_capture {index, apply}`

Session: `shutdown`, for an idle headless session only.

### 2.6 What the snapshot holds
`agent_snapshot`, `ui/app-agent.rs:352`. The main keys:
- `revision, projects, active_stack, source_count, selected_frame, status, stage, busy, stack_blocker, settings, session`
- `development` (the recipe), `ground_spots` (a count), `relief`, `plate` (frame and measured outline), `adaptive`, `photo_history`, `selected_region`, `before_preview`
- `photo {width, height, origin, source}`, `photo_view`, `display`, `frame_performance`
- `export_capabilities`, `diagnostics` (alignment, placed and refused frames, noise model, checks), `saved_diagnostics`, `grants`
- `capture` (host state, receiver, tools, plan view), `route, notices, activities, output_directory`

The "This region" column, which joins capture, depth, placement, merge, highlights, restoration, clipping and develop for a picked area (`ui/region-provenance.rs`), is used only by the Stack station (`ui/app-station-stack-region.rs:12`). **It is not in the snapshot or the probe.**

### 2.7 Traps in the interface
1. **`set_develop` wipes what the caller does not send.** The recipe is replaced whole. Only empty `spatial`, `ground_spots`, `relief` and an unchanged `plate` are carried over (`ui/app-agent.rs:687-719`). Missing `heals`, `backdrop`, `glints`, `crop`, `scale_bar` and `layers_order` become their defaults.
2. **The MCP recipe schema does not list those fields.** It has only `version, global, spatial, regions, hdr` and forbids others (`ui/agent-mcp.rs:380-406`, `:315`). A client that obeys the schema removes the black ground key with its first `set_develop`. Undo brings it back.
3. The same schema tells the client not to "invent coefficients" for `spatial` (`:386`). The code allows it.
4. A request answered "queued" says nothing about success. The result must be read from the snapshot.

## 3. The command line
All in `cli/lib.rs:196-1137`. Subcommands read RAWs and never write into the source folder, except `compact --apply`.

| Subcommand | What it does | Files it writes |
| --- | --- | --- |
| `stack` (alias `merge`) | the whole engine, RAWs to a photograph | see 3.1 |
| `develop` | master plus recipe to an export | one export file, see 3.3 |
| `import-preset` | XMP preset to a recipe | one recipe JSON |
| `align` | solves the geometry of a bracket | a warp map file, in the cache or at `--out` |
| `follow` | checks a run plane by plane while it is captured, then can stack it | a journal under the cache, and `--out` with the photograph |
| `pixel-shift` | checks the four-shot groups of a run | `--json` |
| `focus-step` | how far detail stays sharp, and the step that supports it | `--json` |
| `subject` | finds the subject: outline, depth range, threshold | `--out` JSON, `--mask-png`, `--dump-evidence` |
| `survey` | reads a calibration survey: subject, depth, step, exposure advice | `--json` |
| `lamp-check` | how steady the light was | `--json` |
| `aperture-check` | compares apertures from short sweeps | `--json` |
| `run-report` | one row a group, joined from the journal | `--json` |
| `stillness` | how still the stand was, from RAWs | JSON, by option |
| `coherent-width` | through-focus width by band | `--json` |
| `compact` | stores a capture in the calibrated lossy format | nothing without `--apply`; with it, replaces the RAW archives |
| `probe` | decodes a folder and reports | none |
| `focus inspect`, `focus list` | Sony focus metadata; the focus operators and their measured noise | JSON or HTML by option |
| `argmax-baseline` | a reference picture that is wrong on purpose | `--out`, `--index-map` |
| `session` | several passes of one subject; feature `multi-stack` | session outputs |
| `lens-research` | research only; feature `research-lens-warp` | a research map |

### 3.1 Files a `stack` run writes
- `--out`: 16-bit TIFF. `--linear-master`: the port of section 1.
- `--sensor-master`: merged colour-filter planes as float TIFF, plus `<name>.json`. Pyramid merge only, with the restoration off. This is the tap just before demosaic.
- `--confidence-map`: a second pass over all frames.
- `--index-map`, `--n-eff-map`, `--stats`: these select the older `estimator` merge. Naming one without `--merge` changes the merge (`cli/lib.rs:325-330`).
- `<out>.four-shot-groups.json`: the per-group record (`cli/stillness-trace.rs:85`).
- `<stem>.depth.tif` and `<stem>.depth.json` with `STREHL_DEPTH_MAP=on` (`cli/merge_cmd/depth-guide.rs:1597-1680`). Two float pages: focus position in frames, and contrast. Written only by a restored four-shot render. **The desktop always asks for it** (`ui/jobs.rs:1080`).
- `highlight-report.jsonl` through `STREHL_HIGHLIGHT_REPORT=<path>` (`cli/highlight-fusion.rs:76`). The desktop always asks for it too.
- `evidence.strehl` and `live.strehl` with `STREHL_UI_PROGRESS=1`, or `--focus-evidence` for the focus records.

### 3.2 `evidence.strehl`
Described at `cli/ui-evidence.rs:1-64`. Little-endian, append-only.

- Header: `STRHEVD1`, version, levels, then the lattice and extent of each level, then the number of frames.
- Record: `u32 frame, u8 level, u8 kind, u16 0, u32 sequence, u32 length`, then the payload.
- Kinds: 0 gate support (one bit a site), 1 averaging map, 2 focus energy, 3 gate floor, 6 preview sample, 7 focus depth, 8 focus share, 9 focus summary.
- The lattice is at most 128 x 96 a level. It is a sample of the merge's decisions, not the decisions themselves.
- Float kinds are kept for at most 384 planes.
- `live.strehl` holds kinds 4 (coefficient) and 5 (coarse preview), replaced whole while the stack runs.

### 3.3 `develop` options
`cli/develop_cmd.rs:20-139`.

- Input master and `--out`. The extension picks the format. An existing file is refused.
- `--recipe`, `--hdr`, `--color-space srgb|display-p3|rec2020`, `--quality`, `--speed`, `--gain-map`, `--relief`
- `--export-presets FILE --preset NAME`
- `--long-edge`, `--resize-filter mitchell|lanczos3`, `--sharpen-amount`, `--sharpen-radius`, `--sharpen-threshold`
- `--artist`, `--copyright`, `--description`, `--date-time`, `--utc-offset-minutes`, `--um-per-px`
- `--seed-ground-key`, `--ground-largest-only`
- `--side-files` or `--without-side-files`. When side files exist the caller must choose. It will not drop them silently (`:143`).
- It prints the `ExportReport` as JSON.
- A linear TIFF and a scale bar are possible only through a preset.
- It cannot develop only a region. It cannot write the developed float buffer.
- Its own list of limits is at `:128-139`.

### 3.4 The desktop's run folder
- `result.tiff` (16-bit, Deflate), `master.tiff`, `render.log`, `region-recipe.json`, `result.strehl-edits.json` and its side files, `confidence.tiff` if asked for, `evidence.strehl`, `live.strehl`, the depth map, `highlight-report.jsonl`, `result.four-shot-groups.json` (`ui/jobs.rs:663-830`, `:974-1148`, `:1540-1623`).
- The depth map is written beside the engine's partial name, so the desktop looks for `result.partial.depth.tif` and then `result.depth.tif` (`ui/region-provenance.rs:102`).
- **The desktop removes every inherited `STREHL_*` variable before it starts the engine** (`ui/jobs.rs:1217-1230`), then sets its own. An agent's engine experiment through the environment works only on the command line.

## 4. Region recipe, depth brush and region-only repair
### 4.1 The file
- `--region-recipe FILE` takes an ordinary `DevelopmentRecipe` as JSON, at most 1 MiB (`cli/merge_cmd/region-repair.rs:29-44`).
- The engine reads only enabled regions that have a `source_range`. It ignores all tone.
- `source_range { first, last }` is inclusive and counts from 0, in file name order of the folded sources. For a four-shot capture that is planes, not RAW files.
- An example of the part that matters:

```json
{"version":1,"regions":[{"id":"leg","name":"Leg","shape":{"kind":"stroke","points":[[0.41,0.52],[0.43,0.55]],"radius":[0.01,0.015]},"feather":0.4,"enabled":true,"source_range":{"first":12,"last":18}}]}
```

- The shape is tagged by `kind` (`edit/recipe.rs:45`). **The MCP schema lists ellipse, rectangle and polygon but not `stroke`** (`ui/agent-mcp.rs:320-326`), so the depth brush's own shape is hidden from an MCP client.

### 4.2 What happens
- `Repairs::apply` (`cli/merge_cmd/region-repair.rs:120`) runs a second fold with only the allowed frames, over the whole analysis area. It finishes that pyramid.
- `blend` (`:265`) then lays the result into the merged colour-filter planes with a feathered weight. This is before colour development.
- `feather` is the share of the region's radius over which the weight falls. The curve is smooth (`feathered`, `edit/recipe-prepared.rs:71`).
- Several repairs are applied in list order. The recipe used is stored in the master as `BakedSourceRecipe`.
- Export refuses if the current recipe's repairs differ from the baked ones (`edit/image.rs:349`).
- With repairs, the merge is finished on the CPU, not on the device (`cli/merge_cmd.rs:5622-5624`).

### 4.3 Refusals
- Uncovered alignment (it needs `--cover scale` or `crop`), a range past the last frame, a range with no placed frame, a region with no sample in it (`region-repair.rs:63-111`).
- Temporal energy, `STREHL_PYRAMID_COARSE_EVIDENCE=relative`, and the direct colour-filter path.

### 4.4 The side effect
- On a four-shot stack, the presence of `--region-recipe` turns off colour carry (`cli/merge_cmd/colour-carry.rs:183`) and the optical restoration (`cli/merge_cmd/optical-restore.rs:1297`, `:1337`) **for the whole picture**.
- The desktop therefore sends the recipe only when a real repair is in it (`ui/jobs.rs:945-971`).
- So one brushed leg, repaired by a full re-stack, makes the whole photograph softer.

### 4.5 Region-only repair
- `--region-only-master M --region-only-photo P --linear-master OUT --region-recipe R`, with `--reuse-ca-from LOG` and the original warp map.
- It inverts the colour matrix of the original master to get the planes back, repairs the painted sites, and keeps the original bytes everywhere outside a 5 x 5 demosaic reach (`cli/merge_cmd/region-only.rs:195-300`).
- It refuses a run of its own with colour carry, restoration, calibrated fusion, depth guide, frame refinement, directional demosaic, a sensor master or temporal energy (`refusals`, `:36`).
- The patch is therefore unrestored inside a restored picture. The glint layer is not in it either.

### 4.6 Who can start it
- The desktop's "Rebuild in the background" button runs `start_depth_repair` (`ui/app-develop.rs:819`). It tries region-only first and falls back to a full re-stack.
- **No control action calls it.** `StartRepair` is a button's intent only (`ui/app-develop.rs:632`).
- An agent can write the repair with `set_develop` (a region with `source_range`) and then send `start_stack`. That carries the open photograph's recipe (`start_edits`, `ui/app-activities.rs:467`) and does a full re-stack, with the side effect of 4.4.
- An agent with a shell can run the region-only path itself, with the flags above.

## 5. Capture programs
### 5.1 The plan as data
`Plan`, `cap/model.rs:6`:

| Field | Meaning |
| --- | --- |
| `start`, `end`, `step` | u16 lens focus units. Not a metric distance. **The spacing is even; there is no list of positions in a plan.** |
| `settle_ms` | 100 to 30000 |
| `approach` | 1 to 4096 units; every plane is reached from the same side |
| `capture_timeout_s` | 5 to 3600 |
| `subject` | outline rings (to 64 rings of 256 points), the focus it was drawn at, magnification rate, provenance |
| `highlight` | see below |

`Highlight`, `cap/model.rs:107`: `shutter`, `every` 1 to 16 planes, `first_plane`, `last_plane`, `shots` 1 or 4, `shorter`, `shortest` (an exposure ladder of up to three), and `react` (one more, shorter group when the PC finds the light still clipped).

The host turns a plan into a `Program` (`cap/program.rs:360`): a list of `WarmUp`, `Plane {ordinal, target, highlight}` and `Sentinel {ordinal, target, visit}`. The entry type is meant to grow ("dark frames, a stopped-down sweep", `cap/program.rs:7`). Clients cannot send a program. They send the plan and two settings.

### 5.2 What can be asked for
`capture_command {request: {id, camera_revision, plan_revision, sequence_id, command}}` passes any host command through (`cap/session.rs:1263-1530`), except `hold_desktop` and `hold_result`, which are refused (`ui/agent-interface.rs:799`). The commands:
- Connection and power: `connect, disconnect, recover, power, power_plan, set_warmup, camera_warm_up, skip_warm_up, warm_up_wait`
- Lens: `focus {target}, jog {delta}, mark {start}, go {start}, magnify {ratio, x, y}`
- Plan: `settings {step, settle_ms, approach, capture_timeout_s}, highlight, subject, roi, sentinels, new_plan, survey, apply_bounds`
- Exposure: `exposure {iso, shutter}, aperture {f_number}, pixel_shift {shots}, pixel_shift_interval`
- Run: `start {keep_power_on}, pause, resume, stop, schedule_stack, cancel_schedule, error_correction {enabled, max_retakes}, queue_retakes {planes}`
- **`capture_positions {positions, kind, shutters, keep_power_on}`**: any list of 1 to 4096 focus positions, in one direction, repeats allowed, with an optional shutter for each. This is the most expressive capture primitive.
- **`queue_pass {planes, tier, shutter}`**: takes chosen planes again at another exposure into the same finished run. `tier` is `highlight`, `shadow` or `base`.
- Holds: `hold_define` (kinds `ask` and `outlet` only), `hold_enable, hold_order, hold_test, hold_stand` and others. A hold that runs a program can only be defined in a settings file on the machine that runs it.

Facts about positions runs:
- `kind` is `positions`, `test` (one position) or `survey`. The desktop will not list or stack `test` and `survey` runs (`ui/capture-client.rs:1963`).
- A `positions` run passes the completed-run check (`ui/capture-client.rs:1804-1820`), so `import_capture` can bring it in as a stack.
- `strehl follow` prints its list of planes to retake as a `capture_positions` command (`cli/follow-cmd.rs:15-17`).
- The camera must be on manual exposure with a fixed ISO and a timed shutter (`cap/worker.rs:4899`). ISO and aperture cannot change within a run (`cap/worker.rs:3779-3793`).
- Sixteen-shot groups can be selected, but a capture with them is refused until the engine can assemble one (`cap/session.rs:314-317`).
- There is no stage, no rail, no light direction and no light level among the commands. Light is an outlet that is on or off.

### 5.3 Guide frames
- Single stopped-down frames across the range, before and after the stack (`ui/capture-guide-frames.rs:1-16`). At most 12, one every 36 steps.
- `start_capture {guide_frames: true}` runs them. The desktop drives them as three ordinary runs; the host does not know the idea.
- They go to `<stack>/guide/` with `guide.json`, schema `strehl-guide-v1`. Each entry has `file, position, lens_position, focus_offset_units, stack_f_number, when, f_number, iso, shutter_s, source, saved_unix_ms` (`:684-720`).

### 5.4 Host API
`cap/remote.rs:92-123`. HTTP with a bearer key, port 8787 by default (`cap/main.rs:26`).

| Route | Returns |
| --- | --- |
| `GET /api/state` | the whole state: phase, plan, exposure and its options, lens travel, camera warmth, holds, retakes, schedule, capabilities |
| `GET /api/preview` | the newest live view frame, JPEG, with a generation number. 204 when there is none |
| `POST /api/command` | runs a `CommandRequest`; answers the new state, or 409 with a reason |
| `GET /api/camera-properties` | every property the camera reports; refused while a run is going |

- The desktop polls the host every 200 ms while a run or the station is live, else every second (`ui/capture-client.rs:866`).
- **The control interface never passes the live view picture on.** The snapshot has only its size, clipped share and median (`ui/capture-client.rs:796-798`). An agent that aims or focuses must ask the host itself, which needs the pairing key.
- The receiver on the PC has its own API: runs, files, and verdicts for error correction (`cap/receiver.rs:228-233`).

### 5.5 What is stored with the frames
Files in a run folder: `frame-000001.ARW` or `.ARW.straw`, `manifest.json`, `events.jsonl`, `result.json`, `transfer-receipts.jsonl`, and `guide/`.

`manifest.json`, schema `strehl-capture-v2` (`cap/journal.rs:65-76`), written once at the start:
- `build, executable_sha256, started_unix_ms, camera, initial_status, plan, capture_kind` (`plan`, `positions`, `test`, `survey`)
- `focus_positions` (one u16 a plane), `planned_planes, planned_raws, pixel_shift_shots, raw_format, raw_destination, focus_units, authority`

`events.jsonl` is one JSON object a line: `{sequence, unix_ms, event, data}`. The file calls itself the authority on which RAW belongs to which plane. For each group:
- `focus_intent` and `focus_complete`: ordinal, target, the lens's answer.
- `capture_intent`: ordinal, target, shots, tier, exposure, and the whole camera status.
- `capture_buffered` (or `capture_complete`): the same, plus `response.files[]` with `name, bytes, sha256, plane, group_id, member_index, members, tier`, plus `lamp` when an outlet is read (`cap/worker.rs:3835-3848`, `cap/transfer.rs:1279`).
- Others: `program, camera_power, camera_warm_up, approach_complete, focus_retry, retake_intent, retake_exhausted, highlight_reaction, sentinel_complete, error_correction, manual_retake_skipped, followup_started, finished`.

`result.json`, schema `strehl-capture-result-v1`: outcome, completed events, message, and how the RAWs were verified.

There is no field for free notes, tags or an agent's intent. The only open JSON value is `plan.subject.provenance`.

## 6. Learned models
**No learned model runs anywhere in the product.**

### 6.1 `strehl-inference`
- A crate outside the main workspace, with its own lock file. Nothing depends on it. Its own words: "infrastructure only", "no enabled photographic treatment" (`inf/Cargo.toml`, `inf/README.md`).
- No weights are included.
- Input: float32 `[1, 5, 384, 512]`, all values 0 to 1 (`inf/src/fields.rs:7`). Two of the five planes are semantic masks. The crate does not make them.
- Output: exactly ten float32 tensors: two gain maps `[1,16,96,128]`, six colour tables `[1,3,32,32,32]`, two exposure numbers (`inf/src/fields.rs:9-20`).
- Model file: NNEF in a tar, at most 128 MiB, run on the CPU by `tract` behind the feature `tract-runtime`. The caller must list the exact hashes it approves. ONNX files are not read.
- The shape is fixed in code. Another kind of network (denoise, segment, depth, inpaint) does not fit without new code.

### 6.2 The `learned-*` files in `strehl-edit`
| File | What it holds | Types |
| --- | --- | --- |
| `learned-profile.rs` | applies frozen fields: matrix, scale, gain map, tone curve, colour tables, blend | f32 RGB in and out |
| `learned-asset.rs` | the container for such fields, magic `STRHLPF`, 32 MiB at most, SHA-256 | bytes |
| `learned-scene.rs` | a second, SDR-only contract, `strehl.scene-sdr-linear.v1` | f32 RGB in and out |
| `learned-scene-asset.rs` | its container, magic `STRHLSC` | bytes |
| `learned-store.rs` | a folder of assets named by content hash | files |
| `learned-development.rs` | a prepared snapshot of image, recipe and asset; HDR is refused | f32 or 8-bit out |

- They are public modules (`edit/lib.rs:27-39`). Outside `strehl-edit` nothing uses them. A search of `strehl-ui` and `strehl-cli` finds no caller.
- The desktop's shared development job says it "carries no learned intent and cannot attach an asset" (`ui/development-job.rs:3`).
- **They matter to a toolbox all the same.** A spatial and brightness gain grid plus a 3-D colour table, frozen, hashed and bound to a source, is a general "agent-made look". The appliers are written and tested. Only a recipe field, HDR, and the wiring are missing.

## 7. Can an agent today...?
"Control" means the mailbox or MCP. "Shell" means a program that can run `strehl` and read files.

### 7.1 Tap
| Tap | Control | Shell | Mechanism, or what is missing |
| --- | --- | --- | --- |
| Finished photograph, 8-bit | yes | yes | `preview final`, 1024 px at most; or export |
| Native crop | yes | yes | `preview` with a region of 1024 px or less; SDR only |
| Linear float master | path only | yes | `photo.source` in the snapshot; no array over the interface |
| Developed float buffer, before encoding | no | no | no option; the buffer often does not exist |
| Output of one develop step | no | no | render twice with the field on and off, and compare |
| Mask of a region, heal or ground key | no | no | the functions are private; the shape rule must be written again |
| Relief gain field, gamut knee | no | no | library only |
| Merged planes before demosaic | no | yes | `stack --sensor-master`, with the restoration off |
| Depth map | no | yes | the file beside a restored four-shot render |
| Which frames made this area | yes, sampled | yes, sampled | `probe`; `evidence.strehl`; not exact ownership |
| "This region" report | no | no | user interface only; its source files can be read |
| Live view from the camera | no | with the host key | `GET /api/preview` |
| Journal and manifest | in part | yes | files in the run folder |

### 7.2 Replace
| Replace | Control | Shell | Mechanism, or what is missing |
| --- | --- | --- | --- |
| Recipe numbers | yes | yes | `set_develop`; `develop --recipe` |
| Local tone field | yes | yes | write a `SpatialTreatment`; ±1 stop, 20 x 20 x 33 at most |
| The master's pixels | no | yes, for an export | write an RGB32F TIFF with the exact description, then `strehl develop`; no action opens it in the desktop |
| Baseline (black, white, contrast, shoulder) | no | yes, by hand | edit the `DisplayBaseline` line in the TIFF; no flag |
| Order of develop steps | no | no | fixed in code; only regions can be reordered |
| Relief, sharpen, knee or resize algorithm | no | no | no plug-in; only the resize filter has two choices |
| The encoder | no | yes | export 16-bit or linear TIFF and encode elsewhere |
| Frames used in an area | yes, by full re-stack | yes | `source_range` and `start_stack`; region-only by shell; both lose the restoration (4.4, 4.5) |
| Engine switches (`STREHL_*`) | no | yes | the desktop clears them |
| Focus positions of a capture | yes | yes | `capture_positions` |

### 7.3 Insert
| Insert | Control | Shell | Mechanism, or what is missing |
| --- | --- | --- | --- |
| A new step in Develop | no | no | no step list, no operator interface; process the master outside instead |
| A pixel layer (patch, texture, generated area) with a mark that it was made | no | no | no layer type; pixels baked into a copy of the master carry no provenance field |
| A raster mask | no | no | shapes only; the nearest is a 256-point polygon |
| A curve, a 3-D table or a colour matrix | no | no | not in the recipe; the learned files hold working code for the first two |
| A learned model | no | no | section 6 |
| An own check on a finished picture | yes | yes | read it with `preview`, answer with `annotate` or `suggest` |
| A note that lasts | yes | yes | `annotate` is saved in the recipe; `suggest` is lost at exit |
| A planned capture step (another aperture, a dark frame) in one program | no | no | only as separate runs, one after another; `queue_pass` changes the shutter only |
| Extra exposures into a finished run | yes | yes | `queue_retakes`, `queue_pass` |
| Own metadata with the frames | no | outside the run only | no field; the run folder's files are fixed |

### 7.4 The shortest list of missing primitives
These are the gaps that stop an agent most often, in this survey's reading (ARGUED, not measured):

1. Arrays in and out: a crop of any stage as float, with its coordinates, and the same going back.
2. A raster mask as a first-class recipe value, usable by every tone, heal, Relief and repair step.
3. A layer: pixels, a mask, a blend and a statement of where they came from.
4. A list of develop steps in the recipe, so a step can be switched off, moved, or run by an outside program.
5. A general gain grid and colour table in the recipe. The applying code is already in the tree.
6. A region repair that keeps the restoration, and a control action that starts it.
7. The "This region" report as data.
8. The live view picture through the control interface.
9. A partial change of the recipe (`patch`) in place of a full replacement, with a schema that lists every field.
