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

## The replacement (the root's message of 2026-12-19, about 03:00)

The root relayed the owner's yes to replacing, through the installed Strehl, the masters and exports of
the green scarab, the glitter weevil and the green-gold scarab (12-05 capture), and the butterfly's
exports. **Nothing was replaced.** The installed desktop was never started; no file of the owner's
library, settings or published folder was written. Two of the brief's own conditions stop it, found
before anything was written:

**1. Opening the green-gold scarab or the butterfly seeds a ground key, and the export uses it (VERIFIED
in code, MEASURED on copies).** `edit-workspace.rs` lines 510-523: a photograph whose recipe has no
`backdrop` and no `ground_key_seeded` is loaded through `seed_ground_key`. `start_export_batch`
(`app-develop.rs` 1897) exports the editor's in-memory recipe (`freeze_export_job`), seeded key
included; "Export again" does the same. A scratch test instance (candidate 20's package, headless, a
scratch catalog and `LOCALAPPDATA`, no capture settings) opened copies of the two run folders: "ground
key: seeded on opening ... background 61.2 % of the frame" (green-gold scarab) and "10.0 %" (butterfly);
the snapshots' recipe held `backdrop` `ground` and `ground_key_seeded: true`. The copies' edits files
were not written (SHA-256 unchanged). So neither picture can be exported through the desktop without its
recipe
changing: by the brief, **both are skipped**. The green-gold scarab is not re-stacked either, since its
export could not follow (no project left half done).

**2. A desktop re-stack takes this PC under the 10 GB stop within 30 s (MEASURED).** A rehearsal on a
copy of the green scarab's run (the same package build as the installed one, headless, scratch catalog,
presets and `LOCALAPPDATA`; the RAWs read from `D:\StrehlCaptures`, listing unchanged): `select_stack`,
then `start_stack` under the render lock with 29.9 GB available, the owner away (`idle_s` 64,130).
Available memory fell to 9.4 GB at 29 s; the watchdog asked `cancel_stack` and the render stopped
cleanly ("Cancelled", 32.8 s). The desktop renders with the stack's recorded 32 workers
(`RAYON_NUM_THREADS` and `STREHL_PYRAMID_WORKERS` 32) and the engine's default decode threads and
read-ahead, unlike this lane's renders (4 / 2048 MB / 2); the hunt's atlas saw the same (45 GB private,
3.7 GB available at 59 s). So the green scarab and weevil re-stacks cannot run through the desktop
within the round's 10 GB rule, and no export without them was asked for. **Both are skipped.**

Also learnt, for whoever does this next (VERIFIED in code): `queue_stack` carries **no** recipe into the
new run (`queue_stack_with(id, None)`); only the idle Start (`start_stack` with the stack's photograph
open, `start_edits`) writes the open photograph's edits beside the new run. A re-stack writes a new run
folder (`create_job_directory`) and never overwrites the old master. Exports never overwrite: a taken
name gets " (2)", " (3)" (`available_path`), so the new green scarab files would be
`green-scarab-result-HDR (2).avif` and `green-scarab-result-Web (2).avif` (the `-2` name template is
keyed to the old run's path), the weevil's `glitter-weevil-result-HDR (4).avif` and
`glitter-weevil-result-Web (5).avif`, beside the old ones. The desktop asks the engine for deflate, so a
new master's SHA-256 could differ from this lane's uncompressed master with equal pixels; the check
compares pixels (corrected later: the desktop's master came out uncompressed, as this lane's did). A GUI
session (`--agent`) refuses the control interface's `shutdown`; a headless one refuses the owner's
`projects.json` ("Use a separate headless catalog").

**What was done.** Snapshot (`C:\strehl-scratch\impl\qf-restack\live\state-before\`): scratch copies of
`projects.json` (SHA-256 `371d6ec9...`), `develop-presets.json` and `export-presets.json`; for each of
the four projects the listing of its run folders and capture folder and the SHA-256 of its newest
master, edits and every export on disk (`tables/replacement-snapshot.json`). Backup, copies verified by
SHA-256, 3.1 GB:
`C:\strehl-scratch\impl\restack\published-backup\<subject>\` with each newest master, its
`result.strehl-edits.json` and 14 exports (green scarab 4, weevil 6, green-gold scarab 2, butterfly 2
including `butterfly-result-HDR-2.avif`). After the tests: the owner's `projects.json` and
`export-presets.json` hashes unchanged; every run folder and capture folder listing of the four projects
equal to the snapshot. The two test instances were shut down through the control interface; the
rehearsal's partial run folder and every copy were deleted. The owner's receiver (`--capture-receiver`)
ran throughout and still runs; no other Strehl desktop was open.

**For the root to decide.** (a) The green-gold scarab and the butterfly: either the owner accepts the
seeded key (a recipe change, and the ground goes black), or they stay as they are. (b) The green scarab
and the weevil: a desktop re-stack needs the stop rule lowered for these renders (for example the 5 GB
stop the root used under its quiet flag, with no other lane rendering), or the stack's worker count
lowered (a setting the owner sees). Scripts: `scripts/drive.py`, `backup.py`, `seedtest.py`,
`mincatalog.py`; ledger `tables/replace-ledger.txt`.

### The root's decisions, carried out (2026-12-19, 03:21 to about 03:40)

**(b) Green scarab and glitter weevil, with a 5 GB stop: nothing replaced.** The root's quiet flag was
up; no `cargo` or `rustc` ran, no `gpu.lock` existed, 34.0 GB were available and `idle_s` was 64,314.
The installed desktop (`desktop-0af176782e80c7dc`) was started through the control helper as a native
window with its agent mailbox and the owner's own catalog (`--gui --catalog`), only the receiver running
before it. The green scarab (stack 77) was opened (`select_stack`): its recipe in the desktop equalled
the saved file (the only differences were the same single-precision numbers written longer).
`start_stack` under the render lock (33.0 GB available): "Stack saved" in 73 s, lowest available 10.7
GB, no stop. The new run `strehl-1797679372537-32704-0` holds the master, the result and the carried
recipe.

**The new master is not the reviewed one (MEASURED, `scripts/samepixels.py`; control: a master against
itself reads equal, one sample nudged by one ulp reads 1 different).** Both are uncompressed float TIFFs
of the same size; 57,261,254 samples differ, by up to 0.086. Cause (VERIFIED from the two logs,
`evidence/replacement-gs/`): the optical restoration's cutoffs. Neither render can measure the
diffraction cutoff on this stack, so each takes a STORED fit: this lane's render, with its private
cache, took the fit seeded from the owner's render log of the harlequin's capture (R/G/B 0.685 / 0.768 /
0.884); the desktop, with the owner's shared engine cache, took the fit measured on the butterfly's
capture of 12-06 (0.781 / 0.876 / 1.008), so the restoration target (0.53 against 0.47 px) and every
restored pixel differ. Alignment, group checks, highlight fusion and the gamut knee agree in their
summary lines. This is the class of log entry Q16 (a restoration cutoff that moves between renders; lane
`qf-cutoff`, off by default).

By the brief the picture was skipped: the old master was never touched (SHA-256 still `13fb338f...`);
the desktop was closed through its own window close (`CloseMainWindow` on the process it was started as;
it exited); then the owner's `projects.json` was put back from the snapshot (SHA-256 `371d6ec9...`
again; the desktop's version, which listed the new run and re-wrote every entry in today's form, is kept
in scratch as `live/projects-after-gs.json`). Left as they are, not deleted: the new run folder
`C:\Users\chris\Pictures\Strehl\strehl-1797679372537-32704-0` (789 MB, now not in the library), the
engine cache entries this render added under the owner's `warpmaps` folder, and three state files the
desktop re-wrote that this lane may not open (`activities.json` 03:24, `capture-lens-memory.json` at the
launch
03:22, `depth-signatures.json` 03:24; names, sizes and times only). After it: every run and capture
folder of the four projects equal to the snapshot; no file in the published folder changed; the receiver
still runs. No export was made.

**The weevil was not attempted.** Its reviewed render also took a STORED cutoff fit seeded from a render
log (`stack-1795433406862-8651`, 0.692 / 0.776 / 0.893), so the desktop would take the store's fit and
differ in the same way (ARGUED, not run); a second render would only leave a second run folder to undo.

So a desktop re-stack cannot match a master reviewed outside the owner's cache while the stored fit
depends on the cache's history. Two ways on, for the root: review the desktop's own masters (render into
the library, compare those against the published files as this lane did, and export after that review),
or wait for the `qf-cutoff` fix to make the cutoff independent of the store.

**(a) The seeded ground key: evidence for the owner, from scratch copies only.** The key was measured by
a scratch test desktop on a copy of each master (green-gold scarab: the re-stacked 12-05 master,
"background 59.6 % of the frame, pedestal 0.000061, threshold 0.000162"; butterfly: the owner's 12-07
master, "10.0 %, pedestal 0.000562, threshold 0.001085"). The seeded recipe differs from the saved one
in these fields only: `backdrop` (`key` "ground", `pedestal`, `threshold`, `softness` 1.0) and
`ground_key_seeded` (true); nothing else (field by field against each saved file). Exports with the key:
`strehl-cli develop` with that recipe at the HDR preset's speed 2 (`scripts/b6.txt`; the unkeyed
butterfly made again from the copy is byte for byte the earlier one, SHA-256 `b37a5c16...`, a control
that the copy and the command are the same).

| Picture | Ground corners, no key -> key (nits, share all-zero) | Collar (`collar.py`, the strongest 128 px blocks) |
| --- | --- | --- |
| green-gold scarab | 0.0053-0.0067, 0.00 -> 0.0000, 1.00 in all four | cut light 0.003-0.009 nits; not visible at +4 stops at the worst place |
| butterfly | bottom 0.014 / 0.018 -> 0.000 (1.00 zero); top left 0.064 -> 0.039 (0.95 zero; glow there) | cut light about 0.010 nits; a grey band 10-20 px wide round every hair, hard-edged, plain at +4 stops, not seen at T1 |

`collar.py` control: a glow cut hard at 40 px scores 1.40, the same glow faded smoothly 0.03. Pairs:
`owner-pairs/key-*` (left without the key, right with it), captions in `captions.txt`. Nothing was
written for these two pictures in the library.

### The root's second word: the desktop's masters become the candidates (2026-12-19, 03:34 to 03:40)

**Glitter weevil, re-stacked and not exported (MEASURED).** The same way as the green scarab: the
installed desktop through its control interface (a fresh session file), `select_stack` 68 (the recipe in
the desktop equal to the saved file field by field), `start_stack` under the render lock with 32.9 GB
available and the owner away (`idle_s` 65,071): "Stack saved" in about 60 s, lowest available 16.3 GB,
no stop. Scratch copy of the catalog after the re-stack (`live/projects-after-gw.json`, SHA-256
`df876588...`; the copy taken before the desktop closed is the same file). The desktop was closed
through its window close and exited; the receiver still runs. Then `projects.json` was put back from the
snapshot: SHA-256 `371d6ec9...` again. The green scarab's post-re-stack catalog was copied after its
desktop closed (`live/projects-after-gs.json`, `a69a8d6b...`).

| Picture | New run folder (in the library's folder, unlisted) | Master SHA-256 | Against the reviewed master |
| --- | --- | --- | --- |
| green scarab | `C:\Users\chris\Pictures\Strehl\strehl-1797679372537-32704-0` (789 MB) | `b387097f5351598a1417af671c70ab2600571d9786bf91068c0c7949a1fccf8c` | 57,261,254 samples differ, up to 0.086 |
| glitter weevil | `C:\Users\chris\Pictures\Strehl\strehl-1797680081874-67276-0` (804 MB) | `a057e57215da19a117167e83c0cde37a3078f45f0c8b6d1e87b391a9e8b0ac55` | 67,668,692 samples differ, up to 0.442 |

Each master is `master.tiff` in its folder. Both folders are kept; nothing else was written there.

**The stored fits (VERIFIED from the logs and `optical-cutoffs.rs`; the store's time MEASURED).**
Neither stack can measure its own cutoff (the one-aperture fit runs to its ceiling), so each render
takes the nearest stored fit in focus position for the same body, optical path, f-number and model,
within 16,000 units. Both desktop renders took the record of the butterfly capture of 2026-12-06
(`stack-1796590004308-2293`, focus 22,667, "measured"; R/G/B 0.781 / 0.876 / 1.008), for the green
scarab at focus 20,108 and the weevil at 25,175. This lane's renders, with a private cache, had only the
built-in seeds read from the owner's render logs (harlequin and lycorma captures). Neither desktop
render added or replaced a record: a stack whose fit runs to its ceiling only reads the store, and
`%LOCALAPPDATA%\strehl\warpmaps\optical-cutoffs.json` still carries its time of 2026-12-12 02:37. This
branch is not pinned per stack (only the "too few tiles" branch records its choice), so a repeat
re-stack gives the same master only while the store holds the same nearest record: a later capture of
the same gear that measures its own fit nearer in focus (within 16,000 units of 20,108 or 25,175) would
change it.

### The replacement carried out: green scarab and glitter weevil (2026-12-19, 04:00 to 04:31)

The review passed the desktop's own masters (`b387097f...`, `a057e572...`; reproduced by the reviewer
with a private store holding only the butterfly fit). On the root's go, each picture was re-stacked and
exported in the installed desktop through its control interface (native window, the owner's catalogue
and settings), one at a time, each render and export under the render lock with the owner away; the stop
at 5 GB was never reached. The queue waited for another lane's renders and builds before each job.

| Step | Started with | Lowest available | Result |
| --- | --- | --- | --- |
| green scarab re-stack | 32.9 GB, `idle_s` 67,058 | 14.0 GB | "Stack saved"; master equal to the reviewed desktop master |
| green scarab export | 32.9 GB | 30.8 GB | "Wrote 2 files to D:\edited\macro\insects" |
| glitter weevil re-stack | 32.7 GB, `idle_s` 67,990 | 20.8 GB | "Stack saved"; master equal to the reviewed desktop master |
| glitter weevil export | 32.7 GB | 30.7 GB | "Wrote 2 files to D:\edited\macro\insects" |

**Recipes.** Before each re-stack the desktop's recipe equalled the saved file field by field; the new
run's `result.strehl-edits.json` is byte for byte the old one (green scarab `e3bed4e5...`, weevil
`ed0d1cf7...`); the key in each stays the owner's (green scarab `ground` seeded on 12-05, weevil
`dark`); nothing was seeded.

**Masters (MEASURED, SHA-256).** Nothing was overwritten: a re-stack writes a new run folder.

| Picture | Old master (stays) | New master (listed now) |
| --- | --- | --- |
| green scarab | `C:\Users\chris\Pictures\Strehl\strehl-1796501579584-8236-0\master.tiff`, 722,614,996 bytes, 2026-12-05 12:13, `13fb338f...` | `...\strehl-1797682068740-2892-0\master.tiff`, 722,614,995 bytes, 2026-12-19 04:08, `b387097f5351598a...` |
| glitter weevil | `...\strehl-1796502948836-8236-1\master.tiff`, 722,614,981 bytes, 2026-12-05 12:36, `a679824d...` | `...\strehl-1797683000194-2892-1\master.tiff`, 722,614,982 bytes, 2026-12-19 04:23, `a057e57215da19a1...` |

**Exports (MEASURED).** The owner's two ticked presets as they stand: Web (AVIF, Rec.2020 PQ, 10-bit,
2546 px, Mitchell, sharpening 0.5 / 0.8 px / 0.016, speed 0) and HDR (AVIF, Rec.2020 PQ, 10-bit, full
size, speed 2), with the desktop's tags. A taken name gets " (n)": nothing was overwritten. Each new
file: dimensions and encoding equal to the published file it follows (9504 x 6336 or 2546 x 1697; nclx 9
/ 16 / 9, full range; 10 bits per channel; one image, no gain map; Exif present); pits 0 by the review's
counter.

| New file in `D:\edited\macro\insects` | Bytes | Written | SHA-256 | Follows (left beside it) |
| --- | --- | --- | --- | --- |
| `green-scarab-result-HDR (2).avif` | 26,250,764 | 12-19 04:20 | `ea67fc0a485e3dca...` | `green-scarab-result-HDR-2.avif` (30,338,637, 12-05 12:32, `16756ce4...`, speed 0, 934 pits) |
| `green-scarab-result-Web (2).avif` | 2,558,077 | 12-19 04:19 | `ac22c6dcbec06e43...` | `green-scarab-result-Web-2.avif` (2,570,261, 12-05 12:17, `b1bd39a0...`) |
| `glitter-weevil-result-HDR (4).avif` | 28,250,133 | 12-19 04:30 | `7909c2efcbf00fbd...` | `glitter-weevil-result-HDR (3).avif` (34,478,409, 12-05 12:53, `9c20951a...`, speed 0, 417 pits) |
| `glitter-weevil-result-Web (5).avif` | 2,900,104 | 12-19 04:29 | `a1edd36e04cad04b...` | `glitter-weevil-result-Web (4).avif` (2,900,685, 12-05 12:38, `fa3ef64b...`) |

Also left where they were, untouched: the green scarab's 12-02 files (`green-scarab-result-HDR.avif`,
`-Web.avif`), the weevil's earlier files (`glitter-weevil-result-HDR.avif`, `HDR (2)`, `Web.avif`, `Web
(2)`, `Web (3)`, `Web.jpg`), and the old run folders with their masters. The new HDR files are written
at speed 2 (the HDR preset today) where the published ones were written at speed 0. Native crops looked
at: `crops/replaced-gs-pits-*` and `crops/replaced-gw-pits-*` (published left, new right, T1): the black
pits are gone, the rest alike.

**Catalogue (MEASURED by meaning, `scripts/catalogdiff.py`, `tables/catalogdiff-final-redacted.txt`).**
Against the snapshot, only these changed: node 77 and node 68 each gained their new run as a revision;
two runs, two photo versions and four exports were added (those above); the selected node moved to 68.
No other entry changed. Every capture folder's and old run folder's listing of the four projects equals
the snapshot. The fit store `optical-cutoffs.json` keeps its time of 12-12 02:37.

**The two unlisted folders removed.** Each checked first: the exact path; not in the catalogue; files
written this morning (`strehl-1797679372537-32704-0` 03:22:52 to 03:24:03;
`strehl-1797680081874-67276-0`
03:34:41 to 03:35:36, its render having run 03:34:41 to 03:35:42, a minute past the root's 03:34); its
master's SHA-256 equal to the newly listed master (`b387097f...`, `a057e572...`). Then one `Remove-Item
-LiteralPath ... -Recurse` each; both gone. Nothing else was deleted.

The desktop was closed through its window close and exited; the receiver still runs. The green-gold
scarab, the butterfly, the dragonfly and the ladder were not touched.

## A dust spot on the dragonfly's cluster (2026-12-19, 07:40 to 08:00)

The root's question: can the shipped dust tool remove the 10 x 12 px multicoloured cluster that no
engine repair removes (the fusion review's section D, near master (5768, 2752))? All in scratch, from
the fresh dragonfly master (read only) and a scratch copy of the published recipe; candidate 20's
package; no desktop, no GPU lock; each export after the idle probe.

**The tool (VERIFIED in code).** The Develop heal is the recipe's `heals` list (`strehl-edit`
`recipe-finishing.rs` `Heal`: `center`, `radius` per axis and `source_offset`, all normalised to width
and height; at most `MAX_HEALS`). `neighbourhood.rs` clones the source disc onto the spot, scaled per
channel so the ring at 1.05 to 1.35 radii around the source matches the ring around the spot, with the
outer 0.3 of the radius feathered. The ground key's "Clear to ground" dots are the other dust tool; they
clear to black on the keyed ground and cannot sit on a glint. So the heal is the tool, written by hand
into the scratch recipe.

**Footprint (MEASURED).** A colour-swing map of the fresh master (each pixel's chromaticity against its
5 x 5 mean, over 0.25, where lit) finds two parts: x 5770 to 5785, y 2749 to 2768 (67 px) and x 5777 to
5784, y 2772 to 2782 (17 px), with 7 px above at y 2742 to 2749.

**Arms** (`scripts/dust.py`; recipes and exports in `C:\strehl-scratch\impl\qf-restack\dust\`; owner's
HDR preset as it stands: quality 100, speed 2, Rec.2020 PQ, full size). One ellipse round both parts
(centre 5777.5, 2765.5; radii 11 x 24 px) with the source 24 px right, 24 px left, 50 px up, 14 up and
18 right, 20 down and 26 right; two small spots with sources to the right; a tighter ellipse (radii 9 x
21) 22 px right; the same moved 2 px up and 2 px taller. Seen in crops (`crops/dust-arms-*`): left gives
a green oval with a dark rim; up a dark hole; up-right a dark oval; down-right a violet patch with a
yellow corner; two spots two stacked discs; 24 px right a flat lavender oval. **The tighter ellipse 22
px right is the best**: the glow runs through and no colour is left but one small magenta dot at the
spot's top; a smooth oval with a faint darker edge shows at three times enlargement and plainer two
stops darker, and is hard to see at real size. Moving it up took the dot but gave the oval a dark top
edge.

**Nothing outside the spot changes (MEASURED).** Through the lossless SDR path (`develop` to PNG, the
same recipe with and without the spot) 580 pixels differ, all inside the spot's box (x 5766 to 5785, y
2745 to 2785). In the HDR AVIF exports pixels differ out to x 5760 to 6079, y 2688 to 3135, by at most 8
codes: the AV1 encoder's coding of the blocks round the changed ones, not the develop (control: an
export against itself reads 0 differing pixels; `scripts/dustcmp.py`).

**For the owner** (`owner-pairs/dfly-cluster-published-restack-spot-*`, captions in `captions.txt`): the
published file, the re-stack as it is, the re-stack with the spot, at three times (T1 and T3) and in
context at real size. The spot is a fair retouch, not an invisible one: at real size the glint reads as
one glow; at three times a smooth oval remains. The heal is kept as `tables/dfly-dust-spot-heal.json`
and the full scratch recipe as
`C:\strehl-scratch\impl\qf-restack\dust\dfly-tight-right.strehl-edits.json`, to be added to the
dragonfly's recipe if the owner says yes. The owner's own Heal in Develop could place it by eye.

## The dragonfly and the butterfly (prepared 2026-12-19 afternoon; run on the root's word)

The owner's yes, relayed by the root (about 14:10): the dragonfly replaced by its re-stack with the one
heal spot on the cluster; the seeded ground key accepted for the green-gold scarab and the butterfly. In
this run: the dragonfly (re-stack, heal, export) and the butterfly (exports only, from its present
master, the seeded key). Not the green-gold scarab: it waits for candidate 21.

**Backup (MEASURED, `scripts/backup2.py`, `C:\strehl-scratch\impl\restack\published-backup\`, now 3.8
GB).** Dragonfly, copied and verified by SHA-256: `master.tiff` of `strehl-1795715293316-42828-0`
(722,614,994 bytes, `31a2f781...`), its `result.strehl-edits.json` (`fbcac3a4...`),
`dragonfly-result-HDR.avif` (`30f0c281...`) and `dragonfly-result-Web.avif` (`7f414875...`). Butterfly:
the master, edits, `butterfly-result-HDR-2.avif` and `stack-1796648455445-2293-result-Web.avif` were
there from the morning and still equal the originals; the 12-06 files `butterfly-result-HDR.avif` and
`butterfly-result-Web.avif` copied and verified. Snapshot: scratch copies of the three settings files
(`projects.json` `2f702729...`) and the listings of both projects' run and capture folders, the
published folder and the run folders' parent.

**Steps, in order.** Each through the installed desktop's control interface, the owner away by the idle
probe and the owner's desktop not running (only the receiver), the render lock around each re-stack and
export, 27 GB to start. 1. Dragonfly: `select_stack` 75; check the desktop's recipe equals the saved
file field by field and holds no seeded key (its `dark` backdrop stays); `start_stack` (the idle Start
carries the open recipe). 2. Check the new master's SHA-256 against the reviewed fresh master
`754588422a1482eb...` (the review reproduced it). Prediction: equal, since the nearest stored cutoff for
focus 32,662 is the seed of `stack-1795300522964-6430` (focus 31,741) that this lane's render took,
unless the owner's store holds a nearer record. If not equal: read the fit the desktop's log names and
run the review's test: candidate 20, this lane's in-focus map (`S4-infocus-information-v1`, through
`STREHL_WARPMAP`), a private cache whose cutoff store holds one hand-written record of that fit; the
master must come out bit for bit the desktop's. 3. Add the kept heal (`tables/dfly-dust-spot-heal.json`)
through `set_develop`: the desktop's own recipe plus `heals`, nothing else; check only `heals` changed.
4. Export with the owner's ticked presets as they stand (Web and HDR); check pits 0, dimensions and
encoding as the published files, the spot in a native crop. 5. Butterfly: `select_stack` 82 (its present
master opens; the desktop seeds the ground key, as the owner accepted); check the recipe differs from
the saved file only in `backdrop` and `ground_key_seeded`; export as in 4; check the ground corners
black. 6. After each picture: the catalogue changed only for it; the capture listings equal the
snapshot. Close the desktop through its window close; the receiver runs.

**Stop conditions, fixed before the run.** Stop, put the listing back and report, at any of: a seeded
key or any other recipe change on the dragonfly; a dragonfly master that is neither
`754588422a1482eb...` nor reproduced bit for bit by the review's test; a butterfly recipe change beyond
`backdrop` and `ground_key_seeded`; a dialogue or error in the desktop; the owner's own desktop open;
available memory under the line the root sets; the owner back (then finish the step in hand only if
stopping is less safe, and close the desktop this lane started). A re-stack stopped part way leaves its
run folder unlisted; nothing is overwritten in any case.

### The run (2026-12-19, 14:18 to 14:27): the dragonfly done, the butterfly stopped

The root's word at 14:18 (its quiet flag up; the 5 GB line for the dragonfly's re-stack only). The other
lane's build was waited out (no `cargo` or `rustc` from 14:22); then `idle_s` 624, `wow=0`, 33.2 GB
available, only the owner's receiver running. The installed desktop (`desktop-0af176782e80c7dc`) through
its control interface, as before.

**Dragonfly: done (MEASURED).**
- Opened (`select_stack` 75): the desktop's recipe equalled the saved file field by field; its `dark`
  backdrop stayed and no key was seeded.
- Re-stack under the render lock (31.9 GB at the start): "Stack saved" in 72 s, lowest available 9.8 GB.
  New run `C:\Users\chris\Pictures\Strehl\strehl-1797718986535-79188-0`; `master.tiff` 722,614,994
  bytes, SHA-256 `754588422a1482eb3f37b637b36a77a9d8e791e3b22342b0ddbbfee2314fe308`: **equal to the
  reviewed fresh master**. The prediction held: the desktop took the seed of `stack-1795300522964-6430`
  (focus 31,741), as this lane's render did. The carried recipe file is byte for byte the old one
  (`fbcac3a4...`).
- Heal (`set_develop`, the desktop's recipe plus the kept heal): only `heals` changed; the heal is the 9
  x 21 px ellipse at (5777.5, 2765.5), source 22 px to the right.
- Export under the lock: "Wrote 2 files to D:\edited\macro\insects", lowest available 30.2 GB.

| New file | Bytes | Written | SHA-256 | Beside the old file |
| --- | --- | --- | --- | --- |
| `dragonfly-result-HDR (2).avif` | 22,085,209 | 14:26:01 | `460c7544646a4a66...` | `dragonfly-result-HDR.avif` (22,912,304, 11-26 10:11, `30f0c281...`, 18 pits) |
| `dragonfly-result-Web (2).avif` | 2,813,205 | 14:25:08 | `98d0b2593657d4a8...` | `dragonfly-result-Web.avif` (2,938,458, 11-26 09:58, `7f414875...`) |

Both: 10 bits, nclx 9 / 16 / 9, Exif present, the published files' sizes; pits 0. The HDR file is pixel
for pixel the scratch export with the same heal (`dust/dfly-tight-right-HDR-c20.avif`, 0 pixels differ),
so the owner gets exactly the spot shown in `owner-pairs/dfly-cluster-*`. Crop seen
(`crops/replaced-dfly-*`). The old run folder, master and exports stay as they were.

**Butterfly: not exported (stopped by the owner's return).** Opened (`select_stack` 82, its present
master): the desktop seeded the key ("background 10.0 % of the frame, pedestal 0.000562, threshold
0.001085"), and the recipe differed from the saved file only in `backdrop` and `ground_key_seeded`, as
accepted. The next idle probe read 24 s: the owner was back. Nothing had been written for the butterfly;
the installed desktop was closed by its window close at once (it exited) and the root told. The
butterfly's edits file is unchanged (`2528063f...`); its export waits for the root's word.

**After (MEASURED).** The catalogue against the afternoon snapshot: node 75 gained the new run, one run,
one photo version and two exports were added (the dragonfly's), the selected node moved to 75; nothing
else changed. The two projects' run and capture folder listings equal the snapshot. The receiver runs.

### The butterfly's exports (2026-12-19, 14:32 to 14:37): done

The root's word at 14:31 (no quiet flag; another lane's build allowed to go on; the 10 GB stop). Probe
before the start: `idle_s` 366, `wow=0`; only the owner's receiver of the owner's programs running.
- Opened (`select_stack` 82, the present master of `strehl-1796662060204-26336-0`): the desktop seeded
  the ground key as the owner accepted (`ground`, pedestal 0.000562, threshold 0.001085, softness 1.0);
  the recipe differed from the saved file only in `backdrop` and `ground_key_seeded`.
- Export under the render lock. A first try waited with the lock held for 27 GB (23.9 GB available while
  another lane's program ran); this lane stopped its own waiting driver, released the lock and ticket,
  and started the export at 12 GB, the line this lane's exports used all day (an export is not a fold
  render). Nothing had been written by the first try (published folder listing unchanged). Then: 30.8 GB
  at the start, "Wrote 2 files to D:\edited\macro\insects", lowest 28.2 GB; the owner stayed away
  (`idle_s` 620 at the end).

| New file | Bytes | Written | SHA-256 | Beside |
| --- | --- | --- | --- | --- |
| `butterfly-result-HDR (2).avif` | 76,408,669 | 14:35:59 | `2fe582178b843e6c...` | `butterfly-result-HDR-2.avif` (79,069,430, 12-07 08:53, 79 pits) and the 12-06 `butterfly-result-HDR.avif` |
| `butterfly-result-Web (2).avif` | 7,711,111 | 14:33:54 | `7b5f45afd4a84242...` | `stack-1796648455445-2293-result-Web.avif` (7,850,360, 12-07 08:51) and the 12-06 `butterfly-result-Web.avif` |

Both: 10 bits, nclx 9 / 16 / 9, Exif present, the published sizes; pits 0. Ground corners of the HDR
file: bottom left and right 0.000 nits, all zero; top left 0.039 nits with 95 % of pixels zero (the
subject's glow reaches that corner); top right is the subject. The HDR file is pixel for pixel this
lane's scratch export with the seeded key (`keyed/butterfly-seeded-key-HDR-c20.avif`), so the owner gets
the key shown in `owner-pairs/key-bfly-*`, its collar included. The butterfly's edits file is unchanged
(`2528063f...`): the seeded key is held in the export's recorded version, and Develop seeds the same key
whenever the photograph is opened. The desktop was closed by its window close and exited; the receiver
runs. Catalogue against the state after the dragonfly: one photo version and two exports added (the
butterfly's), the selected node moved to 82; nothing else. The butterfly's capture folder listing equals
the snapshot.

What remains of the owner's yes: the green-gold scarab, waiting for candidate 21.

## The green-gold scarab (prepared 2026-12-19 evening; waits for the root's word)

Candidate 21 (`desktop-b03534778d92b0f1`) is installed. The owner's yes covers the re-stack of the 12-05
capture and the seeded ground key. The root asks for the re-stack with
`STREHL_HIGHLIGHT_PINNED_HUE=lift` in the installed desktop's process environment, the master checked
against `704a43aa...` (lift; off is `3e15e96f...`).

**Backup (MEASURED, `scripts/backup3.py`).** The present master (`29aa2e72...`, 722,614,997 bytes), its
`result.strehl-edits.json` (`08bc416f...`), `green-gold-scarab-result-HDR.avif` (`bd039807...`) and
`-Web.avif` (`077a53d3...`) were in `published-backup\green-gold-scarab\` from the morning; each copy
still equals its original by SHA-256. Snapshot: scratch copies of the three settings files
(`projects.json` `ec8c7d3f...`, equal by meaning to the state after the butterfly) and the listings of
the run folder, the capture folder, the published folder and the run folders' parent.

**A blocker found before the run (VERIFIED in candidate 21's code).** The desktop removes every
inherited `STREHL_*` variable from the engine's environment before a render
(`crates/strehl-ui/src/jobs.rs` `configure_render_environment`, line 1177, calling
`remove_experimental_overrides` on `std::env::vars_os()`; the render logs of every desktop run today say
"Inherited STREHL_* overrides removed"). Nothing in the desktop passes `STREHL_HIGHLIGHT_PINNED_HUE` on,
and the integration record calls the switch "not offered in the desktop". So a desktop started with the
variable re-stacks with the switch off, and the master would be the off master (`3e15e96f...` if the
desktop takes the same stored cutoff), not `704a43aa...`: the run would stop at the master check by the
root's own rule.

**The recipe, if run.** Opening the stack seeds the ground key on the present master (measured this
morning on a copy: pedestal 0.000069, threshold 0.000183); the idle Start carries that recipe into the
new run, so the new run's key is the one measured on the old master, not the new (a key measured on the
new 12-05 master read pedestal 0.000061, threshold 0.000162). Everything else in the recipe stays.

## The green-gold scarab replaced (2026-12-20, 03:51 to 04:05)

Candidate 22 (`desktop-524da95a7efa3939`) makes the flame fix the engine's default (pinned hue `auto`),
so no switch or variable was set. The root installed it at 03:51 and gave the go, with its quiet flag
naming this lane. The owner was away throughout (`idle_s` 8,828 at the start, 9,351 at the export).
Scripts, tables and crops are in `qf-restack/ggs-2026-12-20/`.

**A risk found in preparation (VERIFIED by the result).** The session's master `704a43aa...` was
rendered with an empty cutoff store, so it took the harlequin seed (focus 16,120). The owner's store
still holds the butterfly capture's fit of 12-06 (focus 22,667), which is nearer this stack's 23,023.
The root decided that the library gets what the product makes with the owner's own state. The
installed desktop's master was therefore to be predicted by hash before the library was touched.

**Controls for a tile review (MEASURED; `tables/controls.txt`).** Before any new master existed,
`scripts/ggs-check.py controls` fixed five measures against `704a43aa...`:
- M1: tile levels.
- M1b: placement.
- M2: flame colour, over the 83,239 px where the fix changes the master.
- M3: ground corners.
- M4: specks.

Every negative control failed as required:
- The off master `3e15e96f...`: 0 % of 103 flame tiles like the fix, and two violet components over
  50 px.
- A 1 px shift: read as 1.000 px.
- The ground raised by 0.001: caught.
- 30 planted specks and 30 planted pits: caught.

The synthetic positive control failed, so the lane stopped as the root's rule required. It was the
fixed master sharpened by an unsharp mask (sigma 1 px, amount 0.3). It failed M1 (8.66 against 0.565),
M2 (86.4 % of tiles against 90 %) and M4 (245 tiles). That arm is far harsher than a real change of
fit: dark pits went 19 -> 536, where the green scarab's real pair went 550 -> 564. M1 is also
fragile: a tile whose channel mean is near zero inflates the ratio. The root chose a prediction by
hash instead. M1 and M1b were dropped; M2, M3 and M4 kept their bounds.

**The prediction P (MEASURED; `tables/p-result.json`).**
- Route (`scripts/p-render.py`): a headless scratch desktop from candidate 22's package. It used a
  scratch LOCALAPPDATA, dead-end capture settings, and a scratch catalogue made from this lane's copy
  of the owner's catalogue, holding only the 12-05 run, with that folder copied in.
- The same operations as the live run: `select_stack 78` (it seeded the key: pedestal 0.0000689,
  threshold 0.000183), then `start_stack`.
- No warp map was placed: the desktop solved its own alignment, as the installed one does.
- The private store held one hand-written record. The values come from the cutoff lines of the 12-19
  desktop renders (`evidence/replacement-gs/`: green 0.876, focus 22,667, 63 tiles, residual 0.0021,
  measured). The gear fields are the A7CR seeds' (`optical-cutoffs.rs`).
- The 12-19 reviewer had reproduced the desktop's green scarab master bit for bit with the same
  hand-written value (`qf-review-restack` b13, GSfit2).
- The owner's store was not opened, copied or hashed.
- Result: master `3f079b9d70b835d772e00055c4432dc7b9258bd93bb3ee9b54de3d3cd5f30abb`. Its log reads
  "STORED fit of stack-1796590004308-2293 (focus 22667, this stack 23023 ...)". 57 s; lowest available
  24.8 GB; the capture and the library's run folder unchanged.

**P judged (MEASURED; `tables/judge-p.txt`): PASS.**

| Measure | P | Off master (control) |
| --- | --- | --- |
| M2 flame colour | 97.1 % of 103 tiles nearer the fix; both patch tiles too (d_ref 0.0012 / 0.0005, d_off 0.0036 / 0.0108); violet 882 px, none over 50 px | 0 %; violet 1,261 px, two components over 50 px |
| M3 ground corners | 0.000043 to 0.000053, equal to `704a43aa`, under the key's threshold | equal |
| M4 specks | no tile flagged; pits 16 (ref 19), swing 21,591 (ref 23,400) | no tile flagged |

Crops seen (old library master left, P right; the review's `rv.py` transform): the green flames and
the column zipper along the stripe edges are gone at T1 and T3, and the violet patch is gone.

**The replacement (MEASURED).**
- The installed desktop was started through the control interface as a native window with the owner's
  catalogue (only the owner's receiver was running).
- `select_stack 78` seeded the same key as P (pedestal 0.0000689, threshold 0.000183).
- Re-stack under the render lock, taken out of turn under the root's flag, with the 5 GB line: 47.5 GB
  at the start, "Stack saved" in about 60 s, lowest available 26.2 GB.
- New run: `C:\Users\chris\Pictures\Strehl\strehl-1797767951276-29528-0`. Its `master.tiff` is
  722,614,995 bytes, SHA-256 `3f079b9d...`: **equal to P**. Its log names the butterfly fit, as P's did.
- Export with the owner's ticked presets (Web, HDR) under the lock: "Wrote 2 files to
  D:\edited\macro\insects", lowest available 45.4 GB.
- The desktop was closed through its window close and exited in 1 s. The receiver still runs. Lock
  and ticket released.

| New file in `D:\edited\macro\insects` | Bytes | Written | SHA-256 | Beside the old file |
| --- | --- | --- | --- | --- |
| `green-gold-scarab-result-HDR (2).avif` | 23,211,161 | 12-20 04:01 | `47e826c0ffff294f...` | `green-gold-scarab-result-HDR.avif` (59,656,775, 12-05, 5 pits) |
| `green-gold-scarab-result-Web (2).avif` | 1,963,193 | 12-20 04:00 | `2c7eb941bd0a9005...` | `green-gold-scarab-result-Web.avif` (4,579,651, 12-05) |

Both new files are the published files' sizes (9504 x 6336 and 2546 x 1697), nclx 9 / 16 / 9 full
range, 10 bits, one image (the old HDR file held two image items), with Exif and 0 pits. The HDR
file's four ground corners read 0.000 nits, all pixels zero: the seeded key holds. That accounts for
most of the smaller files, the ground being about 60 % of the frame.

Violet in the HDR file (`tables/violet-hdr2.tsv`): 2,232 px, three components of 50 px or more. The
largest is the 91 px place at (4318, 4682), which the pinned lane found no arm changes. The two
patches inside the white specular, at (4849, 4809) and (4907, 4576), are gone.

**After (MEASURED; `scripts/verify6.py`, `catalogdiff.py`).**
- Catalogue against the snapshot: node 78 gained the new run; one run, one photo version and two
  exports were added; the selected node moved from 82 to 78; nothing else changed.
- The capture folder and the old run folder equal the snapshot.
- The published folder only gained the two files.
- The old master, edits and both old exports still equal their backups by SHA-256.
- The fit store keeps its time of 12-12 02:37.
- No key-holding file was opened.

**Kept in scratch.** P's run folder (`C:\strehl-scratch\impl\qf-restack\pwork\out\...`, 812 MB,
until the root's word) and the scripts and tables. The copy of the old run folder and the decoded
export were deleted.

Not checked: the four-shot CPU fold (not run, by rule); the Web file's violet count; the new master's
crops against P, which are not needed since the two are equal bit for bit.
