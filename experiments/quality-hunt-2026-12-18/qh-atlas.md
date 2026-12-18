# qh-atlas: an atlas of visible defects in the owner's own pictures

Lane `qh-atlas` of the quality hunt of 2026-12-18 (brief: `README.md` in this folder). Territory: the finished
picture. Author-run; nothing here has had independent review. Known ground was checked against
`qh-ground.md` at its commit 5e434d258 and the documents it maps.

Two passes. The **first pass** (01:20-02:10) could not render and worked on the owner's published files and on
today's develop of the owner's old masters. The **second pass** (from 02:15, under the coordinator's changed
memory conditions) rendered the owner's stacks from their RAWs with today's build and settled or corrected the
first pass's claims; its findings come first, in "Second pass: fresh renders", and each entry below says in
place what the fresh renders changed.

## Second pass: fresh renders

### What was rendered and how

Each capture was stacked from its RAWs by `C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe`
(candidate 19) through `qh-atlas/scripts/render2.py`: the desktop's command line and environment for a
four-shot capture with every render setting at its default (`crates/strehl-ui/src/jobs.rs`
`render_command_with`, `configure_render_environment`: `stack <capture> --merge pyramid --srgb --out
result.tiff --linear-master master.tiff`, `STREHL_GPU_FOLD=auto`, `STREHL_TEMPORAL_ENERGY=off`,
`STREHL_ALIGN_TILES=infocus`, `STREHL_HIGHLIGHT_SHIFT=fallback`, `STREHL_TONE_GROUND=key`,
`STREHL_GROUND_REGION=robust`, `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_PIXEL_SHIFT_ASSEMBLY=refused`,
`STREHL_RESTORE_GLINTS=carry`, `STREHL_DEPTH_MAP=on`, `STREHL_TIFF_COMPRESS=deflate`), every other `STREHL_*`
and `RAYON_*` removed, a private `STREHL_CACHE_DIR` per render (arms copy the base render's cache), the
night's lean limits `STREHL_DECODE_THREADS=3`, `STREHL_READ_AHEAD_MB=512`, `STREHL_PYRAMID_WORKERS=1`, and
`STREHL_FOLD_TRACE=1`. Gate: the GPU lock held, `idle_s` at least 300, `wow=0`, at least 27 GB available;
watchdog: stop under 5 GB, stop if the owner returns, stop after 300 s without a log line. One render at a
time; the lock released between renders. Each master was then developed with the owner's recipe for that
photograph at the owner's **HDR** preset (`develop --recipe <edits> --hdr --color-space rec2020 --quality 100
--speed 2`). The **Web** preset (2546 px, Mitchell, output sharpening 0.5 / 0.8 px / 0.016) has no command-line
path; `qh-atlas/scripts/web.py` emulates it from the HDR file (resize in linear light with the Mitchell
filter of `resample.rs`, then the sharpening of `sharpen.rs` on PQ-coded luminance). Control: the emulation
of the owner's own `butterfly-result-HDR-2.avif` against the owner's own Web file of the same run differs by
under 4 codes on 98.3 % of samples, mean +1.0 code (`tables/fresh/web-emulation-check.txt`). Every capture
folder's listing was unchanged after its render. `stack` has no region (crop) option; `--region-only-master`
rebuilds only a recipe's source-range repairs, so it cannot stand in for a default render; every render was
full size.

| Tag | Capture | Exit | Wall s | Peak working set GB | Peak private GB | Least available GB | Master SHA-256 (prefix) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ggs | green-gold scarab `stack-1796516720085-650` | 0 | 103.6 | 13.19 | 29.29 | 15.3 | 73b5aae7d1cd |
| gs | green scarab `stack-1796268703331-23913` | 0 | 134.9 | 13.13 | 29.76 | 15.5 | 964ea7c60ca8 |
| gw | glitter weevil `stack-1795460665629-8651` | 0 | 119.6 | 13.47 | 23.19 | 16.7 | cbdaf573fe24 |
| hq | harlequin `stack-1795371396674-6430` | 0 | 112.7 | 11.01 | 23.71 | 21.9 | 399b2d5b639d |
| dfly | dragonfly `stack-1795713444768-14989` | 0 | 386.2 | 13.13 | 29.68 | 13.5 | b66ff2d7ce7e |
| bfly | butterfly `stack-1796648455445-2293` | stalled, stopped by me | 787.2 | 13.95 | 31.63 | 13.0 | none |
| bfly2 | butterfly, the same again | stalled, stopped by the watchdog | 485.3 | 14.25 | 31.05 | 13.7 | none |
| ggs-knee-off | green-gold scarab, `STREHL_HIGHLIGHT_KNEE=off` | 0 | 54.0 | 12.36 | 27.35 | 17.8 | 6a44b836fc6c |
| ggs-hlf-off | green-gold scarab, `STREHL_HIGHLIGHT_FUSION=off` | 0 | 38.4 | 9.25 | 21.94 | 23.0 | c5f21934b600 |

(Rows for the later renders are in "Second pass, later renders" below.) Full lines with the result hashes:
`tables/fresh/renders.txt`. Wall times are as the host clock read them; host load was other lanes' work.

### What the fresh renders settled

- **qh-atlas-01, black pits: zero today.** Fresh HDR exports: green-gold scarab 1 one-pixel component, green
  scarab 0, weevil 0, harlequin 0, dragonfly 0 (`tables/fresh/*-holes.txt`). Re-export or re-stack removes them.
- **qh-atlas-02, period-2 zipper and grid: gone after a re-stack, on all four affected subjects.** On fixed 96 px
  boxes, old master against fresh master, the green power at 0.5 cycles/px falls 30x (green-gold scarab), 11x
  and 2.4x (green scarab, x and y), 4600x and 730x (weevil), 730x and 160x (dragonfly); R-G falls further
  (`tables/fresh/zipper-boxes.txt`). The tile indicators on today's develop agree: green scarab median `per05`
  26.4 -> 3.1 and `percdiag` 270 -> 0.6; weevil `per05` 19.5 -> 0.2 and `perc05` 140 -> 0.9; the green-gold
  scarab's worst tile 531 -> 5.6 (`tables/fresh/tile-indicators-old-vs-fresh.txt`). Seen in crops:
  `crops/f2-ggs-zipper-oldmaster-vs-fresh-4900-4500-200-T3z2.png`, `f2-gscarab-grid-oldmaster-vs-fresh-6976-
  3136-128-T1z3.png`, `f2-weevil-oldmaster-vs-fresh-6464-2368-128-T1z3.png`, `f2-dfly-grid-pub-vs-fresh-6400-
  1570-160-T1z2.png`, with their high-pass views. **Correction to the first pass:** its table of the share of
  blocks over 1 % on the exported AVIFs does not measure the zipper: the fresh green-gold scarab's export reads
  0.127 against the published 0.135 although its master has no zipper; that estimator is fooled by real fine
  structure and glints after the develop. The box powers and tile peaks above replace it.
  A **residual** remains at glints: on the fresh green scarab one glint box still holds green power at
  0.5 cycles/px 68x (x) and 156x (y) its median (`f2-gscarab-glint-residual-grid-*`); at T3 and x4 it is a
  faint grid on the glint, not visible at x1. MEASURED, low visibility; not an entry.
- **qh-atlas-04, the collar at the ground key: still made today, native size only.** Fresh green scarab, the
  owner's keyed recipe: 17-32 px from the subject 0.107 nits, 54 % of pixels non-zero (first pass 0.112 and 58 %);
  weevil 0.014 nits and 10 %. At the Web size (emulated) the green scarab's collar is 0.051 nits at 9-16 px
  (28 % non-zero) and 0.004 nits at 17-32 px: a 1-2 px band, not visible even at +4 stops
  (`crops/f4-gscarab-collar-fresh-webemulated-1640-262-64-T2z6.png`). Seen in the fresh render at native size:
  `owner-pairs/e4-*`.
- **E5 (first pass's untested idea), magenta patches inside white speculars: still made today; now entry
  qh-atlas-06.** Fresh green-gold scarab master: 49 magenta patches of 9 px or more (old master 47), the same
  places, the largest 142 px at (4849,4809) (`tables/fresh/ggs-magenta.txt`).
- **The butterfly, rendered at last** with a 2048 MB read-ahead (bfly7-decode8): black pits 5 one- or two-pixel
  components against 157 (860 px) in the published HDR-2; its tile indicators match the owner's 12-07 master
  (stacked after site lift): `per05` median 0.5, `percdiag` 0.3, the worst chroma tile 9.9 against 18.0
  (`tables/fresh/bfly-*.txt`). No new class on it.
- **qh-atlas-03, unkeyed ground: not settled by rendering.** The command line develops the recipe as saved and
  never seeds a key; the fresh harlequin and green-gold scarab exports read 0.0295 and 0.0080 nits, as before.
  Whether today's desktop seeds a key when these photographs are opened stays ARGUED.
- **New: with tonight's lean read-ahead (512 MB) the fold never ends on the two captures planned with reactive
  highlight groups** (the butterfly, tonight's night11 close-up); with 2048 MB the night11 stack finishes
  (entry qh-atlas-08).
- **New, a gain worth one line:** the harlequin (stacked 11-22) re-stacked today resolves its fine hairs more
  crisply (`crops/f8-harlequin-hairs-oldmaster-vs-fresh-7480-3120-128-T1z3.png`; diagonal power near
  0.5 cycles/px 24x higher on the same box). That is detail, not a defect; it fooled the tile indicator
  `perdiag` upward on the harlequin and the green-gold scarab.

### Second pass, later renders

| Tag | Capture and arm | Exit | Wall s | Peak working set GB | Peak private GB | Least available GB | Master SHA-256 (prefix) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bfly3 | butterfly, `STREHL_PYRAMID_WORKERS=2` | stalled, stopped by the watchdog | 404.5 | 13.36 | 30.58 | 18.7 | none |
| bfly4-gated | butterfly, `STREHL_PIXEL_SHIFT_ASSEMBLY=gated` | stalled, stopped | 384.0 | 13.42 | 30.54 | 19.5 | none |
| bfly5-desktop | butterfly, the desktop's resources (32 workers, engine-default decode and read-ahead) | stopped under 5 GB available after 59 s; not repeated | 59.2 | 27.52 | 45.42 | 3.7 | none |
| ggs-ladder | green-gold scarab, the owner's ladder capture `stack-1796555766941-2293` | 0 | 101.4 | 13.28 | 30.48 | 14.5 | 19c3ea3d9743 |
| ggs-knee-040 | green-gold scarab, `STREHL_HIGHLIGHT_KNEE=0.40` (first attempt stopped at 1.7 GB available while another lane compiled; retried) | 0 | 40.3 | 12.62 | 27.41 | 21.1 | 73a07d13fced |
| n11 | night11 product `stack-1797591159745-115392` | stalled, stopped | 364.5 | 13.94 | 31.74 | 13.0 | none |
| n11-hlf-off | night11 product, `STREHL_HIGHLIGHT_FUSION=off` | stalled, stopped | 342.0 | 9.78 | 25.10 | 24.5 | none |
| n11-decode8 | night11 product, `STREHL_DECODE_THREADS=8 STREHL_READ_AHEAD_MB=2048` | 0 | 56.6 | 20.87 | 38.96 | 13.0 | 9c4616c75715 |
| n11-ra2048 | night11 product, `STREHL_READ_AHEAD_MB=2048` | 0 | 64.5 | 15.29 | 33.12 | 17.8 | 9c4616c75715 |
| bfly7-decode8 | butterfly, `STREHL_DECODE_THREADS=8 STREHL_READ_AHEAD_MB=2048` | 0 | 105.7 | 21.68 | 39.74 | 10.5 | 128a52033a6c |

From about 03:14 every render queued with a ticket under `locks\queue` (coordinator's rule) and took the lock
only when no older ticket waited, or after an older ticket had left a free lock untaken for 5 minutes.

### The rig's close-up of tonight (night11 product)

`C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392` (64 four-shot planes from focus
60000 to 61071 in steps of 17, with highlight rungs, 512 archives, `raws_downloaded: true`). With tonight's lean
settings it stops after the fold (qh-atlas-08); rendered with `STREHL_DECODE_THREADS=8 STREHL_READ_AHEAD_MB=2048`
(n11-decode8; the same master with 3 decode threads) and developed with the default recipe (the owner has none
for it) at the HDR preset. What it shows:
- The in-focus scales of the leg and pronotum are clean at native scale (`crops/f9-night11-scales-fresh-1800-4600-
  192-T1z2.png`); black pits 0 (`tables/fresh/n11-holes.txt`).
- Most of the frame lies outside the planned focus range (the right half: the far legs are soft by plan, not by
  render; `crops/f9-night11-overview-orientation-only-T1.png`, orientation only).
- The ground is not keyed (default recipe): 0.117 nits, with the defocused legs' light over it (`n11-ground.txt`).
- `magenta.py` counts 116 patches, but the crop shows real blue-violet scales
  (`crops/f9-night11-blue-scale-not-magenta-3362-4806-160-T3z2.png`): the measure is fooled by saturated blue
  and is only meaningful inside white highlights (as on the green-gold scarab).
- A faint diagonal grid in smooth defocused areas: green power at 0.5 cycles/px 210x the box median at
  (7460,5410), visible only in a x12 high-pass view (`crops/f9-night11-defocus-grid-highpass-7460-5410-96-x12z3.png`);
  not at T1. MEASURED, not visible.
- Colour spill outside the silhouette: blue 0.77, red 1.06 against green (`n11-rimspill.txt`): no coloured halo
  on this subject.

## What was looked at

Five of the owner's subjects, chosen to span what the owner shoots:

| Tag | Subject | Capture (`D:\StrehlCaptures`, read only) | Owner's render used (master, build, date) | Owner's exports (`D:\edited\macro\insects`) |
| --- | --- | --- | --- | --- |
| bfly | butterfly (sunset moth): scales and fur on black | `stack-1796648455445-2293` (99 planes) | `strehl-1796662060204-26336-0`, `desktop-6daa4aee588b7990`, 2026-12-07 08:49 | `butterfly-result-HDR-2.avif` (12-07 08:53), `butterfly-result-Web.avif`, `stack-1796648455445-2293-result-Web.avif` |
| ggs | green-gold scarab: metallic, specular | `stack-1796516720085-650` (135 planes) | `strehl-1796517716087-30520-0`, `desktop-9b428726848fe99b`, 2026-12-05 16:42 | `green-gold-scarab-result-HDR.avif` (12-05 18:10), `-Web.avif` |
| gs | green scarab | `stack-1796268703331-23913` (182 planes) | `strehl-1796501579584-8236-0`, `desktop-589fd3971b953348`, 2026-12-05 12:13 | `green-scarab-result-HDR-2.avif` (12-05 12:32), `-Web-2.avif` |
| gw | glitter weevil, full body | `stack-1795460665629-8651` (199 planes) | `strehl-1796502948836-8236-1`, `desktop-589fd3971b953348`, 2026-12-05 12:36 | `glitter-weevil-result-HDR (3).avif` (12-05 12:53), `-Web (4).avif` |
| hq | harlequin beetle: dark matt, hairs on legs | `stack-1795371396674-6430` (162 planes) | `strehl-1795373067952-16708-0`, `desktop-c468b220b88f238a`, 2026-11-22 10:44 | `harlequin-beetle-result-HDR.avif` (11-22 10:56), `-Web.avif` |

Also measured where cheap: the owner's lycorma (11-23) and dragonfly (11-26) exports and the earlier exports of
the same subjects.

The owner's settings (scratch copies of `develop-presets.json`, `export-presets.json`, `projects.json`):
export presets **Web** (AVIF, Rec.2020, HDR PQ, quality 100, speed 0, long edge 2546 px, Mitchell, output
sharpening 0.5 / 0.8 px / 0.016) and **HDR** (AVIF, Rec.2020, HDR PQ, quality 100, speed 2, full size
9504 x 6336). Both are HDR; neither is SDR. Each photograph's develop recipe is its run's
`result.strehl-edits.json` (copied to scratch, used as `--recipe`).

### Two kinds of picture in this atlas

1. **Published**: the owner's own exported AVIF files as they are on disk. Decoded with `imagecodecs.avif_decode`
   (10-bit PQ codes, Rec.2020).
2. **Today's develop**: the owner's own master from the run above, developed by the round's reference build
   `C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe` (candidate 19) with the owner's recipe:
   `strehl-cli develop <master.tiff> --recipe <edits.json> --hdr --color-space rec2020 --quality 100 --speed 6
   --out <x.avif>` (exit 0 for all five; 16-49 s each; speed 6 instead of the presets' 0/2 to save time, which
   changes AV1 coding only). This is what the owner would export today from the pictures in the library.

**Today's re-stack (a fresh render of the captures at today's defaults) was not run**: the memory floor of
the brief was never met (see "Renders"). The render harness is ready (`qh-atlas/scripts/render.py`, the
desktop's environment for a four-shot capture, read from `crates/strehl-ui/src/jobs.rs`
`render_command_with` and `configure_render_environment`, plus the round's limits and an isolated
`STREHL_CACHE_DIR`). Every claim below says which picture it rests on.

## Method

- Tiles of 256 px over the full 9504 x 6336 picture (888 tiles), per-tile indicators
  (`qh-atlas/scripts/atlas.py`), each first made to fail on a synthetic tile (`tables/indicator-controls.txt`):
  ground level and colour; glow at 2-12 px from the silhouette against 40-90 px; lateral colour (phase
  correlation of the channels' gradient maps); spectral peaks at 0.5 and 0.25 cycles/px on green and on R-G;
  negative lobes beside edges in the master; noise relative to level in the quietest quarter of 16 px blocks;
  fine-band energy per 32 px block against its neighbours (soft islands); 5x5 code plateaus on a gradient
  (banding); pixels at the PQ peak (clipping, and partial-channel clipping); isolated specks on the ground;
  secondary autocorrelation peaks (doubled edges).
- Purpose-built measures where a class showed up: black-core counter (`holes.py`), far-ground level
  (`ground.py`), ground light against distance from the subject (`profile.py`), period-2 alternation after the
  site-lift spec's demodulated second difference (`period2.py`). Each has its control in its table.
- Crops of at most 400 px native (some shown enlarged by an integer nearest-neighbour factor, `zN` in the name),
  origin and size in the file name (`x-y-size`). Fixed display transforms (`crop.py`): **T1** PQ to linear over
  203 nits, Rec.2020 to Rec.709, identity to 0.8 then an exponential knee to 1.0, sRGB; **T2** T1 after +4 stops
  (ground, glow); **T3** T1 after -2 stops (highlights, as an HDR display shows them). A master crop uses the same
  transform after BT.709 to Rec.2020.
- The viewer was commissioned (rule 48): a 0.45 cycles/px grating resolves at 400 and at 600 px.
- Known traps kept: the noise indicator is fooled upward by fine texture (control: a noiseless 3 px texture reads
  0.020 against 0.009 for 1 % noise); the soft-island indicator fires on dark gaps between scales; the specks
  and ground indicators fire on dim parts of the subject under 1 nit. These ranked where to look; the crops
  decided.

## Catalogue (ranked by visibility at the owner's export sizes)

"Native" is the HDR preset (full size, the owner's own transform for viewing is not known; T1/T2/T3 as in Method);
"Web" is the Web preset (2546 px long edge): the owner's own Web files for the published pictures, the
emulation (`web.py`) for the fresh renders. "Fresh" means seen in a render of today's build from the RAWs.

### Made by today's build (fresh renders)

| Rank | Class (entry) | Looks like | How often | Native | Web | Seen fresh |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Magenta patches at specular rims (06) | pink or violet blotches in white highlights | green-gold scarab 49 patches of 9 px or more (largest 142 px); green scarab 2 small; others none | visible at T3 (as HDR shows highlights) | a faint pink smudge at T3 | yes |
| 2 | Coloured halo outside the silhouette (07) | a thin magenta or blue line on dark-side edges | red/blue spill 1.2-1.5x green on 3 of 4 subjects | the harlequin's leg edge at T1, enlarged | 1-2 px band | yes |
| 3 | Grey collar where the ground key stops (04) | each claw, seta, tubercle in a dim grey bubble | every keyed edge: 54 % of pixels non-zero at 17-32 px (green scarab), 10 % (weevil) | not at T1; clear at +4 stops; 0.1-0.4 nits on HDR | not visible (1-2 px) | yes |
| 4 | Residual grid on glints (02, residual) | faint pixel grid on a few glints | one box of the green scarab 68-156x the median | only enlarged at T3 | no | yes |
| - | The fold never ends with a 512 MB read-ahead on reactive-highlight captures (08) | no picture | 6 of 6 attempts on 2 captures | - | - | yes |

### In the owner's published files, gone after a re-export or re-stack

| Rank | Class (entry) | Looks like | How often | Native | Web | Fixed by |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Black pits in blue glints (01) | pure black cores in blue scales | 15-2300 per published file | plainly at T1 | larger pits as dark dots | re-export (fresh: 0-1) |
| 2 | Period-2 zipper and grid (02) | alternating columns, pixel grid | green-gold scarab, green scarab, weevil, dragonfly | at T1 (dragonfly), T3 (green-gold scarab) | not visible | re-stack (fresh: gone) |
| 3 | Ground not black (03) | faint navy veil | 4 of 8 HDR files | not at T1; faint at +4 stops | the same | opening in Develop and exporting (argued) |

Not a defect at the owner's sizes: ringing, lateral colour shifts, clipped plateaus, banding, specks, doubled
edges and soft islands (see Negatives).

## Renders in the first pass

None. The brief then let a render start with 33 GB available and stopped it under 10 GB; the PC showed
29.7-32.8 GB available with nothing of this lane running, and a full-size four-shot render peaks at 26.8-29.4 GB
private, so no render could run inside those limits. The coordinator changed the conditions at about 02:10; the
renders of the second pass are listed in "Second pass: fresh renders".

## Entries

### qh-atlas-01: black pits in saturated blue and violet glints of the published files
- Where: develop (export), already fixed in the product; the loss is in the owner's files on disk.
- What is lost today: the brightest blue and violet scales and glints of the butterfly, the green scarab and the
  weevil carry pure black cores, one pixel to about 180 pixels across, in the files the owner has published.
  Exported again from the same masters with today's build, they are gone.
- Evidence: MEASURED. `holes.py` (near-black components, max channel under 0.003 of reference white, 1-400 px,
  whose 2 px ring averages over 0.5 of reference white in its largest channel; control: a planted 9 px hole is
  found, a clean glint and a dark patch on the ground are not; `tables/holes.txt`). Published against today's
  develop of the same master and recipe (command in "Two kinds of picture"):

  | Picture | Published: holes / pixels | Today's develop: holes / pixels |
  | --- | --- | --- |
  | butterfly HDR-2 (12-07) | 157 / 860 (largest 94 px) | 2 / 2 |
  | butterfly HDR (12-06) | 164 / 1009 (largest 178 px) | (same master) |
  | green scarab HDR-2 (12-05) | 2300 / 2721 | 24 / 25 |
  | green scarab HDR (12-02) | 210 / 1266 (largest 107 px) | not developed |
  | glitter weevil HDR (3) (12-05) | 757 / 956 | 0 / 0 |
  | glitter weevil HDR (2), HDR (11-24, 11-23) | 118 / 642, 61 / 245 | not developed |
  | green-gold scarab HDR (12-05) | 15 / 134 (largest 105 px) | 1 / 1 |
  | dragonfly HDR (11-26) | 36 / 136 | not developed |
  | harlequin, lycorma HDR (11-22, 11-23) | 0 / 0 | 0 / 0 |

  Crops (T1, z2 unless named): `qh-atlas/crops/e1-bfly-blue-glints-pub-vs-today-4059-3164-200-T1z2.png`
  (left published, right today's develop; black cores in the blue glints at left only),
  `e1-bfly-hole-pub-vs-today-6219-1659-200-T1z2.png` (the 94 px hole in a blue scale),
  `e1-gscarab-holes-pub-vs-today-1413-1822-200-T1z2.png` (black pixels sprinkled through the blue rim),
  `e1-weevil-holes-pub-vs-today-6190-2850-200-T1z2.png` (black pixels in blue scales). At the Web size the
  94 px hole survives as a dark navy dot of about 3 px: `e1-bfly-hole-pubweb-1643-421-100-T1z4.png` (crop of
  the owner's `butterfly-result-Web.avif`). Seen with my own eyes in all five crops.
  The library index lists 32 exports, 30 still on disk; the newest was written on 2026-12-07 08:53
  (`tables/library-exports.tsv`), so every published file predates D1.
- Cause: VERIFIED as the develop's rule, not the stack: the owner's master holds the glint as a bright blue with
  negative red and green (printed values at (4158,3264): R -4.78, G -3.14, B 32.3 in BT.709 master units), and
  today's develop of the same master no longer turns it black. This is frontier item D1 ("black holes in
  saturated lights", a bug fix, on since the frontier round); the owner's files predate it.
- Proposed fix: re-export the affected photographs from today's desktop (no re-stack needed for this class):
  the butterfly (both HDR files and both Web files), the green scarab (HDR, HDR-2 and their Web files), the
  glitter weevil (all three HDR files), the green-gold scarab and the dragonfly. Product side, so this does not
  recur after the next fix: the library already records each export's build (`projects.json`
  `photo_exports`); a short list of "export-affecting fixes" (build id, what changed) would let the desktop
  mark exports written before a fix with "export again". Name: an `export_fixes` table beside the presets; no
  engine change.
- Expected gain: every black pit gone at native scale (today's develop leaves 0-24 one-pixel components per
  picture against 15-2300 components); at the Web size the larger pits stop reading as dark dots.
- Cost and risks: export time only (minutes per picture at the owner's speeds). Re-exporting also brings in
  every other develop change since (the gamut knee, the ground key, relief off): the owner should look at each
  before replacing a published file. No rule 51 exposure.
- Control: the same counter on today's develop of the same masters (the null: if the counter counted real dark
  gaps it would not fall from 2300 to 24 on an unchanged master). Placebo: harlequin and lycorma, without
  saturated blue glints, read 0 in both.
- Known ground: FR D1 (`docs/proposals/2026-12-image-quality-frontier.md` section D1, built and on). New: the
  count in the owner's published files and the fact that none of them has been exported again.
- Confidence: high. The defect, its absence after re-export and the cause are each shown on the same master.
- Second pass: SETTLED on fresh renders. The fresh HDR exports hold 1 one-pixel black component (green-gold
  scarab) and 0 on the green scarab, weevil, harlequin and dragonfly (`tables/fresh/*-holes.txt`).

### qh-atlas-02: period-2 zipper and pixel grid in pictures stacked before site lift
- Where: engine (the fold), fixed by site lift on 2026-12-06; the loss is in the owner's masters and files.
- What is lost today: in the green-gold scarab a one-pixel column alternation runs along the bright green
  band beside the elytra's specular stripe; in the dragonfly a pixel grid covers the blue glow around the eye's
  highlight; the weevil's scales carry a fine checker in their colour. All are at native scale; none survives
  to the Web size.
- Evidence: MEASURED. `period2.py` (the site-lift spec's demodulated second difference along x, along y and on
  the diagonal, per 32 px block of the subject, over the block's level; control: a planted 1 % column
  alternation reads 0.0100 in x only, a planted 1 % checker 0.0099 in the diagonal only, a ramp with noise
  0.0003; blind spot: a real glint or thin line reads high; `tables/period2.txt`). Share of subject blocks over
  1 %, x / y / diagonal:

  | Published file (build date of its master) | x | y | diagonal |
  | --- | --- | --- | --- |
  | green-gold scarab (12-05) | 0.135 | 0.058 | 0.005 |
  | green scarab HDR-2 (12-05) | 0.317 | 0.330 | 0.027 |
  | dragonfly (11-26) | 0.214 | 0.222 | 0.004 |
  | glitter weevil (3) (12-05) | 0.011 | 0.011 | 0.018 |
  | butterfly HDR-2 (12-07, after site lift) | 0.033 | 0.044 | 0.001 |
  | harlequin (11-22) | 0.001 | 0.001 | 0.000 |
  | lycorma (11-23) | 0.000 | 0.000 | 0.000 |

  The green scarab's share is mostly glints (the strongest block away from glints reads 0.010); the green-gold
  scarab, the dragonfly and the weevil were checked by eye. Crops:
  `e2-ggs-zipper-today-vs-pub-4900-4500-200-T3z2.png` (left today's develop, right published, T3: the column
  alternation in the green band, identical in both, so it is in the master),
  `e2-ggs-zipper-highpass-4950-4600-96-x4z3.png` (diagnostic: green and R-G minus their 3x3 mean, x4),
  `e2-dfly-grid-pub-6400-1570-160-T1z2.png` (the grid in the eye's blue glow, visible at T1),
  `e2-weevil-checker-highpass-today-vs-pub-6464-2368-96-x6z3.png` (diagnostic: a maze-like R-G pattern at the
  pixel pitch over the scales; at T1 it is hard to see). Web size: `e2-ggs-zipper-pubweb-1300-1195-80-T3z4.png`
  and `e2-dfly-grid-pubweb-1700-410-80-T1z4.png`, crops of the owner's Web files at the same places: no pattern.
  Seen with my own eyes: the green-gold scarab and dragonfly crops; the weevil's only in the high-pass view.
- Cause: VERIFIED for the green-gold scarab as the fold's period-2 hand-over, by known ground: the site-lift spec
  (`docs/proposals/2026-12-site-lift-fold-spec.md` section 1) measured this pattern in the box x 4955-4995,
  y 4590-4670 of the ladder scarab, which is this subject in this framing, and site lift took its column
  alternation from -2.31 / -2.02 / -2.50 % to -0.02 / -0.02 / -0.01 %. The butterfly, stacked the day after site
  lift, reads an order lower. For the dragonfly and the weevil the same cause is ARGUED (stacked 11-26 and
  12-05, before site lift; same signature), not shown on a fresh render (see "Renders"). The dragonfly's grid is
  in its master, not added by the export: on a 96 px box at (6420,1590) the green's power at 0.5 cycles/px is
  4400x (x) and 6000x (y) the box's median spectral power in the master, against 9500x and 10200x in the
  published file (`hpview.py`, its printed line kept in `tables/dragonfly-master-period2.txt`).
- Proposed fix: re-stack the green-gold scarab, the green scarab, the glitter weevil and the dragonfly at today's
  defaults, then re-export (which also clears qh-atlas-01). Product side: the same "export-affecting fixes"
  list as qh-atlas-01, with "stack again" for engine fixes (site lift, 2026-12-06).
- Expected gain: the column alternation in the green-gold scarab's bright band from about 2 % to about 0 % of
  the level at native scale (the spec's figures on the same box); nothing at the Web size.
- Cost and risks: one render per photograph (minutes each); the owner's region repairs, if any, need their
  recipe. A re-stack changes everything else that changed since 12-05 (glint layer, Lanczos clamp, restoration
  gate): compare before replacing.
- Control: the frames do not carry it (site-lift spec, `STREHL_ONLY_FRAME=86`: -0.1 %); the harlequin and lycorma
  read 0.000-0.001 (no such pattern) on the same estimator.
- Known ground: SL W1-W7 (`STREHL_SITE_LIFT`, default on). New: the owner's published files still carry it and
  the dragonfly is affected too.
- Confidence: high for the green-gold scarab (same box, fix measured there); medium for the dragonfly and
  weevil until a fresh render of each shows the pattern gone.
- Second pass: SETTLED on fresh renders of all four subjects: the pattern is gone after a re-stack (box powers
  and tile peaks in "What the fresh renders settled"; crops `f2-*`; owner pairs `owner-pairs/e2-*`). The table
  above (share of blocks over 1 % on the exports) is withdrawn as a measure of the zipper: the fresh green-gold
  scarab's export reads 0.127, nearly the published 0.135, with no zipper in its master. A faint residual grid
  remains on some glints (68x and 156x the box median on one green scarab glint), visible only enlarged.
  Confidence now high for all four.

### qh-atlas-03: the ground is not black in four of the owner's eight published HDR files
- Where: develop (the ground key was never applied to these photographs); the loss is in the files on disk.
- What is lost today: the ground of the harlequin, the lycorma, the green-gold scarab and the butterfly sits at
  0.009-0.055 nits with a blue cast instead of black; the green scarab, the weevil and the dragonfly are black.
  On an HDR screen in a dim room this is a navy veil over the whole ground, at every export size.
- Evidence: MEASURED. `ground.py` (the far ground: more than 60 px from anything over 1 nit; control: a keyed
  synthetic reads all-zero 1.0, a band lifted to code 60 reads 0.70 and 0.026 nits; `tables/ground.txt`):

  | Published HDR file | far ground share | share all-zero | mean / p99 nits | mean code R / G / B |
  | --- | --- | --- | --- | --- |
  | harlequin (11-22) | 0.43 | 0.0006 | 0.029 / 0.102 | 28 / 36 / 50 |
  | lycorma (11-23) | 0.48 | 0.0006 | 0.055 / 0.087 | 43 / 48 / 66 |
  | green-gold scarab (12-05) | 0.71 | 0.050 | 0.009 / 0.021 | 21 / 17 / 31 |
  | butterfly HDR-2 (12-07) | 0.09 | 0.0007 | 0.020 / 0.037 | 27 / 32 / 32 |
  | green scarab HDR (12-02, earlier export) | 0.63 | 0.003 | 0.061 / 0.101 | 42 / 51 / 69 |
  | green scarab HDR-2 (12-05) | 0.64 | 0.9996 | 0 | 0 |
  | glitter weevil (3), dragonfly | 0.62, 0.47 | 0.9999, 0.9997 | 0 | 0 |

  Today's develop of the same masters with the same recipes gives the same ground (harlequin 0.029 nits,
  green-gold scarab 0.009 nits): the recipes of the four lifted files carry no `backdrop`.
- Cause: VERIFIED that it is the recipe: the keyed files' recipes hold a ground key (`backdrop.key = ground`), the
  lifted ones none. Today's desktop seeds the ground key when a photograph is opened in Develop
  (`crates/strehl-ui/src/edit-workspace.rs`, `seed_ground_key`, owner's decision of 2026-12-05), so opening and
  exporting again would key them: ARGUED from the code, not run (no desktop may be started against the owner's
  library). UNVERIFIED: why the butterfly, exported on 12-07 by a build with seeding, has no key (perhaps the
  seed's measurement failed on a frame with 9 % ground, or the export ran from a state loaded before seeding).
- Proposed fix: open each of the four in today's Develop, check the seeded key, export again. Product side: at
  export, when the recipe has no backdrop and the far ground of the developed picture is not zero, say so in the
  export result ("ground not keyed: 0.03 nits") rather than writing silently.
- Visibility, said plainly: at native scale and T1 the lifted ground cannot be told from black; at +4 stops (T2)
  it is a faint navy (`crops/e3-harlequin-ground-pub-8400-4600-256-T2.png`, and the same at the Web size,
  `e3-harlequin-ground-pubweb-2250-1230-128-T2z3.png`). It is measurable everywhere and visible at best on a
  dark-adapted HDR screen. By rule 57 this would be a reason to stop, except that the owner's requirement is
  stated as exact black and the fix costs nothing.
- Expected gain: ground from 0.009-0.055 nits to exactly 0 over 43-71 % of the picture area, all sizes.
- Cost and risks: none in render time. The key's own collar (qh-atlas-04) comes with it.
- Control: the far-ground mask excludes the subject and its glow (60 px); the keyed files read exactly 0 on the
  same measure.
- Known ground: owner's black-ground requirement; ground key (`STREHL_TONE_GROUND=key`, Develop key, robust
  ground region, 12-05 to 12-09). New: which published files are not keyed, and that the export path does not
  warn.
- Confidence: high for the measurement; medium for "opening re-seeds it" until tried in the owner's desktop;
  low for visibility to a viewer.
- Second pass: not settled. Fresh renders developed with the saved recipes keep the same ground (harlequin
  0.0295 nits, green-gold scarab 0.0080 nits), as expected: the command line never seeds a key.

### qh-atlas-04: a scalloped grey collar where the ground key stops
- Where: develop (the ground key's level rule) acting on glow that is in the master (engine or optics).
- What is lost today: with the ground keyed to black, the glow beside the silhouette is kept as subject for
  15-30 px and then cut to black along a line that follows every bump of the outline; at +4 stops it reads as a
  dim grey bubble around each tubercle and claw. On an SDR screen it is invisible (T1); on an HDR screen in a
  dark room the collar is 0.1-0.4 nits against 0.
- Evidence: MEASURED. `profile.py` (ground light by distance from anything over 1 nit; control: a planted 0.5 nit
  exp(-d/8) collar reads 0.42 / 0.33 / 0.22 / 0.11 / 0.03 nits over the bins; `tables/ground-profile.txt`).
  Green scarab, today's develop, keyed: 1-2 px 0.755, 3-4 px 0.507, 5-8 px 0.391, 9-16 px 0.273, 17-32 px
  0.112 nits (58 % of pixels non-zero), 33-64 px 0.014 nits (9 %). The same with the key removed from the recipe
  (causal arm, `develop --recipe gs-edits-nokey.json`): identical to 16 px, then 0.136 / 0.054 / 0.040 nits,
  100 % non-zero. Weevil (keyed): 0.704 / 0.391 / 0.222 / 0.080 / 0.015 nits. Crops: 
  `e4-gscarab-collar-today-vs-pub-4300-4860-192-T2z2.png` (T2: the collar outline in today's develop and the
  published file), `e4-gscarab-collar-key-vs-nokey-4300-4860-192-T2z2.png` (T2: keyed against unkeyed: without
  the key the glow fades into a lifted ground and there is no outline), `e4-gscarab-collar-today-4300-4860-192-
  T1z2.png` (T1: not visible), and two more keyed-against-unkeyed pairs on leg setae,
  `e4-gscarab-setae-key-vs-nokey-1800-1900-192-T2z2.png` and `e4-gscarab-setae-key-vs-nokey-6150-1000-192-
  T2z2.png` (each seta and claw sits in its own grey bubble with a hard outer edge). Seen with my own eyes.
- Cause: VERIFIED for the outline: it is the key's boundary (it moves with the key, it is absent without it).
  The light inside it is in the master before any key; whether it is the merge's glow or optical veil is not
  shown here (see known ground). A wider key softness (`softness` 3 stops instead of 1) did not move it
  (17-32 px 0.112 -> 0.099 nits): the collar is above the key's level, so a level rule cannot remove it without
  also darkening dim parts of the subject.
- Proposed fix: not yet. The experiment that would tell: a spatial key that also uses distance from the in-focus
  silhouette (the depth map the render already writes, `STREHL_DEPTH_MAP`), tried on the green scarab and the
  weevil, judged at T2 for the outline and at T1 on dim hairs and claws for loss.
- Expected gain: an even fall from subject to black instead of an outlined band; HDR screens only.
- Cost and risks: a spatial key can eat real hairs (the estimator's halo correction did: known ground below).
- Control: the unkeyed arm above; the synthetic profile control.
- Known ground: pooled evidence halved the glow (`STREHL_PYRAMID_POOLED_EVIDENCE`); guide tone N4 refuted; halo
  correction erases real hairs (`STREHL_FIX_HALO`); veil correction exists only on the estimator. New: the key
  makes the glow's end visible as an outline.
- Confidence: medium for the defect (shown at +4 stops; its visibility on the owner's HDR screen is not
  checked); low for any fix.
- Second pass: SETTLED that today's build still makes it: fresh green scarab with the owner's key, 17-32 px
  0.107 nits and 54 % non-zero; weevil 0.014 nits and 10 %. At the Web size (emulated) it shrinks to a 1-2 px
  band that is not visible even at +4 stops (`crops/f4-gscarab-collar-fresh-webemulated-1640-262-64-T2z6.png`).
  Owner pairs: `owner-pairs/e4-*` (fresh render, keyed against the same with the key removed).

### qh-atlas-05: nothing has been exported since 2026-12-07, and nothing says the exports are stale
- Where: desktop (library and export).
- What is lost today: every picture the owner has published was written before D1 (01), and the ones stacked
  before 2026-12-06 before site lift (02); four lack the ground key (03). The desktop shows them as finished.
- Evidence: MEASURED. The library index (scratch copy of `projects.json`) records 32 exports, 30 on disk, the
  newest on 2026-12-07 08:53 (`tables/library-exports.tsv`); entries 01-03 measure what each carries.
- Cause: VERIFIED as far as the record goes: `photo_exports` stores each export's settings and path, and its
  version stores the photograph's hash, but no list of fixes exists to compare them against.
- Proposed fix: a small table of export-affecting fixes (build, date, "export again" or "stack again", one line
  of why) shipped with the desktop; the library marks each export older than an applicable fix and offers "Export
  again" with its recorded preset (the code path exists: `start_export_batch(again)` in
  `crates/strehl-ui/src/app-develop.rs`). Default on; it changes no pixel by itself.
- Expected gain: the owner's published set catches up with the product: entries 01-03 on the files they were
  measured on (black pits in 9 of the 11 HDR files checked, the zipper in at least 3 subjects, unkeyed ground
  in 4), and whatever else changed since on all 30.
- Cost and risks: none in render time; the risk is noise (too many marks): list only fixes that change what a
  viewer sees.
- Control: the counts in 01-03 are the evidence that the marked files differ; a fix with no measured change on a
  picture should not mark it.
- Known ground: none found in qh-ground's map for a stale-export marker. New.
- Confidence: high that the files are stale; medium that a marker is what the owner wants (owner's decision).

### qh-atlas-06: magenta patches at the rims of the specular highlights (second pass)
- Where: engine (highlight companions pinned in a channel) with capture (no shorter rung on this capture).
- What is lost today: inside and around the green-gold scarab's white specular stripes, patches of pink and
  violet up to about 140 px sit where the highlight should be white or green. The same picture rendered today
  has them in the same places.
- Evidence: MEASURED. `magenta.py` (pixels over 1.0 master unit whose green is under 0.85 of the mean of red
  and blue, in components; control: a planted 100 px patch in a white highlight is found, `tables/magenta.txt`).
  Green-gold scarab: owner's 12-05 master 47 patches of 9 px or more (1740 px); fresh master 49 (1907 px), largest
  142 px at (4849,4809) and 115 px at (4907,4575) in both. The master's values at the patch: a plateau of 6.72 in
  all three channels (the companion's ceiling) and, on its rim, green below red and blue (for example R 5.58,
  G 4.29, B 6.69). Crops: `crops/f5-ggs-magenta-pub-vs-fresh-4770-4730-160-T3z2.png` (published against fresh
  export, T3: the violet patch at the centre in both; the zipper beside it gone in the fresh one).
  Seen with my own eyes. Green scarab: 5 small patches in the old master, 2 in the fresh one (largest 14 px);
  weevil and harlequin none.
- Cause: VERIFIED in part by two arms on the same capture and cache (`render2.py`, one switch each):
  `STREHL_HIGHLIGHT_FUSION=off` leaves the stripe flat grey at the base ceiling with violet rims along all of it
  (`crops/f5-ggs-magenta-fresh-vs-fusionoff-master-4770-4730-160-T3z2.png`), so the companions remove most of the
  defect; `STREHL_HIGHLIGHT_KNEE=off` raises it to 111 patches (4613 px), so the chroma knee at 0.60 of the
  container halves what remains (`crops/f5-ggs-magenta-fresh-vs-kneeoff-master-4770-4730-160-T3z2.png`). What
  is left is where the companion itself pinned a channel: the plateau at 6.72 is the companion's ceiling.
  The rest is ARGUED: the knee works on the camera's container per frame and does not see a channel pinned in the
  companion after fusion.
- Capture arm: the owner's ladder capture of the same subject on the same plan and framing with one more,
  shorter highlight rung (`stack-1796555766941-2293`, never stacked into the library), rendered today and
  developed with the published recipe: 52 patches of 9 px or more (1674 px), the largest 47 px; the 142 px
  violet patch at (4849,4809) is gone, small ones remain along the stripe
  (`crops/f5-ggs-magenta-fresh-vs-laddercapture-4770-4730-160-T3z2.png`). A shorter rung shrinks the
  patches; it does not remove the class.
- Proposed fix: two parts. (a) Library: stack and publish the ladder capture of this subject instead of the
  12-05 capture (no code; the largest patches go). (b) Engine: where a channel is pinned in the companion that
  replaced a site (the fusion already counts "sites with a pinned sample in their footprint": 50.3 M on this
  stack), treat that site's colour as unknown and pull it to the neighbourhood's unpinned chroma, instead of
  leaving the pinned channel low. A switch `STREHL_HIGHLIGHT_PINNED_CHROMA`, default off until shown; the place
  is the highlight fusion's replacement step (`crates/strehl-cli/src/highlight-fusion.rs`). The knee moved to
  0.40 was the cheap arm tried first: `STREHL_HIGHLIGHT_KNEE=0.40` on the same capture and cache gives 37
  patches (1486 px; largest 128 px at the same place) against 49 (1907 px): a fifth less, not a fix.
- Expected gain: the 49 patches (1907 px) of the green-gold scarab at native scale; at the Web size the faint
  pink smudge (`crops/f5-ggs-magenta-web-fresh-emulated-vs-pubweb-1270-1262-64-T3z5.png`).
- Cost and risks: (b) could grey real violet glints (the butterfly has real magenta scales: 3649 "patches" on
  it are real colour); its control must be the butterfly and the dragonfly's blue eye.
- Control: the fusion-off and knee-off arms bracket the effect; the weevil and harlequin read 0.
- Confidence: high that the defect is made today (fresh render, crops, two arms); medium on the cause (the
  companion's pin is shown by the plateau, the rim mechanism is argued); low on fix (b) until built.
- Known ground: SP GH1-GH3 (highlight fusion, ceiling), `STREHL_HIGHLIGHT_KNEE` (BUILD-HIGHLIGHT), the exposure
  ladder (N13, captured on this subject on 12-06: "clipping gone"). New: the residue measured on the picture the
  owner published and on today's render of it, its cause split by two arms, and that the ladder capture shrinks
  but does not remove it.

### qh-atlas-07: a magenta or blue halo in the glow just outside the silhouette (second pass)
- Where: engine (the fold selects on green; red and blue follow green's choice while focusing elsewhere).
- What is lost today: the dim light within a few pixels outside an edge carries more red and blue than green,
  so dark-side edges wear a thin magenta or blue line; on the harlequin's leg against the unkeyed ground a dark
  blue line about 8 px wide runs along the edge.
- Evidence: MEASURED on the fresh renders. `rimspill.py` (per channel, mean light at 4-8 px outside the subject
  over the mean at 1-3 px inside, relative to green; control: a neutral halo reads 1.00, a planted halo with
  twice the blue reads 2.00; `tables/fresh/rimspill.txt`): blue / red spill against green 1.23 / 1.23
  (harlequin), 1.23 / 1.54 (green-gold scarab), 1.30 / 1.46 (green scarab, key removed so the ground is not
  cut), 1.07 / 0.92 (dragonfly). By thirds of the frame the harlequin reads 1.21-1.33 everywhere (not a radial
  pattern), the green scarab's blue 0.65 on the left and 1.86 on the right (partly radial). Profile across the
  harlequin's leg edge at (630-650, 4590-4600), fresh master: red falls from 0.105 to 0.003 in 4 px, blue
  takes 10 px (0.108 -> 0.004); the owner's 11-22 master has the same tail. Crops:
  `crops/f7-harlequin-blue-rim-fresh-610-4560-64-T1z5.png` (the blue line at T1),
  `f7-harlequin-leg-oldmaster-vs-fresh-480-4520-192-T1z2.png`. Seen with my own eyes on the harlequin; on the
  scarabs only as numbers.
- Cause: ARGUED from known ground: axial colour (red focuses 3-3.5 planes after green, blue 2-2.5 on the scarab,
  `qh-ground.md` section 2.9) with a fold that weighs every plane by green's focus. The partly radial blue on
  the green scarab may add a lateral-colour residual. No switch tests it today: `STREHL_AXIAL_CA` is refused
  with pixel shift and F3 (colour at its own focus in the fold) is stopped on a branch.
- Proposed fix: none new. The evidence here reopens the known "residual coloured rim" item (DI A19, proposed,
  never built) with a measure that can be made to fail (`rimspill.py`) and four subjects' numbers.
- Expected gain: up to a third of the halo's red and blue (spill 1.2-1.5 to 1.0) at native scale; at the Web
  size the band is 1-2 px.
- Cost and risks: whatever F3 or the coloured-rim item costs; the known risk is detail loss (F3: three lines
  fail).
- Control: the neutral and planted halo above; the dragonfly, a nearly neutral subject at its edges, reads 1.07
  / 0.92.
- Known ground: DI A19 and 4S item 10 (residual coloured rim, open), F3 (stopped), `STREHL_AXIAL_CA` (refused
  with pixel shift). New: a falsifiable measure and that it holds on three of four subjects today.
- Confidence: medium for the measurement; low for the cause (argued, not shown).

### qh-atlas-08: today's build stops after the last frame on two captures, one of them tonight's (second pass)
- Where: engine (the end of the fold), on the captures planned with reactive highlight groups.
- What is lost today: the butterfly (`stack-1796648455445-2293`, the owner's most recent photograph) and the
  rig's close-up product stack of tonight (`night11\product\stack-1797591159745-115392`, 64 planes,
  four-shot groups with highlight rungs) cannot be stacked with candidate 19 under tonight's settings: every
  attempt with tonight's lean settings folds all planes and then stops working, with no output and no error,
  until stopped. With a larger read-ahead budget the night11 stack renders (below).
- Evidence: MEASURED, four renders, same capture, fresh cache each:

  | Render | Settings beyond the desktop's | Last log line (time) | Then |
  | --- | --- | --- | --- |
  | bfly | lean (workers 1, decode 3, read-ahead 512) | frame 99 of 99 folded, a heartbeat (02:26:58) | 11 min idle: CPU time flat over 5 s, all 50 threads waiting, GPU 6 %; stopped by me |
  | bfly2 | the same | the same point (02:55:40) | 300 s silent; stopped by the watchdog |
  | bfly3 | `STREHL_PYRAMID_WORKERS=2` | the same point | 300 s silent; stopped |
  | bfly4-gated | `STREHL_PIXEL_SHIFT_ASSEMBLY=gated` (N11 off) | the same point | 300 s silent; stopped |

  | n11 (night11 product) | lean | frame 64 of 64 folded, a heartbeat (03:49:20) | 300 s silent; stopped |
  | n11-hlf-off | lean, `STREHL_HIGHLIGHT_FUSION=off` | frame 64 of 64 folded (04:00:35) | 300 s silent; stopped |
  | n11-decode8 | `STREHL_DECODE_THREADS=8`, `STREHL_READ_AHEAD_MB=2048` | finished, 56.6 s | master 9c4616c75715 |
  | n11-ra2048 | `STREHL_READ_AHEAD_MB=2048` (3 decode threads) | finished, 64.5 s | the same master |
  | bfly7-decode8 | butterfly, `STREHL_DECODE_THREADS=8`, `STREHL_READ_AHEAD_MB=2048` | finished, 105.7 s | master 128a52033a6c |

  A healthy render at that instant prints the fold trace within seconds of its last frame (the green-gold
  scarab's next line is `fold trace : 57.02 s of fold`). Log tails: `tables/fresh/bfly-stalled-log-tail.txt`,
  `bfly2-stalled-log-tail.txt`. The five other stacks finished with the same settings in 104-386 s. A render
  with the desktop's own resource settings (32 workers, the engine's default decode threads and read-ahead,
  bfly5-desktop) reached 45.4 GB private and 3.7 GB available in its first 59 s and was stopped by the memory
  watchdog before its fold; it was not repeated (it would starve the machine).
- Cause: not found. Not the pyramid worker count (1 and 2 both stop), not N11's rebuild of refused groups.
  What sets this capture apart in its log: 41 four-shot groups demoted to member 1 ("witness tiles disagree
  locally ... motion, a focus slip or a wrong member"; 3 on the harlequin, 0 on the others) and highlight fusion
  of demoted groups' member 1 ("5 of them a demoted base group's member 1"), a path the finished stacks never
  took. The one field in the capture manifests that separates the two stalled captures from the seven that
  finished (green-gold scarab and its ladder capture, green scarab, weevil, harlequin, dragonfly) is the plan's
  `highlight.react: true`; both stalled captures have it, none of the finished ones does (CORRELATION only).
  Highlight fusion is not the cause: the night11 stack with `STREHL_HIGHLIGHT_FUSION=off` stops at the same
  point (n11-hlf-off, 04:00:35, stopped at 04:05:35). Where it stops, from the code
  (`crates/strehl-cli/src/merge_cmd.rs`, the fold's `std::thread::scope` at about line 11469 and its end at
  11680-11687): after the last frame is folded and before `fold_trace::report`, the fold drains the device
  (`gpu.wait_idle`), finishes the chunk, stops the decode-ahead (`ahead.stop()`), ends the highlight pass,
  clears the preload and then joins the decoder and prefetcher threads. One of these waits forever; which one is
  not shown (no stack could be taken: no debugger on this PC).
  **The trigger is the read-ahead budget** (VERIFIED on the night11 stack): with `STREHL_READ_AHEAD_MB=2048` it
  finishes, both with 8 decode threads (n11-decode8, 56.6 s) and with the night's 3 (n11-ra2048, 64.5 s), and
  the two masters are identical (SHA-256 9c4616c75715...); with 512 it stops (n11, n11-hlf-off). 512 MB was the
  coordinator's lean setting for tonight; the brief's own was 1024 (not tried); the desktop sets none and
  takes the engine's default, so the owner's desktop is probably not affected (ARGUED, not run). It is still a
  hang the engine should not have: a small budget should cost speed, not deadlock. The two captures that stop
  are the two planned with reactive highlight groups (`highlight.react: true`); the harlequin, whose files are
  larger than the night11 stack's (44.5 against 38.5 MB on average), finishes at 512 MB, so file size alone does
  not explain it.
- Proposed fix: find the wait at the fold's end that a full read-ahead budget can starve (decode-ahead stop,
  prefetchers, preload clear; `merge_cmd.rs` about 11460-11687) and make a full budget block a reader without
  blocking the fold's end; a test that folds a reactive four-shot capture with a budget smaller than one group's
  files. Also an engine watchdog: the end of the fold reports what it still waits on after 60 s. The owner's desktop, which runs with 32
  workers and no watchdog, should be checked on this capture by the root (UNVERIFIED whether it hangs there).
- Expected gain: the owner's newest photograph can be stacked again; a hang becomes a message.
- Cost and risks: none in picture terms.
- Control: the four other subjects and the dragonfly under the same settings and build finished.
- Known ground: none found in `qh-ground.md`.
- Confidence: high that it stops (six times, two captures) and on the trigger (read-ahead 512 against 2048,
  same capture, same master when it finishes); low on the exact wait.

## Negatives

Looked for and not found, on today's develop of the five masters (tile tables `tables/rank-dev-*.txt`; the
published butterfly `rank-pub-bfly.txt`), with the crops that decided:

- **Ringing beside edges** (negative lobes in the master at 1-16 px outside the silhouette): the 0.5th percentile
  of master luminance there is positive in the median tile of every subject, and the share of pixels below
  three noise sigmas is 0 in the median tile (largest 0.07 on the green-gold scarab's leg tips, 0.029 on the
  green scarab). The large negative master values that do exist are colour, not ringing: a saturated blue
  glint at (4158,3264) of the butterfly holds R -4.78, G -3.14, B 32.3 (out of BT.709 gamut), which is
  qh-atlas-01's input. Control: a planted -0.01 lobe reads 0.34 of pixels.
- **Lateral colour fringes**: the shift between the red and green gradient maps per tile has a median of 0.00-0.05
  px and a 90th percentile of 0.05-0.11 px on all five subjects; the largest values (0.36 px on the butterfly,
  1.66 px on a dark weevil tile) are dark, low-contrast tiles where the phase correlation has nothing to hold
  (crop checked: `q-gw-fringe`, no fringe). Control: a planted 1.0 px red shift reads 0.95 px, 0.5 px blue reads
  0.50.
- **Clipped or flattened highlights at the export's peak**: at most 2.2e-6 of pixels within 2 codes of each
  file's maximum PQ code (772 = about 1000 nits); no plateau in the histograms' tails. The highlight compression
  of the owner's recipe rolls them off instead. (Colour inside near-white highlights is a different matter:
  see ideas not tested, E5.)
- **Banding in the 10-bit exports**: the share of 5x5 single-code plateaus on gradients is 0.000 in the median
  tile of every subject; the highest tiles (0.19 on the weevil) are on its bright, glinting edge, not on a dark
  gradient (crop `q-gw-band`). The keyed ground is exactly 0, which is a constant field, not banding. Control: a
  noiseless quantised ramp reads 0.72, the same ramp with 0.8 code of noise 0.00.
- **Specks and dust on the keyed ground**: none found on the keyed weevil and green scarab beyond the subject's
  own dim parts (the specks indicator fired on dark textured body areas under 1 nit; crop `q-gw-specks`).
- **Doubled edges**: the autocorrelation indicator ranked fur and scale rows (periodic texture); the crops of the
  top tiles (`q-bfly-double`) show parallel hairs, not doubled edges.
- **Soft islands inside sharp regions**: the block-energy indicator fired only on dark gaps between scales or
  tubercles (crops `q-bfly-soft`, `q-gs-soft`); no soft patch inside a sharp region was found by eye at the top
  tiles. The indicator is weak (it is not normalised for local level), so this negative is weak.
- **Glow at the wing edge of the butterfly** (the highest glow tiles): at +4 stops the ground is black to the
  fringe scales (`q-bfly-glow`).
- **Second pass, on the fresh renders** (`tables/fresh/*-rank.txt`): the same negatives hold. Ringing: the
  only hit (weevil tile 1536,4352, 0.64 of pixels) is one lone speck on the keyed ground at (1619,4485)
  (`crops/f6-weevil-lone-speck-fresh-1536-4352-256-T2.png`): a dust-tool job, not ringing. Banding: the weevil's
  highest tiles (up to 0.35) are code-0 plateaus where the ground key meets the subject, a constant black, not
  contours (the indicator should exclude code 0; noted, not changed). Soft islands: dark pits between hairs
  (harlequin 5920,1376) and dark stripes (green-gold scarab), not soft patches. The harlequin's femur that looked
  soft sits at focus index 66-85 of 162 in the fresh depth map, inside the stack, with full contrast: no depth
  gap; it looks the same in the old and fresh renders. A diagonal peak in dark noise on the weevil (19x the box
  median) is not visible in an x8 high-pass view.

## Ideas not tested

Each is a lead without the evidence an entry needs; the test that would settle it is named. (The first pass's
E5, magenta inside white speculars, became entry qh-atlas-06; its "soft legs on the harlequin" was settled as a
negative by the fresh depth map.)

- **A spatial ground key** (qh-atlas-04's fix): key strength from distance to the in-focus silhouette (the depth
  map the render writes) as well as level. Test on the green scarab and the weevil: the outline at T2, the dim
  setae and claws at T1.
- **Pinned-channel chroma in highlight fusion** (qh-atlas-06's fix b): treat a site whose companion pinned a
  channel as unknown colour. Test on the green-gold scarab's box (4770,4730), with the butterfly's real magenta
  scales and the dragonfly's blue eye as the controls that must not grey.
- **Coloured speckle in the butterfly's dark fur** (5440,4160): iridescent hair or chroma noise. Test: two single
  four-shot planes at that depth, same crop and transform; real colour is in both, noise is not.
- **A residual grid on glints and in smooth defocus** (green scarab glint 68-156x, night11 defocus 210x the box
  median at 0.5 cycles/px): measurable, not visible at T1. Test: the site-lift spec's `period2.py` on those
  boxes with `STREHL_SITE_LIFT` on against off, to tell a remainder of the old fold pattern from something new.
- **"Export again" marking in the library** (qh-atlas-05): count how many `photo_exports` predate D1, site lift
  and the ground-key seeding (a script over `projects.json`), then ask the owner whether a mark is wanted.
- **The read-ahead stall in the owner's desktop** (qh-atlas-08): the desktop sets no read-ahead; whether the
  engine's default can be filled the same way on a large reactive capture is untested. Test: the butterfly from a
  test desktop instance with the owner's settings copied to scratch (not run: a desktop on this PC tonight would
  have needed the owner's settings and about 45 GB).

## Kept on disk

In git, under `qh-atlas/`: crops (`crops/`, `<entry>-<subject>-<what>-<x>-<y>-<size>-<transform>.png`; the
second pass's are `f*`), owner pairs with captions (`owner-pairs/`), tables with their controls (`tables/`, the
second pass's in `tables/fresh/`) and the scripts (`scripts/`).

In scratch `C:\strehl-scratch\impl\qh-atlas\` until the review has looked (about 7 GB): the fresh linear masters
and photographs of the owner's stacks and of tonight's close-up (`r\{ggs,gs,gw,hq,dfly,bfly7-decode8,
n11-decode8,ggs-ladder}\master.tiff` and `result.tiff`, about 0.75 GB each, with each render's `log.txt`), the
HDR exports developed from them (`dev\*-c19-hdr.avif`), and the render logs of the stalled and arm renders
(`r\<tag>\log.txt`). The arms' masters, the caches, the Web emulations, the tile tables and the scratch copies
of the owner's settings were deleted. Nothing was written under `D:\StrehlCaptures`, `D:\edited`, the rig's
capture folders or the owner's `%LOCALAPPDATA%\strehl` and `Pictures\Strehl`; there, only the three settings
files named above were copied, and the masters, render logs and edit sidecars of the owner's runs and the
published AVIFs were read.
