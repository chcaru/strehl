# GT1 in Develop: the measured ground key (2026-12-05)

Owner decision (2026-12-05): measure the key from the master in Develop and seed
it as an editable backdrop; do not bake it into the master or its description.
Nothing here is committed or installed. Scope: `crates/strehl-edit`,
`crates/strehl-ui`.

## What was built

- **`BackdropKey::Ground`** (`recipe-finishing.rs`). A backdrop gains an optional
  `pedestal` (serde default 0, skipped when 0). Light = master luminance less the
  pedestal, Gaussian blur, then a disc maximum, all **before** placement and
  exposure, so the key stays put when exposure changes. Membership is GT1's
  smoothstep in log2 over `softness` stops above `threshold`; the stage multiplies
  the healed master by (1 - m). Validation: the ground threshold is 1e-6..16
  (others keep 0.001..16) and only the ground key may carry a pedestal.
- **Supports as fractions of the long edge** (`neighbourhood.rs`): sigma
  3/9504, disc radius 8/9504 (3 px and 8 px on the A7CR's 9504 px master, the CLI's
  1.5 and 4 quads). The stage's halo is ceil(3 sigma) + radius (17 px at full
  size), so a region patch is computed from the same taps as the whole picture.
  Out-of-image positions are excluded from the disc (GT1's rule); the blur reads
  repeat the edge.
- **`measure_ground_key`** (`ground-key.rs`), a port of GT1's measurement with its
  guards: quad luminance, 16-quad blocks, dark (median <= 2 x the 5th percentile
  of block medians) and flat (p95 <= 1.5 x median) blocks, largest 4-connected
  region >= 2 %; refused unless the region's median is <= 1/128 and it covers
  >= 10 % of the frame. The threshold is one stop over the p99.9 of the stage's
  own key over background blocks whose eight neighbours are background. Returns
  the seeded backdrop or the reason in words.
- **Desktop seeding** (`edit-workspace.rs`). When a master is opened and **no
  sidecar exists**, the loader thread (not the UI thread) measures and seeds the
  key into the in-memory recipe. Nothing is written by opening: the document is
  clean, there is no undo step, and the seed reaches disk only with the first
  real edit. A photo with a sidecar (any existing edited photo, the scarab
  included) is not changed; Develop's Backdrop tool offers **Measured** (and
  **Measure again**), which runs the measurement on a worker task and lands it as
  one undo step, or shows why there is none ("no ground key: the background
  covers 2.4 % of the frame, under 10 %").
- **Station wording.** The Backdrop strip reads Measured / Dark ground / Light
  ground; for the ground key the level slider is logarithmic, 0.001 % to 1 %, as
  "0.048 % over the ground". The Layers row reads "Ground key - Measured - black to
  0.048 % over the ground - soft edge", with the usual eye and remove.
- **Export** carries the recipe's backdrop through the same stage (no separate
  path).
- **Harness targets.** Develop marks the Exposure slider's track as the `scrub`
  target and the photograph as `photo`, so `scripts/check-smoothness.py` can
  drive Develop (`--route develop`).
- `examples/ground-key-review.rs`: rewrites recipes and checks bytes, times the
  measurement, exports key off/on TIFFs and times the stage.

## Tests (VERIFIED)

`cargo test --locked -p strehl-edit`: all pass (unit 99; integration files
including `ground-key.rs` 5 and `finishing.rs` 11), exit 0.
`cargo test --locked -p strehl-ui`: 1632 passed, 0 failed, 57 ignored, exit 0
(no pre-existing failures on this tree). Clippy
(`cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps`) printed
no warning, with **Checking strehl-edit / strehl-ui** after touching sources.
`rustfmt --edition 2024 --check` on every changed file: clean.

New tests:

- GT1 synthetic (`tests/ground-key.rs`): a 9504 x 640 noisy velvet ground with a
  one-pixel seta and a dim leg. Measured threshold 1.209e-5, pedestal 1.150e-4,
  share 0.9965. 863 612 / 863 612 far-ground pixels exactly 0; seta and leg
  pixels bit-identical to key off; exposure +2 leaves the key unchanged.
  **Negative control:** with a threshold of 1e-3 the same check sees the seta
  blackened, so the "kept" assertion can fail. Refusals: a grey card (median over 1/128), a small dark patch
  (2.4 % < 10 %), a display-referred image.
- Region vs whole: any rect of a 4000 x 300 picture (halo 4 + 3 there, heal
  included) equals the whole-picture pass bit for bit; preview strides 1/2/4 and
  the TIFF export equal their references.
- Without the key a recipe renders as before; old backdrops serialise as before
  (`{"threshold":0.012,"softness":1.0,"key":"dark"}`), and the previous schema
  (`deny_unknown_fields`, no `ground`) refuses a ground key instead of misreading
  it.
- UI: seeding on a first opening writes nothing and leaves no undo step; a grey
  ground is not seeded; Measure runs on a worker and is one undo step; the strip
  and layer row read as above.

## Real master: the green scarab

Input: the CLI-defaults run of 2026-12-05 12:35 (peer lane `g-keep`), copied to
scratch: `master.tiff` 9504 x 6336 scene-linear, and the CLI's `result.tiff` with
GT1 (background 37.5 %, median 0.000473, threshold 0.000488, 68.4 % black).
Host: Ryzen 9 9950X3D, 16 c / 32 t, 61.6 GB, load 2 %, release build of this tree.

```powershell
cargo build --locked --release -p strehl-edit --example ground-key-review
target\release\examples\ground-key-review.exe <scratch>\cli\master.tiff <scratch>\export <14 recipe copies>
python -I compare.py <scratch>\export <scratch>\cli\result.tiff <scratch>\view
```

- **Old recipes unchanged (VERIFIED):** all 14 of the owner's sidecars (two with
  dark backdrops), parsed and rewritten, are byte-identical.
- **Measurement (MEASURED):** 0.509, 0.471, 0.517 s on the full master (load
  0.17 s). Threshold 0.00047587, pedestal 0.00047180, share 37.29 %, p99.9
  0.00023793 (CLI: 0.000488 / 0.000473 / 37.5 %; the CLI keys on quads, Develop on
  pixels with the same supports).
- **Exported ground exactly 0 (MEASURED, 16-bit TIFF):** key off 0.43 %, key on
  **68.48 %**, CLI GT1 68.39 %; both 68.37 %, key-on only 0.11 %, CLI only 0.02 %.
  Feathered (changed but not 0) 0.52 %. Every pixel the key leaves alone equals
  key off. Where neither keys, key off vs CLI: median and p99 difference 0, max 699
  (the CLI encodes before its multiply).
- **Setae and claws kept (MEASURED + inspected):** native 400 x 300 crops, same
  display transform. Lit subject pixels blackened / dimmed by the key: setae
  36 809 -> 0 / 0, claw 28 594 -> 0 / 0, tarsus 13 700 -> 0 / 0. Black share per
  crop, key on vs CLI: setae 44.1 / 43.5 %, claw 59.6 / 59.1 %, tarsus 68.2 /
  68.1 %. Visually the subject in the crops is the same in all three; the ground
  edge is clean.
- **Stage cost (MEASURED):** whole master 0.399, 0.430 s; 1600 px preview 16.2,
  14.7, 15.0 ms. Export of the master 0.29 s key off, 0.71 s key on.

## Develop smoothness (MEASURED; rule 51)

`scripts/check-smoothness.py run --route develop` on isolated copies (own
`LOCALAPPDATA`, own catalog naming only scratch runs, hard-linked master/result;
the owner's catalog only read, the owner's desktop untouched), offscreen,
1680 x 1050, release build of this tree. Script: drag the Exposure slider's
track across and back (240 steps x 2 at 8 ms, button held), wheel-zoom the
photograph 24 notches, pan 240 steps. Host load 0 to 18 % (idle; the peer lane's
`cli-s` had finished; a first trial while it ran was discarded). Arms ran off,
on, off, on, seed, then on, off.

| Arm | Drag latency p50 / p95 / max ms | Drag frame p50 / p95 ms | Drag interval p95 ms | Pan latency p50 / p95 ms |
| --- | --- | --- | --- | --- |
| off-1 | 16.75 / 21.95 / 52.5 | 4.63 / 6.05 | 20.96 | 13.11 / 17.10 |
| off-2 | 17.77 / 22.13 / 50.4 | 5.18 / 6.34 | 20.94 | 13.65 / 17.24 |
| off-3 | 17.12 / 22.03 / 22.8 | 5.08 / 6.36 | 21.49 | 13.55 / 17.38 |
| on-1 | 13.48 / 17.26 / 43.6 | 1.05 / 1.43 | 17.18 | 13.36 / 17.21 |
| on-2 | 13.79 / 17.80 / 20.9 | 1.18 / 2.05 | 17.42 | 13.76 / 17.14 |
| on-3 | 13.25 / 17.25 / 26.2 | 1.04 / 1.53 | 17.30 | 13.44 / 17.05 |
| seed (no sidecar) | 13.74 / 17.53 / 21.6 | 1.12 / 1.66 | 17.43 | 13.64 / 17.09 |

Every phase valid, no frame over 33 ms frame time. Preview results landed on 24
to 25 frames of the drag in every arm (6.8 MB of egui textures each): the
preview keeps the same pace with the key on. Key on is **not slower** on any
row. Key off's drag spends 3.4 to 4.1 ms per frame in the GPU stage (key on
0.12 to 0.14 ms), in all three off arms whatever the order; zoom and pan do not.
Its cause is **UNVERIFIED**; ARGUED: detail tiles reach the GPU outside egui's
texture count (the viewport publishes its own GPU handles) and, with no ground
stage, keep up with the drag. If so, with the key on the sharp tiles arrive
after the drag rather than during it; time to settle after a release was not
measured.

"Before" is the key-off arm of this build: the HEAD build has no Develop targets
for the harness. ARGUED equal to HEAD for a recipe without the key: the stage is
skipped as before (byte-identical tests above), and the only other change is two
rectangle marks per frame, made only while a trace runs.

The seed arm opened a master with no sidecar; the key seeded on the loader
thread equals the example's measurement to the last digit (threshold
0.00047586983, pedestal 0.0004718022, VERIFIED from the sidecar written after the
drag edited exposure).

## Not done

- Time to settle (detail tiles) after a change with the key on, and a window-mode
  (real present) run: not measured.
- The preview applies the key on the downsampled master with full-size supports
  scaled to the preview's long edge. ARGUED close (a thin line's blurred peak is
  about L/7.5 at both scales); the export is exact (tests).
- No offscreen screenshot of the Backdrop strip or Layers row; their wording is
  checked by UI tests.

## Owner decisions

Answered 2026-12-05: 1 yes, photographs with a sidecar are seeded too (`ground_key_seeded` keeps a removed key from returning); 2 and 3 unchanged. See the README's "Next work after the third round".

1. **Seeding scope.** Seeded on opening only when no sidecar exists, which also
   covers old renders opened for the first time. Existing edited photos (the
   scarab) need **Measured** once. Keep, or also offer it for photos with a
   sidecar?
2. **Persist on open?** The seed is written only with the first edit; until then
   reopening measures again (about 0.5 s on the loader thread).
3. **Feather.** Develop multiplies in linear light; the CLI multiplies the encoded
   value. The feather (0.5 % of the picture) is slightly darker in Develop.
   Either is defensible; say if the CLI's should be matched.
