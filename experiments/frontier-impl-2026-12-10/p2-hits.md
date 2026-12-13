# Lane p2-hits: P2 part 1, single-frame photosite hits

Specification: `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`, item P2 (part 1). Brief:
`briefs/p2-hits.md`. Branch `impl/p2-hits`, base e460c0ab6 (main be54380fd, candidate 7's code). Scripts and
their outputs are in `p2-hits/`; crops in `p2-hits/crops/`, text results in `p2-hits/results/`. Part 2 (the
noisy-site map) is not built: the plan's section 12 leaves it until F2 or the owner's lifts show the trails.

## What the owner sees

- On the black ground the lone coloured pixels that came from a hit are gone: 3 of 11 ground specks on the
  granulate scarab, 2 of 6 on s650, 2 of 6 on s2293, among them every speck traced to a hit (MEASURED).
- The ground specks that stay are real: 4 of the 7 left on the scarab were traced, and each is a small
  point of light seen in all four shots of 3 to 5 neighbouring planes (dust on the backdrop). P2 must not
  and does not remove them.
- No glint loses light that can be seen: the 200 brightest glints of each picture move by at most 1.9e-4
  of their value, up or down (MEASURED); the crop of a glint field is the same to the eye.
- The ground is as black as before: the share keyed to exactly black moves by under 0.05 % of the picture,
  and the pixels that leave it hold 16-bit codes of 32 or less (8-bit code 0).

Crops (A/B, left off, right on, from the desktop's default export `key-on.tiff`, codes unchanged,
nearest-neighbour enlargement; origins are export pixels):

| File | What | Origin, size, enlargement |
| --- | --- | --- |
| `crops/scarab-hit-3749-4704.png` | scarab, traced hit (plane 114 member 1, 3 285 DN) | (3719, 4674), 60 px, x6 |
| `crops/scarab-hit-1221-4370.png` | scarab, traced hit (plane 25 member 2, 1 338 DN) | (1191, 4340), 60 px, x6 |
| `crops/s2293-hit-3407-358.png` | s2293, traced hit (plane 112 member 1, 1 062 DN) | (3377, 328), 60 px, x6 |
| `crops/s650-hit-557-124.png` | s650, traced hit (plane 26 member 0, 1 108 DN) | (527, 94), 60 px, x6 |
| `crops/scarab-dust-kept-3111-4000.png` | scarab, a real point (all members, planes 96 to 99), kept | (3081, 3970), 60 px, x6 |
| `crops/scarab-glints-5476-4409.png` | scarab, a field of glints, unchanged | (5276, 4209), 400 px, x1 |

The scarab crops' "on" side is the arm `v3-on-scarab`, whose master is byte-equal to the final build's
(`v4-on-scarab`, both `88533f70...`).

## What was built

**The switch.** `STREHL_SITE_HITS = off | reject`, default `off` (unset, empty and `0` are `off`; any
other value is an error before a frame is read). `crates/strehl-cli/src/site-hits.rs`:
`site_hits::{ENV, Mode, mode, active, install, repair, untested, report_line}`.

**The test** (`crates/strehl-core/src/site-hits.rs`, `strehl_core::site_hits`; tests in
`site-hits-tests.rs`). `reject(data, layouts, offsets, gains, noise, Params, parallel) -> Outcome` finds and
repairs one group's hits in place. A photosite of member `m` is a hit when:

1. it exceeds the largest of its eight same-colour neighbours by more than `k` = 8 sigma of the injected
   model at that neighbour's level (`NoiseModel::sigma_at`, so a P6 filled site is judged on its own
   noise when the model carries the map);
2. the group's other three members are quiet at the same scene point: over every same-colour photosite of a
   5 x 5 window centred where that member sees the point, the largest sample stands less than 0.25 of the
   excess above the hit's background (the median of its eight neighbours); gains divided out;
3. no sample of any colour is clipped in its own 5 x 5 neighbourhood or in a witness window. The hit itself
   may be clipped.

Repair: the median of the eight same-colour neighbours (mean of the middle two, rounded up). Then a second
look: the eight same-colour neighbours of each repair are tested again on the repaired data (a P6 filled
site carries a share of the blue site beside it, and the hit hid it). Sites within two photosites of the
active area's edge are not tested; a candidate whose witness window leaves a member's active area is left.

Public items: `Params { k, witness, radius }` (default 8, 0.25, 2), `Layout { stride, buffer_height, active,
black, white }`, `Hit`, `Tally` (tested, candidates, witnessed, unwitnessable, near_clipping, hits per
member, `by_excess` in five bins: under 32, 128, 512, 2048 DN and more, second), `Outcome`, `EXCESS_BINS`,
`CLIP_FRACTION` (0.95), `floor_dn`.

**The witness: the group's members, not the adjacent planes.** The specification left this open (its
item 6). The other three members see the same scene at the same focus about a second apart, each through a
photosite one step away, so a real point of light is in them: through the same colour for the other green,
and one or two photosites away for the rest, where the optics' blur at f/8 already puts several tenths of
the peak. A hit is in one member only. This needs no three-plane window on the decoder threads, no map at
decode time, and cannot take a facet that flashes in one plane only (it is in all four shots of that plane).
A site hot in every frame is in the witness window too, so it is left for part 2.

**Where it runs.** `RawPyramidSource::decode_with` (`merge_cmd.rs`), right after the group's check
(`StackGroups::prepare_with`) and before the highlight planning, the gather and N11's rebuild, on the
decoder thread (serial under decode-ahead, the shared pool otherwise):
`StackGroups::repair_hits(index, path, first, serial)` (`pixel-shift-cmd.rs`). It tests:

- a group that passed the gate (the parked `MeasuredGroup`), at its offsets and gains;
- a group refused and kept for N11's rebuild (the default `refused` assembly), at each member's measured
  position (`offset + residual`, rounded) and gain, when all three members were measured.

The group's check reads the members as decoded, so no gate verdict and no journal entry changes. Under the
switch a row-range decode (the restoration's references) decodes the whole frame, so every reader sees the
repaired samples. Not tested, and counted in the closing line: one-shot captures, planes folded as one
shot, `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` and `STREHL_DEMOTED_MEMBERS` groups, a rebuilt group with a
member not measured (1 plane of 135 on s2293), and highlight companions (a companion sample is used where
the base is clipped; not examined).

**The model** is the stack's injected one (`site_hits::install` in `run_pyramid_attempt`, after
`filled_sites::attach`).

**Report.** Per plane with a repair, once: `site hits : plane N: R repaired (members [...]; by excess ...);
largest <file> (x, y) value -> repaired (+excess DN)`. A closing line: planes tested, frames, repairs and
repairs a frame by excess, candidates, seen by a witness, witness off the sensor, beside a clipped sample,
untested planes and why, the largest hit. A fold-trace step `of which site hits (P2)`
(`fold_trace::Step::SiteHits`, only when the switch is on).

**Cost of the scan.** A block of 64 sites is skipped on a branch-free max of `v - max(left, right)` against
the model's floor (10.7 DN); a site then passes only if it stands above its sides by `k` sigma at the
sides' level (a 65 536-entry table, a safe lower bound: `the_level_table_never_rejects_what_the_test_would_
take`); only then the full test. Nothing is listed, sorted or uploaded per site; the per-site work is on the
decoder threads.

## Step 1: the specks before, and where they come from

Counter: `p2-hits/specks.py` on the desktop's default export (`develop.py`: `ground-key-review`, the census
lane's tool). A speck is a group of at most 4 pixels where one channel stands at least 8 display codes above
the largest value of that channel in its ring (7 x 7 less the central 3 x 3) and at least three times either
other channel's excess. Ground: over half of its 61 x 61 window keyed to exactly black.

Control first (`specks.py control base-scarab`, exit 0, `results/specks-control-scarab.txt`): on a ground
tile, 30 planted lone one-primary pixels are all found and 30 planted glints (white sigma 1 px, green-tinted
sigma 1 px, white sigma 0.6 px, +120 codes) count 0. Before the colour rule was tightened from 2 to 3, the
green-tinted glints counted 30 (FAIL), so the rule was changed and the control rerun. On the subject the
counter is weak and says so: it also counts the scene's own small coloured glints (about 30 000 on each
beetle), finds 25 of 30 planted specks on a dark tile and 8 on a lit one, and counts 1 to 10 of 30 planted
glints there. On the subject only the change between arms means anything.

Renders: `p2-hits/render.py` (the desktop's settings as lane p6's, a fresh scratch cache per arm, deleted
after; capture folders listed before), under the GPU lock. Base binary sha256 `0c9aa816...` (this branch's
base). Counts on the base (MEASURED, `results/specks-base-counts.txt`):

| Stack | Ground | Dark | Lit |
| --- | --- | --- | --- |
| scarab `stack-1796268703331-23913` (182 planes) | 11 | 4 865 | 26 999 |
| s650 `stack-1796516720085-650` (135 planes) | 6 | 2 137 | 27 551 |
| s2293 `stack-1796555766941-2293` (135 planes) | 6 | 2 043 | 28 221 |

(The census counted 26, 9 and 12 with its own looser blob rule.)

**Traced** (`p2-hits/trace.py`, the census lane's method: every base frame of the stack, through the render's
in-focus map, rawpy on restored copies; `results/trace-*.txt`):

| Speck (export px) | Frame and photosite | Verdict |
| --- | --- | --- |
| scarab (3749, 4704), G +89 codes | plane 114 member 1, `frame-000706`, sensor (3756, 4693) G, 3 285 DN over black; median of the neighbourhood 11; no other of 728 frames over 29 DN at the 99th percentile | hit |
| scarab (1221, 4370), G +46 | plane 25 member 2, `frame-000163`, (1273, 4348) G, 1 338 DN; median 6 | hit |
| s2293 (3407, 358), G +81 | plane 112 member 1, `frame-000898`, (3415, 372) G, 1 062 DN; median 1 | hit |
| s650 (557, 124), G +45 | plane 26 member 0, `frame-000157`, (613, 164) G, 1 108 DN; median 1 | hit |
| scarab (3111, 4000) | every member of planes 96 to 99, 600 to 915 DN | real point |
| scarab (2858, 2966) | every member of planes 90 to 94, 880 to 1 396 DN | real point |
| scarab (819, 3000) | members of planes 170 to 174, 840 to 1 110 DN | real point |
| scarab (1273, 3896) | members of planes 162 to 166, 640 to 817 DN | real point |
| scarab (3425, 2246) | members of planes 102 to 104, 2 183 to 2 602 DN | real point |

All four hits are single green photosites in one frame. Where they sit: all traced ones on the ground; on
the subject none was traced (the counter cannot separate them there).

## Step 3: the controls

Unit tests, `cargo test --locked -p strehl-core --lib site_hits`: exit 0, 11 passed ("Compiling strehl-core"
seen; log `core-test-hits5`, rerun after the last edit below).

| Control | Test | Result |
| --- | --- | --- |
| A planted hit in one frame is removed | `a_hit_in_one_frame_is_found_and_replaced_by_its_neighbours_median` (+3 285 DN in one member; exactly one repair, to the median; no other sample changes) | PASS |
| A point of light in every shot survives at full value | `a_point_of_light_in_every_shot_survives_at_full_value`: 144 cases, sigma 0.85 and 0.7 px, peaks 3 000, 300 and 60 DN, 24 sub-site positions: no sample changes | PASS |
| ... and the test can fail | `without_its_witness_the_test_would_take_a_point_of_light` (witness fraction 10): the same light is taken | PASS (the failing input) |
| A hot site in every frame is left for the map | `a_site_hot_in_every_frame_is_left_for_the_noisy_site_map` (+500 DN at one sensor site in all four) | PASS |
| A flat field keeps every sample | `a_flat_field_keeps_every_sample` (0, 10, 200, 3 000 DN with the model's Gaussian noise) | PASS |
| Clipping | `a_clipped_neighbourhood_is_left_and_a_clipped_hit_is_not` | PASS |
| Second look | `the_second_look_finds_what_the_hit_hid` | PASS |
| Edges, a group of one, serial = parallel | three tests | PASS |
| The scan's table is safe | `the_level_table_never_rejects_what_the_test_would_take` (ISO 100 and 1 600, P6 map on and off) | PASS |

`cargo test --locked -p strehl-cli --lib site_hits`: exit 0, 2 passed (switch parsing, report bins).

On real frames (MEASURED, render logs): the specification's control "the traced hit must be found": the
log of `v4-on-scarab` reads `frame-000706.ARW.straw (3756, 4693) 3797 -> 525 (+3269 DN)` (3 797 raw =
3 285 over black 512), and the other three traced hits are repaired at their photosites. Hits of 512 DN or
more per frame: 0.040 (scarab, 29 in 728), 0.013 (s650), 0.019 (s2293), 0.058 (product stack, 12 in 208):
the specification's expected 0.05 (`results/large-hits.txt`).

**A failing input found on real data.** The first build (no clipping guard) repaired a blue site at
9 627 DN in `frame-000708` (6905, 2401) and one at 3 305 DN in `frame-000947`: both sit in a blown glint where
the green is clipped and the blue swings by thousands of DN between shots (`results/look-708.txt`,
`look-947.txt`). A same-colour window cannot judge that. Guard 3 above was added; those sites are now left
(1.6 million candidates on the scarab are "beside a clipped sample").

**Flat ROI** (the 512 px tile at (256, 256), all keyed ground, master): the robust sigma per channel moves by
at most 3.4 % (s650 red), the mean by at most 1.7 %; the plain sd falls 1 to 8 %, because the tail of
swinging sites (below) is cut. MEASURED.

## Step 4: counts after, glints, ground

Final arms (binary sha256 `2f21b136...` for s650, `v4` for scarab and s2293; see "Builds"):

| Stack | Ground specks | Gone | New | Dark | Repaired a frame (of them 512 DN or more) |
| --- | --- | --- | --- | --- | --- |
| scarab | 11 -> 7 | 3 (2 traced hits) | 0 | 4 865 -> 4 865 (2 gone, 1 new at +8.0) | 286 (0.040) |
| s650 | 6 -> 4 | 2 (1 traced hit, both halves) | 0 | 2 137 -> 2 135 | 3 112 (0.013) |
| s2293 | 6 -> 4 | 2 (1 traced hit) | 0 | 2 043 -> 2 042 | 3 072 (0.019) |

**The 200 brightest glints** (`glints.py`, master peak per channel and of luma over a 5 x 5 window): no glint
falls by more than 1.9e-4 of its luma (scarab; 3.3e-5 s2293, 1.1e-5 s650), and as many rise by up to 6.9e-5.
"None may fall" therefore **fails as written** and passes at a tolerance of 2e-4. Why everything moves
(ARGUED, from the logs): the fold measures noise from the data per band (`ensemble band 0 : 64.7 % -> 64.8 %
of coefficients averaged ... measured noise`), and the glint layer chooses its cores from the planes (76 971
-> 76 969 core samples); removing a few hundred tail samples a frame moves those global figures a little, so
almost every pixel changes by about 1e-5 of its value (median 6e-6 on the scarab). The worst glint (5771,
2808) has no repair within 30 px.

**Ground.** Master mean on the keyed ground: scarab unchanged to six figures; s650 and s2293 within 1 % per
channel (5e-5 to 1e-4 of white). Keyed to exactly black: scarab 0.67736 -> 0.67691, s650 0.73789 -> 0.73795,
s2293 0.73884 -> 0.73887. The key's threshold is measured on the master and moves with it (scarab
0.000433 -> 0.000428); pixels that leave the black hold 16-bit codes up to 32, which is 8-bit 0.

**chroma_real's adjacent-plane correlations.** Not run (the census's three patches need its scratch maps).
Its plane-against-plane correlations read the RAWs and cannot change; only its plane-against-master figures
could, by the 1e-5 changes above. DERIVED, not MEASURED.

## Step 2: off is byte-identical

| Stack | Fold | Base build | This build, switch unset | |
| --- | --- | --- | --- | --- |
| scarab, 182 planes | GPU | `964ea7c6...` | `964ea7c6...` | VERIFIED (v1, v4) |
| product stack `stack-1796903300319-8919`, 52 planes | GPU | `dbbd6f27...` | `dbbd6f27...` | VERIFIED (v3, v4) |
| dense-f8 chunk 4 `stack-1796900787786-8919`, 28 planes | CPU | `73f541a3...` | `73f541a3...` | VERIFIED (v4) |
| the same | GPU | `73f541a3...` | | base GPU = base CPU |

On: GPU and CPU fold give the same master on the 28-plane stack (`d0819453...`, both). The full product
stack's CPU fold was not run: it needs 45 GB free and the machine had 36 to 38 GB for an hour, so a smaller
stack was used, as the brief allows. All hashes: `results/sha256-arms.txt`.

## Step 5: cost (not rule 51 timings)

Fold trace (`STREHL_FOLD_TRACE=1`), main render, GPU fold, 16 decoder threads, other lanes building and
rendering beside (host load not recorded, so these are hints only):

| Stack | Fold, off -> on | Wall, off -> on | Fold waiting for decodes | Site hits on a decoder thread |
| --- | --- | --- | --- | --- |
| scarab | 37.3 -> 35.8 s | 76.0 -> 73.2 s | 24.3 -> 24.3 s | 322 ms a plane (58.7 s over 182) |
| s650 | 33.6 -> 28.2 s | 76.1 -> 62.2 s | 21.5 -> 18.7 s | 371 ms a plane |
| s2293 | 51.5 -> 39.5 s | 110.7 -> 77.5 s | 38.6 -> 28.5 s | 563 ms a plane |

The base renders ran under heavier load; no wall difference can be read here. The first build, without the
level table, spent 743 ms a plane. The fold waits on the decoders in every arm, so the 0.3 to 0.6 s a plane
of decoder-thread work could show in an idle timing: rule 51's timings are needed before any default. Off
costs one parsed switch a frame.

## P6 off and on

P6 off: filled blue sites are judged on plain noise, so the threshold there is too high by about 1/0.89 and
the lighter-tailed filled sites are flagged less. P6 on (`STREHL_FILLED_SITES=noise`): `sigma_at` gives them
their own sigma; the floor falls from 10.7 to 9.5 DN. Product stack (build v3): repairs 48 229 -> 48 441
(+0.4 %), hits of 512 DN or more unchanged (8 and 8); the masters differ in 12.2 million pixels at the 1e-5
level. Either way a large hit beside a filled row leaves a share in the filled site; the second look takes it
(20 second-look repairs on the scarab).

## Acceptance

| Line | Result |
| --- | --- |
| Brief 1: specks counted on three stacks with a counter that a planted speck makes fail and a planted glint does not | PASS on the ground; on the subject the counter's limits are stated |
| Brief 1: where they sit; three traced to frame and photosite | PASS: four traced hits, five real points |
| Brief 2 / spec 5: off byte-identical, GPU and CPU fold, at least one stack | PASS (three stacks GPU, one CPU) |
| Spec control: the traced hit (plane 114 member 1, (3756, 4693), 3 285 DN) is found | PASS |
| Spec control: a real glint in the adjacent planes is not flagged | PASS by unit test (light in every shot of the group; the witness here is the group) |
| Brief 3: planted hit removed; light in every shot kept at full value; hot site left; flat ROI | PASS, PASS, PASS (unit); flat ROI on real ground: robust sigma within 3.4 %, plain sd 1 to 8 % lower (tail cut) |
| Spec: count per frame reported | PASS (by excess; 0.013 to 0.058 a frame of 512 DN or more) |
| Spec: the ground specks are gone | PASS for every speck traced to a hit; FAIL as written for the 26 census specks: most remaining ones are real points (dust), traced |
| Brief 4: the 200 brightest glints, none may fall | FAIL as written: falls up to 1.9e-4 of luma, rises up to 6.9e-5, from the fold's global noise measurement; PASS at a 2e-4 tolerance |
| Brief 4: ground level | PASS: black share within 0.05 %, leavers at 8-bit 0 |
| Spec: chroma_real correlations unchanged | NOT RUN (DERIVED unchanged for plane-plane) |
| Falsifier: real one-plane sparkle removed | not observed; glint counts move by -4 to 0 on lit texture against 26 000 to 28 000 counted (scene grain), and the brightest glints hold |
| Brief 5: fold trace and rough wall, host load beside | given; host load not recorded (other lanes active) |
| Shipping: rule 51 timings | NOT RUN (needs the root's word and an idle machine) |

## Not done, and why

- Part 2, the noisy-site map: not in scope (plan section 12).
- The adjacent-plane witness of the specification: replaced by the group's members (above). One-shot captures
  and planes folded as one shot are therefore untested.
- Highlight companions are not tested.
- Rule 51 timings; chroma_real.

## Risks and open questions for the architect

- **k = 8 takes the swinging-site tail.** 99.6 % of repairs are under 32 DN: 286 a frame on the scarab, about
  3 100 on s650 and s2293 (darker ground). This is part 2's population, as the specification's risk paragraph
  foresaw. It costs nothing visible, but it is why every pixel moves by 1e-5 and why the plain sd of the
  ground falls. Two ways on: keep `k` = 8 (the specification), or add an excess floor (for example 128 DN)
  so that only hits are repaired, the tail is left to part 2, and far fewer pixels move. **Question: k = 8
  or a floor? Default: k = 8 as specified, decided by the owner's crops.**
- A real point of light that moves more than two photosites between the members of a group would be taken
  in the member where it stands alone. A passing group's members agree to a fraction of a photosite; N11's
  rebuilt groups were refused for disagreeing locally (3 of the product stack's 16), and are tested.
- I would not make it a default yet: the rule 51 timings are owed, and the glint line fails as written at
  the 1e-4 level. With them done and the k question settled I would.

## Builds, tests and checks

Toolchain from `rust-toolchain.toml`; `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug;
NASM on `PATH` for the release build. Binaries, all `cargo build --locked --release -p strehl-cli --bin
strehl`, exit 0, "Compiling strehl-cli" seen each time:

| Build | What changed | strehl.exe sha256 | Used for |
| --- | --- | --- | --- |
| base | e460c0ab6 as checked out | `0c9aa816...` | base arms |
| v1 | first build | `e825c0eb...` | `v1-*` arms, superseded |
| v3 | clipping guard, level table | `2f21b136...` | s650 on, product P6 arm, `v3-*` |
| v4 | N11 rebuilt groups tested | `c336bd99...` | scarab and s2293 on, product, small stack |
| v5 | clippy-only edits (`div_ceil`, an iterator); the committed code | `150b2758...` | small stack, both folds, on and off |

The s650 arm on v3 equals v4's behaviour there: s650 has no rebuilt group ("untested planes: none" in both).
v5 gives the same masters as v4 on the 28-plane stack, GPU and CPU fold, on (`d0819453...`) and off
(`73f541a3...`, the base's) (VERIFIED, `results/sha256-arms.txt`).

- `cargo test --locked -p strehl-core --lib site_hits` (final tree): exit 0, 11 passed.
- `cargo test --locked -p strehl-cli --lib -- site_hits pixel_shift_cmd fold_trace measured_assembly`: exit
  0, 69 passed, 7 ignored ("Compiling strehl-cli" seen).

- `cargo clippy --locked -p strehl-core --all-targets --no-deps -- -D warnings`: exit 101, no finding in
  `site-hits.rs` or its tests (after the edits); all findings in files this lane did not touch (pyramid.rs,
  merge.rs, edgeaware.rs, restore.rs, softgate.rs, align.rs, defect_map.rs, experiment sources).
- `cargo clippy --locked -p strehl-cli --lib --bins --tests --no-deps -- -D warnings`: exit 101, findings only
  in untouched code (image_out.rs, measured-assembly.rs, merge_cmd.rs lines 2367, 3839, 5140, fold-trace.rs
  line 164 `items_after_test_module`, which predates this lane, gatefloor.rs, experiment sources).
- `rustfmt --edition 2024 --check` on the three new files: no diff; the hunks this lane added to
  `merge_cmd.rs`, `pixel-shift-cmd.rs`, `fold-trace.rs` and the two `lib.rs` files show no diff (the files
  already fail elsewhere at the base).

Shared-work notes: the GPU lock was taken by `mkdir` with `owner.txt` = p2-hits and removed after each
batch. Twice a batch of mine held it while waiting for memory; I stopped those batches (my processes) and
released the lock, and the batch script now waits for memory before it takes the lock. One render of mine
(`strehl.exe`, a CPU-fold base arm) was left running after I stopped its parent; I stopped it within a
minute. No other process was touched. Capture folders were only read (listings before the renders kept).
