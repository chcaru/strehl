# qh-atlas: an atlas of visible defects in the owner's own pictures

Lane `qh-atlas` of the quality hunt of 2026-12-18 (brief: `README.md` in this folder). Territory: the finished
picture. Status: DRAFT, being filled in during the night. Author-run; nothing here has had independent review.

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

**Today's re-stack (a fresh render of the captures at today's defaults) could not be run during the first
half of the night**: the brief allows a render to start only with 33 GB of memory available, and the PC
showed 24-31.8 GB available from 01:35 (psutil `available`, with none of this lane's work running it read
29.7-31.8 GB). The render harness (`qh-atlas/scripts/render.py`, the desktop's environment for a four-shot
capture from `crates/strehl-ui/src/jobs.rs`) waited in the background the whole time. See "Renders" below for
what ran later. Every claim below says which picture it rests on.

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

To be completed below.

## Entries

To be completed below.

## Negatives

To be completed below.

## Ideas not tested

To be completed below.
