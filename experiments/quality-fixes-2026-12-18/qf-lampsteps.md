# Lane qf-lampsteps (2026-12-20): light steps between frames, stage zero

Measurement lane of the round [README.md](README.md); ledger row `quality-fixes-qf-lampsteps-2026-12-20`. No
product code changed. Worktree `C:\strehl-scratch\impl\wt\qf-lampsteps`, branch `impl/qf-lampsteps` from main
of 2026-12-20 (its crates equal candidate 22's: `git diff --stat 0a8c6eb6e HEAD -- crates` is empty). Scripts,
tables and crops in [qf-lampsteps/](qf-lampsteps/). Plane numbers in this record are 1-based in capture order
(the capture journal's `plane`); the engine's plane window (`STREHL_QF_PLANE_WINDOW`) counts from 0, so its
"41-46" is planes 42 to 47 here. This branch is not to be merged with its ancestry (its files reach main by
path).

## The answer

- **The picture.** On night 11's close-up the light step makes most of the veil on the weevil's eye at the
  depth step. With the plane-to-plane light equalised (same build, settings and map), the eye's lift falls:
  - 0.534 / 0.465 / 0.320 / 0.251 at 16 / 24 / 32 / 48 px;
  - to 0.107 / 0.100 / 0.028 / -0.003 against the review's judges;
  - to 0.159 / 0.157 / 0.070 / 0.038 against judges made from the same evenly lit frames.

  Both are under a third of today's, so the line passes (MEASURED, 3c).
- **In the finished HDR export**, with the bright side matched, the eye's excess at 16 px falls from 0.45 to
  0.14 of its level. Crops: `qf-lampsteps/crops/n11/`.
- **A step inside a four-shot group leaves no mark.** The engine divides it out: 0.2, 6.3 and 24 % groups
  weave at the floor, with no fringe in the exports (3a).
- **A plane step on a shallow stack** shows as a smooth brightness change, not a seam (3b).
- **Size and frequency (MEASURED, 1).**
  - The five published captures: inside steps at most 2.51 %, plane steps at most 1.70 %.
  - Night 11 and the 12-06 ladder: plane steps up to 9 to 10 %. Night 11's light fell about 20 % over planes 23
    to 34; blue fell more.
- **The engine today (VERIFIED, 2):**
  - member steps corrected, or refused outside 0.870 to 1.15 and rebuilt;
  - plane steps neither corrected nor reported;
  - base-to-companion steps absorbed up to 0.25 EV.
- **Proposal (4).**
  - A per-plane gain on member 1's light, multiplied into the four-shot assembly's existing inverse gains,
    estimated once per run on the decoder threads.
  - A dead band at a 3 % step keeps the five published captures byte-identical (DERIVED).
  - Plus a Checks sentence, and a live warning during capture, from frames the desktop already decodes.

## 1. Do the owner's captures carry light steps? (MEASURED)

### The estimator and its controls

- **Decode.** `qf-lampsteps/measure.py` restores each `.straw` with this lane's `strehl-raw-archive` build
  into scratch, decodes with rawpy, copies `raw_image_visible` inside the `RawPy` context and cuts it to
  LibRaw's crop rectangle. On the check frame (session 2, `frame-000001`) its per-site sums over black equal
  the engine's decode exactly (`qf-lampsteps/decode-check.rs`, run as an example of `strehl-raw` with a
  temporary `[[example]]` entry in its `Cargo.toml`, removed again before the commit; active area x 32 y 20
  9504 x 6336, black 512, white 15360; whole-frame site
  sums 8611960201 / 10161964852 / 10166148330 / 8676518414 from both).
- **Blocks.** 128 x 128 photosite blocks (64 px margin), per CFA site the sum over black; a block counts for a
  site only with no photosite at or over 0.95 of the range in any frame compared and at least 300 DN mean
  (100 DN on highlight rungs).
- **Inside a group.** Each member's median over (block, site) of its ratio to the group mean, normalised to
  mean 1; the step is the range of the four.
- **Between planes.** Per tier (base, and each highlight rung by its shutter), consecutive groups: the median
  over blocks of the log ratio of the member-mean sums. The level series is the product of the steps; the
  "abrupt" part is the step less its running median over 9 neighbours.
- **Controls.**
  - Planted gain 1.05 on whole frames (session 2, 48 frames; session 1): read within 3e-6.
  - Shift control, the same frame read with the window moved 2 photosites (true gain 1): |read - 1| at most
    0.02 to 0.09 % on the rig sessions and the weevil, 0.27 to 0.45 % on the green scarab, dragonfly and
    butterfly, 0.78 % (ladder) and 1.30 % (one butterfly frame, y). That is the estimator's floor on a single
    frame where the subject has structure at block scale.
  - Planted lasting step of 2 % in each real series (from its middle group on): read 1.0194 to 1.0200 on every
    capture and tier.
  - Session 2 reproduces qf-rigsessions' member levels within 0.1 %; my member gains match the engine's own
    (`result.four-shot-groups.json`) within 0.03 to 0.09 % median, 0.19 to 0.57 % max, on four captures.
- **How it can be fooled.** Flux moving across block edges as the subject goes through focus or breathes
  (between planes; this is why the step is a median of per-block log ratios and the level a chain of
  neighbours, not a direct comparison of distant planes); clipping (blocks with near-clip photosites are
  dropped, so a step that only clips cannot be seen); a sub-pixel move between members (bounded by the shift
  control). On night 11 the chained level agrees with a direct comparison of each plane with the last within
  0.18 % (base), so accumulation is not the issue there; a ratio of summed blocks instead of a median drifts
  1.8 % from it over 64 planes.

### The distribution

`qf-lampsteps/tables/table-all.txt` (all tiers); base groups below, inside range and plane-to-plane step, as
median / p90 / max:

| Capture | Groups | Inside | Steps | Inside over 5 % | Steps over 2 % | Level range |
| --- | --- | --- | --- | --- | --- | --- |
| rig session 1 (8 planes) | 8 | 1.38 / 5.76 / 12.90 % | 1.58 / 5.16 / 9.40 % | 1 | 3 | 12.9 % |
| rig session 2, warm (same plane) | 12 | 1.46 / 17.71 / 24.06 % | 5.73 / 16.89 / 19.46 % | 4 | 8 | 28.0 % |
| rig session 2, cold | 4 | 2.24 / 9.39 / 12.09 % | 3.82 / 14.55 / 17.24 % | 1 | 3 | 18.1 % |
| green-gold scarab (published) | 135 | 0.33 / 0.62 / 1.71 % | 0.10 / 0.34 / 1.36 % | 0 | 0 | 4.1 % |
| green-gold scarab ladder (not published) | 135 | 0.98 / 2.62 / 11.93 % | 0.86 / 2.45 / 9.27 % | 8 | 26 | 14.2 % |
| green scarab (published) | 190 | 0.28 / 0.56 / 2.51 % | 0.17 / 0.46 / 0.93 % | 0 | 0 | 4.8 % |
| glitter weevil (published) | 205 | 0.10 / 0.30 / 0.84 % | 0.06 / 0.16 / 0.45 % | 0 | 0 | 3.7 % |
| dragonfly (published) | 162 | 0.27 / 0.76 / 1.16 % | 0.17 / 0.45 / 1.70 % | 0 | 0 | 8.9 % |
| butterfly (published) | 99 | 0.18 / 0.44 / 0.87 % | 0.13 / 0.42 / 0.97 % | 0 | 0 | 1.9 % |
| night 11 close-up (not published) | 64 | 0.98 / 3.55 / 9.67 % | 0.64 / 3.25 / 10.18 % | 5 | 10 | 23.8 % |

- The five published captures carry no step over 2.51 % inside a group or 1.70 % between planes. Their level
  ranges (1.9 to 8.9 %) are slow, not abrupt (abrupt part at most 1.54 %).
- The ladder and night 11 carry steps of the rig sessions' kind. On night 11 the light fell by about 20 % in
  steps over planes 23 to 34 (about 10 minutes; 0.960, 0.898, 0.974, 1.035, 0.963, 0.959, 0.978, 1.034,
  0.948, 1.035) and stayed down: planes 1 to 22 sit at 0.98 to 1.005, planes 35 to 64 at 0.785 to 0.812.
  Blue fell more than red and green: at plane 33, R 0.778, G 0.770, B 0.745 (site spread up to 4.4 %).
- Highlight companions: on the published scarab and butterfly the base / companion ratio stays within 0.77 %
  and 0.70 % of its median; on the ladder 6.55 % (11 pairs over 2 %); on night 11 11.9 % and 9.8 %.
- Night 11's eleven refused groups ("offsets do not cover the four CFA parities") are not the lit ones: their
  inside ranges have a median of 0.81 % against 1.01 % for the passed groups.

## 2. What the engine does with a step today (VERIFIED by reading the code of main of 2026-12-20)

**Inside a four-shot group: measured and divided out, one number a member.**

- The group check registers members 2 to 4 against member 1 on white-balanced block luma
  (`crates/strehl-core/src/pixel-shift.rs` 143-229). The same sums give each member's gain, the ratio of its
  luma to member 1's over the registration area: `gain: a[5] / a[6]` (`pixel-shift.rs` 780; sums at 289-290).
  The sums include clipped photosites and the whole frame's light, so a glint that clips in both members pulls
  the gain towards 1 (ARGUED).
- The check copies each fit's gain into `GroupCheck::gains` (`crates/strehl-cli/src/pixel-shift-cmd.rs`
  430-435).
  A passing group is parked with those gains (`pixel-shift-cmd.rs` 3446-3456 and 3588-3597).
- The assembly divides each member's samples by its gain before it takes red, green and blue from the
  members by parity class: on the CPU `pixel_shift::assemble` (`pixel-shift.rs` 1328-1362, `v * inv[k]` at
  1354), on the device the fold's `asm_at` (`crates/strehl-gpu/src/fold.wgsl` 1245-1254, the inverse gains
  from `merge_cmd.rs` 7324).
- The gain term (`STREHL_GROUP_CHECK_GAIN`, on by default since candidate 20: `pixel-shift-cmd.rs` 1773) fits
  the shift with the member's gain taken out, so a few per cent of light no longer reads as "offsets
  unmeasurable". It also refuses a group whose member lies outside 0.870 to 1.15 of member 1's light
  (`GAIN_BOUND`, `pixel-shift-cmd.rs` 2313-2339), with its own reason and a retake allowed
  (`pixel-shift-cmd.rs` 2415-2422).
- A refused group is not folded as one shot by default. `STREHL_PIXEL_SHIFT_ASSEMBLY` defaults to `refused`
  (`crates/strehl-cli/src/measured-assembly.rs` 121-146), which keeps the refused group's members for the
  rebuild from measured positions (`pixel-shift-cmd.rs` 3323-3334 and 3417-3426). The rebuild places each member
  whose fit has structure and a finite positive gain (`measured-assembly.rs` 718-731) and divides it by that
  gain (`measured-assembly.rs` 1996). Only when no member can be placed is the plane folded as member 1 alone
  (`pixel-shift-cmd.rs` 2983-2997).
- The reviewer of the gain term measured what one gain cannot fix (comment at `pixel-shift-cmd.rs` 2316-2327):
  the colour of a lamp dip, and clipped photosites, which keep `1/g` at every clipped site of that member's
  parity.

**Between planes: nothing.** The fold of the product (`--merge pyramid`, the GPU fold) applies no per-frame
level correction. The run banner says so (`merge_cmd.rs` 11047-11051: "not applied: photometric gain ... this
arm is the merge only"); the photometric normalisation that is on by default (`merge_cmd.rs` 2720) belongs to
the `--merge` estimator path (`merge_cmd.rs` 3940-4060). Every render log of this round shows the line. A plane
that is 5 % brighter enters the fold 5 % brighter, wherever its pyramid weights win.

**Base against highlight companion: measured per pair.** The companion's ratio to its base group is measured
from cells well exposed in both (`crates/strehl-cli/src/exposure-ratio.rs`), within 0.25 EV of the commanded
ratio (`highlight-fusion.rs` 200), and checked at the hand-over sites within 3 % (`highlight-fusion.rs` 211),
so a
step between a base group and its own companion is absorbed by the ratio. A step larger than 0.25 EV (19 %)
refuses the ratio and the plane keeps its base exposure alone (`highlight-fusion.rs` 12-26).

**What reaches the user.** A refused group's reason is counted under "members differ in light" in the run's
four-shot line and record (`pixel-shift-report.rs` 356-358). A step under the bound is corrected without a
word, and a step between planes is never reported: no check compares the planes' light.

**Which steps are corrected, tolerated or refused.**

| Step | Today |
| --- | --- |
| inside a group, member within 0.870 to 1.15 of member 1 | measured and divided out, one number a member (all colours alike) |
| inside a group, outside that | group refused ("members differ in light", retake allowed); its members rebuilt from measured positions, each divided by its gain; costs a retake prompt during capture, and the rebuild's slightly different noise (session 2's 24 % group: green variance 1.05 x an assembled plane's) |
| inside a group, colour of the step | not corrected: one gain per member; session 2's steps move blue about 2.5 % more than red at a 12 % split |
| between planes, any size | tolerated, uncorrected, unreported |
| base against its own companion | absorbed by the measured ratio up to 0.25 EV; beyond, the plane keeps its base alone |

## 3. Does a step leave a mark in a finished picture? (rule 57)

### 3a. Inside a group, controlled: session 2 (MEASURED)

Session 2 (qf-rigsessions' warm set, one plane, same settings), three single groups rendered alone by build c22b
(`C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe`, pyramid, GPU fold, the product's
switches, private cache and state) and exported by the qf-clidevelop CLI build (`strehl 0.1.0-alpha.6
(fb8c0703b4bc)`, `develop --export-presets <scratch copy> --preset Web|HDR --seed-ground-key`):

| Group | Inside step | Engine | Weave R / G / B (median over tiles) |
| --- | --- | --- | --- |
| `stack-1797802736909-150415` (g335) | 0.2 % | assembled from 4 | 0.21 / 0.18 / 0.21 % |
| `stack-1797803105317-150415` (g703) | 6.3 % | assembled from 4, gain-corrected | 0.21 / 0.17 / 0.21 % |
| `stack-1797802982932-150415` (g580) | 24 % | refused "members differ in light ... 0.790 of member 1's", rebuilt from measured positions | 0.22 / 0.16 / 0.21 % |

- **Weave** (`qf-lampsteps/weave.py`): on 64 px tiles of the linear master that are smooth, lit and unclipped,
  each pixel over its 2 x 2 box mean, the range of the four parity classes' means per colour. A member gain
  error left in the picture is a 2 x 2 pattern of exactly this kind. Controls: 1 % planted on one parity class
  of g335's master reads 1.07 % against its floor of 0.21 %; 2 % planted on session 1's reads 2.10 % against
  0.28 %. All three groups sit at the floor: the engine's division removes a 24 % member step to below
  0.01 to 0.02 %.
- **Exports**, native crops (`qf-lampsteps/crops/s2/`, captions there): antenna, pronotum and scape, HDR at
  256 px x2 in T1 and T3, Web at 200 px x3. No colour fringe, checker or zipper in any panel; the groups
  differ by the subject's sub-pixel sway between groups and by noise.
- **Gate refusals**: one (g580), by the light bound, rebuilt; its plane costs a retake prompt during capture
  and nothing visible afterwards.

So a step inside a group leaves no mark (MEASURED, 0.2 to 24 %, one plane). The published captures' worst
inside step (2.51 %, green scarab) is ten times under the largest shown clean here; no published capture was
re-rendered for this (ARGUED from the controlled case).

### 3b. Between planes, controlled: session 1 with a step planted and a step removed (MEASURED)

Session 1 (`stack-1797799379786-150415`, 8 planes, read from qf-rigsessions' scratch) in three arms, each a
scratch copy with whole frames rescaled over black by `qf-lampsteps/plant-capture.py` (records re-keyed so the
engine trusts and groups the copy as it does the capture; each arm solved its own map, placements within
0.007 px of the original's), rendered and exported as 3a:

| Arm | What changed | Master over the original's (green, lit pixels): 1 / 50 / 99 % |
| --- | --- | --- |
| `s1-orig` | nothing (real step: plane 1 at 1/0.906 of plane 2) | 1 |
| `s1-plant` | planes 5 to 8 (16 frames) x 1.10: a lasting 10 % step mid-stack | 0.998 / 1.040 / 1.087 |
| `s1-fix` | plane 1 (4 frames) x 0.9054: the real 9.4 % step removed | 0.938 / 0.966 / 1.026 |

- **Where the step lands** (`qf-lampsteps/compare.py`, ratio maps `cmp/s1-*-ratio.png` in scratch): broadly
  and smoothly. The plane's gain spreads over the whole subject through the coarse levels and the base band
  (the fixed arm darkens almost everywhere by 2.5 to 6 %, not only where plane 1 is sharp). The 4 px change of
  the ratio has p99 0.046 (plant) and 0.039 (fix), concentrated in in-focus texture where the election moves
  between frames; no ratio edge follows a seam in smooth areas.
- **Exports** (`qf-lampsteps/crops/s1/`, captions there): at the tiles with the largest 4 px change and on a
  smooth part, no seam, edge, fringe or texture; only the overall brightness differs. One artefact belongs to
  the plant (scaling up pushed sites into clipping: a new dark pixel inside a saturated blue scale) and is why
  the night 11 arm scales only down.

So on a shallow, evenly lit stack a 10 % plane step shows as a smooth change of brightness across the subject,
not as a seam (MEASURED, one capture). Whether it shows as a veil at a depth step is 3c.

### 3c. Night 11, the evenly lit arm

Night 11's close-up, `stack-1797591159745-115392`, read from qf-rigsessions' scratch (read only). This is the
capture of the "veil at depth steps" (a grey haze on the weevil's dark eye beside its bright pronotum). The
light
fell by about 20 % over planes 23 to 34 (section 1), so the pronotum's planes (11 to 21) were lit about 1.24
times as brightly as the eye's (42 to 53).

**The line, stated before looking (the root's).** If the evenly lit render's lift is under a third of today's at
16 to 48 px, the veil on this capture is the light step's. In that case the cure is a per-plane gain, not a
change to the fold.

**How the evenly lit capture was made** (`qf-lampsteps/gains.py`, `equalise.py`, `rekey-map.py`):

- **Gains.** For each tier (base and each highlight rung), the chained plane-to-plane steps (section 1), run on
  each CFA site's sums alone, because blue fell more than red and green. Each gain is g = min over the tier of
  the site's level, divided by the group's level. So every gain is at most 1 (0.74 to 1.00); nothing is scaled
  up and nothing is pushed into clipping. A group's four members share its gain.
  - The chain agrees with a direct comparison of each plane with the last within 0.18 % (base). Summing the
    blocks instead of taking a median drifts 1.8 % from it. Per frame: `tables/n11-gains.json`,
    `tables/n11-equalise-frames.tsv`.
- **The frames.**
  - Each `.straw` is restored by this lane's `strehl-raw-archive` build.
  - LibRaw's whole raw buffer is found exactly once in the file. Each photosite's signal over black (512) is
    multiplied by its site's gain and rounded.
  - The file must decode to exactly that buffer; it is then packed again. The journal's SHA-256 and the
    receipts' size and time are rewritten for the new bytes only.
- **Clipped sites.** A photosite at or over 0.95 of the range (the engine's highest clip test) keeps its raw
  value, so every clip test in the engine still reads it as clipped. Scaled down, it would read as an
  unclipped value the light never produced. That is 4,770,151 site-frames over the 512 frames, 4,114,151 of
  them at or over the white level. Per frame: `tables/n11-equalise-frames.tsv`.
- **Same map.** The review's map (`Coff`'s, byte-equal to this lane's own render's) is copied with only its
  `stack-digest` line changed. The engine keys a map on the member-1 files' names and sizes, and a rescaled
  file packs to another size. `rekey-map.py` refuses unless the original capture reproduces the map's digest;
  the placements are byte-equal (diff of all other lines empty).
- **Same build and settings.** Build c22b, the product's switches as in 3a (`render.py`). The half judges use
  the review's `rv2` build (`c68b0b8b...`, copied) with `STREHL_QF_PLANE_WINDOW=41-46` and `47-52` and their own
  maps, re-keyed the same way.
- **The identity (the failing-input check for the whole route).** The same route with every gain exactly 1
  rewrote all 512 frames (each packed byte-identical to the original) and the records. It gave master
  `cc01f466...` (today's, equal to the review's `Coff`) and judge `9e55ae8e...` (the review's `P41to46`).
- **Residual light steps after equalising** (member 1 of every plane, measured again on the copy). The engine
  scales each member to member 1's light, so member 1 sets a plane's level. Steps: median 0.65 %, p90 2.70 %,
  max 5.89 % (before: 0.67 / 4.90 / 9.48 %). Level range 8.5 % (before: 23.8 %).
  - The residual comes from the gains being set on the group mean, not on member 1. In the falling planes
    member 1 differs from its group by up to 5 %.
  - This arm therefore removes about two thirds of the plane-to-plane light change, not all of it.

**Masters**: evenly lit `476f49d2...`, judges `b67722a5...` (41-46), `64df9e85...` (47-52).

**The gate (MEASURED; the review's `vsrule.py` copied unchanged as `qf-lampsteps/vsrule-lampsteps.py`, inputs
and distances added; `tables/vs-rule-lampsteps.txt`).** Lift at d px inside the far edge, as a share of the
judge's level 100 to 150 px in, median over rows 4100 to 4250 (halves-mean judge):

| Render | 16 | 24 | 32 | 48 | 64 | 96 | 128 px |
| --- | --- | --- | --- | --- | --- | --- | --- |
| today (`cc01f466`) | 0.534 | 0.465 | 0.320 | 0.251 | 0.223 | 0.160 | 0.103 |
| evenly lit, the review's judges | 0.107 | 0.100 | 0.028 | -0.003 | 0.004 | -0.019 | -0.047 |
| evenly lit, judges rendered on the evenly lit copy | 0.159 | 0.157 | 0.070 | 0.038 | 0.031 | 0.014 | -0.017 |
| the seam prototype v5, the review's judges | 0.038 | 0.004 | -0.042 | -0.031 | -0.017 | -0.004 | -0.026 |

- Against today, the evenly lit render keeps 0.20 / 0.22 / 0.09 / 0.0 of the lift at 16 / 24 / 32 / 48 px with
  the review's judges, and 0.26 / 0.30 / 0.18 / 0.13 with judges made from the same evenly lit frames. **Both
  are
  under a third: the line passes. On this capture, 70 to 90 % of the veil at 16 to 48 px is the light step's.**
  128 px lies inside the judges' own normalisation band (100 to 150 px).
- **The judges' meaning.**
  - The far-side render (P10to20) only places the edge. Its rule is a midpoint between that render's own two
    levels, so a gain does not move it.
  - The half judges' frames changed by 0.94 to 0.97 per site. Their re-rendered versions read about 0.05
    below the originals, a uniform level change. The matched pair (the last but one row) is the fair one.
  - On the review's 0.10 line it still fails at 16 and 24 px (0.16) and passes from 32 px.
- **Bright side.** The evenly lit render is 0.801 of today's (minimum 0.774; all 150 rows under 0.95). This is
  by construction: the pronotum's planes were scaled down by 0.77 to 0.79 to the dimmest plane's light. Dimming
  the bright side alone would cut the lift by about a fifth (0.534 to about 0.43 at 16 px), not to 0.11.
- **The gates' counts, today against evenly lit** (`stack.log` of each render):
  - Four-shot gate: identical (53 assembled, 11 rebuilt from measured positions, the same 11 reasons).
  - Highlight fusion: identical in kind (62 planes fused, 2 the base alone). Planes 7 and 8's companions are
    refused in both arms: today at +0.345 and +0.352 EV, evenly lit at +0.270 and +0.275 EV, against the 0.25 EV
    bound. The tiers were equalised each to its own dimmest group, so the base-to-rung ratio is not restored.
  - Sites replaced by the companions: 33.5 M down to 24.4 M. Scaled-down sites that sat near the clip no longer
    count as near it.
  - The restoration: designed rise 4.24 up to 5.80; cutoffs 0.534 / 0.464 / 0.414 down to 0.511 / 0.444 / 0.396
    (B / G / R).
  - The ensemble's measured noise over the model, band 0: 0.352 down to 0.308.
- **The noise model's mismatch (DERIVED, ISO 100 profile: 0.4 DN per electron, read noise 3.3 e, 1.74 DN^2).** A
  frame scaled by g has variance g^2 (0.4 S + 1.74). The injected model, at the scaled level gS, expects
  0.4 g S + 1.74.
  - At g = 0.78: the ratio is 0.78 where shot noise dominates and 0.61 where read noise dominates. At the eye
    (about 300 DN) it is 0.77.
  - The scaled frames are therefore 12 to 22 % quieter in sigma than the model says. This is the ensemble's
    0.352 to 0.308 above (0.875).
  - The gates that compare residuals with the model (the restoration's budget, the ensemble's averaging, the
    glint layer's noise floor) became more permissive. The four-shot gate did not change.
  - The review found that turning the restoration off moves the veil's excess by 0.02 (its `Crof` against
    `Coff`), so these changes are not what moves the veil here (ARGUED).

**Why a light step makes a veil** (MEASURED on the review's plane-window renders, `qf-lampsteps/veilcause.py`,
`tables/veilcause.txt`; levels over the eye's own level 100 to 150 px in, plain band):

| Over the eye at | 16 | 24 | 32 | 48 px |
| --- | --- | --- | --- | --- |
| the eye's own planes (P41to52) | 1.00 | 1.01 | 1.01 | 0.78 |
| the pronotum's planes (P10to20), as lit | 1.59 | 1.44 | 1.34 | 1.26 |
| the same, evenly lit (DERIVED: x their gain relative to the eye's, 0.81 / 0.81 / 0.78 R / G / B) | 1.28 | 1.16 | 1.08 | 1.02 |
| today | 1.56 | 1.41 | 1.31 | 1.05 |
| evenly lit render | 1.16 | 1.05 | 1.00 | 0.80 |

1. The pronotum's planes, focused about 30 planes away, carry the pronotum's defocused light over the eye: 1.3
   to 1.6
   times the eye's own level within 48 px of the edge, at the brighter light.
2. Today's picture there reads like those planes, not like the eye's (1.56 against 1.59 at 16 px). The fold
   takes those coefficients from the pronotum's planes. Its focus measure grows with a frame's light, and those
   frames are 1.24 times brighter.
3. Under even light the render reads near the eye's own planes (1.16, 1.05, 1.00, 0.80), lower at every
   distance than the evenly lit pronotum planes would give (1.28, 1.16, 1.08, 1.02). So most of the cure is the
   election moving back to the eye's planes, not the spilled light becoming dimmer.

The coarse band (Gaussian sigma 8 and 16 px, same table in `tables/veilcause.txt`) tells the same: today
1.85 / 1.64 / 1.48 at 16 / 24 / 32 px (sigma 8), evenly lit 1.41 / 1.29 / 1.19, the eye's planes 1.33 / 1.16 /
  1.13.

**The residual at 16 and 24 px** (0.16 against the matched judges; ARGUED, no new render):

- **What it is.** The evenly lit render sits 0.16 / 0.05 above the eye's planes at 16 / 24 px (plain). That is
  about half of what the evenly lit pronotum planes carry there (0.28 / 0.16). So the fold still takes part of
  those coefficients from the pronotum's planes. They are now at the eye's light, but they still carry the
  pronotum's defocus spill.
- **Its light is real, its place is wrong.** That spill is real light in those frames, but it belongs to the
  pronotum seen out of focus, not to the eye in focus.
- **Two causes this arm does not separate.**
  - The fold's choice at the step (the review's model: coarse coefficients joined across the step).
  - The light this arm did not equalise: about a third of the plane-to-plane change is left, since member 1
    sets a plane's level and the gains were set on the group mean.
- **What would separate them.**
  - An arm equalised on member 1's level (the same route, other gains). If the residual stays at 0.16, it is the
    fold's.
  - The plane-window renders of the two sides, combined in the review's pyramid model, against the same
    render. A residual that follows the pyramid's kernel support (2^level px) is the fold's; one that follows
    the pronotum planes' blur radius over the eye is spill the fold is right to keep.
  - The seam prototype v5 reaches 0.04 at 16 px on today's light, so the fold's part is at most about 0.12.

**The picture (rule 57; MEASURED).** Exports by the qf-clidevelop CLI build (`strehl 0.1.0-alpha.6
(fb8c0703b4bc)`, `develop --recipe ... --export-presets <scratch copy> --preset HDR|Web`). All use the veil
lane's saved GlitterWeevil recipe (`today-recipe.json` on its branch: the owner's GlitterWeevil preset, the
adaptive look and ground key a scratch desktop of candidate 22 saved on today's master).

- **The pair.**
  - The evenly lit arm is shown once with one global +0.32 EV exposure in that recipe (log2(1 / 0.801), the
    bright side's measured ratio), and once as rendered.
  - With the offset, the pronotum matches today's within 4 % (HDR 20.05 against 20.82 nits, +4 to +40 px).
  - The eye then reads about 17 % brighter than today's eye level (1.90 to 2.23 nits, 100 to 150 px in),
    because it is shown under the pronotum's light, not the dimmer light its own planes had.
- **The veil in the finished files** (the review's `vsexport.py`): the eye's excess over its own level at 16 /
  24
  / 32 px.
  - HDR: today 0.85 / 0.60 / 0.41 nits (0.45 / 0.32 / 0.22 of the eye level); evenly lit, matched 0.31 / 0.19 /
    0.17 nits (0.14 / 0.08 / 0.07).
  - Web: 0.97 / 0.63 / 0.53 (0.51 / 0.33 / 0.28) against 0.50 / 0.35 / 0.21 (0.23 / 0.16 / 0.10).
- **Native crops** of the veil lane's windows, today | evenly lit, matched | evenly lit as rendered, one
  transform per file, with captions: `qf-lampsteps/crops/n11/`. The grey haze on the eye along the step is
  visibly weaker in the matched panel. The eye's granules and the pronotum's scales are unchanged.
- **What the equalisation does to the rest of the frame** (HDR, matched, against today, over lit pixels):
  - The median is +1.9 %; the quartiles +0.1 % and +8.2 %; the 95th percentile +37 %.
  - The parts made from planes 35 to 64 (the eye and everything behind the step) are shown about a quarter
    brighter, because they now carry the front planes' light. The parts made from the front planes are
    unchanged by the offset.
  - Colour: red +3 %, green +2 %, blue -5 % (blue fell more with the lamp, and one global offset cannot match
    a colour).
  - White point: unchanged at the top (1008 against 1009 nits peak); the 99.99th percentile 646 to 790 nits.
  - Ground: stays black (median 0 nits; pixels at exactly 0 rise from 30.1 to 35.5 %).
  - Without the offset, the whole picture is about 0.80 of today's (master: lit median 0.796, ground 0.81,
    blue 0.76).

## 4. Proposal (question 4)

Question 3 found a mark: on night 11 the light step makes most of the veil at the depth step (3c). A step
inside a
group leaves none (3a), and a step on a shallow, evenly lit stack shows only as a smooth change of brightness
(3b).
So two items, both priced here and neither built.

### 4a. A per-plane light gain in the engine (proposal; ARGUED unless marked)

**Prior art.** `crates/strehl-core/src/photometric.rs` (M99) already fits one gain per frame for the `--merge`
estimator path. It uses a flux ratio over a low-detail region, gain only, no offset. The pyramid fold the
product runs does not use it (`merge_cmd.rs` 11047-11051). Its promotion question was refused as KEEP-OFF by
M122
(SYNTHESIS fact 1678): a large win at 13.8 % drift, but 6.4 % worse blotch at 1.6 % drift. That refusal is the
reason for the dead band below: correct only a capture that needs it, and leave every other byte-identical.

**What it does.** Each plane is scaled to one gauge level. For each tier, a plane's gain is the gauge level over
the plane's light, measured on member 1. Member 1 is right because the four-shot assembly already scales each
member to member 1's light (`pixel-shift.rs` 780 and 1354, `fold.wgsl` 1245-1254).

- **Where the gain is applied.**
  - Four-shot planes: the plane gain multiplies the four members' existing inverse gains (`merge_cmd.rs` 7324
    for the device, `pixel_shift::assemble` for the CPU, `measured-assembly.rs` 1996 for the rebuild). That is
    one scalar per member, already uploaded, so no new per-pixel work on either fold.
  - Single-shot frames: one multiply per gathered sample inside the gather kernel the fold already runs.
  - Highlight companions: the same, per tier.
- **Where it is estimated.**
  - Once per run, on the decoder threads, never on the thread that feeds the device.
  - Per frame: per-site sums over black on 128 px blocks of member 1, plus a near-clip flag per block. That is
    one pass over a frame the decoder already holds; its cost is unmeasured (rule 51 below).
  - Between consecutive planes: the median over qualifying blocks of the log ratio, as `analyse.py`.
  - A result that is a pure function of the files, so it is cached with the plan journal and keyed on the
    binary's hash (rule 52).
  - The fold needs plane k's gain when plane k is folded, while a chain is complete only at the end. So the
    gauge must be fixed in advance (below), or the gains must be ready before the fold starts.
  - The restoration's windows-first plan already reads member 1 of every group before the fold (its run-log
    line). The block sums belong in that pass: no second read of any file.
- **The estimator's error over a long chain (MEASURED on the owner's captures).**
  - The random part is small. Each step's standard error is 0.00004 to 0.00017 in log (median over steps,
    from the blocks' spread). Over 187 planes that random walks to 0.05 to 0.23 %.
  - The systematic part is not small: the scene's flux moves through focus and breathing. The chained level
    against a direct comparison of each plane with the last (no chain): night 11 0.18 %, the ladder 0.70 %,
    the green-gold scarab 0.98 %, the green scarab 1.29 %, the butterfly 1.39 %, the glitter weevil 1.62 %,
    the dragonfly 6.08 %.
  - The direct comparison has its own bias (the scene moves between distant planes), so neither is truth.
  - Their disagreement is the closure check: compute both. Where they differ by more than 2 % over the stack,
    correct only the abrupt part (the steps the dead band admits) and leave the slow trend alone. A slow trend
    cannot be told apart from flux moving through focus.
  - Per-site chains are worse on the published captures: their four sites drift apart by up to 8.5 % (green
    scarab) and 7.0 % (dragonfly) with no abrupt step, which is subject colour moving through focus.
  - So the colour of a step should be corrected only at an abrupt step, and only on a capture the dead band
    admits.
- **The gauge.**
  - The dimmest plane (this arm's) never scales up, but it darkens the whole picture by the stack's range (0.80
    on night 11), and the user would see a different picture.
  - Proposed instead: the alignment reference plane (night 11's is engine frame 32 = journal plane 33, which
    happens to be its dimmest). That keeps the picture at a known plane's light.
  - Gains above 1 are then normal, so every clip test must read the raw DN before the gain, as the pinned and
    near-clip tests do on member 1's samples today (UNVERIFIED: each test's input needs an audit).
  - A site clipped in a frame stays clipped whatever its gain. Under a gain below 1, a value at the clip must
    not be scaled into the unclipped range: the classification comes first, as this arm's raw-value rule did.
- **The noise model.**
  - One model, scaled per frame; no private estimate (AGENTS: inject one noise model). A frame scaled by g has
    variance g^2 (a S + r^2) at the level gS, where the model at gS says a g S + r^2.
  - The frame's noise scale handed to the fold (the four-shot `noise_scales` already carry this kind of
    per-plane factor) must carry g per term: g for the shot term, g^2 for the read term.
  - This arm did not do that, and the ensemble and the restoration moved (3c). The engine must, or the gates
    see quieter frames than they are.
- **The dead band** (DERIVED from section 1's table).
  - Gains exactly 1, and so a byte-identical picture, unless some base step of member 1's level reaches 3 %.
  - The five published captures' largest step is 1.70 % (dragonfly) and their abrupt part at most 1.54 %, so
    all five stay identical, with 1.3 points of margin.
  - Night 11 (largest 9.5 % on member 1), the ladder (9.3 %), rig session 1 (9.4 %) and session 2 cross it.
  - Once a capture crosses, the whole chain is corrected; a threshold on single steps is not enough. Correcting
    only steps of 2 % or more on the ladder, whose light switches up and down, leaves a residual range of 27 %
    against 14.8 % uncorrected, because the small returning steps are left out.
- **The four-shot gate's gain term.**
  - It is unchanged. It measures each member against member 1 and divides it out, and the plane gain multiplies
    on top.
  - Its refusal at 0.870 to 1.15 stays a capture-time retake signal; the plane gain does not mask it.
  - Night 11's gate counts did not move under equalising (3c).
- **The exposure ladder's rungs.**
  - The highlight blend already measures each base-to-companion ratio from the frames (`exposure-ratio.rs`;
    `highlight-fusion.rs` 200 and 211). It accepts a correction of up to 0.25 EV from the commanded ratio and
    checks the hand-over within 3 %.
  - So a light step between a base group and its own companion is absorbed up to 0.25 EV. Beyond that the
    plane keeps its base exposure alone: night 11's planes 7 and 8, +0.345 and +0.352 EV.
  - Per-tier gains to one common gauge would bring those ratios back near the commanded one. The measured
    ratio then becomes a check, not a correction.
  - The plan journal caches ratio fits keyed on files and settings, so its key must include the gains.
- **Rule 51 plan.**
  - Stacks: the glitter weevil (typical, 205 planes, inside the dead band: must be byte-identical with the
    feature on) and night 11 (triggers everywhere).
  - Both render passes, GPU fold and CPU fold (`STREHL_GPU_FOLD=off`), `STREHL_FOLD_TRACE=1`, feature off
    against on, the same build. Report wall times, the trace, host load and peak memory.
  - The irreducible work is one pass of block sums per member 1 on the decoder threads. Anything more (a second
    read of member 1) needs the owner's acceptance.
  - No timings while the owner uses the machine.
- **What makes it a negative.**
  - The engine's estimator cannot hold the five published captures at exactly 1.
  - Or, on night 11 and the ladder, the corrected picture loses light or detail outside the depth steps (the
    bright-side and white-point checks of 3c, at the gauge).
  - Or the veil's lift at 16 to 48 px falls by less than half.
- **Cost estimate (ARGUED).**
  - The engine change: the estimator in the decoder threads, the gains into the existing inverse-gain scalars
    and noise scales, the journal key, the CPU and GPU paths, tests.
  - Evidence: the evenly lit arm above rerun on member-1 gains at the reference gauge, the ladder, and the
    five published at byte identity.
  - Roughly one lane for the build and one for the review.

### 4b. A Checks sentence (cheap; proposal)

- **Measure.** The same chain on member 1 of each base plane, computed when the frame arrives.
- **Threshold.** Any plane-to-plane step of 3 % or more, or a level range over the stack of 10 % or more. The
  five published reach 1.70 % and 8.9 % (dragonfly, slow); night 11 reaches 9.5 % and 31 % on member 1.
- **Wording** (after the run, on the Checks page; numbers from the run): "The light changed during this capture:
  planes 23 to 34 are up to 20 % darker than plane 1, the largest change 10 % between planes 23 and 24. Check
  the lamp. Where the picture joins those planes, a bright part can veil a dark one."
- **During capture.**
  - The desktop already stacks during capture and decodes each frame as it arrives, so the same step can be
    raised live from frames it already has, with no extra exposure and no shutter wear: "The light dropped
    10 % between planes 23 and 24".
  - The owner can then stop under a failing lamp instead of learning it afterwards.
  - The Pi host could compute it too, but it has less spare processing; the desktop is the natural place
    (ARGUED).

### 4c. Which captures would change (DERIVED from section 1, member 1 where measured)

| Capture | Largest base step | Gains would span | Picture |
| --- | --- | --- | --- |
| night 11 close-up | 9.5 % (member 1) | 31 % (member 1; 24 % on the group mean) | changes |
| green-gold scarab ladder of 12-06 | 9.3 % | 14.8 % | changes |
| rig session 1 | 9.4 % | 14.8 % | changes |
| the five published (green-gold scarab, green scarab, glitter weevil, dragonfly, butterfly) | at most 1.70 % | 0 (dead band) | byte-identical (DERIVED, not rendered) |

## 5. Unverified

- The per-plane gain itself: nothing is built. The evenly lit arm is a rescaled RAW stand-in, with three known
  differences from what the engine would do:
  - the gains were set on the group mean, not member 1, which leaves a third of the light change;
  - the gauge was the dimmest plane;
  - the noise model was not scaled, so the ensemble and the restoration saw quieter frames.
- The residual at 16 and 24 px (0.16 with matched judges): fold or untreated light. Not separated.
- The veil and the dead band on any capture but night 11. The five published captures were not re-rendered;
  their byte identity under the dead band is DERIVED from this estimator, not the engine's.
- The derived evenly lit pronotum row of the veil table assumes the fold is linear in a frame-wide gain. That
  holds except where clipping differs.
- Whether every clip test in the engine reads raw DN before any gain (needed for a gauge with gains above 1).
- The estimator's cost on the decoder threads (no timings were taken: rule 51 and the owner's use of the
  machine).
- Inside-group colour: one gain per member leaves a colour difference (blue about 2.5 % more at a 12 % step in
  session 2). No mark was found at 24 %, but colour was not measured separately.
- The highlight rungs of rig session 1 and the green scarab could not be measured (too little light over 100
  DN on the black ground).
- Session 1's "flagged 1 member" (qf-rigsessions) is a smear verdict, not a light check (ARGUED from
  `follow-smear.rs`).
- Native crops were judged by eye and by the review's export lines; no one else has looked at them yet.

## 6. Files

- Scripts (all in `qf-lampsteps/`):
  - `measure.py`: block sums, read only.
  - `analyse.py`, `table.py`: distributions and controls.
  - `engine-gains.py`: my gains against the engine's.
  - `weave.py`: 2 x 2 weave on a master.
  - `compare.py`: arm over base ratio map.
  - `plant-capture.py`: planted or removed steps in a scratch copy.
  - `gains.py`, `equalise.py`, `rekey-map.py`: the evenly lit copy and its map.
  - `veilcause.py`: section 3c's band table.
  - `vsrule-lampsteps.py`: the review's lines with this lane's inputs.
  - `render.py`: queue, lock, watchdog, isolation.
  - `crops.py`: native crops.
  - `decode-check.rs`: the engine's decode summary.
  - `combine.py`, `run-measure.sh`: helpers.
- Tables (`qf-lampsteps/tables/`):
  - `table-all.txt`;
  - `n11-gains.json`, `n11-equalise-frames.tsv`;
  - `vs-rule-lampsteps.txt`, `veilcause.txt`.
- Crops with captions: `qf-lampsteps/crops/s2/`, `crops/s1/`, `crops/n11/`.
- Renders and exports (scratch, kept): `C:\strehl-scratch\impl\qf-lampsteps\work\`. Each folder holds
  `stack.json` / `stack.log` with the command, environment, executable hash and master hash.
  - Masters: `s2-g335` dc1e71d0, `s2-g703` 9bc6093c, `s2-g580` e1908cfb, `s1-orig` f78284d0, `s1-plant`
    d8a18691, `s1-fix` b6681529, `n11` and `n11-id` cc01f466, `n11-id-P41to46` 9e55ae8e, `n11-eq` 476f49d2,
    `n11-eq-P41to46` b67722a5, `n11-eq-P47to52` 64df9e85.
  - Night 11 exports: today HDR 6ec5aa09 / Web 657a64ae; evenly lit matched f45786e1 / 910b32fa; as rendered
    00bdb985 / 06630b2c.
- **Deleted.** The planted session 1 copies and the evenly lit night 11 copy, once their renders and exports
  were hashed. `equalise.py` with `tables/n11-gains.json` rebuilds the copy exactly: the per-frame SHA-256 is in
  `tables/n11-equalise-frames.tsv`.
