# Q47: place the body, not the top (2026-11-28)

Survey item Q47 (`docs/proposals/2026-11-improvement-opportunities.md`, section 4.7;
evidence in section 3.6): the subject tone placed the 2026-11-28 wing's median at 0.002
and the photograph reads as glare on black, while the linear master lifted 24 times shows
every cell. Ledger row `q47-body-tone-2026-11-28`.

**The look is the owner's decision.** This record says what changed and what was
measured. It does not say the result is better.

## What was built

A default-off switch, `STREHL_TONE_BODY`:

| Value | Effect |
| --- | --- |
| unset, empty, `off` | nothing; the render is byte for byte what it was (measured below) |
| `on` | the global body placement below |
| anything else | the render fails with an error |

It needs a subject (the capture manifest's `plan.subject`, or `stack --subject`). Without
one it prints a note and does nothing.

With `on`, `tone-subject.rs` measures one more statistic, after its own highlight
set-aside (pinned quads and their 4-quad reach, compact glints over 2x the local diffuse
level):

* **body** = the median of the brightest colour of the kept subject samples (the same
  samples whose 99.9th percentile is the diffuse top), developed linear.
* **stops under** = log2((top - black) / (body - black)), both from the tone's effective
  black.

When the body is 5 or more stops under the top:

1. white is re-placed so the body lands at **k = 0.85 / 16 = 0.0531** placed linear
   (four stops under the diffuse top's 0.85; the x24 view of section 3.6 put the median
   at 0.053);
2. above k, the brightest channel m of each placed triple goes to

   ```text
   c(m) = k * (1 + b ln(m / k))^(1/b)        (m > k; identity at and below k)
   ```

   with the other channels scaled by c(m)/m, so chromaticity is kept. In log terms
   ln(c/k) = ln(1 + b u)/b with u = ln(m/k): value and slope one at the knee, strictly
   increasing, log-slope 1/(1 + b u) falling with m, unbounded. b is the root of
   ln(1 + b U)/b = ln(0.85/k) with U = stops x ln 2, so the diffuse top lands at 0.85;
3. the existing shoulder from 0.80 then rolls everything above it off below one, as
   before (the top ends at 0.8442 in both arms).

Black point, toe, gamut map, sRGB transfer and display contrast (0.55) are untouched.
(Since the owner's look the black moves to the background; see "The ground black" below.)
Under the trigger, or with the body at or under the black point, the tone is the
subject tone unchanged. A body just over the trigger is lifted one stop (5 under to 4
under), so the placement jumps by one stop at the trigger.

Code: `crates/strehl-cli/src/tone-subject.rs` (`BODY_ENV`, `body_tone`, `solve_b`,
`measure_with`, `place_body`), `crates/strehl-cli/src/image_out.rs` (`Tone.body`,
`BodyCurve`, one step in `develop_pixel`, the TIFF description, the master's baseline).

**Not built: the local (base-layer) variant.** A base layer has to be computed over the
whole frame before the writer's row pass, which never materialises the float image, and
it needs edge-aware smoothing to avoid halos where glints meet black ground. The global
curve was built and rendered first so the owner can judge the placement itself before a
local operator is added on top of it. An HDR export (no compression) is also not built.

### Limits of what was built

* The linear master's display baseline records the subject tone (white before the body
  placement), because `DisplayBaseline` cannot carry the curve without a strehl-edit
  and strehl-ui change. The desktop's view of the master is the subject tone's, not the
  photograph's. The on-arm masters are byte-identical to the off-arm masters (below).
* A region-only repair of a body-placed render would pin the baseline's tone (no curve)
  against the original's photograph pixels. Not handled; the switch is off by default.
* Not wired on half-size writes, as the subject tone is not.
* The outline on both stacks is the same one (58.1 % of the frame), the previous
  staging's (survey W2). The body statistic is over whatever that outline covers.

## Tests (VERIFIED, `cargo test --locked -p strehl-cli --lib image_out`, 43 passed)

New in `tone-subject.rs`:

* `the_body_curve_keeps_its_fixed_points_and_rises`: identity below the knee bit for bit;
  the body lands on k; the top lands on 0.85 (and below one after the shoulder); slope
  one at the knee; strictly increasing with falling log-slope from k to 100 x the top;
  chromaticity kept.
* `the_body_is_placed_from_five_stops_under_and_not_before`: 5.0 and 5.05 stops placed
  (one-stop lift at the trigger); **failing input: 4.9 stops returns `None` and
  `place_body` returns the subject tone unchanged**; 1 stop and a body at or under black
  are not placed.
* `the_compression_is_solved`: residual under 1e-9; refuses v >= u, v <= 0, NaN.
* `the_body_placement_reaches_the_pixels`: through `develop_pixel`, a neutral body
  sample shows at the display value of 0.0531 and the top at that of 0.8442; without
  the curve the top is in the same place and the body under half the target's value.
* `the_switch_parses_and_the_body_is_measured_only_when_asked`: values; `measure()`
  (the default path) does not compute the body and otherwise equals `measure_with`.

## Byte identity without the switch (MEASURED)

Reference build: HEAD `5869d0961` plus the other lanes' uncommitted files as they were at
18:55 (`align_cmd.rs`, `lib.rs`, `align.rs`, `align-rotation.rs`,
`rotation-model-tests.rs`), without this change. Both builds release,
`cargo build --locked --release -p strehl-cli --bin strehl` with
`STREHL_BUILD_ID=q47-check` (the stamp goes into TIFF tag 305). Same command,
environment and cache directory; the reference renders ran after this build's.

| Stack | File | SHA-256, this build with the switch unset and the reference build |
| --- | --- | --- |
| 2026-11-26 | photo | `d20e3d91045159ac923476f5d938048beecc37affc4b898424c4343f747816d5` |
| 2026-11-26 | master | `2a6833f0249e5a8cd1a6f11500eb8a4c8d16a7252f85c27a2236ad224d92cb89` |
| 2026-11-28 | photo | `a022a78c734a28449d535e1d6a7dbe6e47ad2759cd6492f5ad0c7a89fbde8fb1` |
| 2026-11-28 | master | `1ea84c2f12c8c5a201b60ace1bce430fe84e6ee66abe4897971d79d005db6975` |

Equal on all four, both builds (sizes 361,310,511 and 722,614,995 bytes). With the switch on
the masters are also byte-identical to these; the photographs differ (and are 191 bytes
longer: the description states the body placement).

After the renders, one predicate in `BodyCurve::map`/`apply` was rewritten for clippy
(`!(m > k)` to `m.is_nan() || m <= k`): the same predicate.

## Renders

As the desktop renders: `strehl stack <dir> --merge pyramid --srgb --out photo.tif
--linear-master master.tif`, every `STREHL_*` removed, then `STREHL_PIXEL_SHIFT=remosaic`,
`STREHL_GPU_FOLD=auto`, `STREHL_CACHE_DIR=C:\strehl-scratch\q47\cache`, and
`STREHL_TONE_BODY=on` for the on arm. Build `strehl 0.1.0-alpha.6 (q47-check)` from
this tree. GPU fold on (RTX 5090), alignment from the cache's map (held-out 6.517 px on
the 2026-11-26 stack, NOT MEASURED on the 2026-11-28 stack). Nothing was written into
the capture folders. Output 9504 x 6336, no crop. No timings are reported.

### Placement (MEASURED, the renders' stderr)

| | 2026-11-26 (151 planes) | 2026-11-28 (216 planes) |
| --- | --- | --- |
| Diffuse top (p99.9 brightest colour), linear | 0.59026 | 0.77326 |
| Body (median brightest colour, kept samples), linear | 0.00778 | 0.00413 |
| Stops under the top | 6.32 | 7.60 |
| Body placed, subject tone (off) | 0.0106 | 0.0044 |
| Body placed, on | 0.0531 (+2.32 stops) | 0.0531 (+3.60 stops) |
| White, off -> on (linear) | 0.69435 -> 0.13911 | 0.90969 -> 0.07525 |
| Top under the new white, -> by the curve | 4.253 -> 0.850 | 10.293 -> 0.850 |
| b; log-slope at the top | 0.30844; 0.425 | 0.42211; 0.310 |
| Top after the shoulder (both arms) | 0.8442 | 0.8442 |
| Subject median luminance (log, both arms) | 0.00483 | 0.00220 |

The range from the body to the top (6.3 and 7.6 stops of scene) is placed in 4 stops.

### The photograph (MEASURED, `crops.py stats` / `region`)

Display values of the 16-bit sRGB photograph's brightest channel, 0..1. "Outline" is the
manifest outline mapped onto the output (58.1 %; on the 2026-11-28 stack it is the old
staging's, so it holds wing and ground in some mix). "Black ground" is a rectangle of
ground only: x 0-1500 full height (2026-11-26), y 0-1000 full width (2026-11-28).

| | 2026-11-26 off | on | 2026-11-28 off | on |
| --- | --- | --- | --- | --- |
| Outline median | 0.067 | 0.203 | 0.031 | 0.203 |
| Outline p90 | 0.218 | 0.491 | 0.134 | 0.495 |
| Outline p99.9 | 0.9985 | 0.9927 | 0.9991 | 0.9919 |
| Outline clipped (a channel at 65535) | 0.060 % | 0.011 % | 0.065 % | 0.000 % |
| Frame at or over 0.98 | 0.163 % | 0.122 % | 0.188 % | 0.130 % |
| Black ground median (8-bit) | 3 | 10 | 2 | 22 |
| Black ground p99 | 0.015 | 0.053 | 0.013 | 0.107 |

Full numbers: `stats-2026-11-26.json`, `stats-2026-11-28.json`.

## What to look at

`crops/`: every file is the photograph converted to 8 bits by round(v / 257), the same
for both arms. Crops are native pixels, 400 x 400, origin in the name (`x`, `y` of the
top-left corner in the 9504 x 6336 photograph). `*-overview.png` is the whole frame
resized to 960 px wide (Lanczos), for orientation only; judge detail on the crops. `s1` is
the 2026-11-26 stack, `s2` the 2026-11-28 stack; compare each `off` with its `on`.

| Crop | Where | What changed (observed on these crops) |
| --- | --- | --- |
| s2 `x4752-y4435` | membrane cells and wax patches, middle of the wing | off: near black, veins faint; on: cells, veins and wax patches visible, with coloured noise specks across the membrane |
| s2 `x2376-y1822` | membrane, wax and a vein, upper left | same: texture of the wax visible on; specks visible |
| s2 `x5544-y2376` | glint "fingers" on a blue band | the band's surroundings are lifted, so the contrast between glint and membrane is lower; dark holes inside glints (master luminance at or under zero, black in both arms) stand out more; a green two-pixel mesh patch at lower left is visible on |
| s2 `x6611-y1463` | a dark blue-black blob inside the brightest cyan band | present in both arms (it is in the data); conspicuous on |
| s2 `x7920-y5148` | overlapping lower wing | membrane and veins visible on |
| s1 `x3564-y1980` | upper wing membrane, veins and wax streaks | streaks and veins brighter; ground between them lifted |
| s1 `x7920-y1505` | blue band and the membrane beside it | membrane beside the band visible on; the band itself changes little |
| s1 `x2376-y4752` | lower wing near its tip | cells, veins and the debris on the membrane visible on; the violet patches at the top brighter |
| overviews | whole frame | on: the black ground is dark grey, not black (table above) |

Questions only the owner can answer: whether a body at 0.053 is the right brightness,
whether the lifted ground (8-bit 10 and 22) is acceptable or needs its own black, and
whether the compressed bands still read as iridescent.

## The owner's look, and the ground black (same evening)

The owner, on the crops above: "definitely not as a default. the grey background has bad
banding/light gradient and should be pure black." The switch stays off by default. Under
it, the background is now placed at black.

**What changed** (`tone-subject.rs` `measure_ground`, `body_tone_on`; `image_out.rs`
`BodyCurve.base_black`):

1. The background is measured over the whole frame, not from the outline (the
   2026-11-28 outline is a stale one that holds wing and ground). It is the largest
   4-connected region of 16-quad blocks that are dark (median luminance at most 2 times
   the frame's 5th percentile of block medians) and flat (95th percentile at most 1.5
   times the median). It must cover 2 % of the frame or more. The region's 99.5th
   percentile of luminance is the ground level.
2. The black moves over the ground level by 3 toe widths (in the placed range), so the
   ground's level develops under the toe. The body is then placed at 0.0531 and the top
   at 0.85 from that black, as before.
3. It is skipped, and the log says why, when there is no such region or the ground is
   less than one stop under the body. The trigger (5 stops) is judged from the subject
   tone's black, as before. Without the trigger the ground is not measured.

**The wing's cells.** The membrane is transparent, so many cells sit at the ground's own
level (0.0009 linear on 2026-11-28, the ground's median). A global black cannot separate
them from the ground. The block test found them dark and flat too, which is why only the
largest connected region counts: the cells are scattered and the background is one piece.
Cells at the ground's level now show black between their veins. The veins, the wax and
the iridescent bands keep the lift.

### Results (MEASURED; same renders, build and cache as above, `crops.py region`)

| | 2026-11-26 (x 0-1500) | 2026-11-28 (y 0-1000) |
| --- | --- | --- |
| Background found | 37.2 % of the frame | 25.5 % |
| Ground median, p99.5 (luminance, linear) | 0.00097, 0.00166 | 0.00088, 0.00130 |
| Black: subject tone, lifted, on the ground | 0.00042, 0.00042, 0.00279 | 0.00014, 0.00014, 0.00182 |
| Ground's brightest channel at 8-bit 0 | 99.41 % (1 in 0.58 %) | 94.23 % (1 in 5.61 %) |
| Ground's median 8-bit (lifted arm, above) | 10 | 22 |

The first version placed black at 2 toe widths over the ground level. That left the
ground's blue at 8-bit 1 over 82 % and 70 % of these regions, so the margin went to 3.

**Byte identity.**
* Default (switch unset): the photograph and the master of the 2026-11-28 stack match the
  hashes in the table above (`a022a78c…`, `1ea84c2f…`; build stamped `q47-check` from
  this tree).
* Switch on: the masters still equal the off arm's on both stacks (`2a6833f0…`,
  `1ea84c2f…`). The master's baseline keeps the subject tone's black and white.

**Tests** (`cargo test --locked -p strehl-cli --lib tone_subject`, 11 passed):
* `the_ground_is_the_background_and_not_the_cells`: a band with an 18 % gradient over a
  textured subject holding isolated flat cells at the ground's level. The band is found
  at its own p99.5, and the cells are excluded.
* Failing input: cells only; the error names "no background region" and the black
  stays the frame's.
* `the_ground_black_develops_the_background_black`: the ground's median and the
  gradient's bright end develop to 8-bit 0, while the lifted tone shows them at 5 or
  more. The body and top keep their places. A ground at the body, under black, or NaN
  is ignored.
* The trigger test now also checks that the ground is not measured under the trigger.

**Crops:** `crops/s1-ground-*` and `crops/s2-ground-*`, at the same positions and with
the same conversion as the `off` and `on` crops. Seen: the ground is black, and so are
cell interiors at the ground's level. Veins, wax and bands are visible as in the lifted
arm, with more contrast. The dark blue holes the lifted arm showed inside glints at
`s2 x4752-y4435` no longer stand out.

Still the owner's call: whether the lift itself (body at 0.053) is right now that the
ground is black. Timings for the extra pass over the frame were not run (rule 51; the
switch is off by default).

## Files

* `crops.py`: the statistics, crops and overviews.
* `crops/`: 24 crops (3 positions on the 2026-11-26 stack, 5 on the 2026-11-28 stack,
  each in the off, on and ground arms) and 6 overviews.
  The repository ignores `*.png`; these are added with `git add -f`, as earlier
  experiments' pictures were.
* `stats-2026-11-26.json`, `stats-2026-11-28.json`: the photograph statistics.

The render TIFFs, logs, cache and the reference build were in `C:\strehl-scratch\q47\`
and are deleted.
