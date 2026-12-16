# Lane relief: Relief as an optional control in Develop (plan item D4)

Brief: [briefs/relief.md](briefs/relief.md). Allocation `frontier-impl-relief-2026-12-15`. Worktree
`C:\strehl-scratch\impl\wt\relief`, branch `impl/relief`, base main `f80dbdd37` (whose crates equal
candidate 14's: `git diff 0482bbfcc f80dbdd37 -- crates scripts` is empty). Scripts, results and
pictures are in [relief/](relief/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

Two rounds. Round 1 (cc23892bb, a8df7b61f) built the control; an independent review
(`impl/review-relief`, 36dfd5c42, `reviews/relief.md`) found it fit to merge after named changes. Round 2
(code a382383e8 and 418314c81, this record after them) makes them: the field built as the specification
says, the rule 56 defect in both side files, the hold over the brightest quarter, the corrected record
and new crops. This record describes the build as it is after round 2; round 1's figures appear where
they are the "before". Round 2's scripts are in [relief/scripts-r2/](relief/scripts-r2/), its results in
[relief/results/round2/](relief/results/round2/).

Round 2's binaries (release, `--locked`, the brief's environment, "Compiling" seen, exit 0), in
`C:\strehl-scratch\impl\relief\r2\bin\`: the desktop the measurements and the round trip used,
`Strehl-relief-round2.exe` `2aa53118e94c7433...` (a382383e8's code; `cargo fmt` changed whitespace only
afterwards), and the head's, `Strehl-relief-round2-head.exe` `ecea6a7be1dc1eda...` (418314c81: only the
order of the two side files' checks differs); `relief-dump` `0a497d7e9f27a775...`, `relief-exports`
`c77cc2f747d1852a...`, `relief-measure` `4e2ac412de2a96cf...`. Round 1's are in
`C:\strehl-scratch\impl\relief\bin\` (desktop `80e94b7a...`, `relief-measure-r2` `e48e17ae...`).

## Round 3 (ca52e316a and 5a4774a3d, and this record after them)

Round 3's binaries (release, `--locked`, the brief's environment, "Compiling" seen, exit 0), built from
5a4774a3d and kept in `C:\strehl-scratch\impl\relief\r3\bin\`: desktop `Strehl-relief-round3.exe`
`70e5a66e90f51a82...`, `relief-dump` `9b0e2b194739dba7...`, `relief-exports` `e42fdef3e8a709bd...`,
`relief-alter-master` `a734a20337f1946f...`, `relief-open-time` `b3afcf1a0b4dd840...`, and the base's
`relief-exports-base.exe` `538be522...`. The staleness table below is from this desktop (run again after
5a4774a3d); the off-identity and 100 % checks were run with ca52e316a's tools, whose rendering code is
the same (5a4774a3d changes only how a load is identified).

The review of round 2 (`impl/review-relief` e5977cd21, its "Round 2" section) found the build fit to merge
after one change, and named a risk in the field's key. Round 3 makes both, and the root's three smaller
items. MEASURED unless marked.

**1. A refused save writes nothing.** When another program had changed the dots' file and the next
edit also set Relief, round 2 wrote Relief's file, then the dots refused, and the edits file was not
written: on reopening, the new Relief showed over the old edits (the review, MEASURED). Now both side
files are planned (checked, and their bytes decided) before either is written (`plan_relief`,
`plan_ground_spots`, `SideSave` in `edit-workspace.rs`); a refusal writes nothing at all. Two tests,
each driving the editor's own autosave to the refusal and asserting the edits file, Relief's file and
the dots' file byte for byte afterwards, and a recovery record holding the whole edit (exposure, Relief,
the dots):

| Test | Fails first | Then |
| --- | --- | --- |
| `a_refused_save_writes_nothing_when_the_dots_file_changed_elsewhere` | on round 2's code: exit 101, "Relief's file was written" | exit 0 |
| `a_refused_save_writes_nothing_when_reliefs_file_changed_elsewhere` | on round 1's order (dots saved first): exit 101, "the dots' file was written" | exit 0 |

**2. The field is keyed on the loaded master, not on its address and a few samples.** Round 2 keyed it
on the gamut cache's identity: the buffer's address, its size, the baseline and 64 samples, all in the
top 53 rows of a 9 504 px master. A re-stack or a repair that reused the address and left the top rows
alone could have been served the old field (the review, ARGUED). Round 3's first answer hashed every
sample of every master `load_tiff` loaded (11 ms an open, whether or not Relief was ever used; against
rule 51, the root's word). Now (5a4774a3d):
- `load_tiff` gives each load a number of its own, unique in this process, and registers it under the
  buffer (its address and length and 256 samples spread over the whole buffer). A new load at the same
  address replaces the entry. Nothing but those 256 samples is read: off costs nothing measurable
  (below).
- The field cache lives only in this process and needs "is this the same loaded master", not "is this
  the same content", so no content hash is needed for a loaded master. The cost of that choice:
  opening the same photograph again builds its field again (as rounds 1 and 2 did, whose key held the
  address).
- A preview inherits its photograph's identity.
- The 256-sample guard: a buffer replaced at a registered address without the loader (a render made in
  memory) whose samples differ is not taken for the loaded master; it is identified by a hash of its
  whole content, computed at every call, as is any image nobody registered (tests, images built in
  memory). The limit: a buffer rewritten in place without the loader, and only away from those 256
  samples, would keep the old number.
- Which paths put a master in the editor without `load_tiff`: none in the product (VERIFIED by reading
  every assignment of the editor's `LoadedPhoto`: the editor's open path, `edit-workspace.rs`, loads
  `master.tiff` with `load_tiff`; a re-stack or a repair writes the file and the editor opens it again by
  that path). The only others are test fixtures (`app-adaptive.rs`), which build images in memory and
  so are identified by their content. The CLI loads with `load_tiff` too (a load number). Small
  thumbnails (`load_tiff_thumbnail`) are not registered and are never developed with Relief.

Tests (`relief-tests.rs`), with the fail-first runs (exit 101 each; MEASURED):

| Test | With the old key | Without the 256-sample guard | Now |
| --- | --- | --- | --- |
| `a_master_changed_below_its_top_rows_is_not_served_the_old_field` (same buffer, changed below the old key's samples; the control asserts the old key cannot see it) | fails ("served the old field") | | exit 0 |
| `two_loaded_masters_equal_in_their_top_rows_do_not_share_a_field` | fails, but only on its preview assertion: two separate loads get different addresses, so the old key differs anyway; the address-reuse case is the first and third tests | | exit 0 |
| `a_buffer_replaced_in_memory_at_a_loaded_masters_address_gets_its_own_field` (a loaded master's buffer overwritten in memory with another render, changed below row 620; the control asserts the old key cannot see it) | fails | fails | exit 0 |

The gamut cache still uses its own key with the same blind spot (it holds one scalar per photograph,
the gamut limit); left for the root.

What opening a master costs now, against round 2 (MEASURED, `results/round3/open-time-r2-vs-r3.txt`):
`load_tiff` of the scarab's master, five loads per arm, arms in the order R2 R3 R3 R2 R2 R3 (R2: round
2's code built at cd7d0b5d9 in a scratch worktree; R3: 5a4774a3d's `relief-open-time` `b3afcf1a...`),
the file in the system's cache, the root's idle line before each arm (`idle_s` 32,901 to 32,913,
`wow=0`, `cpu_load` 0 to 5 %; no other lane building). Medians per arm: R2 165, 174 and 183 ms, R3 167,
168 and 179 ms; over all fifteen, R2 174 ms and R3 171 ms. Both drift upward through the run by about
the same; the difference is within that noise. The 11 to 13 ms in R3's `hash_s` column is the
diagnostic hash the tool times separately, not part of the load. So with Relief off, opening costs what
it did in round 2.

**3. The staleness test, where the review could not go** (MEASURED, run first on ca52e316a's desktop and
again, with the same figures, on 5a4774a3d's; `scripts-r3/stale3.py`,
`stale3_cmp.py`, `results/round3/stale-*.json`). One desktop (round 3's build) with a scratch catalog
holding copies of the scarab's run (measured ground key) and the weevil's under copies of their own
stack, subject and project; a granted folder with an XMP preset. After each step the agent's `preview` of
two native 380 px regions (one straddling the silhouette, one round a dust dot) is compared with a fresh
offline render (`relief-dump view`, a new process) of the recipe the editor held, on the master it
showed:

| After | Preview against the offline render | The step changed the preview (the control) |
| --- | --- | --- |
| Relief 1.00 on the scarab | 0 codes, both regions | |
| a dot cleared on the keyed ground ("cleared 9 px") | 0, 0 | dot region 5 px; body 0 |
| an XMP preset (exposure, contrast, shadows, blacks) | 0, 0 | 70 694 px; 5 828 px |
| switched to the weevil, Relief 1.00 | 0 | (another photograph) |
| switched back to the scarab | 0, 0 | 0 (the same photograph, edits and Relief) |
| the scarab's master replaced under the same name by a different render (rows 3 000 to 3 400 x 1.6, `relief-alter-master`) while the weevil was shown, then switched back | 0, 0 | 69 670 px; 138 px |

No stale field. The last row is the nearest thing to a re-stack without the rig: the desktop loads the
new file by its own path when the photograph is opened again, as it does after a re-stack. The product's
re-stack itself (from the captures) was not run.

**4. One line of words.** The Relief row already has a place for a hint beside its slider (as Glints
has). With Relief on, it reads "ground not keyed to black: key it first" when no enabled backdrop key
cleans the ground to black (neither the measured ground key nor a dark key; a light key or none), and its
hover adds: "No key cleans this photograph's ground to black: Relief treats a visible ground as subject
and lifts it. Key the ground first." The condition reads only the recipe's backdrop, nothing on the
per-edit path. A first version checked for the measured ground key alone, which was wrong both ways (the
review's second read): it warned on the weevil, whose dark key already makes the ground black, and never
on the harlequin, whose ground key the desktop seeds on opening. The row's test checks no key, the
ground key, a dark key, a light key, a dark key switched off, and Relief off at the start and back at 0.
No new control or setting.

**5. From the review, for the record.**
- A later field inside a dot makes the whole dots' file unreadable to this build (`GroundSpot` refuses
  unknown fields): the file is kept byte for byte and no dot applies. Safe, but a later build that needs
  a new field inside a dot must bump the file's format, not add the field.
- Relief's own slider has no stand-in (the specification's half-size gain): each strength is a new
  field. While it is dragged the overview builds its own field per value and the full-size field is
  built once the strength stops changing, so the picture lags (at 100 % it shows the overview until
  about 2 to 2.5 s after release) while frames stay smooth (ARGUED from the code by the review; the
  overview's rate during such a drag is owed).
- The review's open items: the round trip through candidates 14 and 10 with a changed dots' file; the
  overview's rate while Relief itself is dragged; Develop's peak memory against off in the same session
  (one session with Relief on measured 4.52 GB private); the exports' cost not re-measured by the review;
  a superseded build stopping (code read only).

**Re-checks after the change.**
- Off is candidate 14, byte for byte: `same.py` with round 3's `relief-exports` (`337a449f...`) against
  the base's (`538be522...`), four photographs, every format and range, the gain-map file, the view's
  overview, native region and stride 4: **52 of 52 identical** (`results/round3/same.json`). The control
  first: the new build at 0.05 makes 12 of the weevil's 13 files differ (`same-control-0.05.json`).
- The 100 % view equals the export at 1.00: the weevil, 2 048 px straddling the silhouette (x5888
  y2560), 0 codes, 0 pixels differ; the control, one planted code, is counted
  (`results/round3/view100-weevil.json`).
- Nothing here touches the per-edit path (from the diff: the save order, the key's lookup, which is a
  table search by address plus 256 samples, and the row's words), so the smoothness cells were not
  repeated.

**Tests (round 3).**

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-edit` | exit 0, 255 passed, 4 ignored; "Compiling strehl-edit" (5a4774a3d) |
| `cargo test --locked -p strehl-ui` | exit 0, 1 898 passed, 61 ignored; "Compiling strehl-ui" (5a4774a3d) |
| `cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 ("Checking"), at ca52e316a and again at 5a4774a3d |
| `cargo fmt -p strehl-edit -p strehl-ui -- --check` | exit 1 at ca52e316a's first check (layout), `cargo fmt` applied, then exit 0; at 5a4774a3d `cargo fmt` first, then exit 0 |
| The fail-first runs above | exit 101 each, as named |

## The picture

At 1.00 the build now gives the approved look on both crops the owner judged: the scarab within 2
codes on average and the harlequin within 3 (round 1: 9.2, visibly darker orange). The pits, the
cuticle between the scarab's ridges and the harlequin's velvet open as before. The trade is unchanged
in kind: the darkest body tones rise and show their noise, worst on the weevil's black scale band,
where black becomes a granular blue-grey. The ground stays black at full size. MEASURED unless marked.

**Against the approved picture** (`refpanel.py`, the screen-rest panels cut back to their 400 px
crops, one display transform; the build's "today" equals the panel's "today", 0 codes, the control):

| Crop | Round 2, codes from approved: mean / p95 / p99 | Round 1 | Change in stops p5 / p50 / p95: round 2 | Approved |
| --- | --- | --- | --- | --- |
| harlequin x6800 y3000 | 2.9 / 5 / 16 | 9.2 / 13 / 32 | -0.13 / -0.04 / +1.45 | -0.08 / 0.00 / +1.57 |
| scarab x6400 y3000 | 2.0 / 7 / 8 | 1.6 / 4 / 8 | -0.17 / +0.55 / +1.08 | -0.25 / +0.51 / +1.16 |

What is left, and why: one exposure factor of +0.045 stop would bring the harlequin crop to 2.0 codes;
one of -0.056 stop would bring the scarab to 1.8 (DERIVED, linear scaling). The two factors have
opposite signs, so no single held share matches both better: holding a brighter share lifts both
crops, which helps the harlequin and moves the scarab further away (round 1's measures: whole subject
11.0 / 1.8 codes, brighter half 9.2 / 1.6, brightest quarter on round 1's field 5.1 / 2.0). The
approved panels each held their own crop's mean light, which a product cannot do. By eye the approved
crop and the build's are hard to tell apart side by side (ARGUED; panels
[harlequin](relief/pictures/ref-harl-x6800-y3000-s400-today-approved-build1.00-build1.25-absdiffx8.png),
[scarab](relief/pictures/ref-scarab-x6400-y3000-s400-today-approved-build1.00-build1.25-absdiffx8.png):
today / approved / build 1.00 / build 1.25 / difference x8). The rest was not chased.

**Crops for the owner** (in [relief/pictures/owner/](relief/pictures/owner/)): the review's four places,
from round 2's build, native, one display transform (the SDR rendition's 16-bit sRGB codes rounded to
8 bits), today against Relief 1.00, origin and size in each name; the Web crops are at the owner's Web
size (2546 px) and the same places.

| Place | Full size | Web size |
| --- | --- | --- |
| Scarab, the approved place (best) | `scarab-full-owner-best-approved-place-x6400-y3000-s400-...` | `scarab-web-owner-best-approved-place-web-x1618-y707-s300-...` |
| Harlequin, the approved place (best) | `harl-full-owner-best-approved-place-x6800-y3000-s400-...` | `harl-web-owner-best-approved-place-web-x1700-y750-s300-...` |
| Weevil, the black band (worst) | `weevil-full-owner-worst-black-band-x2400-y3400-s400-...` | `weevil-web-owner-worst-black-band-web-x560-y820-s300-...` |
| Weevil, the jewel scales' gaps (worst in colour) | `weevil-full-owner-worst-scale-gaps-x5600-y800-s400-...` | `weevil-web-owner-worst-scale-gaps-web-x1404-y118-s300-...` |

Round 1's sixteen owner crops were removed: their worst places were not the worst tiles (below).

## The record corrected (the review's five points)

1. **The harlequin's gap.** Round 1 put it down to running the pyramid over the whole photograph. That
   was wrong: it was the hold, one exposure factor (the review, MEASURED). Holding the brightest
   quarter closes most of it (above).
2. **The worst crops.** Round 1's worst places were in the right regions but ranked 29th of 859
   (harlequin), 5th of 520 (scarab), 10th of 606 (weevil) and 2nd of 969 (moth) by its own measure on
   the review's renders. The owner crops are now the review's places, and the worst tiles of round 2's
   build are listed under the darks below.
3. **The view at fit.** Round 1 said the fit view (the overview) differs from the export by 0.7 to
   2.6 codes on average. By tenths of light it shows about half the darkest tenth's lift on the
   harlequin (0.30 stop in the overview against 0.65 in the export, round 2; round 1 0.28 / 0.57).
   The hover text now says to judge the darkest tones at 100 %.
4. **The Web-size ground.** Round 1 said every changed Web pixel near the subject is the subject's own
   edge. By the review's stricter rule (a Web pixel is ground when no subject pixel lies in its
   full-size footprint grown by 1 px) a few are ground and go from code 0 to code 1 (counts below).
5. **"About 90 ms".** That was the median of runs of the longest wait between frames after a drag.
   The worst runs held 136 ms (hover after opening) and 105 ms (after a drag) (review, from round 1's
   traces).

## What was built

| File | What |
| --- | --- |
| `crates/strehl-edit/src/relief.rs` | The operator (`llf`, a port of the research round's `llf.py`), the field (`field`: per photograph, neighbourhood stage and strength, on `pool`), the look (`relief`: the hold per recipe), `Relief::gain` (the ease and the ground's 1), `relief_want`, `ReliefFile` (keeps unknown fields), constants |
| `crates/strehl-edit/src/neighbourhood.rs` | `staged_for_finish`: the neighbourhood stage, then Relief per sample; with Relief off it returns `with_neighbourhood` and nothing else runs |
| `display-region.rs`, `image.rs`, `export.rs`, `export-preview.rs` | Every renderer: exports (all formats, SDR, HDR, gain map), the export preview, the whole SDR view, thumbnails, the Develop view's tiles and overview |
| `ground-spots.rs` | `GroundSpotsFile` keeps unknown fields |
| `recipe.rs` | `DevelopmentRecipe::relief` (`#[serde(skip)]`), validated `0..=1.25` |
| `crates/strehl-ui/src/develop-station.rs` | The Relief row under Glints, `DevelopIntent::SetRelief`; hover text |
| `edit-workspace.rs` | Relief's own file beside the edits and its save; the dots' save; `relief_want` when the editor's job changes |
| `edit-workspace.rs` and others (round 1) | Versions, recovery records, re-stacked runs, Archive export, repair carry, the agent's `set_relief` |
| `crates/strehl-cli/src/develop_cmd.rs` | `develop --relief <0..1.25>` (default 0) |
| `examples/relief-dump.rs` (round 2, the review's tool), `relief-exports.rs`, `relief-measure.rs`, `relief-llf.rs`, `relief-diag.rs` | Evidence tools; `RELIEF_EVIDENCE_HOLD_FROM` sets the hold for a comparison only |

New public interface: `strehl_edit::{RELIEF_RANGE, RELIEF_MAX, RELIEF_REFERENCE, MATTE_LIGHT,
EDGE_STOPS, HOLD_FROM, HOLD_TOLERANCE, RELIEF_FORMAT, ReliefFile, ReliefReport, relief_beta,
relief_path, relief_want}` and, hidden, `relief_gain`, `relief_llf`, `relief_builds`,
`relief_set_hold_from_for_evidence`. No environment switch in the product: Relief is off until a
photograph has it, and off runs the old code.

### How it works (round 2)

Two parts, as finish.md D4 says ("run once per (master, beta) ... cached; the preview multiplies by
it").

**The field**, per photograph, neighbourhood stage and strength:
1. The samples the finish develops (the master after heals, backdrop, glints and dots) give a log2 norm
   (the placement's: luminance floored at 0.0722 times the largest channel).
2. Its matte reads no part of the look: a sample whose light under the photograph's own placement (the
   default development) is over `MATTE_LIGHT` = 1e-3.
3. The operator, as `llf.py`: sigma 1 stop, alpha 1, beta = 1 - 0.4 x strength (0.6 at 1.00), sample
   levels every stop, levels to the coarsest, pyramids normalised by the matte (the ground filled from
   the subject), the residual remapped about the matte's median (a lattice of about a million points).
4. The field is the gain against the input the operator filtered: the sample's own level in the matte,
   the subject's smooth extension outside it. It is defined everywhere.
5. The field keeps its lattice points' staged samples and gains for the hold.
6. It is built on its own thread pool (every processor but two, `strehl-relief-<i>`), once, and
   remembered (eight fields, at most 640 MB). One caller builds; others wait and stop waiting when
   they are cancelled. The builder finishes even when its own caller stops waiting (a pan at 100 %
   must not throw a field away), unless the editor has since asked for another field of the same
   photograph (`relief_want`, called when the editor's development job changes): then it stops at its
   next step. An export's build is never stopped that way.

**The look**, per recipe, cheap:
7. The ease: the gain at a sample is `(field x k) ^ w`, where `w` rises smoothly from 0 at today's
   shown light 1e-3 to 1 at 4e-3 (`EDGE_STOPS` = 2), today's light being the SDR view's
   display-linear BT.709 luminance with Relief off. At or under 1e-3 the gain is exactly 1. The ease is
   applied where the sample is developed: per sample in the export, per texel in the view.
8. The hold: one exposure factor `k`, found by a secant in log space (3 to 4 iterations, to 0.1 %),
   so that the mean shown light over the subject's brightest quarter (the field's lattice points
   whose light today is at or over the 75th percentile of those over 1e-3) equals today's. It is
   remembered per field and recipe.

At a stride over 1 (the view zoomed out from 100 %) a texel takes the norm-weighted mean of the field
over its bin, and the ease reads the bin's mean sample. At 100 % that is the sample's own
gain, so the view is the export (below).

**The overview** (the 1 600 px picture the view shows while detail develops, and at fit where it is
enough) has its own field, built once per strength on that reduced picture, with its own hold. It shows
the general look right and less of the darkest tones' lift (correction 3).

**Departure 1, the eased matte.** The reference's hard matte multiplied a pixel just over 1e-3 by about
3.3 and left its neighbour just under it alone: blotches in the harlequin's black velvet and a lifted 1
to 3 px rim round the weevil (round 1's panels `cmp-harl-velvet-...` and `cmp-weevil-edge-...`). The
ease removes both. Its cost, as the review corrected it: across the ease the curve is steeper than the
gain alone, because the weight rises with each pixel's own noisy light. In the 1e-3 to 2e-3 band the
darks rise 0.23 to 0.32 stop and their log contrast (rms of log light less its 1 px blur, Relief over
today) by 1.53 to 1.83 times; in 2e-3 to 4e-3 they rise 0.80 to 1.42 stops with a log contrast gain of
1.33 to 1.72 (four photographs, 1.00; MEASURED, `darks.py`). So in the deepest tones the noise is not
only "noise that was hidden": the matte steepens the curve there. Kept, on the review's default: the
hard matte's blotches were worse. An ease on a smoothed light would remove the steepening (ARGUED;
not built).

**Departure 2, the hold over the brightest quarter.** The reference held its crop's mean light. Over
the whole subject the harlequin's orange sat 0.20 stop under the approved picture; over the brighter
half 0.17; over the brightest quarter the crop is within 3 codes (above).

**The operator** (VERIFIED in round 1, `llfcheck.py`; the operator is unchanged): on two real windows
the product's operator equals `llf.py` to 4e-6 stops at most. Its controls in `relief-tests.rs`: beta 1
returns the input to 1e-4 stops; the specification's synthetic step keeps the texture at 0.97 or more on
both sides, leaves a 3.00 stop step within 0.05, and its profile beside the step spans no more than 0.1
stop; a global gamma 0.5 read by the same measure gives 0.50 (the control).

## What moved against round 1 (MEASURED, `r1r2.py`, `bands.py`)

Full-size SDR renditions at 1.00 of round 1's build (`relief-measure-r2`), of this build with round 1's
hold (`RELIEF_EVIDENCE_HOLD_FROM=0.5`, "half") and of this build. "Today" is equal in round 1 and round
2 on all four, 0 codes (the control). Codes are 8-bit, the largest channel, over the subject.

| Photograph | The new field (half against round 1): mean / p99 / max codes | The hold (round 2 against half): mean / p99 / max | The hold by tenths of today's light, stops |
| --- | --- | --- | --- |
| scarab | 0 / 0 / 0 (byte for byte) | 1.1 / 4 / 5 | +0.03 to +0.08 |
| moth | 0.4 / 2 / 10 | 1.4 / 4 / 5 | +0.02 to +0.08 |
| weevil | 0.6 / 2 / 75 | 3.0 / 6 / 166 | +0.01 to +0.12 |
| harlequin | 3.0 / 16 / 68 | 2.6 / 5 / 38 | +0.05 to +0.11 |

- **The scarab** moves by the hold and nothing else: its recipe has no global edit, so the placement
  matte is the look's matte, and the new field reproduces round 1 bit for bit.
- **The harlequin** moves by more than the hold. Its look darkens the ground (Blacks -100): under the
  placement 11.7 % of the frame is ground over 1e-3 that today's look shows under it (`m-default`
  dump). The field's matte counts that ground as subject, so the pyramid sees the step to the ground
  and lifts the parts beside the silhouette less: by distance inside the outline, the lift with round
  1's hold is 0.05 to 0.13 stop smaller from 4 to 256 px inside, and within 0.02 stop at the outline
  and deeper. The worst 200 px
  window is the yellow leg crossing the ground at x6956 y569: round 1 lifted it 10 codes over today,
  round 2 leaves it 6 codes under today. No dark rim: the profiles fall smoothly from the outline in
  both builds ([panel](relief/pictures/r1r2-harl-full-x6956-y569-s200-today-r1-r2half-r2-absdiffx8.png),
  today / round 1 / half / round 2 / difference x8; overview
  [box 4](relief/pictures/look-harl-x5600-y0-w2400-h1600-box4-today-r1-r2.png)). It is the price of a
  matte that does not read the look: an unkeyed ground the look crushes is subject to the field. With a
  ground key the ground is 0 and counts as nothing. These "unkeyed harlequin" pictures (rounds 2 and
  3) come from the saved recipe, which has no key; the desktop seeds a measured ground key when it
  opens the harlequin, so what the owner sees there is keyed.
- **The moth and the weevil** move by less than a code on average from the field. The large single
  values are glints: white today, they take a pale colour when Relief lowers them under white (their
  own colour, clipped today). Of the weevil's 55 176 pixels white today, 10 606 take a cast of over 30
  codes at 1.00 (round 1: 14 984); [crop](relief/pictures/weevil-full-glint-colour-x6107-y2952-s200-today-round1-relief1.00-relief1.25.png),
  today / round 1 / round 2 1.00 / 1.25. ARGUED: at native size the white points read a little warmer.

## Off is candidate 14, byte for byte (MEASURED, `same.py`)

`relief-exports` built at the base (`538be522...`, `git archive f80dbdd37` with the one `RELIEF` line
removed) against round 2's (`c77cc2f7...`) at strength 0, `STREHL_GAIN_MAP=on`, the four photographs
with the owner's recipes: JPEG, PNG, 16-bit TIFF, SDR AVIF, HDR AVIF, the gain-map AVIF at full and
Web size, the owner's Web preset, the same as SDR TIFF, the recipe written back, and the Develop view's
overview, a 2 048 px native region and the whole photograph at stride 4. **52 of 52 files identical**
(`results/round2/same.json`). The control: the same comparison with the new build at 0.05 finds 12 of
the weevil's 13 files different (the recipe written back is the same, as it must be). The code path is
not entered: `field` returns `None` before any work at 0 and `staged_for_finish` returns
`with_neighbourhood` (test `off_enters_nothing`); in the view the per-texel branch is not taken.

## The ground (MEASURED, `ground.py`, controls first)

Controls: the metric on today against today counts 0; a +1 code patch planted on the ground is counted
in full (2 500 of 2 500 at full size and 900 of 900 at Web size on the scarab, moth and weevil; the
harlequin's ground is codes 1 to 12, so its code-0 control has 26 pixels and counts them).

At full size outside today's matte the gain is exactly 1, whatever the field holds there, so the
ground cannot change. That holds for a look that darkens what the field's matte counts as subject: the
test `the_ground_is_never_lifted` plants that case (an unkeyed ground under a darker look; more than
100 such pixels) and a one-code lift its measure must find.

| At 1.00 (1.25) | harlequin | scarab | moth | weevil |
| --- | --- | --- | --- | --- |
| Full SDR: pixels at code 0 today lit | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Full SDR: pixels outside the matte's margin changed | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Full HDR: pixels at 0 today lit | not written | 112 (128), all inside the matte, at most 0.40 (0.59) nits | not written | 0 (0) |
| Web SDR, strict rule: ground pixels at code 0 today lit | 12 (10), to code 1 | 0 (0) | 7 (14), to code 1 | 3 (5), to code 1 |
| their distance from the subject, full px | 4 to 7.6 | | 7.1 to 7.6 | 5 to 5.8 |
| Web HDR, strict rule: ground pixels at 0 today lit | 0 | 0 | 0 | 257 (344), at most 0.0022 nits |
| Any ground change beyond 18 px, SDR or HDR | 0 | 0 | 0 | 0 |

So by the strict rule the Web renditions lift a few ground pixels beside the silhouette from code 0 to
code 1 (0.03 % of white): spill from the subject's lifted dark rim through the resize and sharpening,
as in round 1 (14, 0, 6 and 3 at 1.00). Where: the harlequin's densest place is Web x954 y164, the
moth's x417 y1234 (1.25: x766 y1266), the weevil's x1636 y399 (1.25: x1781 y399). The scarab's 112
HDR pixels are saturated reds of non-positive luminance that today's HDR rendition shows black and
the SDR view shows coloured: an HDR defect of today that Relief reveals (round 1 found 108 to 109). In
coded files the coder decides these pixels: any change to the subject churns the ground (the review's
control, an exposure edit of +0.05, moved 5 369 ground pixels of the owner's Web file).

## The body's darks and their noise (MEASURED, `darks.py`, round 2's build at 1.00)

The worst place by the rise of fine noise (grey less its 1 px blur, rms codes) over the subject's
darkest fifth, per 400 px tile:

| Photograph | Worst tile | Fine noise today -> 1.00 (1.25) | Grey today -> 1.00 |
| --- | --- | --- | --- |
| harlequin | x3200 y800 | 3.17 -> 5.64 (6.40) | 5.7 -> 9.5 |
| scarab | x2800 y2400 | 0.94 -> 1.97 (2.29) | 5.4 -> 7.1 |
| moth | x1200 y5200 | 2.61 -> 3.92 (4.32) | 7.0 -> 10.1 |
| weevil | x2400 y3400 (the black band, an owner crop) | 1.75 -> 3.18 (3.63) | 9.7 -> 16.6 |

Blotches (1.5 to 6 px band) rise less: at most 7.8 -> 11.1 codes (harlequin x3400 y3000). Colour noise
rises most on the weevil's jewel scales (x5600 y800, 6.5 -> 11.6; an owner crop). The harlequin's worst
tile is a panel in [relief/pictures/](relief/pictures/)
(`harl-full-darks-fine-worst-x3200-y800-s400-...`). In plain words: the darkest body tones rise by a
quarter stop at the very bottom and by about one to one and a half stops just above it; where they
were black and grainless today (the weevil's band) they become a visible blue-grey grain.

## Halos and edges (MEASURED, `halos.py`; panels at 1.00 and 1.25)

- **The silhouette.** By distance inside the outline, the change rises from the outline and falls
  smoothly inward; the outermost pixel rises least (the ease): harlequin +0.25 / +0.93 / +0.97 stop at
  1, 2, 3 px, +0.79 at 8 px; weevil +0.15 / +0.67 / +0.85, +0.71 at 8 px. The outline's contrast (6 to
  10 px inside over 1 to 3 px inside) rises: harlequin 2.64 -> 2.89 stops, scarab 0.87 -> 1.47, moth
  0.98 -> 1.21, weevil 2.72 -> 3.08. The edge gets a little harder; no dark line in the edge panels
  (`relief-<tag>-full-edge-...`, remade from round 2's build; ARGUED by eye).
- **Glints.** Median change by rings round the 300 brightest groups, core / 2-4 / 4-8 / 8-16 / 16-32 /
  32-64 px: harlequin -0.19 / -0.19 / -0.17 / -0.15 / -0.12 / -0.01 (no ring); scarab -0.00 / -0.00 /
  +0.06 / +0.49 / +0.60 / +0.62 (the glint and 8 px round it keep today's light while the body rises);
  moth -0.04 / -0.11 / -0.07 / -0.01 / +0.04 / +0.15 (the 2 to 4 px ring 0.07 stop under the core,
  0.12 at 1.25); weevil -0.08 / +0.08 / +0.13 / +0.15 / +0.18 / +0.24. No ring is seen in the glint
  panels (`relief-<tag>-full-glint-...`; ARGUED by eye).
- **Reversals** (neighbours over a quarter stop apart that swap order): harlequin 0, moth 1 204, scarab
  14 276, weevil 26 076 at 1.00, at most 0.3 % of such pairs; saturated scales where luminance through
  the gamut step is not monotonic in the gain. None seen.
- **The maximum** stays 1.25: in the panels it adds a fifth to the lift and to the grain and breaks
  no picture.

## Where it runs; the view against the export

The gain multiplies the samples before the per-pixel development in every export (full and reduced,
every format, SDR and HDR, the gain-map file) and in every Develop render.

- **100 %** (MEASURED, `view100.py`): the Develop view's region against the export's SDR rendition, 2 048
  px regions straddling the silhouette (weevil x5888 y2560, harlequin x6400 y2560, half subject, half
  ground), 1.00 and 1.25: **0 codes, 0 pixels differ**. Control: one planted code is counted.
- **The overview** (MEASURED, `fit.py`, the 1 600 px overview with its own field against the export
  reduced to the same size): Relief adds a difference of 2.5 to 3.0 codes on average, p99 9 to 16. The
  darkest tenth's lift in the overview against the export: harlequin 0.30 / 0.65 stop, scarab 0.24 /
  0.30, moth 0.48 / 0.54, weevil 0.91 / 0.96. The middle tenths agree within 0.1 to 0.2 stop. The
  export is the truth; in the overview the darkest tones are under-lifted on the harlequin.
- **What the view shows at fit.** The overview is the view at fit only where it is enough. On the
  1 680 x 1 050 window of the cells the photograph at fit takes stride-4 detail (9 504 px over about
  1 270 screen px; the overview has 1 600), so once its tiles arrive the view at fit shows the full
  photograph's field, averaged over each 4 x 4 bin, and the overview is the stand-in until then
  (VERIFIED in code: `target_stride`, `overview_enough`). That is also why the full-size field is
  built when such a photograph opens (cost below). How far the stride-4 view is from the export
  reduced was not measured; the hover's advice (judge the darkest tones at 100 %) stands for both.

## Saved state and the rollback round trip (rule 56)

Relief never enters a recipe, a version payload, a recovery record, the activity file or a preset:
older builds read those strictly. It lives in `<name>.strehl-relief.json` beside
`<name>.strehl-edits.json` (`{"format": 1, "relief": 1.0}`), and beside a version payload or a
recovery record as `<id>.relief`. It is written and removed with the edits under the dust tool's rule:
only a file this session read or wrote is replaced or removed; a file this build cannot read is kept
byte for byte, Relief stays off and the control says why; Relief found without its edits file is held.

**The defect the review found, fixed for both files.** Round 1 read a Relief file with a field it did
not know and then rewrote it without that field on the next save of any edit; the dots' file
(`<name>.strehl-ground-spots.json`) was saved the same way. Now both files keep unknown fields
(`ReliefFile::extra`, `GroundSpotsFile::extra`), a file that already holds the value is left as it
is, and a rewrite of a new value carries the later fields (a file with later fields is kept with
Relief 0 or an empty list rather than removed). Tests, written first and seen to fail on round 1's save
code (exit 101: the file was rewritten without the field, "kept byte for byte" failed), then pass:
`a_later_field_in_relief_survives_every_save`, `a_later_field_in_the_dots_file_survives_every_save`
(`edit-relief-tests.rs`); in the engine, the files' round trips in `relief-tests.rs` and
`ground-spots-tests.rs`.

**When another program changes Relief's file while the photograph is open**, the save of the edits
stops (nothing is saved), the other file is kept, and the edits go to a recovery record. The words now
say: "Saving edits: Relief's file beside this photograph was changed by another program after the
photograph was opened. Nothing was saved and that file is kept as it is; your edits are kept for
recovery. Open another photograph and then this one again: your edits come back and are saved, with
your Relief, over the other program's file." Test
`relief_changed_by_another_program_says_why_and_what_to_do` drives the editor's own autosave to the
failure and then does what the words say: the edits and this Relief are saved. Relief's file is now
checked before the dots' file is written, so "nothing was saved" is true also when the same edit
changed the dots. (Round 2 fixed only that direction; round 3 checks both files before writing
either, above.)

**The round trip** (MEASURED, `rollback3.py`, `rollback3b.py`, `results/round2/rollback-*.json`): a
scratch copy of the scarab's run (it has the measured ground key, so its dots act), each desktop
headless with scratch `LOCALAPPDATA`, catalog, output and a dead-end capture settings file; every
process shut down through the helper and seen gone. The run was seeded with Relief 1.00 and two dots,
each file with `"later_field": "kept"`. This build (`2aa53118...`), then candidate 14 (`e55a9250...`),
this build, candidate 10, this build, candidate 7, this build. Each older build edited contrast, saved a
version and exported a JPEG; this build edited contrast and set a new strength.

| Step | Relief's file | Dots' file |
| --- | --- | --- |
| This build, contrast edit | byte for byte as it was | byte for byte as it was |
| This build, new strength (0.70, 1.25, 1.00, 0.85) | rewritten with `later_field` kept | as it was |
| Candidate 14 | untouched | **rewritten without `later_field`** (its own save, unchanged) |
| Candidate 10 (seeded again) | untouched | **rewritten without `later_field`** |
| Candidate 7 (seeded again) | untouched | untouched (it has no dust tool) |

Every older build opened the photograph without a warning, and this build read every older build's
edits back (contrast 0 -> 10 -> 20 -> 30) and its own Relief (0.70, 1.25, 1.00). So the Relief file is
safe across all three older builds. The dots' later fields are lost when candidate 14 or 10 saves
edits: that is those builds' own save code, which this build cannot change; from this build on, they
survive. Older builds' exports carry no Relief and say nothing of it (round 1 checked their pixels
against a render without Relief; not repeated).

**Treated as the other look controls:** undo and redo, reset by double-click, the Before view (always
without Relief), versions, recovery, re-stack and repair carry, Archive export, the agent's
`set_develop` (keeps Relief). **Not as the others:** a saved look (preset) never carries Relief; a
queued Start that survives a restart reads Relief from the photograph's file when its run begins, but
the frozen copy used when neither the editor nor the files can be read has none. There is no
copy-edits-between-photographs command in the desktop today.

## Cost and smoothness (rule 51)

### What round 1 cost (measured in the root's quiet window, 2026-12-15 15:42 to 15:52)

Round 1 rebuilt the full-size field after every edit with Relief on, because its matte and hold read
the recipe. Its cells (`results/timing/`, kept): exports +2.07 to +2.60 s and +1.27 to +1.84 GB on;
with Relief on, whole drag-final runs 3.1 s longer (11.7 s against 8.6 s), which round 1 read as the
100 % view's delay after an edit. About 1.5 s of that was the opening (its default cell's whole runs,
with no look edit, were 1.5 s longer too), so the delay after an edit was about 1.6 s (DERIVED). The
fit overview developed in 94 to 108 ms per edit against 17 to 23 ms off; after a drag, frames took 6
to 12 ms and the longest wait between frames was 88 ms as a median of runs, 105 and 136 ms in the
worst runs (correction 5).

### What round 2 changed

- A look edit with Relief on never rebuilds the field (test `a_look_edit_keeps_the_field`, which fails
  when the field's key reads the recipe). Per edit the build does the hold (about 2 million display
  samples on the full photograph's lattice, on Relief's pool) and, where it develops a subject texel,
  a second development of that texel (the ease needs today's light). Ground texels with gain 1 reuse
  today's.
- Only a change of the strength or of the neighbourhood stage (heals, backdrop, glints, dots: the
  field's input samples) builds a field; it is built on Relief's pool, every processor but two, so the
  UI thread and the presenter keep theirs. A superseded build stops at its next step.
- The tile worker no longer throws a field away on a pan: the builder finishes for the next tile.

### Round 2's cells

MEASURED on 2026-12-15 from 17:06, with `scripts-r2/run-timings.sh`. The root's idle line before each
cell ran from `idle_s=26,592 wow=0 cpu_load=2 time=17:06` to `idle_s=27,151 wow=0 cpu_load=1 time=17:15`
after the last; cpu_load was 0 to 15 % (every line in `results/round2/timing/runs.log`). No other lane
was building; another reviewer's script (`review-hold2`, a headless capture demo) was running throughout
at about 0.05 to 0.1 s of processor per 3 s (the load lines in the same log). No rig session. The host
has 32 logical processors. No cell was stopped and none is incomplete. Offscreen, 1 680 x 1 050, the
Develop route, a scratch copy of the harlequin's run, under the GPU lock (`smooth2.py`, round 1's
harness and scripts). Arms: B = candidate 14's packaged desktop; N0 = round 2's desktop without a Relief
file; N1 = round 2's desktop with Relief 1.00; R1 = round 1's desktop with Relief 1.00; R1t28 = R1 with
`RAYON_NUM_THREADS=28`. Medians over three runs each; all times in ms; every run's `result.json` is kept
(`results/round2/timing/`, summaries from `smoothsum2.py`). The desktop seeds the measured ground key
when it opens the harlequin (its log: "ground key: seeded on opening"), so in these cells its ground is
keyed, unlike the renders above.

**Hover after opening, zoom, pan** (the default script; order B N0 N1 N1 N0 B B N0 N1):

| Phase | Arm | Frame p50 / p95 / p99 | Worst frame, median / of all | Latency p95 / max | Longest interval, median / worst |
| --- | --- | --- | --- | --- | --- |
| hover | B | 0.60 / 1.12 / 1.38 | 1.76 / 1.85 | 17.1 / 36.2 | 38.0 / 38.1 |
| hover | N0 | 0.60 / 0.87 / 1.09 | 1.13 / 1.37 | 17.0 / 35.5 | 37.7 / 38.8 |
| hover | N1 | 0.62 / 1.03 / 1.18 | 1.22 / 1.49 | 17.1 / 18.0 | 18.6 / 20.6 |
| zoom | B | 0.65 / 1.24 / 2.29 | 2.29 / 2.38 | 15.2 / 15.5 | n/a |
| zoom | N0 | 0.64 / 1.21 / 2.41 | 2.41 / 2.55 | 15.2 / 15.7 | n/a |
| zoom | N1 | 0.71 / 2.04 / 3.21 | 3.21 / 4.16 | 15.3 / 15.3 | n/a |
| pan | B | 0.69 / 1.12 / 1.42 | 1.45 / 1.66 | 17.2 / 17.6 | 17.8 / 18.6 |
| pan | N0 | 0.69 / 1.00 / 1.43 | 1.52 / 1.64 | 17.0 / 17.6 | 17.5 / 18.0 |
| pan | N1 | 0.64 / 1.20 / 1.38 | 1.60 / 1.92 | 17.0 / 17.8 | 18.0 / 18.0 |

Round 1's N1 in the hover phase: worst frame 21 ms, latency maximum 83 ms, longest interval 90 ms
(136 ms in its worst run). Round 2's N1 hover is at the base's; the base's own runs show a 38 ms
interval in every run, so that is the harness's A/A, not Relief. The zoom with Relief on, when the
full-size field is being built on Relief's pool, has frames up to 3 to 4 ms against 2.3 to 2.6 (round
1: 23 to 43 ms in its drag cell's zoom).

**A drag of another look slider with Relief on** (zoom in, drag Exposure 240 moves over 2 s, then 6 s
still; order B N0 N1 N1 N0 B):

| Phase | Arm | Frame p50 / p95 / p99 | Worst frame, median / of all | Latency p95 / max | Longest interval, median / worst |
| --- | --- | --- | --- | --- | --- |
| zoom | B | 0.64 / 1.42 / 11.95 | 11.95 / 21.85 | 18.6 / 24.7 | n/a |
| zoom | N0 | 0.63 / 1.32 / 2.29 | 2.29 / 2.33 | 17.8 / 23.4 | n/a |
| zoom | N1 | 0.63 / 1.37 / 2.27 | 2.27 / 2.66 | 16.3 / 17.3 | n/a |
| drag | B | 0.85 / 1.23 / 1.81 | 2.37 / 2.68 | 17.2 / 18.0 | 18.5 / 18.7 |
| drag | N0 | 0.86 / 1.39 / 2.55 | 3.10 / 3.39 | 17.5 / 18.6 | 18.5 / 18.8 |
| drag | N1 | 0.71 / 1.51 / 2.24 | 2.67 / 3.37 | 17.0 / 18.5 | 19.3 / 19.4 |
| after the drag | B | 0.69 / 1.18 / 1.39 | 1.88 / 2.05 | 17.0 / 17.9 | 18.4 / 18.6 |
| after the drag | N0 | 0.65 / 1.11 / 1.30 | 1.49 / 1.67 | 16.8 / 18.1 | 18.2 / 18.2 |
| after the drag | N1 | 0.66 / 1.22 / 1.39 | 2.16 / 2.72 | 17.0 / 18.1 | 18.8 / 18.8 |

So with Relief on, the settle after the drag shows no wait between frames beyond the base's own A/A
spread (the longest interval 18.8 ms in both runs against 18.2 to 18.6; round 1: 88 ms median, 105 ms
worst; the worst frames 2.2 to 2.7 ms against round 1's 10.6 to 11.8). During the drag the longest
interval is 19.1 to 19.4 ms against 18.2 to 18.8: about half a millisecond over the base's spread, with
frames under 3.4 ms (round 1: 20.3 ms).

**The cause of round 1's stalls** (the review's test, round 1's build, the drag script, order R1 R1t28
R1t28 R1 R1 R1t28):

| Phase | Arm | Frame p50 / p95 / p99 | Worst frame, median / of all | Latency p95 / max | Longest interval, each run |
| --- | --- | --- | --- | --- | --- |
| drag | R1 | 0.96 / 2.61 / 3.37 | 3.50 / 4.49 | 17.4 / 20.5 | 19.8, 20.6, 21.1 |
| drag | R1t28 | 0.93 / 2.00 / 3.52 | 3.58 / 30.29 | 17.1 / 42.8 | 45.4, 45.7, 17.5 |
| after the drag | R1 | 0.68 / 6.09 / 8.83 | 11.00 / 13.53 | 20.8 / 92.8 | 75.2, 99.1, 116.4 |
| after the drag | R1t28 | 0.64 / 4.38 / 7.35 | 22.21 / 42.90 | 19.3 / 113.9 | 115.7, 73.9, 113.7 |

With four processors left free the waits after the drag stay near 0.1 s (74 to 116 ms) and the worst
frames get longer, not shorter. By the review's criterion the cause was not processor starvation: it
was the rebuilds themselves, each allocating and freeing 2 to 3 GB (memory churn, ARGUED from the
test; the test does not separate churn from other per-build work outside the threads). Round 2 removes
the rebuilds, which is the cure; the capped pool alone would not have been.

**How long until the 100 % view is final** (the drag-final script: zoom in, drag Exposure, then the
offscreen screenshot, which waits until the Develop view is settled with nothing pending; order N0 N1
N1 N0 N0 N1). Whole runs: N0 8.6 s (three runs, 8.6 each), N1 10.0 s (three, 10.0 each); round 1:
8.6 and 11.7. The traces show where the 1.4 s goes: the script starts 1.46 to 1.50 s later with Relief
on (at 3 461 to 3 478 ms against 1 975 to 2 048 ms after launch), because the harness waits for the
view to settle on opening, and from the script's start to the process's end N0 and N1 take the same
time to the 0.1 s the harness reports. So after an edit the 100 % view is final as soon as the base's,
within 0.1 s (DERIVED from those two figures; round 1: about 3.1 s later). The 1.4 s is the opening:
when a photograph with Relief opens, its full-size field is built once (on this window the view at fit
needs it, above), about 1.5 s on Relief's pool here. The overview shows the photograph meanwhile, and
the hover phase above shows the UI does not wait. That is the option's irreducible work, once per
photograph and strength.

**The overview's development per edit** (`final2.py`, round 1's probe: a headless desktop, the view at
zoom 4, four exposure edits through the agent; `last_development_ms` is the overview's development
time): N0 17.2 to 17.7 ms per edit; N1 28.8 to 36.4 (the first edit 36.4, then 28.8 to 30.2); round 1:
17 to 23 off, 94 to 108 on. So with Relief on the overview follows an edit about 34 times a second
against 57 off (round 1: about 10). **The target (the base's rate) is missed by about 12 ms per
edit.** Why (ARGUED from the work counted; the parts were not timed apart): the ease reads today's
light, so every subject texel is developed twice (on the harlequin about 45 % of the overview's 1.7
million texels), and the hold adds about 0.4 million display samples on the overview's lattice. Both
are per-edit work the look-free field cannot remove: the ease must know today's light to keep the
ground at 1 exactly.

**Exports** (`timing3.py`, round 1's cell with round 2's binaries; each run a fresh process; B = the
base build `538be522...`, N0 / N1 = round 2's `relief-exports` at 0 / 1.00; order B N0 N1 N1 N0 B B N0
N1; wall seconds of three runs and their median; peak private and working set, GB):

| Photograph, export | B | N0 | N1 | N1 against N0 |
| --- | --- | --- | --- | --- |
| harlequin, full TIFF | 0.78 1.63 0.78 (0.78); 1.02 / 1.02 | 0.77 0.97 0.82 (0.82); 1.02 / 1.02 | 2.94 3.15 2.88 (2.94); 2.42 / 2.41 | +2.12 s, +1.40 GB |
| harlequin, Web HDR AVIF | 1.74 1.70 1.74 (1.74); 1.59 / 1.59 | 1.74 1.71 1.75 (1.74); 1.59 / 1.59 | 3.92 3.92 3.93 (3.92); 2.51 / 2.51 | +2.18 s, +0.92 GB |
| scarab, full TIFF | 1.06 1.06 1.06 (1.06); 1.69 / 1.69 | 1.05 1.05 1.06 (1.05); 1.69 / 1.69 | 3.96 3.97 3.64 (3.96); 3.09 / 3.08 | +2.91 s, +1.40 GB |
| scarab, Web HDR AVIF | 1.60 1.63 1.62 (1.62); 2.26 / 2.26 | 1.61 1.55 1.65 (1.61); 2.26 / 2.26 | 4.26 4.22 4.18 (4.22); 3.09 / 3.08 | +2.61 s, +0.83 GB |

- A/A (B against B): 0.01 to 0.04 s, except one harlequin TIFF run of 1.63 s against 0.78 (an
  outlier; the medians are given). N0 lies within the base's spread and its peak memory equals the
  base's: off costs nothing.
- On, an export in a fresh process builds the field: +2.1 to +2.9 s (round 1: +2.1 to +2.6) and +0.8 to
  +1.4 GB (round 1: +1.3 to +1.8). The time is a little longer on the scarab (19 sample levels) than in
  round 1: the field is built on every processor but two, and every subject sample is developed twice
  (the ease). The memory is lower: the build no longer keeps the ease's plane or a copy of the log plane.
- In the desktop an export of the photograph being edited reuses the field the view built when the
  strength and stage are the same (the same key), so it does not pay the build again (ARGUED from the
  code; not timed).

## The control and its screenshots (VERIFIED by screenshot)

One row in Develop's Light section, under Glints, as Glints is drawn: the square slider with its
hairline track, "Relief", the number, a tick at 0 (the reset) and a second tick at 1.00. Beside it in
small grey: "off" and "SET 1.00", "the look you were shown" at 1.00, "darks lifted, light held"
elsewhere, or the held file's words. Its hover states the trade, that the brightest quarter's light is
held, and that the darkest tones are judged at 100 %. Round 1's screenshots are in
[relief/pictures/screens/](relief/pictures/screens/); round 2's build drew the same row and a settled
zoomed view (`round2-develop-relief-on-zoom-1680x1050.png`, offscreen through the helper, the
harlequin's run copy at 1.00).

## Tests and checks (MEASURED; env `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only)

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-ui --bin strehl-ui -- a_later_field relief_changed_by_another_program` on round 1's save code | exit 101, 3 failed (the fail-first runs: rewritten without the field; the words) |
| `cargo test --locked -p strehl-edit` | exit 0, 252 passed, 4 ignored, 22 targets; "Compiling strehl-edit" |
| `cargo test --locked -p strehl-ui` | exit 0, 1 896 passed, 61 ignored; "Compiling strehl-ui" |
| Mutation: `Relief::gain` without the ease and the ground's 1 | exit 101, `the_ground_is_never_lifted` fails ("pixel 8829"); restored |
| Mutation: the field's key reads the recipe | exit 101, `a_look_edit_keeps_the_field` fails ("a look edit rebuilt the field"); restored |
| `cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 ("Checking"), again after `cargo fmt` |
| `cargo fmt -p strehl-edit -p strehl-ui -- --check` | exit 1 at first (layout only, in the files round 2 touched), `cargo fmt` applied, then exit 0 |
| `cargo build --locked --release -p strehl-ui --bin strehl-ui` and the three examples | exit 0, hashes above |
| After the save-order change (Relief's file checked first): `cargo test --locked -p strehl-ui --bin strehl-ui -- relief ground_spots spots` | exit 0, 12 passed; "Compiling strehl-ui" |
| Then `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`; `cargo fmt -p strehl-edit -p strehl-ui -- --check` | exit 0 ("Checking"); exit 0 |

New tests in round 2: `a_look_edit_keeps_the_field`, `a_superseded_build_stops_and_a_wanted_one_finishes`,
the planted case and control in `the_ground_is_never_lifted`, the darker-look case in
`the_view_and_the_export_agree`, the later-field cases in both files' round trips, and the three UI
tests above. `strehl-cli` was not touched in round 2.

## The specification's acceptance lines (finish.md D4)

| Line | Status |
| --- | --- |
| Synthetic step control: profile flat to 0.1 stop | pass (test; the operator is unchanged) |
| Planted texture log gain at least 0.85 mid, 0.75 bright and glint at beta 0.6 | not run in the product; the operator equals `llf.py` to 4e-6 stops, on which the research round measured 0.88 / 0.78 / 0.76 (DERIVED) |
| The band beside the silhouette not above the picture's without Relief | pass at full size (gain 1 outside the matte); at Web size a few ground pixels reach code 1 (strict count above) |
| Ground exactly 0 | pass at full size, four photographs, SDR and HDR, 1.00 and 1.25; at Web size the strict count above |
| Run once per (master, beta), cached; the preview multiplies by it | built (round 2); see the cells for what each edit still costs |

## Not done, risks, questions

- **Not shown (code reading only):** a re-stack writes the Relief file beside the new run's edits; a
  queued Start reads the photograph's files when it runs, and its frozen queue copy carries no Relief.
  The product's re-stack from the captures was not run; round 3 replaced the master under the same name
  and let the desktop load it (above).
- **Owed:** the overview's rate while Relief itself is dragged; Develop's peak memory against off in the
  same session; a round trip through candidates 14 and 10 with a dots' file changed elsewhere.
- **Not built:** the specification's stand-in while Relief's own slider is dragged (a half-size gain
  upsampled). A drag of Relief itself builds a field per strength the view reaches (the overview's in
  about a tenth of a second, the full-size field for 100 % in the export's added time); superseded
  full-size builds stop.
- **The overview's rate:** with Relief on it develops in about 29 ms per edit against 17.5 off (the
  target was the base's rate; the cause is the ease's second development and the hold, above). Not
  closed.
- **Relief's file and the dots' file under older builds:** candidates 14 and 10 drop a later field
  from the dots' file when they save edits; nothing in this build can change that.
- **The planted-texture acceptance** was not re-measured on the product's field.
- **Unkeyed-ground dust:** on a ground without a key (harlequin, moth) a speck above the matte's light
  is subject to Relief and is brightened a little (the review: 4 pixels by up to 3 codes on the
  harlequin's top-left ground). Not addressed.
- **The harlequin's field** counts its unkeyed ground as subject (above). A ground key removes that.
  Question for the architect: keep the placement's light as the field's matte (my default: it reads no
  look, and with a key the ground counts as nothing), or give the field a ground measure of its own
  for unkeyed photographs.
- **HDR defect found, not Relief's:** the scarab's saturated reds of non-positive luminance are black in
  today's HDR rendition.
- Two words the review named on the row are unchanged: "darks lifted, light held" says the same at
  0.50 and 1.25, and a held slider still looks movable.

## Files and scratch

- Scripts: round 1's in [relief/scripts/](relief/scripts/); round 2's in
  [relief/scripts-r2/](relief/scripts-r2/): `rr.py`, `refpanel.py`, `ground.py`, `fit.py`, `crops.py`,
  `darks.py`, `halos.py`, `desk.py` (the review's, paths changed), `r1r2.py`, `bands.py`, `view100.py`,
  `same.py`, `rollback3.py`, `rollback3b.py`, `shot.py`, `rdesk.py`, and the timing cells
  `smooth2.py`, `smoothsum2.py`, `dragfinal.py`, `exportsum.py`, `timing3.py`, `final2.py`, the runners
  `dump-r1.sh`, `dump-r2.sh`, `run-timings.sh`, `load.ps1`, and `renders.py` (rule 58).
  Round 3's in [relief/scripts-r3/](relief/scripts-r3/): `stale3.py`, `stale3_cmp.py`, `desk.py`.
- Results: [relief/results/round2/](relief/results/round2/) and [relief/results/round3/](relief/results/round3/)
  (every file named above).
- Pictures: owner crops in [relief/pictures/owner/](relief/pictures/owner/); the edge, glint and
  reference panels `relief-<tag>-full-...` remade from round 2's build; the comparison panels named
  above.
- Scratch after round 3, kept for the review: `C:\strehl-scratch\impl\relief\r3\bin\` (round 3's
  desktop and four tools, and the base's `relief-exports-base.exe` `538be522...`, moved there from round
  1's folder because the off-identity check needs it), the scratch copies of the four masters and
  recipes in `C:\strehl-scratch\impl\relief\photos\` (2.7 GB), and the rounds' small logs in
  `C:\strehl-scratch\impl\relief\r2\` and `r3\` (under 1 MB each). Deleted, one folder at a time,
  after looking: round 1's binaries (`relief\bin`), round 2's (`r2\bin`), round 3's renders, run copies
  and staleness folder. Round 2's renders were deleted in round 2; their SHA-256 are in
  `results/round2/renders-sha256.txt`, and `scripts-r2/dump-r1.sh` and `dump-r2.sh` make them again
  with round 2's code (rule 58). The worktree's `target` was deleted at the end.
