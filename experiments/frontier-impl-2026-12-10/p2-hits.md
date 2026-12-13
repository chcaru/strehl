# Lane p2-hits: P2 part 1, single-frame photosite hits

Specification: `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`, item P2 (part 1). Brief:
`briefs/p2-hits.md`. Branch `impl/p2-hits`, base e460c0ab6 (main be54380fd, candidate 7's code). Scripts and
their outputs are in `p2-hits/`; crops in `p2-hits/crops/`, text results in `p2-hits/results/`. Part 2 (the
noisy-site map) is not built: the plan's section 12 leaves it until F2 or the owner's lifts show the trails.

Two rounds. Round 1 (commit 3428becd9) built the test as specified, with `k` = 8 sigma and nothing else; it
also repaired 300 to 3 100 noise outliers a frame. Round 2 (the root's decision of 2026-12-13): a floor of
320 electrons (129 DN at ISO 100) so that only hits that show are repaired, and a second look over each
repair's 5 x 5 square without the floor. Every figure below is round 2's unless it says round 1. The
section "P3 step 0" at the end is a separate task (renders only, no code).

## Closing, 2026-12-13

**Where it stands.** Built, off by default, unmerged, unreviewed. Branch `impl/p2-hits` (pushed by the root);
the root's decision of 2026-12-13: both switches stay off on this branch, because the visible gain is too
small to spend a review and rule 51 timings on today. P3 stays unbuilt.

- `STREHL_SITE_HITS=reject` (P2 part 1, round 2: `k` = 8 sigma and a floor of 320 electrons, the group's
  other members as witnesses, a second look around each repair). On the three stacks it removes every
  ground speck traced to a single-frame hit: scarab 11 -> 7 ground specks (3 gone, 2 of them traced hits),
  s650 6 -> 4 (1 traced hit), s2293 6 -> 4 (1 traced hit). Repairs: 0.32, 0.40 and 0.33 a frame. Noise
  statistics of the ground hold (0.01 %, s650 1.3 %). The 200 brightest glints move by at most 1.9e-4 of
  their peak, from the fold's global measurements, not from a repair.
- `STREHL_GROUND_ISLANDS=clear` (round 3, the desktop's develop and export). On round 2's pictures it clears
  11 islands on the scarab, 1 on s650 and 2 on s2293; of those only s650's is visible (a faint grey point,
  display code 39.5). Visible islands: scarab 4 -> 4, s650 8 -> 7, s2293 6 -> 6.
- **Why the island rule stops where it does.** Of the 16 visible dots left on the three beetles, 9 are joined
  to the subject through the faint moat the key keeps, and 7 lie 2 to 28 px from other kept ground, among
  bristles and scattered scales. A rule loose enough to take them would take real detail; the root's
  decision: no looser rule; dust is for the blower before a capture or a by-hand tool.
- **P3 step 0:** the butterfly's gather phase pattern belongs to the fold (14 % of fine-band power with the
  restoration off, 15 % with it on); the scarab shows none. By the specification's rule P3 stands as its own
  item, for detail-rich subjects.

**What a later lane needs to pick any of it up:** an independent review of both switches against this record;
rule 51 timings on an idle machine (GPU and CPU fold, a typical stack and a hit-rich one; the desktop view's
smoothness for `STREHL_GROUND_ISLANDS`); a decision on the glint line's tolerance (about 2e-4); the owner's
answer on the dots beside the subject (dust or bristles, crops `crops/islands-*.png`); declaring both switches
in `scripts/check-defaults.py`. To rebuild a measurement, see "Measured masters, rebuildable" below.

**Measured masters, rebuildable.** On the root's word the scratch folder `C:\strehl-scratch\impl\p2-hits\`
was deleted at the close (one `Remove-Item -LiteralPath`), so the review's re-measurement must re-render. This
departs from rule 55: these are deterministic renders of kept captures (the base and off arms reproduced
byte for byte across builds and folds), and no review is scheduled. Every master: `python -I
p2-hits/render.py <arm> <strehl.exe> <capture> [KEY=VALUE ...]` (the desktop's settings, a fresh cache; see the
script), then `python -I p2-hits/develop.py <ground-key-review.exe> <arm>` for the export.

| Arm | Capture | Build (source) | Arguments | master.tiff SHA-256 |
| --- | --- | --- | --- | --- |
| base-scarab | `D:/StrehlCaptures/stack-1796268703331-23913` | base `0c9aa816...` (e460c0ab6) | none | `964ea7c60ca84b0ec1b1c3397cf55c925586940a2f06285469c202de2f42e2a6` |
| base-s650 | `D:/StrehlCaptures/stack-1796516720085-650` | base (e460c0ab6) | none | `73b5aae7d1cd9b9b95085c44aff780567bfa7465c30c49a37ee96e8fc8dc4236` |
| base-s2293 | `D:/StrehlCaptures/stack-1796555766941-2293` | base (e460c0ab6) | none | `19c3ea3d9743d640554f3c2531c5cb2a13428d9d738fce71e9f37af5f7690031` |
| v4-on-scarab (round 1) | scarab | v4 `c336bd99...` (= 3428becd9, VERIFIED on the 28-plane stack only) | `STREHL_SITE_HITS=reject` | `88533f707e3b6dae0e68b372c81e3e79d0c061435fab993224e86f5855807a72` |
| p2-on-s650 (round 1) | s650 | v3 `2f21b136...` (round 1 behaviour on this stack) | `STREHL_SITE_HITS=reject` | `9462e981af27bab9a73ca463d71db987ce12347a5909e6ae912bfc2cf5b93877` |
| v4-on-s2293 (round 1) | s2293 | v4 (3428becd9) | `STREHL_SITE_HITS=reject` | `586b95ec5482f4d7f97c33424552db24a8c8303889b900bdf6fe7f2ce114990a` |
| v7-on-scarab (round 2) | scarab | v7 `eb76cc95...` (8f380a59e) | `STREHL_SITE_HITS=reject` | `6e411b2ae309236e2b510c0f86c0469d068edecbfe895022e2fa6358ef73d143` |
| v7-on-s650 (round 2) | s650 | v7 (8f380a59e) | `STREHL_SITE_HITS=reject` | `2ecbcad27c574d04fa2e50162a9bf2514e420746710390cc2f0bebdc45bde3d8` |
| v7-on-s2293 (round 2) | s2293 | v7 (8f380a59e) | `STREHL_SITE_HITS=reject` | `56824c2d5b0b53c69f3a4088e77887a84493d95bfc9c2aed43e488bd54a85b6f` |
| p3-bfly-foldonly | `D:/StrehlCaptures/stack-1796648455445-2293` | base (e460c0ab6) | `STREHL_OPTICAL_RESTORE=off KEEP=1` | `dfa9e3df7c6b8a9514db61357a68ae19048cec59699d9ee35c6e7504b4c27d12` |
| p3-bfly-def | butterfly | base (e460c0ab6) | `KEEP=1` | `128a52033a6c437bf7de9e311525124edaa2512eac53a850f032b63d8a61cd06` |
| p3-scarab-def | scarab | base (e460c0ab6) | `KEEP=1` | the same as base-scarab |

Island exports (round 3): `python -I p2-hits/islands_develop.py <ground-key-review.exe built at ad5083124,
6b8c48cf...> v7-on-<stack>`; `key-on.tiff` with the switch on: scarab
`cdf8fa1de413ff71487c5535000ebaa18728c6878dcf029dce0dabab3a5bcb53`, s650
`c198038815afc5961f6060b25cf32c5817f6272563e3c428088fd09ab1eeb27e`, s2293
`9d5bc58d003b348257afedb00e40406304229e42f5640f5a33be3c288a75a2a2`; off, equal to the arm's own export
(`results/islands-develop.txt`). Every other arm's hashes: `results/sha256-arms.txt`.

## What the owner sees

- On the black ground the lone coloured pixels that came from a hit are gone: 3 of 11 ground specks on the
  granulate scarab, 2 of 6 on s650, 2 of 6 on s2293, among them every speck traced to a hit (MEASURED).
- The ground specks that stay are real: 4 of the 7 left on the scarab were traced, and each is a small
  point of light seen in all four shots of 3 to 5 neighbouring planes (dust on the backdrop). P2 must not
  and does not remove them (section "Dust left on the ground").
- No glint changes in a way that can be seen: of the 200 brightest glints of each picture the largest change
  is 1.9e-4 of the peak (65 DN of the base exposure on a red peak of about 413 000), the others under 2.1e-5
  (MEASURED). The crop of a glint field is the same to the eye.
- The ground is as black as before, and its noise is unchanged: on a flat patch of ground the sd and the
  robust sd move by 0.01 % or less on the scarab and s2293 and by at most 1.3 % on s650.

Crops (A/B, left off, right on, from the desktop's default export `key-on.tiff`, codes unchanged,
nearest-neighbour enlargement; origins are export pixels). Made in round 1; round 2 repairs the same hits
(each crop's hit is in round 2's log), so the crops stand:

| File | What | Origin, size, enlargement |
| --- | --- | --- |
| `crops/scarab-hit-3749-4704.png` | scarab, traced hit (plane 114 member 1, 3 285 DN) | (3719, 4674), 60 px, x6 |
| `crops/scarab-hit-1221-4370.png` | scarab, traced hit (plane 25 member 2, 1 338 DN) | (1191, 4340), 60 px, x6 |
| `crops/s2293-hit-3407-358.png` | s2293, traced hit (plane 112 member 1, 1 062 DN) | (3377, 328), 60 px, x6 |
| `crops/s650-hit-557-124.png` | s650, traced hit (plane 26 member 0, 1 108 DN) | (527, 94), 60 px, x6 |
| `crops/scarab-dust-kept-3111-4000.png` | scarab, a real point (all members, planes 96 to 99), kept | (3081, 3970), 60 px, x6 |
| `crops/scarab-glints-5476-4409.png` | scarab, a field of glints, unchanged | (5276, 4209), 400 px, x1 |

The scarab crops' "on" side is round 1's arm `v3-on-scarab`. The s650 crop shows the speck's green core
gone and a faint grey point left there (39 codes, all three channels; see "Dust left on the ground").

## What was built

**The switch.** `STREHL_SITE_HITS = off | reject`, default `off` (unset, empty and `0` are `off`; any
other value is an error before a frame is read). `crates/strehl-cli/src/site-hits.rs`:
`site_hits::{ENV, Mode, mode, active, install, repair, untested, report_line}`.

**The test** (`crates/strehl-core/src/site-hits.rs`, `strehl_core::site_hits`; tests in
`site-hits-tests.rs`). `reject(data, layouts, offsets, gains, noise, Params, parallel) -> Outcome` finds and
repairs one group's hits in place. A photosite of member `m` is a hit when:

1. it exceeds the largest of its eight same-colour neighbours by more than `k` = 8 sigma of the injected
   model at that neighbour's level (`NoiseModel::sigma_at`, so a P6 filled site is judged on its own
   noise when the model carries the map), **and by more than `floor_e` = 320 electrons** (that plane's
   gain times 320: 129 DN at ISO 100, 16 times that at ISO 1 600);
2. the group's other three members are quiet at the same scene point: over every same-colour photosite of a
   5 x 5 window centred where that member sees the point, the largest sample stands less than 0.25 of the
   excess above the hit's background (the median of its eight neighbours); gains divided out;
3. no sample of any colour is clipped in its own 5 x 5 neighbourhood or in a witness window. The hit itself
   may be clipped.

**Why electrons, not DN.** A hit and the noise tail it must be told from are both charge: a particle leaves
electrons, and the swinging sites swing in electrons at the source follower. In DN both scale with the ISO
gain, so a floor in DN would take noise at high ISO and miss hits at low; in electrons it holds at every ISO.
Exposure does not change either one (a hit is in one frame of any length; the tail is read noise). The
level-dependent part is already `k` sigma. 320 electrons is the root's 128 DN at ISO 100 (0.404 DN per
electron). Repaired hits run from 129 DN up to 3 300 DN; the traced ones that made specks are 1 062 to 3 285
DN; the tail measured by the round reaches about 100 DN (veil.md 2.4).

**Repair.** The median of the eight same-colour neighbours (mean of the middle two, rounded up). Then a
**second look**: every photosite of each repair's 5 x 5 square (all colours) is tested again on the
repaired data by tests 1 to 3 **without the floor**: a confirmed hit makes its neighbours suspect. A
particle leaves a smaller charge beside the photosite it hit (MEASURED on s650: `frame-000157` holds +717,
+204 and +120 DN at (613, 164), (616, 162), (614, 162)), and the camera's filled blue rows carry a share of a
neighbour (P6). Sites within two photosites of the active area's edge are not tested; a candidate whose
witness window leaves a member's active area is left.

Public items: `Params { k, witness, radius, floor_e }` (default 8, 0.25, 2, 320), `Layout { stride,
buffer_height, active, black, white }`, `Hit`, `Tally` (tested, candidates, witnessed, unwitnessable,
near_clipping, hits per member, `by_excess` in five bins: under 32, 128, 512, 2048 DN and more, second),
`Outcome`, `EXCESS_BINS`, `CLIP_FRACTION` (0.95), `floor_dn`, `floor_e_dn`.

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
largest <file> (x, y) value -> repaired (+excess DN[, second look])`. A closing line: planes tested, frames,
repairs and repairs a frame by excess, second-look repairs, candidates, seen by a witness, witness off the
sensor, beside a clipped sample, untested planes and why, the largest hit. A fold-trace step `of which site
hits (P2)` (`fold_trace::Step::SiteHits`, only when the switch is on).

**Cost of the scan.** A block of 64 sites is skipped on a branch-free max of `v - max(left, right)` against
the floor (129.2 DN at ISO 100, the larger of `k` sigma at black and the floor); a site then passes only if it
stands above its sides by the larger of `k` sigma at the sides' level and the floor (a 65 536-entry table, a
safe lower bound: `the_level_table_never_rejects_what_the_test_would_take`); only then the full test.
Nothing is listed, sorted or uploaded per site; the per-site work is on the decoder threads.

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
after; capture folders listed before and after, unchanged), under the GPU lock. Base binary sha256
`0c9aa816...` (this branch's base). Counts on the base (MEASURED, `results/specks-base-counts.txt`):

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

All four hits are single green photosites in one frame (the s650 one with smaller charge beside it). Where
they sit: all traced ones on the ground; on the subject none was traced (the counter cannot separate them).

## Step 3: the controls

Unit tests, `cargo test --locked -p strehl-core --lib site_hits`: exit 0, 13 passed ("Compiling strehl-core"
seen; final tree).

| Control | Test | Result |
| --- | --- | --- |
| A planted hit in one frame is removed | `a_hit_in_one_frame_is_found_and_replaced_by_its_neighbours_median` (+3 285 DN in one member; exactly one repair, to the median; no other sample changes) | PASS |
| A point of light in every shot survives at full value | `a_point_of_light_in_every_shot_survives_at_full_value`: 144 cases, sigma 0.85 and 0.7 px, peaks 3 000, 300 and 60 DN, 24 sub-site positions: no sample changes | PASS |
| ... and the test can fail | `without_its_witness_the_test_would_take_a_point_of_light` (witness fraction 10): the same light is taken | PASS (the failing input) |
| A hot site in every frame is left for the map | `a_site_hot_in_every_frame_is_left_for_the_noisy_site_map` (+500 DN at one sensor site in all four) | PASS |
| A flat field keeps every sample | `a_flat_field_keeps_every_sample` (0, 10, 200, 3 000 DN with the model's Gaussian noise) | PASS |
| The floor leaves the noise tail | `the_floor_leaves_the_noise_tail_and_scales_with_the_gain`: a lone +100 DN is left, +140 DN taken; the floor is 120 to 140 DN at ISO 100 and 16 times that at ISO 1 600 | PASS |
| A particle's track under the floor | `a_track_under_the_floor_beside_a_hit_is_taken` (+1 100, +200, +90 DN side by side: all three) | PASS |
| Clipping | `a_clipped_neighbourhood_is_left_and_a_clipped_hit_is_not` | PASS |
| Second look | `the_second_look_finds_what_the_hit_hid` | PASS |
| Edges, a group of one, serial = parallel | three tests | PASS |
| The scan's table is safe | `the_level_table_never_rejects_what_the_test_would_take` (ISO 100 and 1 600, P6 map on and off, with the floor) | PASS |

`cargo test --locked -p strehl-cli --lib -- site_hits pixel_shift_cmd fold_trace measured_assembly`: exit 0,
69 passed, 7 ignored.

On real frames (MEASURED, render logs): the specification's control "the traced hit must be found": the
log of `v7-on-scarab` names `frame-000706.ARW.straw (3756, 4693)` (+3 269 DN), its largest repair; the other
three traced hits are repaired at their photosites. Hits of 512 DN or more per frame: 0.040 (scarab, 29 in
728), 0.013 (s650), 0.019 (s2293), 0.058 (product stack, round 1, 12 in 208): the specification's expected
0.05 (`results/large-hits.txt`).

**A failing input found on real data.** The first build (no clipping guard) repaired a blue site at
9 627 DN in `frame-000708` (6905, 2401) and one at 3 305 DN in `frame-000947`: both sit in a blown glint where
the green is clipped and the blue swings by thousands of DN between shots (`results/look-708.txt`,
`look-947.txt`). A same-colour window cannot judge that. Guard 3 above was added; those sites are now left
(1.6 million candidates on the scarab are "beside a clipped sample").

## Step 4: counts after, glints, ground, noise (round 2, the final build)

Final arms: `v7-on-*`, binary `eb76cc95...` (see "Builds"); `results/diffspecks-v7-*.txt`,
`glints-v7-*.txt`, `flatroi-v7.txt`.

| Stack | Ground specks | Gone | New | Dark | Repairs a frame (round 1, k only) | Of them 512 DN or more | Second look |
| --- | --- | --- | --- | --- | --- | --- | --- |
| scarab | 11 -> 7 | 3 (2 traced hits) | 0 | 4 865 -> 4 866 (2 gone, 2 new at +8.0) | 0.32 (286) | 29 | 62 |
| s650 | 6 -> 4 | 2 (1 traced hit, both halves) | 0 | 2 137 -> 2 137 | 0.40 (3 112) | 7 | 12 |
| s2293 | 6 -> 4 | 2 (1 traced hit) | 0 | 2 043 -> 2 043 | 0.33 (3 072) | 10 | 4 |

The same specks go as in round 1: the floor costs no speck. Repairs fall from hundreds or thousands a
frame to one every three frames.

**The 200 brightest glints** (`glints.py`, master peak per channel and of luma over a 5 x 5 window; 1.0 in the
master is the sensor's reference white, so a master value times 15 871 is DN of the base exposure):

| Stack | Largest fall | Largest rise | Glints that move |
| --- | --- | --- | --- |
| scarab | 1.9e-4 of the peak, 0.0041 master = 65 DN | 2.1e-5, 7 DN | 177 fall, 154 rise (by any amount) |
| s650 | 3.2e-6, 0.35 DN | 2.1e-5, 2.4 DN | 53 fall, 141 rise |
| s2293 | 8.7e-6, 3.9 DN | 7.9e-6, 2.2 DN | 192 fall, 163 rise |

"None may fall" **still fails as written** on all three, by at most 1.9e-4 of the peak. With the floor the
change moved from noise outliers to the fold: on the scarab the worst glint (5771, 2808) is 308 px from the
nearest repair in the master (all 161 listed repairs mapped through the render's map), so no repair touches
it. ARGUED from the logs: the fold measures noise per band from all the data (`ensemble band ... measured
noise`), and the glint layer chooses its cores from the planes; any change to any frame moves those global
figures a little, and every pixel with them (median change 9e-7 of the value on the scarab, 2e-6 on s650,
3e-7 on s2293; round 1 6e-6). This is the fold's sensitivity, not a loss of light: falls and rises are of the
same order. A test of "none may fall" needs a tolerance of about 2e-4, or the fold's global measurements held.

**Flat ROI** (the 512 px tile at (256, 256), all keyed ground, master; `results/flatroi-v7.txt`):

| Stack | Mean | Plain sd | Robust sd | Round 1 (k only), plain sd / robust sd |
| --- | --- | --- | --- | --- |
| scarab | 0.00 % | 0.00 % | +0.01 % | -1.9 % / -0.3 % |
| s650 | -1.1, -2.8, -0.1 % (R, G, B) | -0.2 % | -1.3 % | -9.5 % / -3.4 % |
| s2293 | 0.00 % | 0.00 % | 0.00 % | -3.9 % / -1.1 % |

PASS: the noise statistics hold. On s650 the ground sits at 1e-5 to 2e-4 of white, so the 2.8 % of its green
mean is 6e-7 of white, 0.009 DN; it is the fold's global coupling above, not a repair in the patch.

**Ground.** Keyed to exactly black: scarab 0.67736 -> 0.67694, s650 and s2293 unchanged to five figures. The
key's threshold is measured on the master and moves with it; pixels that leave the black hold 16-bit codes
of 3 or less (8-bit 0), except one pixel on s650 at (556, 125), 4.6 codes, beside the faint grey point left
where the s650 hit was (next section).

**chroma_real's adjacent-plane correlations.** Not run (the census's three patches need its scratch maps).
Its plane-against-plane correlations read the RAWs and cannot change; only its plane-against-master figures
could, by the changes above. DERIVED, not MEASURED.

## Dust left on the ground (the root's item 3; measured, nothing built)

`p2-hits/islands.py` on the final exports: an island is an 8-connected set of pixels that shows on an 8-bit
display (some channel at code 1 or more); the largest is the subject. Fainter 16-bit codes join the key's
kept discs to the subject through the ground, so they are not counted. Islands with a brightest code of 8 or
more, other than the subject (`results/islands-*.txt`):

| Stack | Before | After | Left after the hits (brightest code, size, from the subject) |
| --- | --- | --- | --- |
| scarab | 15 | 4 | 57 G, 776 px; 49 G, 2 210 px; 12 B, 214 px; 11 G, 525 px; 15 to 37 px from the subject |
| s650 | 10 | 8 | 40, 31, 29, 15, 14, 12, 11, 9 (G or R), 59 to 643 px; one at 2 788 px from the subject, one at the picture's edge, the rest 6 to 40 px |
| s2293 | 10 | 6 | 45, 33, 29, 15, 11, 11 (G or R), 68 to 576 px; 5 to 45 px from the subject |

Every island left is wholly surrounded by black except one on s650 that touches the edge. Each is a disc of
about 20 to 30 px (the key's kept neighbourhood) around a core of a few pixels.

The dust I traced (all on the scarab):

| Dust (export px) | Evidence (`results/trace-*.txt`) | Brightest code | An island of its own? |
| --- | --- | --- | --- |
| (819, 3000) | in members of planes 170 to 174, 840 to 1 110 DN | 57 G, 776 px, 32 x 33 | yes, 25 px from the subject |
| (3111, 4000) | in every member of planes 96 to 99, 600 to 915 DN | G +28 (not counted by the speck rule: not one primary) | no: joined to the subject's lit area |
| (2858, 2966) | in every member of planes 90 to 94, 880 to 1 396 DN | R +9 | no: joined |
| (1273, 3896) | in members of planes 162 to 166, 640 to 817 DN | B +17 | no: joined |
| (3425, 2246) | in members of planes 102 to 104, 2 183 to 2 602 DN | B +13 | no: joined |

So of the five traced dust points one is an island on the keyed ground and four sit in lit ground the key
keeps beside the subject. The other islands in the table were not traced; their shape (a few-pixel core in
a kept disc) is the dust's, and none is a hit (the switch did not remove them). The s650 point at (557, 122)
is a faint grey point (39, 30, 31 codes in G, R, B) under where the hit was: the trace found no frame above
19 DN there at the 99th percentile besides the hit, so it is faint real light, not the hit's remainder; round
1 (no floor) leaves the same 39 codes.

## Step 2: off is byte-identical

| Stack | Fold | Base build | This build, switch unset | |
| --- | --- | --- | --- | --- |
| scarab, 182 planes | GPU | `964ea7c6...` | `964ea7c6...` | VERIFIED (v1, v4, v6, v7) |
| product stack `stack-1796903300319-8919`, 52 planes | GPU | `dbbd6f27...` | `dbbd6f27...` | VERIFIED (v3, v4) |
| dense-f8 chunk 4 `stack-1796900787786-8919`, 28 planes | CPU | `73f541a3...` | `73f541a3...` | VERIFIED (v4, v5, v6, v7) |
| the same | GPU | `73f541a3...` | `73f541a3...` (v5) | base GPU = base CPU |

On: GPU and CPU fold give the same master on the 28-plane stack (v7: `612fafa5...`, both). The full product
stack's CPU fold was not run: it needs 45 GB free and the machine had 36 to 38 GB for an hour, so a smaller
stack was used, as the brief allows. All hashes: `results/sha256-arms.txt`.

## Step 5: cost (not rule 51 timings)

Fold trace (`STREHL_FOLD_TRACE=1`), main render, GPU fold, 16 decoder threads, other lanes building and
rendering beside (host load not recorded, so these are hints only). Round 2, the same binary off and on, two
minutes apart:

| Stack | Fold, off -> on | Wall, off -> on | Fold waiting for decodes | Site hits on a decoder thread |
| --- | --- | --- | --- | --- |
| scarab | 33.7 -> 35.1 s | 74.0 -> 76.7 s | 21.5 -> 22.5 s | 225 ms a plane (41.0 s over 182) |
| s650 | (on only) 25.8 s | 56.5 s | 16.5 s | 168 ms a plane |
| s2293 | (on only) 34.2 s | 70.1 s | 23.8 s | 218 ms a plane |

The floor makes the scan cheaper (round 1: 320 to 560 ms a plane; the first build 743 ms). The fold waits on
the decoders, so this decoder-thread work can show in wall time: about +4 % of the scarab's fold here.
Rule 51's timings are needed before any default. Off costs one parsed switch a frame.

## P6 off and on

P6 off: filled blue sites are judged on plain noise, so their `k` sigma is too high by about 1/0.89. With the
floor this rarely matters: the floor (129 DN) is above `k` sigma at the ground's level either way. P6 on
(`STREHL_FILLED_SITES=noise`) gives them their own sigma (round 1, product stack: repairs +0.4 %, hits of
512 DN or more unchanged, 8 and 8). A large hit beside a filled row leaves a share in the filled site; the
second look takes it without the floor.

## Acceptance

| Line | Result |
| --- | --- |
| Brief 1: specks counted on three stacks with a counter that a planted speck makes fail and a planted glint does not | PASS on the ground; on the subject the counter's limits are stated |
| Brief 1: where they sit; three traced to frame and photosite | PASS: four traced hits, five real points |
| Brief 2 / spec 5: off byte-identical, GPU and CPU fold, at least one stack | PASS (two stacks GPU, one CPU, final build) |
| On: GPU fold and CPU fold agree | PASS (28-plane stack) |
| Spec control: the traced hit (plane 114 member 1, (3756, 4693), 3 285 DN) is found | PASS |
| Spec control: a real glint in the adjacent planes is not flagged | PASS by unit test (light in every shot of the group; the witness here is the group) |
| Brief 3: planted hit removed; light in every shot kept at full value; hot site left | PASS, PASS, PASS (unit) |
| Brief 3: a flat ROI keeps its noise statistics | PASS with the floor (0.01 % on two stacks, 1.3 % at most on s650); round 1 FAIL (plain sd 1 to 9.5 % lower) |
| Spec: count per frame reported | PASS (0.32 to 0.40 repairs a frame; 0.013 to 0.040 of 512 DN or more) |
| Spec: the ground specks are gone | Hits removed against real dust left: every ground speck traced to a hit is gone (4 of 4); every remaining ground speck traced is dust (4 of the 7 left on the scarab, and a fifth dust point the counter does not count; each in all four shots of 3 to 5 planes; table above). Ground specks: scarab 11 -> 7, s650 6 -> 4, s2293 6 -> 4. The census's 26 / 9 / 12 counted the dust too. Untraced: 3 left on the scarab, 4 on s650, 4 on s2293 |
| Brief 4: the 200 brightest glints, none may fall | FAIL as written: the largest fall 1.9e-4 of the peak (65 DN of the base exposure), from the fold's global measurements, not from a repair (nearest repair 308 px away); PASS at a 2e-4 tolerance |
| Brief 4: ground level | PASS: black share unchanged to five figures on two stacks, -0.04 % on the scarab, leavers at 8-bit 0 but one pixel |
| Spec: chroma_real correlations unchanged | NOT RUN (DERIVED unchanged for plane-plane) |
| Falsifier: real one-plane sparkle removed | not observed; lit-texture counts move by -6 to 0 against 27 000 to 28 000 counted (scene grain), and the brightest glints hold |
| Brief 5: fold trace and rough wall, host load beside | given; host load not recorded (other lanes active) |
| Shipping: rule 51 timings | NOT RUN (needs the root's word and an idle machine) |

## Not done, and why

- Part 2, the noisy-site map: not in scope (plan section 12). The floor leaves its population alone.
- The adjacent-plane witness of the specification: replaced by the group's members (above). One-shot captures
  and planes folded as one shot are therefore untested.
- Highlight companions are not tested.
- Rule 51 timings; chroma_real.
- An automatic clean-up of dust islands: measured only, for the owner's decision.

## Risks and open questions for the architect

- The floor is in electrons through the model's gain. A body whose profile gain is wrong gets a wrong floor
  in proportion; the A7CR's is measured.
- A hit under the floor that stands alone is left (by design); its speck would be under about 5 display
  codes on the ground (DERIVED: the 1 108 DN s650 hit made 45 codes).
- A real point of light that moves more than two photosites between the members of a group would be taken
  in the member where it stands alone. A passing group's members agree to a fraction of a photosite; N11's
  rebuilt groups were refused for disagreeing locally (3 of the product stack's 16), and are tested.
- **Default:** with the floor the picture changes only where hits were, plus the fold's 1e-6-level global
  coupling. I would make it a default after the rule 51 timings and a decision on the glint line's
  tolerance.

## Builds, tests and checks

Toolchain from `rust-toolchain.toml`; `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug;
NASM on `PATH` for the release build. Binaries, all `cargo build --locked --release -p strehl-cli --bin
strehl`, exit 0, "Compiling strehl-cli" seen each time:

| Build | What changed | strehl.exe sha256 | Used for |
| --- | --- | --- | --- |
| base | e460c0ab6 as checked out | `0c9aa816...` | base arms |
| v1 | first build | `e825c0eb...` | `v1-*` arms, superseded |
| v3 | clipping guard, level table | `2f21b136...` | round 1 s650 on, product P6 arm, `v3-*` |
| v4 | N11 rebuilt groups tested | `c336bd99...` | round 1 scarab and s2293 on, product, small stack |
| v5 | clippy-only edits; commit 3428becd9 | `150b2758...` | small stack, both folds, on and off |
| v6 | the floor | `b2cb763f...` | `v6-*`, superseded (the s650 track's third site was left) |
| v7 | the second look over the 5 x 5 square without the floor; this commit | `eb76cc95...` | round 2's arms |

- `cargo test --locked -p strehl-core --lib site_hits`: exit 0, 13 passed.
- `cargo test --locked -p strehl-cli --lib -- site_hits pixel_shift_cmd fold_trace measured_assembly`: exit
  0, 69 passed, 7 ignored ("Compiling strehl-cli" seen).
- `cargo clippy --locked -p strehl-core --all-targets --no-deps -- -D warnings`: exit 101, no finding in
  `site-hits.rs` or its tests; all findings in files this lane did not touch (pyramid.rs, merge.rs,
  edgeaware.rs, restore.rs, softgate.rs, align.rs, defect_map.rs, experiment sources).
- `cargo clippy --locked -p strehl-cli --lib --bins --tests --no-deps -- -D warnings`: exit 101, findings only
  in untouched code (image_out.rs, measured-assembly.rs, merge_cmd.rs lines 2367, 3839, 5140, fold-trace.rs
  line 164 `items_after_test_module`, which predates this lane, gatefloor.rs, experiment sources); none in
  `site-hits.rs` or `pixel-shift-cmd.rs`.
- `rustfmt --edition 2024 --check` on the three new files: no diff; the hunks this lane added to
  `merge_cmd.rs`, `pixel-shift-cmd.rs`, `fold-trace.rs` and the two `lib.rs` files show no diff (the files
  already fail elsewhere at the base).

Shared-work notes: the GPU lock was taken by `mkdir` with `owner.txt` = p2-hits and removed after each
batch. Twice a batch of mine held it while waiting for memory; I stopped those batches (my processes) and
released the lock, and the batch script now waits for memory before it takes the lock. One render of mine
(`strehl.exe`, a CPU-fold base arm) was left running after I stopped its parent; I stopped it within a
minute. No other process was touched. Capture folders were only read (listings before and after equal).
The kept masters were deleted at the close on the root's word (see "Closing").

## Round 3: the dust-island clean-up (`STREHL_GROUND_ISLANDS`, off by default)

The root's request of 2026-12-13: a small faint island wholly surrounded by keyed ground, not connected to the
subject, becomes ground; nothing connected to the subject is touched, and no real detached part is removed.

**Where the ground is keyed today, and where an island can be known.** Two keys exist, with one rule and
two codes:

- The **desktop's develop** (what the owner looks at and exports): `strehl-edit`'s neighbourhood stage
  (`neighbourhood.rs` `ground_band`), seeded by `ground-key.rs` `measure_ground_key` (the 2026-12-09 robust
  ground region, `STREHL_GROUND_REGION`, on). It runs on the master's linear samples before development;
  the export (`export.rs`), the export preview (`export-preview.rs`) and the desktop's view
  (`display-region.rs`) all call `Neighbourhood::region`, so preview and export share the code. The key is
  per pixel: the master's luminance over the pedestal, blurred (sigma 3/9 504 of the long edge), its maximum
  over a disc (radius `r` = 8/9 504 of the long edge), and a membership from the threshold and softness.
- The **engine's photograph** (`result.tiff`, `STREHL_TONE_GROUND=key`): `strehl-cli` `tone-ground.rs`, the
  same rule per quad on the developed photograph. The linear master is not keyed.

An island is known on the master's key (the membership), so in both places in principle; the owner's
picture comes from the first. The clean-up lives there, inside `ground_band`, on the key's own membership:
no second notion of ground. The engine's `result.tiff` is not changed by it.

**What it does** (`crates/strehl-edit/src/ground-islands.rs`, a child module of `neighbourhood.rs`; about 190
lines and 200 of tests). Switch `STREHL_GROUND_ISLANDS = off | clear` in `finish-switches.rs`
(`ground_islands_clear()`, default off; an environment switch only, no desktop control; a desktop started
with it set applies it to its view and its export, the same code). In each band the key is computed over
the band widened by the island limits' reach (`size + gap + 1` = 73 px at the A7CR's master), clipped to the
picture; kept pixels (membership under 1) are labelled 8-connected; a component that meets the window's edge
(or the picture's) is left. A component is cleared (output 0, as ground) only when every limit holds:

| Limit | Value (A7CR master, `r` = 8 px) | Reason |
| --- | --- | --- |
| size: bounding box each way | at most `5 r` (40 px) | a point's kept disc is about `3.5 r` across; the largest island measured on the three beetles was 33 px (`4.1 r`) |
| area | at most `pi (2.5 r)^2` (1 256 px) | measured islands 200 to 840 px; a leg segment is thousands |
| round: area over bounding box | at least 0.5 | a point's disc fills about 0.78; a hair or bristle cut by the key is long and thin |
| peak: brightest master luminance | at most 0.1 of the picture's display white (`DisplayBaseline.white`; about display code 89) | measured dust to code 57 (0.04); a lit leg or antenna is brighter |
| alone: no other kept pixel within | `4 r` (32 px) | twice the reach of the key's disc; a hair tip the key cut from the subject sits closer |

All five are in units of the key's disc (a fixed fraction of the long edge, so a preview raster and the
export agree) or of the picture's white (so exposure does not move them); magnification changes how large
dust is in the picture, and the limits are kept tight enough that only a point's disc passes. A picture with
no display white, or a raster whose disc radius rounds to 0, is left alone. The band's output does not
depend on where the band starts: a cleared island and its gap ring lie within the widened window from any
band that holds one of its pixels. The stage's `halo()` grows by the same reach when the switch is on.

**What it will not remove** (by design): an island joined to the subject through faintly kept ground (the
key keeps a moat of 16-bit codes 1 to 3 around the subject that does not show on an 8-bit display); an
island within 32 px of any other kept pixel; anything longer than 40 px, larger than 1 256 px, thinner
than half its box, or brighter than a tenth of white; anything touching the picture's edge; the engine's
`result.tiff`.

**Controls** (`cargo test --locked -p strehl-edit --lib ground_islands`, exit 0, 4 passed; a synthetic
760 x 520 scene with the A7CR master's kernel):

| Control | Result |
| --- | --- |
| A planted mote inside every limit is removed (two of them, one per band) | PASS: their lit pixels, and only theirs, go to 0 |
| A planted island just outside each limit is kept: brighter (0.11 of white), larger (two motes 24 px apart, about 44 px), nearer (about 26 px from the subject's kept rim) | PASS: byte-equal |
| A detached dark leg segment (150 x 12 px at 0.3) is kept | PASS: byte-equal |
| A faint hair tip attached to the subject and the subject are byte-equal | PASS |
| The failing input: with the limits opened wide, the leg, the three outside islands and the subject are taken | PASS (they go), so the limits are what keeps them |
| Bands of 64 rows give the same pixels as one pass | PASS |
| No display white, or a tiny raster: nothing | PASS |

On real pictures (`islands_develop.py`, this branch's release `ground-key-review`, sha256 `6b8c48cf...`,
on round 2's masters):

- **Off is byte-identical**: the export with the switch unset equals the old build's, all three stacks
  (`key-on.tiff` `ef7b7492...`, `35d042b4...`, `4434393d...`).
- **No ground key: byte-equal**: the export without the key (`key-off.tiff`) is the same with the switch on
  and off, all three stacks.
- Hair tips and fine edges touching the ground: three 300 px crops byte-equal (crops below); no cleared
  pixel belongs to the subject's kept region on any stack.

**What it cleared** (MEASURED; `results/islands-v7-on-*-cleared.txt`, `islands-v7-held-back.txt`):

| Stack | Islands cleared | The brightest cleared | Visible islands (code 8 or more) before -> after |
| --- | --- | --- | --- |
| scarab | 11, 3 476 px | code 1.0 at (7252, 5955); the rest 0.5 or less | 4 -> 4 |
| s650 | 1, 484 px | the faint grey point where the hit was, code 39.5 at (557, 122), 2 788 px from the subject | 8 -> 7 |
| s2293 | 2, 543 px | code 2.4 at (2068, 5133), 34 px from other kept ground | 6 -> 6 |

The visible islands that stay are held by the "alone" rule or by the subject itself, read on the export (a
16-bit code over 0 taken as kept): of the 16 visible ones on the three beetles, 9 are joined to the subject's
kept region through faint ground and 7 have other kept ground 2 to 28 px away (scarab (818, 3001), the
traced dust, 5 px). So in the key's own terms most of what the owner sees as islands are not islands: they
sit in the moat the key keeps round the subject, among bristles and setae. Clearing them needs either a
looser "alone" rule or islands judged on what shows (8-bit), which would be a second notion of ground and
would come close to hair tips; I did not build that. **Question for the owner: are these near-subject dots
dust to clear, or the specimen's own bristles?** The crops show them.

**Cost** (not a timing): the export of the default photograph went from 0.9 to 2.7 s (scarab), 2.1 to 4.1 s
(s650), 1.2 to 2.0 s (s2293) with the switch on (the key over the widened bands and a serial labelling). The
desktop view's smoothness with the switch on is not measured.

**Crops** (`crops/islands-*.png`; left off, right on; the desktop's default export; native pixels unless the
name says `x4`; display codes unchanged unless the name says `codes-x8` or `-x16`; origins export pixels):

| File | What | Origin, size |
| --- | --- | --- |
| `islands-s650-brightest-557-122-native.png` | s650's brightest island, cleared | (357, 0), 300 px |
| `islands-s650-brightest-557-122-x4.png` | the same, enlarged x4 (nearest neighbour) | (507, 72), 100 px |
| `islands-scarab-brightest-818-3001-kept-native.png` | the scarab's brightest island (traced dust), kept: 5 px from other kept ground | (668, 2851), 300 px |
| `islands-scarab-cleared-7252-5955-native.png` and `-x4-codes-x16.png` | the scarab's brightest cleared island (code 1.0: invisible without the stretch) | (7102, 5805), 300 px; (7202, 5905), 100 px |
| `islands-s2293-brightest-2384-3017-kept-native.png` | s2293's brightest island, kept: joined to the subject | (2234, 2867), 300 px |
| `islands-s2293-cleared-2068-5133-native.png` and `-x4-codes-x8.png` | s2293's cleared island (code 2.4) | (1918, 4983), 300 px; (2018, 5083), 100 px |
| `islands-scarab-edge-5752-5150-native.png` | the scarab: edge and dots beside the subject, byte-equal | (5602, 5000), 300 px |
| `islands-s650-edge-2140-5175-native.png` | s650: two lit edges meeting the ground, byte-equal | (1990, 5025), 300 px |
| `islands-s2293-edge-2384-3467-native.png` | s2293: a bristle tip meeting the ground, byte-equal | (2234, 3317), 300 px |

Checks: `cargo test --locked -p strehl-edit` (every target): exit 0, lib 113 passed, every integration test
passed (export-freeze, ground-key, ground-robust and neighbourhood included). `cargo clippy --locked -p
strehl-edit --all-targets --no-deps -- -D warnings`: exit 0. `rustfmt --check` on `ground-islands.rs`: no diff;
the hunks added to `neighbourhood.rs` and `finish-switches.rs` show none. `scripts/check-defaults.py` lists
31 undeclared switches at this branch, `STREHL_SITE_HITS` and `STREHL_FILLED_SITES` among them, and fails its
own bookkeeping before any of them; I did not declare mine (the registry's owner decides the kind).

## P3 step 0 (the root's task of 2026-12-13; renders only, no code)

The specification's step 0 (before-the-fold.md, P3, Acceptance 0): `master_phase.py` (the resample lane's
lock-in, `experiments/frontier-2026-12-10/resample/`) on the fold-only butterfly master and on one scarab
master. Renders with the base binary under the desktop's settings (`render.py ... KEEP=1`, which keeps the
warp maps and the depth map): `p3-bfly-foldonly` (`STREHL_OPTICAL_RESTORE=off`, master `dfa9e3df...`),
`p3-bfly-def` (default, master `128a5203...`; needed because a render with the restoration off writes no
depth map, and the two renders' warp maps are byte-equal), `p3-scarab-def` (default; its master equals
`base-scarab`'s). Outputs: `results/p3-master-phase-*.txt` and `.json`. MEASURED.

| Master | beta, B3, f^-2 [95 %] | wrong plane (k + 9) | sign flip at (1/2, 1/2) | B3/B1 at the (1/2, 1/2) bin over (0, 0) |
| --- | --- | --- | --- | --- |
| butterfly, fold only | +0.215 [+0.169, +0.263] | +0.031 [-0.022, +0.073] | yes, -0.206 | 0.857 (14 % of power) |
| butterfly, default (restored) | +0.220 [+0.168, +0.265] | +0.026 [-0.021, +0.065] | yes, -0.214 | 0.847 (15 %) |
| scarab, default | +0.085 [-0.146, +0.268] | +0.104 [-0.079, +0.272] | no clear flip (-0.072) | no ordered pattern (0.83 to 1.00 across bins) |

- The butterfly's pattern belongs to the fold: with the restoration off it is the same 14 % (E3 read 14 % and
  beta +0.219 on the restored master; this build reads 15 % and +0.220).
- The scarab shows no measurable pattern: beta's interval spans zero and the wrong-plane placebo reads the
  same. The scarab's B3 is grain-dominated (8 527 one-plane blocks against the butterfly's 42 241, and a
  log-ratio spread of 1.25 against 0.74).
- Not done: the predictor weighted by each master's own B3 ring spectrum (the script offers f^-2 and a
  uniform weight; changing it is code). The bin ratios above do not depend on the predictor.

**Verdict.** The specification's rule drops P3 to "with F2 only" if the scarab shows no pattern **and** the
fold-only butterfly shows under half of 14 %. The first holds; the second does not (14 %). **P3 stands as
its own item**, for detail-rich subjects like the butterfly; on grain-limited subjects like the granulate
scarab it has nothing measurable to remove.
