# GT2, GT3, GU1 and GU2: Glints, colour outside sRGB, the desktop's rows and switches

Specular-subject plan (`docs/proposals/2026-12-specular-subject-quality-plan.md`)
§ GT2, § GT3 and § 10 GU, built 2026-12-05 in `strehl-edit` and `strehl-ui` on
f4d89cf15 plus GT1 (`gt1-develop.md`). Not committed, not installed.

## What was built

### GT2: a Glints dial in Develop

- **Recipe** (`recipe.rs`): `glints: Option<f32>`, 0 to 1.5 (`GLINTS_RANGE`),
  absent at 1 (the capture) and skipped when absent, so untouched recipes serialise
  as before. `glints()` reads it; `validate` bounds it; it counts as finishing and
  as neighbourhood work.
- **Stage** (`neighbourhood.rs`): the last step of the neighbourhood stage, after
  heals and the backdrop. Per channel, in the square-root domain, the CLI's GR1
  split ported (not linked): body level = the channel's median over blocks of
  32/9504 of the long edge (32 px on the A7CR master; at least 2), the largest of
  each 3 x 3 block neighbourhood, read bilinearly between block centres;
  `cap = sqrt(4 x body + off)`, `r = sqrt(max(v, 0) + off)`; above the cap
  `r' = cap + glints x (r - cap)`. `off` is the engine's 25 DN on a 14-bit range,
  0.0015 of reference white (ARGUED: the master's units are not the CLI's DN).
  Body levels are read from the master's own samples (not the healed ones) on blocks
  fixed to the photograph's grid, only the blocks a band reaches, so any rectangle
  equals the same pixels of a whole pass (VERIFIED, tests).
- **Station** (`develop-station.rs`): a Glints slider (0 to 1.5, default 1,
  two decimals) on its own row under the Light grid, whole-photograph scope only,
  with a note beside it ("as captured", "dimmed toward the surface",
  "brightened"). The Light grid is three rows of pairs (Exposure | Contrast, ...),
  so "beside contrast" became the row after it. `DevelopIntent::SetGlints` writes
  `None` at 1 (within 0.001) and clamps; drags coalesce into one undo step like
  the other sliders (`edit-workspace.rs`).
- Not built: the plan's "Body" slider (GU2's list); it was not in this job.

### GT3: colour outside sRGB

**What Develop did before (read first).** `display_sample`: placement, the recipe,
the highlight shoulder, then `gamut_map` (a blend toward the grey of equal
luminance just far enough that every channel is in 0..1, the CLI's own map), the
sRGB curve and the baseline's display contrast. Every out-of-gamut sample landed
with its weakest channel at exactly 0. SDR Display P3 and Rec.2020 exports were
converted from that sRGB result, so **they never held any colour outside sRGB**.

- **The knee** (`gamut.rs`, new). Per pixel, `d = (max - min) / max` (over 1 is out
  of gamut). At most 0.8 nothing moves. Above it, the largest distance is
  compressed with the ACES reference gamut compression curve (power 1.2) so that
  the picture's own 99.9th-percentile distance lands on the gamut edge, and
  **every channel's distance is scaled by the same ratio**: the colour moves on the
  straight line toward the neutral at its largest channel. The grey blend still
  runs afterwards for what is left (the 0.1 % beyond the limit, channels over 1).
- **Deviation from the brief (ARGUED, probe MEASURED).** The brief said compress
  "each channel's distance", which is the ACES per-channel form. On scarab-like
  colours that moved OKLab hue by 5 to 17 degrees (a scratch probe, since deleted; five colours:
  per-channel 8.0 / 5.6 / 15.3 / -4.6 / -17.0; common ratio 1.7 / 1.2 / 6.4 / 0.3 /
  -8.2; the old grey blend 1.7 / 1.0 / 6.4 / 0.2 / -7.7), so it would fail the 3 degree
  gate on saturated glints. The common ratio keeps hue as well as the grey blend
  does and still keeps gradation.
- **The limit** is measured once per photograph and output space on about 2^20
  placed samples on a fixed lattice (visible ones: placed luminance at least
  1/512), clamped to 1..4, and cached by the samples' address, extent, space,
  placement and 64 sample values (`LinearImage` and `DisplayBaseline` cannot gain
  fields: the CLI builds them). `LinearImage::preview` hands the photograph's sRGB
  limit to its preview, so the overview and the full-size tiles drawn over it use
  one knee (VERIFIED, test).
- **Every SDR renderer** takes the knee explicitly: `render_sdr8/16`,
  `render_region_sdr8`, `render_display_region`, the learned development,
  `display_pixel(_prepared)`, the export and the export preview.
- **Wide-gamut SDR export.** Display P3 and Rec.2020 SDR exports now develop the
  same linear value, convert it to their primaries and bring it into *their* gamut
  there (their own knee and grey blend, then the sRGB curve and display contrast).
  A display-referred photograph is no longer clipped to sRGB first either. The
  baseline's display contrast is now applied to the coded value in the output's
  primaries (before: in sRGB, then converted), a small saturation difference for
  in-gamut colour in P3/Rec.2020 files only (ARGUED; neutral pixels are identical).
- **Linear transfer for prints.** `ExportSettings.linear` (skipped when false;
  SDR TIFF only, validated): the same colours in linear light, 16-bit, tagged with
  the linear ICC profile of the chosen primaries ("Strehl linear Rec.2020 (D65)");
  the TIFF description says "linear transfer". The Export station's preset editor
  has a Transfer row (sRGB curve | Linear) for TIFF, and the preset line says
  "Rec.2020 linear".
- **Diagnostics:** `gamut_census` (share outside, share the knee moved, clipped
  channel shares before and after, OKLab hue change of the brightest 1 %) and
  `gamut_crops` (before/after crops), used by `examples/gamut-review.rs`.

### GU1: Stack station rows (`pipeline.rs`, `app-station-stack.rs`)

All new fields are optional; an older engine's lines read as before (VERIFIED,
`the_specular_subject_checks_are_read_and_older_lines_still_work`).

- `event=alignment-census` becomes a row **In-focus alignment**: "In-focus census
  0.26 px (ordinary map 0.42 px) · in-focus map chosen" (`na` reads "not measured").
  No mark: the choice is the engine's, not a threshold.
- `event=optical-restore ... tiles= planned= hot= glints=` extends the **Optical
  restoration** row: "... · 36 of 200 tiles measured (164 near clipping) · glints
  carried around the filter" (or "held out by the highlight guard"). A line without
  them clears the previous tiles.
- `event=highlights ... ceiling=raised|held`: the **Highlight groups** row adds "the
  fused planes raised the white ceiling, so an unfused plane's clipped glints may
  render coloured", or "the white ceiling was held at the clip, so unfused glints
  stay white".
- `event=gamut-knee share=<0..1> limit=<d>` (proposed, no engine writes it yet): a
  row **Colour outside sRGB**, "0.84 % of samples brought into sRGB by the knee
  (limit 1.42)". See "CLI changes asked for".

### GU2: the switches now on by default (`jobs.rs`, `controls.rs`, `app.rs`)

Each has a natural home in the Render settings panel, beside an option of the same
kind, so each was added. All default on; settings saved before them take the
default; each is named to the engine either way (as N11 is), so an engine default
never decides and an inherited override never reaches the engine.

| Switch | Home | On | Off | Shown |
| --- | --- | --- | --- | --- |
| In-focus alignment | 03 Geometry | `STREHL_ALIGN_TILES=infocus` | `ladder` | always |
| Fuse highlight groups that fail the shift test | 01 Merge, under the four-shot rebuild | `STREHL_HIGHLIGHT_SHIFT=fallback` | `refuse` | captures planned with highlight groups (`manifest.json` `plan.highlight`) |
| Carry glints around the restoration | 02 Develop, under Detail | `STREHL_RESTORE_GLINTS=carry` | `guard` | four-shot captures (the env is set only for them) |
| Key the dark ground to black | 02 Develop | `STREHL_TONE_GROUND=key` | `off` | always |

- The brief's off value for alignment, `ordinary`, is **not accepted** by the
  engine (`align-infocus.rs` takes `infocus`/`on` or `ladder`/`off`; anything else
  errors), so the desktop passes `ladder`. The census line's `chosen=ordinary` is a
  separate token and is read as written.
- The depth-map layer was not built (not wanted now).

## Measurements

Host: Ryzen 9 9950X3D, 16 c / 32 t, 61.6 GB; load 2 to 7 % during every timing
(no game running). Release builds of this tree.

### Green scarab master (MEASURED)

Input: the owner's render `strehl-1796271674418-97020-0` (stack
`stack-1796268703331-23913`, 182 planes, 2026-12-02), `master.tiff` 9504 x 6336 and
its `result.strehl-edits.json`, copied to scratch; the library was only read.
Elytra crop x 4600, y 2700, 900 x 600.

```powershell
cargo build --locked --release -p strehl-edit --example gamut-review
target\release\examples\gamut-review.exe <scratch>\master.tiff <scratch>\edits.json <out> 4600 2700 900 600
# then a scratch script (deleted) read the TIFFs: clipped codes, hue, luminance
```

- **Limits:** sRGB 2.863, Display P3 2.676, Rec.2020 2.792; measured in 2 to 3 ms,
  cached thereafter. The scarab's colour reaches far outside sRGB (the camera
  matrix gives strongly negative blue on the elytra).
- **Census, the owner's recipe, sRGB** (linear values before/after the stage;
  "clipped" = channel at 0 or 1):

  | | Outside sRGB | Knee moved | Clipped, grey blend (before) | Clipped, knee (now) | Hue change of brightest 1 %, before / now |
  | --- | --- | --- | --- | --- | --- |
  | Elytra crop | 42.8 % | 70.3 % | 13.71 % | 0.28 % | 0.10 / 0.23 deg |
  | Whole picture (every 4th) | 14.5 % | 41.2 % | 4.97 % | 0.39 % | 0.62 / 0.84 deg |

  Neutral recipe: crop 13.66 % -> 0.19 %, hue 0.26 / 0.37 deg; Display P3 crop
  9.06 % -> 0.07 %. The "knee moved" share counts every pixel whose largest
  distance exceeds 0.8, including near-black ground noise; that is the share GU1's
  row would report.
- **Gate 1, clipped channels in the sRGB export of the crop (file):** **0.549 %**
  of channel codes at 0 or 65535 (gate under 1 %: PASS). Display P3 file 0.073 %,
  Rec.2020 linear file 0.077 %.
- **Gate 2, hue of the brightest 1 % vs the unclamped master:** mean OKLab hue
  change **0.23 degrees** (gate 3: PASS); the old grey blend 0.10.
- **Wide gamut holds more (file):** 20.25 % of the P3 crop's pixels have an sRGB
  channel below -0.01, colour an sRGB file cannot hold. The sRGB and P3 files agree
  on luminance over the whole picture: median absolute difference 0.00000, p99
  0.00705.
- **Crops** (native 900 x 600, same display transform; `owner-srgb-clip.png`,
  `owner-srgb-knee.png`, inspected): the knee's yellow ridges carry tonal modulation
  where the clip had flat saturated yellow; slightly less saturated; teal pits
  unchanged.
- **Export time**, owner's recipe (ground key on), full master to 16-bit TIFF:
  sRGB 0.55 / 0.59 s, P3 0.53 / 0.65 s, Rec.2020 linear 0.55 / 0.58 s.

### Glints on the scarab (MEASURED)

- 2.50 % of the master's pixels lie above the cap (the same set for any setting).
  Their mean linear luminance (master units) 0.4210 goes to 0.2038 at 0, 0.2925 at
  0.5, 0.5893 at 1.5.
- In the SDR view the effect is small: the brightest 1 % of the crop's 8-bit
  luminance 243.2 (1.0) -> 242.1 (0.5) -> 235.0 (0); 1.5 equals 1.0 (243.2): those
  samples already sit in the highlight shoulder at white. The darker half is
  unchanged (32.55). ARGUED: the dial mainly matters for HDR display and export,
  and for lower exposure; the owner should judge it on screen.
- Stage cost: whole master 0.10 to 0.29 s (cold first run 0.19 s), crop 2 to 3 ms;
  on a preview-sized picture (2376 x 1584, every 4th pixel) 10.3 to 11.1 ms. The
  Develop preview is 1600 px on the long edge, about half that area.

### Knee cost (MEASURED)

Owner's recipe without the neighbourhood stage, the same parallel loop over a
2376 x 1584 picture (every 4th pixel), identity vs the knee, three rounds:
18.0 / 19.3 / 19.5 ms vs 21.3 / 22.6 / 22.3 ms: **+3.0 to 3.4 ms (about 17 %)** of
per-pixel development on this picture, where 41 % of pixels are touched (two
`powf` each). Pictures with less colour outside the gamut touch fewer.

### Develop smoothness (MEASURED; rule 51)

The GT1 harness and script (`gt1-develop.md`, "Develop smoothness"): offscreen,
1680 x 1050, isolated `LOCALAPPDATA` and catalog naming only scratch runs (hard
links to the scrub copies of the scarab master and result), the owner's desktop and
catalog untouched. Drag the Exposure slider across and back (240 steps x 2 at
8 ms), wheel-zoom 24 notches, pan 240 steps. Three arms, all release builds of this
tree:

- **knee off**: this tree with `srgb_knee()` returning the identity (built,
  copied, reverted; a stand-in for "before", since GT2 is skipped at 1),
- **after**: this tree, the owner's recipe (no neighbourhood stage),
- **glints**: this tree, the owner's recipe plus `glints: 0.5`.

```powershell
python -I scripts\check-smoothness.py run --exe <exe> --run <run-plain|run-glints> --catalog <scratch catalog> --route develop --script drag-script.json --out <fresh dir>
```

Order off, after, glints, glints, after, off, off, after, glints. Host load 1 to
10 % before each arm (no game). Every phase valid; no frame time over 33 ms; the
exposure drag edited every arm's sidecar (exposure -3.78 or -3.84).

| Arm | Drag latency p50 / p95 / max ms | Drag frame p50 / p95 ms | Drag interval p95 ms | Drag frames with new textures | Pan latency p50 / p95 ms |
| --- | --- | --- | --- | --- | --- |
| off-1 | 20.83 / 25.71 / 26.4 | 8.88 / 10.03 | 24.47 | 25 | 13.72 / 17.22 |
| after-1 | 17.49 / 26.30 / 27.1 | 1.48 / 11.47 | 26.06 | 25 | 13.76 / 17.08 |
| glints-1 | 13.78 / 17.68 / 18.2 | 1.17 / 1.62 | 17.49 | 25 | 13.78 / 17.16 |
| glints-2 | 13.65 / 17.51 / 68.0 | 1.08 / 1.55 | 17.41 | 23 | 13.51 / 17.32 |
| after-2 | 20.24 / 26.46 / 27.6 | 6.06 / 11.27 | 26.10 | 24 | 13.90 / 17.44 |
| off-2 | 19.00 / 25.67 / 27.2 | 2.24 / 10.46 | 25.46 | 25 | 13.80 / 17.52 |
| off-3 | 18.03 / 24.61 / 26.7 | 1.38 / 10.13 | 25.29 | 23 | 13.83 / 17.51 |
| after-3 | 21.04 / 27.14 / 27.5 | 6.65 / 11.51 | 26.60 | 25 | 13.82 / 17.40 |
| glints-3 | 13.77 / 17.87 / 62.0 | 1.30 / 1.87 | 18.58 | 26 | 14.02 / 17.34 |

- **The knee** (after vs off, like for like): drag latency p50 overlaps (17.5 to
  21.0 vs 18.0 to 20.8); p95 **+1.3 ms** (26.3 to 27.1 vs 24.6 to 25.7), frame time
  p95 **+1.2 ms** (11.3 to 11.5 vs 10.0 to 10.5), interval p95 +0.9 ms. Zoom and pan
  unchanged. Preview results landed on 23 to 25 drag frames in both. This is the
  detail-tile path that keeps up with a drag when there is no neighbourhood stage
  (GT1 found the same GPU-stage time in its key-off arms; cause still
  UNVERIFIED), consistent with the knee's +3 ms of per-pixel work above.
  **Not free**: the owner should accept or refuse about 1.2 ms per frame at p95
  on this picture.
- **Glints on** takes the neighbourhood path, as the GT1 key did (its key-on
  arms 13.25 to 13.79 / 17.25 to 17.80): 13.65 to 13.78 / 17.5 to 17.9 here, the
  same. Against the no-stage arm it is *faster* during the drag, because the
  sharp tiles then arrive after the drag rather than during it (ARGUED in GT1;
  settle time after release was not measured). So "glints at 0.5 vs 1" is not a
  like-for-like cost of the stage; the stage's own cost is the 5 to 11 ms per
  preview above, off the UI thread.
- **One late frame** in glints-2 and glints-3 (68 and 62 ms latency), at the
  same point of the drag (about 1.15 s in), in the `wait` stage: the frame began
  60 to 66 ms after its input and then took 2 ms; one coalesced frame of 8 to 9
  events. None in glints-1 or any no-stage arm this round; GT1 saw 43 to 52 ms
  ones in both its key-on and key-off arms. Cause UNVERIFIED (not traced).

## Tests (VERIFIED)

```powershell
cargo test --locked -p strehl-edit -p strehl-ui   # exit 0: 1846 passed, 0 failed, 57 ignored (strehl-ui 1635)
cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps -- -D warnings   # exit 0
cargo fmt -p strehl-edit -p strehl-ui -- --check   # exit 0
```

New: `tests/glints.rs` (body never moves; glints scale with the dial; 0 leaves them
at the cap; region equals whole, with a key too; every renderer; serialisation and
bounds), `tests/gamut.rs` (knee identity inside 0.8, the limit lands on the edge,
monotone; the elytron keeps gradation and hue; every SDR renderer uses one knee; a
wide-gamut export reaches further than sRGB and the grey ramp is the same light in
every file; linear transfer is TIFF/SDR only and says so; a preview inherits the
photograph's limit), UI tests for the slider, the Transfer summary, GU1 parsing and
GU2 env both ways.

**Export freeze, changed deliberately** (`tests/export-freeze.rs`, re-recorded for
those cases only, with a note): every SDR Display P3 and Rec.2020 case (now
developed in their primaries; of the neutral display-referred fixture only the
16-bit TIFF and PNG changed, as rounding of the skipped sRGB round trip would), and
the four `placed-*-Srgb` cases (the knee replaces the clip for their out-of-gamut
samples). Scene and display-referred sRGB exports are byte-identical. The CLI's
`linear_master_is_observational_and_neutral_edit_matches_legacy_pixels` still
passes (its fixture stays inside the gamut).

## Not done

- No Body slider (plan GU2), no depth-map layer.
- The engine's own SDR photograph (`result.tiff`, CLI `image_out.rs`) still uses
  the hard grey blend, so for out-of-gamut pictures the Develop view of a master
  with neutral settings no longer equals the engine's photograph pixel for pixel.
- The Glints preview reads its body levels on the 1600 px preview (blocks scale
  with the long edge); area averaging lowers glint peaks, so the preview may show
  slightly less change than the export (ARGUED, not measured; exports are exact).
- No offscreen screenshot of the Glints row, the Transfer row or the new Stack
  rows; their wording is checked by tests.

## CLI changes asked for (not made: CLI is off-limits for this lane)

1. **Gamut-knee share for GU1.** If the engine's SDR photograph adopts the knee
   (port `strehl-edit/src/gamut.rs`: limit from the placed picture's p99.9 distance,
   common-ratio compression above 0.8, then the existing grey blend), print
   `STREHL_UI_PROGRESS event=gamut-knee share=<fraction of output pixels moved,
   0..1> limit=<limit>`; the desktop already reads it. Without the port, Develop's
   view and the engine's photograph differ on out-of-gamut colour (see above).
2. `STREHL_ALIGN_TILES` names: the desktop passes `ladder` for "off"; if
   `ordinary` should also be accepted, add it to `align-infocus.rs`.

## Owner decisions

Answered 2026-12-05: 1 kept (+1.2 ms accepted); 2 kept as built (the root's call; reasoning in the README's "Next work after the third round"); 3 done (the engine knee).

1. **Knee strength.** On the scarab the limit is 2.86, so every colour whose
   weakest channel is under a fifth of its strongest is desaturated a little,
   including in-gamut ones (70 % of the elytra crop). A lower threshold cap (for
   example a limit of at most 2) would touch less but clip more. Keep? It also
   costs about 1.2 ms per frame at p95 during an Exposure drag on this picture
   (rule 51: accept or refuse).
2. **Glints in SDR.** The dial barely shows in the SDR view of this exposure
   (above). Keep its range, or let it also lower the shoulder's input?
3. **Engine photograph.** Port the knee to the CLI's SDR photograph so the two
   agree?
