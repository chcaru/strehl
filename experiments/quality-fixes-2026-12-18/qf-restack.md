# qf-restack: the published pictures stacked and exported again with candidate 20

Lane `qf-restack` of the quality fixes of 2026-12-18 (log entry Q1, with Q4 for the ladder arm). Brief:
the root's message of 2026-12-19. Work run from 00:40 to about 02:00 on 2026-12-19, the owner away
throughout (`idle.ps1` at every job start). Nothing in the library or among the published files was
changed: every fresh file is under `C:\strehl-scratch\impl\restack\<subject>\` for the owner to look at
first.

## In short

- Every fresh file has **no black pits** (published: 5 to 934 per file), and every re-stacked picture
  has **no zipper or pixel grid** at the boxes where the published ones had it (MEASURED, below).
- The green-gold scarab's **ground is still not black** in any fresh file: its recipe has no ground key,
  and the key can only be seeded by opening the photograph in the desktop's Develop (VERIFIED in code).
- **Worse, in the green-gold scarab's ladder arm only:** a band of bright green speckle along the edge
  of the specular stripe, plainly visible at T1, that neither the published nor the fresh 12-05 file has
  (`owner-pairs/ggs-ladder-speckle2-*`). The ladder arm does remove the pink-violet patch inside the
  white.
- The gain term changed one group's verdict in the five captures: plane 6 of the ladder (refused off,
  assembled on). Rendered off as well: no difference seen at the two places where the masters differ
  most.
- The Web size was not made: the command line has no resize or output sharpening (only the desktop's
  Export does). The fresh files lack the artist and copyright tags for the same reason.

## Build, inputs and method

- Build: candidate 20's package, `C:\strehl-scratch\impl\integration\c20\package\strehl-cli.exe`,
  `strehl 0.1.0-alpha.6 (desktop-0af176782e80c7dc)`, SHA-256 `5083d503142c08eb...` (as in
  `integration.md` section 13). Nothing was built; cargo was not run.
- Published files (VERIFIED: each file's SHA-256 equals the `photo_exports` record of a scratch copy of
  `projects.json`; `tables/published.txt`). `butterfly-result-HDR-2.avif` is the export the library
  records as `stack-1796648455445-2293-result-HDR.avif` (12-07 08:53; renamed on disk, same bytes).
- Recipes: each run's `result.strehl-edits.json`, copied to scratch. Every recipe's file time is before
  its published export (VERIFIED, `tables/recipes.txt`), so it is the recipe the file was made with.
  None holds a region with a source range, so the desktop would pass no `--region-recipe`. Backdrops:
  green scarab `ground` key (seeded), weevil and dragonfly `dark` key; green-gold scarab, butterfly,
  harlequin, lycorma none.
- Render settings: every published run records the desktop's defaults in `projects.json` (Catmull-Rom,
  safe detail, lateral colour on and refined, rebuild refused, in-focus alignment, highlight fallback,
  carry glints, ground key; no exposure, gate or confidence map). The renders used the integration's
  `gate` environment for a four-shot capture (`render20.py`): those defaults, a private
  `STREHL_CACHE_DIR`, a scratch `LOCALAPPDATA`, and the round's limits `STREHL_DECODE_THREADS=4`,
  `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`. Script: `qf-restack/scripts/restack.py`;
  ledger: `tables/ledger.txt`.
- Exports: `strehl-cli develop <master> --recipe <recipe> --hdr --color-space rec2020 --quality 100
  --speed <s> --out <file>`, with the speed each published HDR file was written with (green-gold scarab
  and butterfly 2; green scarab, weevil and dragonfly 0). The owner's presets as they stand; none of the
  log's proposed preset changes.
- Machine rules: a queue ticket and `gpu.lock` for every render and export, 27 GB available to start a
  render and 12 GB an export, `idle_s` of 300 or more and `wow=0` at each start, a watchdog at 10 GB and
  on the owner's return (never triggered). Every capture's listing (name, size, time) was equal before
  and after its render; each master's listing equal before and after its export.

## Alignment isolation: the `STREHL_WARPMAP` route failed its control

The brief asked for alignment isolated by `STREHL_WARPMAP`. The first render made the map with `strehl
align <capture> --out <scratch map>` (member-1 plane list, the render's own environment) and stacked
with `STREHL_WARPMAP` naming it. The control was the ladder capture, whose candidate 20 master is known
(`6816d8d2...`, integration step 3, `s3-ladder-default`, same environment, the render solving its own
alignment). Result: exit 0, master `f500cc48...`, **not equal** (MEASURED). Cause (VERIFIED from the
logs,
`evidence/warpmap-route/`): `strehl align` solves the ordinary map (held-out error 3.09 px), while the
render's own solve runs the in-focus solve and chooses its map by the census (0.414 against 0.419 px).
That master was deleted.

Every render after it solved its own alignment, as the desktop's does; the solve writes its maps only
into the private `STREHL_CACHE_DIR` in scratch (both maps were found there and kept with each render's
work folder), and each capture's listing was unchanged. The rerun of the ladder gave `6816d8d2...`:
**equal** to candidate 20's own render (MEASURED). So the fresh masters are what candidate 20's desktop
would make from these captures, apart from scheduling-only limits. Where a second arm of the same stack
is needed, `MAP_FROM=` names that render's own cached map through `STREHL_WARPMAP`.

## The renders (MEASURED; `tables/ledger.txt`, logs in each subject folder)

| Subject | Capture (`D:\StrehlCaptures`) | Planes | Exit | Master SHA-256 | Lowest available GB |
| --- | --- | --- | --- | --- | --- |
| green-gold scarab | `stack-1796516720085-650` (12-05) | 135 | 0 | `3e15e96f0d2c5e6d...` | 20.2 |
| green-gold scarab, ladder | `stack-1796555766941-2293` (12-06) | 135 | 0 | `6816d8d2b1a51015...` | 18.7 |
| green scarab | `stack-1796268703331-23913` | 182 | 0 | `af2f8af5f5405132...` | 19.6 |
| glitter weevil | `stack-1795460665629-8651` | 199 | 0 | `20206763fa66fb21...` | 20.3 |
| dragonfly | `stack-1795713444768-14989` | 151 | 0 | `754588422a1482eb...` | 19.2 |

The butterfly was not re-stacked (Q1: its master of 12-07 was stacked after site lift); its HDR file was
exported again from the owner's master, read only.

## Published against fresh (MEASURED)

Counters from the hunt's review (`reviews/qh-atlas/scripts/`), copied unchanged into
`qf-restack/scripts/`.
Pits: `pits.py` (every ring pixel over 0.25 of reference white, core under 0.002). Zipper: `zippeak.py`
on the linear masters (the published file's master is the owner's run's `master.tiff`). Ground: four 256
px corners (`corners.py`, the review's `ground-exports.py` on decoded codes). Regression: `regress.py`,
old master against fresh, per 256 px tile.

**Controls, run first.** Pits: a planted 9 px pit inside a glint is found (1 pit, 9 px) and a dark line
open to the ground is not; the harlequin and lycorma published files read 0 (they have no saturated blue
glints).
Zipper: a texture reads x 0.64; with a 1 % column alternation x 8.60; the same blurred x 8.64 (a blur
does not hide it); the texture blurred alone 0.54 (a blur makes no peak). Corners: an all-zero block
reads 0.000 nits and 1.00 zero, a block at PQ code 60 reads 0.087 nits; the owner's keyed files read
0.000. Regression: a blurred tile is flagged at 0.19x, added blue noise at 6.43x. All as the review
recorded them (`tables/controls.txt`).

**How each can be fooled.** Pits: a real dark pore inside a glint is counted; a pit touching dark ground
is missed. Zipper: a real thin diagonal structure reads high (the harlequin's hair). Corners: subject or
glow in a corner reads high (the butterfly's top right corner). Regression: recovered highlights read as
more fine band (upward), so a loss inside a highlight tile is missed; a changed framing moves every
ratio.

| Picture | Pits published -> fresh (count / pixels) | Zipper box, x / y published -> fresh | Ground corners, nits |
| --- | --- | --- | --- |
| green-gold scarab | 5 / 10 -> 0 / 0; ladder 0 / 0 | (4950,4600): 9.76 / 2.52 -> 0.95 / 0.94; ladder 1.00 / 1.18 | 0.0065-0.0078 -> 0.0053-0.0067; ladder 0.0052-0.0068 |
| green scarab | 934 / 1122 -> 0 / 0 | (6976,3136): 1.64 / 3.06 -> 0.84 / 1.21; glint (5170,2100): 2.88 / 4.84 -> 1.96 / 3.96 | 0 -> 0 (keyed) |
| glitter weevil | 417 / 474 -> 0 / 0 | (6464,2368): 3.75 / 3.38 -> 0.85 / 0.83 | 0 -> 0 (keyed) |
| dragonfly | 18 / 24 -> 0 / 0 | (6420,1590): 25.79 / 15.69 -> 1.36 / 1.34 | 0 -> 0 (keyed) |
| butterfly (export again) | 79 / 230 -> 0 / 0 | not measured (same master) | 0.0138-1.894 -> the same (unkeyed) |
| harlequin, lycorma (published only) | 0 / 0 (control) | not measured | 0.0156-0.0225; 0.0341-0.0579 |

Regression, old master against fresh (lit tiles softer / dark tiles noisier / colour speckle up):

| Picture | Lit tiles | Softer | Noisier dark | Speckle | Read |
| --- | --- | --- | --- | --- | --- |
| green-gold scarab | 110 | 0 | 0 | 17 | dark tiles at level 0.0000 to 0.009; seen at T2: the fresh bright edge lost its zipper speckle, the ground looks the same (`crops/ggs-speckle-master-old-vs-fresh-*`) |
| green scarab | 81 | 0 | 90 | 146 | the glow beside the rim narrowed and its grid went (`crops/gs-speckle-master-old-vs-fresh-*`, T2); a few dark pixels sit on the very rim at +4 stops in the fresh master |
| glitter weevil | 133 | 0 | 0 | 0 | |
| dragonfly | 19 | 0 | 29 | 47 | the clipped white glow became cyan with structure (the review's reading of the same tiles) |
| ladder against the 12-05 fresh master | 111 | 2 | 10 | 21 | another capture: framing shifted by about 10 px; the softer tile (5120,4608) lost the zipper; the speckle tiles hold the green speckle band below |

The numbers for the four re-stacks equal or nearly equal the review's candidate 19 renders of the same
captures (for example the green scarab's 90 and 146 tiles, the weevil's zipper 0.85 / 0.83); the
dragonfly's x reads 1.36 against candidate 19's 1.39.

## What improved, picture by picture (crops seen with my own eyes)

- **Butterfly** (export again): the black cores in the blue glints are gone (79 pits to 0; the largest,
  a blue scale at (6219,1659), is blue all through). Elsewhere no difference: the same master and
  recipe.
- **Green-gold scarab** (re-stack): the column zipper along the bright green band is gone (9.76 to
  0.95). The pink-violet patch inside the white specular at (4849,4809) stays: the master still holds a
  neutral plateau at 6.725 with 196 px whose green is under 0.85 of red and blue
  (`tables/patchvals-ggs.txt`), as the review found on candidate 19. The ground is not keyed (0.005 to
  0.007 nits).
- **Green-gold scarab, ladder arm** (Q4): the plateau is gone (peak 39.8, 20 px under the green test
  against 196) and the specular reads white-green. **Worse:** a band of bright green speckle along the
  right edge of the stripe at (5376-5632, 4736-4992) and beside the leg at (5120-5376, 4608), visible at
  T1; not in either 12-05 file. Cause not tested (a guess: the shorter rung's noisier samples used at
  partly pinned sites; ARGUED at most). Whether the ladder arm is worth publishing is the owner's call
  after looking.
- **Green scarab** (re-stack): the black pixels sprinkled through the blue rims are gone (934 pits to
  0); the pixel grid and the red and green dots in the yellow glints are gone; the glints are crisper.
  The ground stays black (keyed).
- **Glitter weevil** (re-stack): the black pixels in the blue scales are gone (417 to 0); the colour
  checker on the scales is gone. The recipe's two heals at about (5633,1503) still land on the same
  place (crop `gw-heal-*`: identical). The ground stays black.
- **Dragonfly** (re-stack): the pixel grid in the blue glow is gone (25.8 to 1.36); the clipped white
  glow of the brightest glints became cyan with visible structure, so the brightest glints look
  different (less white and yellow, more cyan in the overview): the owner should judge that change, not
  only the grid. A few red dots appear near the glow's lower edge in the fresh crop (`dfly-grid-*`),
  where the published file had blue and green ones; small.

## The group check: the gain term (MEASURED)

**The renders' own counts** (the main pass's `four-shot groups` line in each `render.log`; candidate 20,
gain term on by default):

| Stack | Groups | Assembled from four shots | Rebuilt from measured positions | Folded as one shot | Refused |
| --- | --- | --- | --- | --- | --- |
| green-gold scarab | 135 | 135 | 0 | 0 | 0 |
| green-gold scarab, ladder | 135 | 133 | 2 | 0 | 2 (witness tiles disagree locally) |
| green scarab | 182 | 182 | 0 | 0 | 0 |
| glitter weevil | 199 | 199 | 0 | 0 | 0 |
| dragonfly | 151 | 151 | 0 | 0 | 0 |

**Which verdicts depend on the gain term.** `strehl pixel-shift <capture> --json` (CPU only,
`STREHL_GPU_FOLD=off`, private cache) with `STREHL_GROUP_CHECK_GAIN=off` and `on` over each capture,
compared group by group with the gate lane's `verdicts.py` (`tables/gainterm-verdicts.txt`). Its counts
agree with the renders' (the ladder: 133 pass and 2 local disagreements, as rendered).

| Capture | Off | On | Changed |
| --- | --- | --- | --- |
| green-gold scarab | 135 pass | 135 pass | 0 |
| ladder | 132 pass, 1 offsets do not cover the four parities, 2 disagree locally | 133 pass, 2 disagree locally | plane 6 (gains 1.11 / 1.13 / 1.10: its light changed by about 11 %) |
| green scarab | 182 pass | 182 pass | 0 |
| glitter weevil | 199 pass | 199 pass | 0 |
| dragonfly | 151 pass | 151 pass | 0 |

The butterfly was not re-stacked; lane `qf-gate` measured its capture: no verdict changed. On groups
that pass in both arms the members' structure moved by -0.0006 to +0.044 (median 0.0000): the gain term
lowered a structure value slightly on four captures, by at most 0.0006, where the gate lane had seen
none lowered.

**The ladder with the gain term off.** Rendered once more with `STREHL_GROUP_CHECK_GAIN=off`, the same
procedure (exit 0, master `19c3ea3d9743d640...`, the same prefix as the hunt's candidate 19 render of
this capture, so off reproduces candidate 19 here too). Its main pass: 132 assembled, 2 rebuilt, **1
folded as one shot** (plane 6), against the on render's 133, 2, 0. Both renders solved identical
alignment maps (SHA-256 equal), so the gain term is the only difference. `scripts/diffplace.py`
(control: a master against itself reads 0 pixels
differing): 98.7 % of pixels differ, by a median of 0.015 % of the block's level over lit 64 px blocks,
at most 2.1 % (blocks (5440,1152) and (6912,2432); `tables/gainterm-ladder-diffplace.txt`). Native crops
of those two places, off left and on right (`crops/gainterm-ladder-off-vs-on-master-*`, linear masters
through
T1): no difference I can see. So the gain term's one change of verdict here is real in the counts and
not visible in the picture at those places. Whether the one-shot plane shows grain elsewhere at its own
focus was not searched beyond the two largest differences.

## The ground key (VERIFIED by reading the code; nothing run)

The key Develop seeds on opening is made by `seed_ground_key` (`crates/strehl-ui/src/edit-workspace.rs`
1601), which calls `strehl_edit::measure_ground_key_with` and is called only from the desktop's loader
(lines 515 and 523; line 619 is Develop's own key button). The command line never calls
`measure_ground_key*`: `develop_cmd.rs` reads the recipe as saved and passes it to the export (lines
64-70). The only other callers are two cargo examples (`spot-export.rs`, `ground-key-review.rs`), which
would need a build, and no cargo was allowed. So the seeded key cannot be applied without a desktop, and
no desktop was started. Keyed and unkeyed exports of the harlequin, lycorma, green-gold scarab and
butterfly were therefore not made.

For the owner, two lines: open each of the harlequin, lycorma, green-gold scarab and butterfly in
Develop, check that the ground key is on and the ground black at +4 stops, and change one thing and back
so the seeded key is saved. Then export with both presets (for the green-gold scarab and butterfly, from
the re-stacked master once it is in the library).

## Pairs for the owner (rule 57)

`qf-restack/owner-pairs/` with `captions.txt`: for each picture the places the atlas named, one place of
typical fine detail chosen by rule before any fresh file existed (`scripts/typical.py`,
`tables/typical-places.txt`; two earlier versions of the rule were changed before any fresh file
existed, as its header says), and one overview shrunk eight times (orientation only, JPEG). The display
transforms are the review's (`rv.py`); every panel of a file uses the same one; origin and size are in
each name. All crops seen.

## Not done, and why

- The Web size: no command-line path (develop has no resize or output sharpening; the hunt's `web.py` is
  an emulation without the AV1 step and is not a file to publish). The owner exports it from the
  desktop.
- The ground key (above): desktop only.
- The artist and copyright tags: the command line does not write them.
- Older files of the same subjects (green scarab HDR of 12-02, weevil HDR and HDR (2), butterfly HDR of
  12-06): the fresh files stand in for the newest published file of each; HDR (2) of the weevil is
  another capture.
- The cause of the ladder arm's green speckle: not investigated (out of this lane's scope).

## Kept and deleted

- Kept for the owner, `C:\strehl-scratch\impl\restack\` (3.7 GB): five `master.tiff` (723 MB each: the
  four re-stacks and the ladder), six HDR files (22 to 79 MB), a `README.txt` in each folder (what the
  file stands in for, the stack, the recipe, the preset, the build, what to look at), and for the
  re-stacks `render.log` and `result.four-shot-groups.json`.
- Deleted: every render's cache and `result.tiff`, the decoded `.npy` files (4.6 GB), the first
  (failed-route) ladder master and the gain-off ladder master (after its crops). Kept in scratch until
  the root's word: `C:\strehl-scratch\impl\qf-restack\` (49 MB: scripts, tables, logs, the solved maps,
  the `pixel-shift` reports).
- In git (8 MB): this record, `qf-restack/owner-pairs/` (24 files and `captions.txt`),
  `qf-restack/crops/` (master crops behind the regression and gain-term readings), `qf-restack/scripts/`
  (the runner, the batch files, the review's counters copied unchanged, `typical.py`, `diffplace.py`,
  `corners.py`, `pairs.py`), `qf-restack/tables/` (ledger, controls, measures, `pixel-shift` reports),
  `qf-restack/evidence/`.
- No key-holding file was opened. Under `%LOCALAPPDATA%\strehl` only `develop-presets.json`,
  `export-presets.json` and `projects.json` were copied to scratch and read there. No desktop was
  started.
