# Review of lane d6-gainmap

Reviewer: independent, branch `impl/review-screen`. Under review: [d6-gainmap.md](../d6-gainmap.md) and its
folder at `impl/d6-gainmap` 504794c05 (read from the commit; not merged here), against `briefs/d6-gainmap.md` on
main f145f1923. Scripts, numbers and pictures of this review are in [d6-gainmap/](d6-gainmap/). Scratch
`C:\strehl-scratch\impl\review-d6\` was deleted at the end. The owner's check folder
`C:\strehl-scratch\impl\d6-gainmap\for-owner\` is kept.

## Verdict

**The prototype stands, and one claim is now proven that the lane could only infer: Edge 159 does read and apply
an AVIF gain map.** The support table is weaker than it reads: the Edge, Safari-AVIF and Android-AVIF cells rest
on a user comment, a third-party review and a blog. The JPEG finding comes from libultrahdr's settings, not from
JPEG itself. The 0.5-code target was the wrong bar: today's own HDR file misses it by as much. One new defect:
on the HDR side the map lifts the pure black ground slightly.

## Reproduction

The lane's pipeline was rerun from its record: candidate 10's CLI (`8cb96750...`), the same develops, the
emulated reduction, and libavif 1.4.2's Windows binaries. The download's SHA-256 is `cb2d9fea...`, and the
three executables match the lane's hashes. The develops, the 2546 px renditions, `gm-q99.avif` and
`today-hdr-q99.avif` are byte-identical to the lane's for all three pictures (VERIFIED, `results/identities.txt`,
`results/for-owner-sha256.txt` against the lane's `outputs-sha256.txt`). The sizes and the HDR-side table
reproduce exactly (`results/<tag>-check.json`, `<tag>-sizes.json`). libultrahdr was not rebuilt, so the JPEG
rows were not rerun.

## 1. Does Edge apply the map at all?

An SDR screenshot of a file with an SDR base shows the base whether or not the map is read, so the lane's claim
1 proves nothing about the map. This review turned the roles round (`scripts/maptest.py`):

- The base is HDR: PQ, Rec.2020, 1 000-nit horizontal bars, base headroom 2.30.
- The alternate is SDR: vertical bars, headroom 0.
- On an SDR screen, a viewer that applies the map shows the alternate (vertical bars). One that ignores the map
  shows the base (horizontal).
- Control: libavif's own tone map gives vertical bars at headroom 0 and horizontal bars at 2.3. Column against
  row contrast is 168.5 / 0.1 and 0.5 / 166.9 (MEASURED).

Headless Edge 159 drew **vertical bars** (column contrast 168.5, row 0.1) for the gain-map file. A plain PQ file of
the same base drew horizontal bars ([screenshot](d6-gainmap/pictures/edge159-headless-maptest-hdrbase-horizontal-sdralt-vertical-then-sdrbase-then-plainhdr.png)).
So Edge decodes the `tmap` item and applies the map at the display's headroom (VERIFIED, `results/edge-runs.txt`:
fresh profile, network closed, exit 0, no process left). This agrees with Chromium's source: `DrawImageOp`
always draws a gain-map image through `SkGainmapShader` at the target headroom, and with an SDR base the weight
is 0 on an SDR screen.

`--force-color-profile=hdr10` changes nothing here: headless rendering keeps headroom 0. **What Edge shows on an
HDR screen cannot be told headless.** The same code path makes it likely, but it is not shown.

## 2. The support table, checked against primary sources

A web-only pass with generic queries, 2026-12-14. Each line: the lane's cell, then the review's finding.

- **Chromium, JPEG gain maps from 116.** Primary source: on by default at 116.0.5845.96, off at 115 (CONFIRMED).
- **Chromium, ISO 21496-1 JPEG from m127.** Primary source: Skia commit c6bb2106 is in `chrome/m127`, not m126
  (CONFIRMED).
- **Chromium, AVIF `tmap` from 129.** Primary source: off at 128.0.6613.84, on at 129.0.6668.58; current main has
  no flag (CONFIRMED). This review's test shows Edge 159 applies it (VERIFIED).
- **Chromium, SDR screen shows the base.** True for an SDR base: weight 0, the base is drawn. Chromium does apply
  the map at headroom 0, which only matters when the base is HDR (CONFIRMED, primary, and the test above).
- **Chromium, PQ without a map tone-mapped with Reinhard.** Contradicted for current Chromium:
  `cc/paint/tone_map_util.cc` is gone. `ui/gfx/tone_map_util.cc` calls Skia's tone map, which builds a
  reference-white curve (`SkHdrAgtm`, RWTMO), not Reinhard. The content peak does come from `clli`
  (CONFIRMED, primary).
- **Edge.** No Microsoft source. The only source is a user's comment in Mozilla bug 1832622 (SECONDARY). This
  review's test now covers Edge 159 on SDR.
- **Safari 26, HDR images.** Primary source: "support for HDR Images"; no format named (CONFIRMED, formats not
  stated).
- **Safari 26, AVIF gain maps.** Third-party review only (SECONDARY). WebKit bug 295354, "HDR AVIF gain map does
  not render properly", was closed as MOVED to Apple's tracker in 2025-07 and never marked fixed.
- **Firefox.** Bug 1832622 (JPEG gain maps): open, unassigned. Bug 1793091 (PQ too dark): assigned, patches in
  review, none landed (CONFIRMED, primary). No source on AVIF gain maps (NOT FOUND).
- **Apple system viewers.** WWDC24 10177 names HEIC and JPEG gain maps for Messages, Quick Look and Preview.
  AVIF is named only for PQ/HLG, not for gain maps (CONFIRMED for JPEG and HEIC; AVIF NOT FOUND).
- **Android.** Ultra HDR JPEG from API 34 and ISO 21496-1 JPEG from API 35 (CONFIRMED, primary). AVIF gain maps:
  only an AOM blog without a version (SECONDARY).
- **Windows Photos.** Its release notes say only "Improved HDR viewing", with no gain map named (NOT FOUND).
- **A viewer that does not know `tmap` shows the base.** AVIF 1.2.0 says to play one item of the `altr` group and
  to ignore unknown groups. libavif keeps the primary item as the base. No breakage reports were found
  (CONFIRMED). A precedent to watch: Firefox once failed on HDR AVIFs over a `clli` box (bug 1805436, since
  fixed).

**Who would see the HDR side, on present evidence:**
- Chromium browsers on HDR screens (primary source; this PC shows Edge applies the map).
- Probably Safari 26 (secondary only, and an open Apple bug).
- Nobody else is shown. Firefox, Android, Apple system viewers (for AVIF) and Windows Photos show the SDR base,
  which is the right SDR picture.

## 3. The JPEG finding: libultrahdr's settings, not the format

The lane's own metadata for `gm-q100.jpg` (`results/<tag>-gainmap-metadata.txt` on its branch) explains the miss:
- `useBaseColorSpace 1`: the map is computed in BT.709, so Rec.2020 colour beyond BT.709 cannot come back.
- Offsets of 1e-7, minimum boost 4.96e-5, maximum 236: an 8-bit map spread over about 22 stops, about 0.087 stop
  (6 % of light) per code step.
- libavif's AVIF map for the same picture: base colour space off, offsets 1/64, -1.73 to +2.48 stops, about 1.1 %
  per step (DERIVED from both files' metadata).

ISO 21496-1 allows the alternate's colour space and chosen offsets in a JPEG too. So a JPEG written with
libavif's choices should not show this miss (ARGUED; not built here). JPEG's own limits are 8-bit and usually
4:2:0, which is why its SDR side was 2.3 to 2.9 codes off where the AVIF was 0.5.

**The plan's reason still holds where it was meant to.** The plan said "JPEG first (widest support)":
- Apple's system viewers and Android document gain maps in JPEG (and HEIC), not AVIF.
- Chromium reads both.
- So for files sent to phones, JPEG reaches more viewers. For the site and browsers, AVIF is enough and keeps
  10-bit colour.

The lane's "AVIF first" is right for the Web preset and the site, and wrong as a general claim. Whether Apple's
and Android's readers honour a map computed in the alternate's colour space is UNVERIFIED.

## 4. The 0.5-code target: what the miss is, and where

Per pixel, the HDR side against the HDR rendition, by the rendition's luminance, as deltaE ITP (ITU-R BT.2124;
about 1 is just noticeable side by side), median / 99th percentile (MEASURED, `scripts/errmap.py`,
`results/errmap.jsonl`):

| File | Moth above 203 nits | Moth 1 to 203 nits | Scarab above 203 nits | Scarab 1 to 203 nits |
| --- | --- | --- | --- | --- |
| today's HDR file, q99 (its own coding) | 1.64 / 4.86 | 1.70 / 4.99 | 1.77 / 5.40 | 1.70 / 5.07 |
| gain-map AVIF, lossless | 1.00 / 2.91 | 1.25 / 3.52 | 0.89 / 8.41 | 1.31 / 3.99 |
| **gain-map AVIF q99 (the candidate)** | **1.76 / 5.23** | **1.83 / 6.31** | **1.78 / 8.33** | **2.11 / 7.79** |
| map at q80, base q99 | 5.16 / 17.5 | 2.35 / 15.2 | 6.11 / 16.7 | 3.56 / 17.1 |
| half-size map, q90 | 24.9 / 72.7 | 7.35 / 32.3 | 24.3 / 68.6 | 7.91 / 26.2 |
| single-channel map, q90 | 15.4 / 53.6 | 7.30 / 35.4 | 12.2 / 41.9 | 9.18 / 34.2 |

- **The candidate's HDR side is as close to the rendition as today's HDR file is.** Today's file at the same
  quality misses 0.5 codes too: 2.1 codes rms above white. So the 0.5-code bar measured nothing an eye could
  use. The lossless map is better than today's file. In the glints the candidate's 99th percentile is a little
  higher (5.2 to 8.3 against 4.9 to 5.4).
- **The large code errors are in near-black.** Errors over 20 codes sit at a median rendition level of 0.02 nits.
- **The black ground is lifted.** On the scarab's keyed ground (66 % of the picture, exactly 0 in the rendition),
  the decode gives 0.0025 nits (PQ code 40), against code 12 or less in today's file. A few pixels reach 0.1 nits
  at q99 and 0.67 nits with a q60 map (MEASURED, `results/ground.txt`). 0.0025 nits is under any screen's
  visible black (ARGUED). Specks of 0.1 to 0.7 nits on an OLED in a dark room may be seen, and the owner wants a
  pure black ground. The cause: the 8-bit map has no exact code for "no change", and the 1/64 offset then
  turns black into a small level (DERIVED). A Strehl writer should make 0 exact, or keep black at 0.
- **Half-size and single-channel maps are visibly worse**, not only measurably. deltaE ITP medians of 12 to 25
  above white. Seen as dimmer, hue-shifted scales in
  [the moth decode](d6-gainmap/pictures/d6g-hdrdecode-moth-x476-y100-s250-rendition-gmq99-ds2-g1-nits-over-1000.png):
  rendition, candidate, half-size, single channel, each as nits/1000 (ARGUED).

## 5. Sizes, and where the bytes go

At the same quality the gain-map file is larger than today's (MEASURED, sizes reproduce the lane's):

| | harlequin | moth | scarab |
| --- | --- | --- | --- |
| today's HDR q99 / SDR q99 / gain-map q99, MB | 4.22 / 3.69 / 6.70 (+59 %) | 6.08 / 7.24 / 9.45 (+55 %) | 1.89 / 2.08 / 2.73 (+44 %) |
| of which the map (gain-map less its SDR base) | 3.01 | 2.21 | 0.65 |
| of which the SDR base over today's file | -0.53 | +1.15 | +0.18 |
| at q90: today / gain-map, MB | 1.00 / 2.25 (+126 %) | 1.82 / 3.14 (+72 %) | 0.58 / 0.89 (+53 %) |
| base q99, map q80 / q60, MB | | 7.80 / 7.53 | 2.23 / 2.16 |

Most of the extra is the map. On the moth, the SDR base itself costs a fifth more than the PQ file: a 10-bit
sRGB coding spends more codes in the visible range. A cheaper map is not free: at q80 the HDR side's error is
three times the candidate's (above).

## 6. The lane's other claims

- **Claim 2, HDR side within 0.4 %.** Stands: reproduced byte for byte. Light is not the whole story (section
  4), and no HDR screen has seen it.
- **Claim 3, size +44 to +59 %.** Stands at q99. At q90 it is +53 to +126 %.
- **Claim 4, AVIF first, full-size three-channel map, a `tmap` item with PQ Rec.2020 and `clli`, extend
  `avif-serialize`.**
  - The map's form stands (section 4).
  - "Not JPEG" stands for the browser and site path only (section 3).
  - Add the ground lift to its risks.
  - The `avif-serialize` point was not re-read.
- **Claim 5, the Web preset to SDR today; site SDR tiers from the SDR rendition.** Stands; it matches the review
  of screen-rest. The site's handling of a gain-map source was not re-checked (ARGUED in the lane).
- **Claim 6, unverified viewers.** Stands, with the table corrected as in section 2.

## 7. The owner's check

`C:\strehl-scratch\impl\d6-gainmap\for-owner\index.html` holds three files per picture:
- today's kind of HDR Web file (the lane's stand-in, `today-hdr-q99`);
- the SDR export (stand-in, `sdr-q99`);
- the gain-map file (`gm-q99`).

They are at 2546 px, side by side at 1:1, in scroll-linked windows that start on each picture's glints. The page
has plain labels and no network reference. Hashes are in `results/for-owner-sha256.txt`, equal to the lane's for
the files it hashed. It renders in headless Edge on SDR as the three expected columns
([screenshot](d6-gainmap/pictures/owner-page-edge159-headless-sdr.png)). Nothing was opened on the owner's
screen.

**What the owner should look for:** with Windows HDR on, the right-hand picture's glints should be as bright as
the left-hand one's and everything else like the middle one; with HDR off, right and middle should look the
same; and the black ground should stay black.

## Scratch

Deleted: develops, renditions, files, decodes, libavif binaries, the Edge profile and screenshots, one
`Remove-Item -LiteralPath` per subfolder. Under rule 58 they are replaced by the lane's and this review's
commands (`scripts/develop.py`, `scripts/proto.py` with paths changed, `scripts/mapq.py`, `scripts/errmap.py`,
`scripts/maptest.py`) and the hashes above. Kept: `C:\strehl-scratch\impl\d6-gainmap\for-owner\` (9 files and
the page, about 44 MB).

## Review of the build (impl/d6-gainmap 7710e5465)

Code: 9 files, +1631 / -78, no dependency added. Built with the lane's target from its worktree (`cargo build
--locked --release`, "Compiling strehl-cli" and "strehl-edit" seen). The three pictures were exported at the
owner's Web preset by the lane's `gainmap-web` example. It calls the same `export_image` as the command line; the
command line has no reduced export. All nine files are byte-identical to the lane's (VERIFIED,
`build/results/checks.txt`). Scratch `C:\strehl-scratch\impl\review-d6b\`, deleted at the end. Numbers are in
`d6-gainmap/build/results/`.

### Verdict

**Fit to merge behind its switch: yes.**
- Off is byte-identical.
- The switch gates the command line.
- The tests pass.
- Nothing in the desktop can write the field.

**Fit to offer the owner as a default or a desktop choice: not yet.**
- In deep shadows the HDR side is worse than today's HDR file (claim 5).
- The file depends on viewers honouring map gamma 4: every one of the three pictures uses it on all three
  channels. A viewer that ignores the gamma shows the HDR side at 1 to 16 % of its light.
- The rule 56 trap reaches the whole export history, not only presets.

It is fit to show the owner on the check page.

### Claims checked

- **1, off unchanged.** VERIFIED. On the harlequin, the HDR AVIF and the JPEG are byte-identical across three
  arms: candidate 10, this build, and this build with `STREHL_GAIN_MAP=on` and no `--gain-map`.
  `develop --gain-map` without the switch exits 1 with the gate's message and leaves no file.
  `cargo test --locked -p strehl-edit`: 238 passed, 0 failed, including the export freeze.
- **2, the file.** Read against AVIF 1.2.0 and the ISO 21496-1 field order:
  - primary `av01` base;
  - `tmap` item with `ispe`, `pixi`, nclx and `clli`;
  - hidden `av01` map;
  - `dimg` 2 -> [1, 3];
  - `altr` group [2, 1] with a group id clear of the item ids;
  - `hdlr` first;
  - metadata version 0, multichannel, the alternate's colour space, rationals over 2^24, offsets 0/1, base
    headroom 0/1.

  Nothing was found that a conforming reader should reject (ARGUED: the ISO text was not at hand; the field
  order is libavif's). The fuzz section below says what a reader does when it does reject.
- **3, ground black.** VERIFIED at full headroom: every pixel black in the HDR rendition decodes to PQ code 0.
  - At 1 stop of headroom, a few ground pixels reach code 12 (moth) and 22 (scarab), about 0.003 and 0.010 nits in
    one channel; at 2 stops, code 1. Effectively black (ARGUED).
  - A viewer that clamps the gain at -8 stops shows the ground at up to 0.015 nits in its worst pixel (scarab);
    the 99th percentile is 0.
- **4, from 1 nit up.** Reproduced: deltaE ITP median 0.42 to 0.56 by the specification's formula on the file's
  own base and map, which matches libavif's tone map to 0.14 to 0.48 PQ codes rms.
- **5, under 1 nit: confirmed, and what it is.** See below.
- **Partial headroom.** At 1 and 2 stops the picture stays between the SDR and HDR renditions on all three. Lit
  pixels outside that interval by more than 3 % and 0.05 nit: 0 to 0.002 %. The ground is as in claim 3.

### Claim 5: what the deep-shadow error is

Full headroom; pixels whose HDR rendition is under 1 nit, against the rendition (MEASURED, `hdrside.py`):

| Picture (share of pixels; median level) | deltaE ITP median / p90: gain-map / today | Error in 12-bit PQ steps, median: gain-map / today | Signed mean | Structure (low-pass rms over raw): gain-map / today |
| --- | --- | --- | --- | --- |
| harlequin (66 %; 0.027 nit) | 3.51 / 5.60 against 0.67 / 1.36 | 5.8 against 1.1 | -2.7 steps (darker) | 0.58 against 0.13 |
| moth (38 %; 0.40 nit) | 1.38 / 4.47 against 0.74 / 1.45 | 2.6 against 1.1 | -1.7 | 0.80 against 0.21 |
| scarab (16 %; 0.38 nit) | 1.31 / 3.06 against 0.76 / 1.53 | 2.3 against 1.1 | -0.4 | 0.16 against 0.09 |

**What it is.**
- Where: the harlequin's backdrop, at 0.02 to 0.4 nit, and the dark edges beside the moth's body.
- How large: an absolute error of 0.004 nit median and 0.01 nit at the 90th percentile.
- What kind: biased darker and spatially structured. It is blotches and crushed patches, not grain. Today's
  error is grain.
- At 0.03 nit, 5.8 twelve-bit PQ steps is several just-noticeable steps on paper. In practice it sits under the
  black level of most screens. It could show only on an OLED in a dark room, as a blotchy, slightly purple
  backdrop (ARGUED).
- The diagnostic crop ([harlequin](d6-gainmap/build/pictures/diag-harl-sub1nit-x0-y1112-s300-rendition-gainmap-today-lift203x.png),
  rendition, gain-map file, today's file) shows 1 nit as white: a lift of 7.7 stops over 203 nits that no eye sees.
  Under that lift the gain-map file's backdrop is flat, darker and posterised, with crushed black patches, where
  the others are smooth navy with grain.
- On the SDR side the base is the same as the SDR export, so nothing changes there.

**Cures tried, cheapest first.**
- **Offsets equal to the regulariser:** a metadata change only. Simulated on the same base and map codes, it does
  not help (harlequin 3.27 against 3.30) (`offsets.py`). So the bias is not the regulariser.
- **A 12-bit base:** libavif stand-in, same renditions, 10-bit against 12-bit base. Under 1 nit the median
  barely moves: harlequin 1.95 to 1.80, moth 1.96 to 1.86 (`base12.py`). The floor is the base's AV1 coding in
  deep shadows, not its bit depth (ARGUED from that).
- **Non-zero offsets with the ground's 24-stop cut kept:** the same libavif stand-in, with its 1/64 offsets,
  reads 1.95 on the harlequin against Strehl's 3.51. With zero offsets the map has to carry wild gains where the
  base is a code or two; with an offset it stays smooth. With the 24-stop cut the ground would stay black. Not
  isolated: a different encoder and map. It is the one candidate worth an experiment (ARGUED).
- **Dither in the base:** would turn the blotches into grain without reducing their size. The base would then no
  longer be the SDR export's bytes. Not tried.

**No cheap cure closes the gap to today's 0.7.**

### The ground's 24-stop cut with gamma 4

- ISO 21496-1 allows a rational gamma and any gain range, and libavif and Edge honour them (the lane's fixtures).
- In practice gamma 4 is not confined to the ground: one black pixel in a channel sets it. All three channels
  of all three pictures carry it (`build/results/<tag>-tmap-metadata.json`).
- Simulated viewers, on the files' own base and map (`hdrside.py`):
  - **Gamma ignored:** the HDR side shows 1.4 % (moth), 2.4 % (scarab) and 16 % (harlequin) of its light: nearly
    black, deltaE ITP 100 to 155. The ground stays black.
  - **Gain clamped at -8 stops:** the same as the specification, ground up to 0.015 nit.
- Such a viewer's SDR side is unaffected, because the weight is 0 there.
- Which viewers ignore the gamma is not known. Ultra HDR and Apple's gain maps both define a gamma. This is the
  failure mode to test first on any new viewer.

### Fuzz of the readers

The scarab's file, 19 variants, read by libavif 1.4.2 and by headless Edge 159 (`fuzz.py`, `fuzzedge.py`,
`build/results/fuzz*.json`):
- **Truncation anywhere in `meta` or `mdat`:** libavif fails cleanly (exit 1), and Edge shows nothing (a broken
  image). Edge shows the file cut by its last byte; libavif refuses it.
- **Valid reorderings:** both read them. These are `iprp` before `iloc`, `meta`'s children reversed after `hdlr`,
  and `mdat` before `meta` with the offsets rewritten. `grpl` before `hdlr` is invalid and refused by both.
- **`grpl` removed, or `tmap` version 1:** both show the base.
- **A malformed `tmap` payload** (gamma 0, a zero denominator, the payload cut short): both refuse **the whole
  image**. Neither falls back to the base.

So the writer has no margin. Any field a reader considers invalid loses the picture, not only its HDR side. The
unit test checks the payload's layout; a test against a second reader's stricter checks would be worth having.

### Rule 56

`ExportSettings` has `deny_unknown_fields`. It is stored in each export of the workspace history
(`photo-history.rs`, `PhotoExport.settings`, also `deny_unknown_fields`, in `workspace-history.rs`'s
`photo_exports` list) as well as in presets.
- An export made with `gain_map: true` and read by candidate 10 would fail that entry. As the vectors are
  declared, it would fail the whole history file, not just a preset (ARGUED from the types; not run).
- Not reachable in this build: no desktop path or agent request can set the field (VERIFIED by reading
  `strehl-ui`).
- The lane names the trap for presets only. The desktop "Both" button must wait for tolerant loaders in an earlier
  release.

### The owner's page, refreshed

`C:\strehl-scratch\impl\d6-gainmap\for-owner\index.html` now holds this build's own Web exports: today's HDR file,
the SDR export and the gain-map file, 2546 px, quality 100. Same layout, no network reference, hashes in
`build/results/sha256.txt`.
- **What the owner should look for, now:** as before (with HDR on, glints as bright as today's file; with HDR off,
  identical to the SDR export; the ground black).
- **Plus one new check:** in a dark room, the darkest backdrop (the harlequin's lower left, the moth's lower edge)
  may look darker or blotchier in the new file than in today's.

## Delta review of round 3 (7710e5465..53f19a312; code to 4782da4f7)

Code since the build review: 5 files, +320 / -81 (`avif-gainmap.rs`, its tests, `export.rs`, `lib.rs`, the example).
- The map is made by a `GainMapDesign`.
- The default is offsets 1/64, the ground 6 stops down, gamma 1 on every channel.
- A hidden export entry takes other designs, for experiments.

Built in the lane's worktree with its target. The example's hash is `7a8e22a5...`, the lane's. The three pictures
were exported at the owner's Web preset. Scratch `C:\strehl-scratch\impl\review-d6c\`, deleted at the end.
Numbers are in `d6-gainmap/round3/results/`.

### Verdict

**Fit to merge behind `STREHL_GAIN_MAP`, off: yes.**
- Off: since 0b7ccb032 only tests, the example and the record changed. The lane's 15-run byte identity stands
  for the command line.
- The Web preset: this review's today's HDR and SDR Web files are byte-identical to the round-2 build's
  (`round3/results/sha256.txt`). The round-2 build's full-size command-line exports were identical to
  candidate 10's (build review, `build/results/checks.txt`).
- `cargo test --locked -p strehl-edit` at the head 53f19a312: exit 0, 240 passed, 0 failed ("Compiling
  strehl-edit" seen). The lane's 239 was counted at 5941ecd10.

**As the default to finish if the owner sees no shadow defect: yes, with two costs to state.**
- From 1 to 203 nits it is a little worse than round 2 on the scarab, and now slightly worse than today's file
  (deltaE ITP median 0.89 against 0.82 and today's 0.81).
- A reader that ignores the offsets fares worse than the lane's "gently" (below).

The gamma risk is gone.

### The round-3 files, the same measure as before (MEASURED)

The files are byte-identical to the owner page's (VERIFIED, the hashes in `round3/results/sha256.txt` against
`round3b/results/for-owner-sha256.txt`). Sizes against today's HDR Web file: +22 %, +59 %, +67 % (VERIFIED).
HDR side at full headroom (libavif), against the HDR rendition, deltaE ITP median:

| Band | harlequin: round 3 / round 2 / today | moth | scarab |
| --- | --- | --- | --- |
| under 1 nit | 3.54 / 3.51 / 0.67 | 1.43 / 1.38 / 0.74 | 1.44 / 1.31 / 0.76 |
| 1 to 203 nits | 0.77 / 0.77 / 0.81 | 0.84 / 0.81 / 0.83 | **0.89 / 0.82 / 0.81** |
| above 203 nits | (under 50 pixels) | 0.64 / 0.64 / 0.77 | 0.59 / 0.58 / 0.75 |

- **SDR side:** the gain-map file's primary image equals the SDR export to 0 codes on all three (libavif).
- **Ground:** PQ code 0 at full headroom, and at 1 and 2 stops of headroom. Lit pixels outside the SDR-HDR
  interval at partial headroom: 0 to 0.0015 %.
- **What the new defaults cost:** a little in the mid tones on the scarab (+0.07) and the moth (+0.03), and a
  little under 1 nit on the scarab. Nothing in the glints.

### Edge 159 and other readers

**Edge applies a round-3 map** (headless, fresh scratch profile, 7 runs, exit 0, no process left). The fixture was
written by round 3's own test with offsets 1/64; its hash equals the lane's committed fixture. Edge shows
vertical bars, with dark bars at 63 (VERIFIED).

**Edge's SDR view of the gain-map file equals the SDR export's to 0 codes** in six 400 px windows (two per
picture, including each darkest place).

Simulated readers on the files' own base, map codes and metadata (the specification's formula matches libavif to
0.3 to 0.6 PQ codes rms):
- **Gamma ignored:** identical to the specification (gamma is 1). The round-2 risk is gone.
- **Offsets ignored:** light within 0.5 %. deltaE ITP from 1 to 203 nits is 0.50 / 0.90 / **1.79** (harlequin,
  moth, scarab), and above 203 nits 1.2 / 1.15. The ground rises to at most 0.03 to 0.06 nit.
- **The map ignored (a legacy reader on an HDR screen):** shows the SDR picture. Above 203 nits deltaE ITP is
  56 to 69, as expected: no headroom.

### The strict checker

`check_tmap` was given the review's own malformed payloads in a scratch copy of the tree
(`round3/scripts/review-strict-check-test.rs`; exit 0, the test passed, every case refused at its own assertion):
- version 1;
- minimum version 1;
- three channels flagged as one (refused on length);
- a reserved bit set;
- a negative base offset;
- an alternate offset with a zero denominator;
- min above max;
- equal headrooms.

A valid one-channel payload is accepted. The checker is stricter than ISO 21496-1 in one place: offsets may be
negative in the standard. That is fine for a writer's test.

### The owner's page

- **Files:** the page shows the round-3 files (VERIFIED by hash).
- **Captions:** they match what the windows show in the SDR export:
  - the harlequin's black backdrop at the top;
  - the moth's dark hairy body;
  - the scarab's head-to-wing-case junction

  ([crops](d6-gainmap/round3/pictures/sdr-owner-page-window-harl-moth-scarab-s400.png)).
- **The links:** they point at the windows with the most pixels between 0.02 and 1 nit, not at the largest
  error. Mean deltaE ITP of the window's under-1-nit pixels, the page's window against this review's
  largest-error window (stride 50 px, at least 20 % under 1 nit):
  - harlequin: 4.74 at (350, 0) against 4.93 at (0, 550), the same kind of backdrop;
  - moth: 1.74 at (650, 1100) against **4.21 at (2000, 1250)**;
  - scarab: 1.63 at (1800, 700) against **2.89 at (150, 450)**.
- **Where the largest errors are:** on the moth and the scarab, at dark edges of the subject against the black
  ground: the moth's hair and legs beside the ground, and the scarab's leg
  ([crops](d6-gainmap/round3/pictures/sdr-largest-error-window-harl-moth-scarab-s400.png)).
- **The fix:** add those two places to the page. This review did not change the folder, as asked.

### The closed-loop estimate

It was measured on the harlequin and the moth only (not the scarab), as a stand-in:
- libavif decoded the product's rav1e base;
- the map was computed against that decode, with offset 1/4096;
- the map was coded by aom at quality 99, not by rav1e.

"+78 to 110 %" is against today's HDR Web file. The arithmetic checks: harlequin 4.81 MB base + 7.08 MB map
against 5.64 MB, +111 %; moth 8.80 + 5.18 against 7.85, +78 % (DERIVED from the record's numbers). Against the
open loop it is +72 % (harlequin) and +12 % (moth). The `Packet.rec` route was read in rav1e's source by the
lane, not run here.

### Rule 56 design

`gain_map` would never be serialised; the mark would live in sidecars keyed by preset and export id. An older
build, candidate 7 or 10, would then read only fields it knows.
- It would show a gain-map export as an HDR export and a "Both" preset as HDR.
- Re-exporting from the old build gives a plain HDR AVIF, which is safe.
- It would rewrite the presets and catalog without touching the sidecars, and the new build restores the marks
  on surviving ids.
- Lost: only the mark on an entry restored from a recovery copy, and any export or preset the old build
  re-creates under a new id.

Nothing in the photograph or its files would be lost (ARGUED from the design; not built, as ruled). The design
leaves `deny_unknown_fields` in place for the old builds, which is right, because they never see the field.

## Delta review of the desktop work (53f19a312..282c0711f)

Lane code: the desktop's one-file choice (`gain-map-marks.rs` and its tests, `export-station.rs`, `app-develop.rs`,
`workspace-history.rs`, the agent interface), and `ExportSettings::gain_map` made never-serialised. The branch sits
on main 58123f626.
- **Build:** `cargo build --locked --release -p strehl-ui` in the lane's worktree and target, "Compiling
  strehl-ui" seen. The desktop's SHA-256 is `54c231a9...`.
- **Setup:** headless desktops through `scripts/strehl-control.py`, each with a scratch `LOCALAPPDATA`.
  - The catalog was made here: one Saved run record on a scratch copy of the harlequin's run. The owner's catalog
    and presets were not read.
  - The presets were made here: an AVIF Rec.2020 HDR "Web" preset at the owner's recorded Web settings, id …01,
    marked "Both" in `export-presets.gain-map.json`, and the default HDR preset.
  - A dead-end `--capture-settings` file.
  - Every `STREHL_*` stripped.
- Scripts, reports and pictures are in [d6-gainmap/desktop/](d6-gainmap/desktop/). Scratch
  `C:\strehl-scratch\impl\review-d6d\`, deleted at the end.

### Verdict

**Fit to merge behind `STREHL_GAIN_MAP`, off: yes.**
- With the switch unset, nothing differs. This holds after a session that had it on and left both marks files
  behind (VERIFIED below).
- One rule 56 defect shows only with the switch on, and only with a file a newer build might write. It must be
  fixed before the switch is offered to the owner.

### With the switch unset (VERIFIED)

The session ran after the switch-on session, with both marks files present.
- The Export station shows HDR | SDR only. The marked Web preset shows "HDR", with no line
  ([crop](d6-gainmap/desktop/pictures/station-range-off-vs-on-x1340-y160-s340x400.png), left).
- A one-file agent export is refused with the gate's message, and nothing is written.
- An HDR AVIF (quality 90, speed 10) and a TIFF are byte-identical to candidate 10's from the same workspace:
  `d024b68b...` and `a4f868ee...`, the lane's hashes too.
- Both marks files are unchanged, the presets file is unchanged, and the catalog never names `gain_map`.

**A "Both" preset used with the switch unset** exports today's HDR AVIF, and the owner is not told: the Range row
reads HDR and the summary "Rec.2020 PQ" (ARGUED from the code and the screenshot; the batch was not clicked).
Turning the switch off removes the feature, so this is consistent. But a line such as "this preset writes one file
when the one-file choice is on" would tell the owner why the files changed.

### With the switch on (MEASURED)

- **The station:** the Range row reads HDR | SDR | **Both in one file**, a square segmented control like its
  neighbours, with one plain line under it
  ([full](d6-gainmap/desktop/pictures/station-switch-on.png), [crop](d6-gainmap/desktop/pictures/station-range-off-vs-on-x1340-y160-s340x400.png), right).
  - No new setting is added.
  - One fault: the preset summary "AVIF · Rec.2020 PQ with SDR inside · 2546 px long edge · 10-bit" is clipped at
    the panel's edge ("long e d").
  - "Both in one file" reads as "HDR and SDR in one file" only beside the HDR and SDR buttons. The line under it
    says what it is for. It is fit, if terse (ARGUED).
- **A full-size one-file export through the control interface**, quality 100, speed 6 (`check-n1-both.json`):
  - its primary image equals the desktop's own SDR export to 0 codes;
  - the `tmap` payload passes an independent strict check written here: offsets 1/64, gamma 1 on three
    channels, headroom 0 to 0.154;
  - libavif's `avifdec` and `printmetadata` exit 0;
  - brands `avif mif1 miaf tmap`; 49.8 MB against the HDR file's 38.6 MB.

  So the desktop writes the reviewed round-3 design.
- **Not the command line's bytes.** The desktop's SDR export of this photograph differs from the command line's by
  up to 83 codes (40 % of pixels over 2 codes), with or without a gain map (`cli-vs-desktop.txt`). Each path's
  one-file primary equals its own SDR export. The difference predates this lane (UNVERIFIED cause).
- **The Web size:** not reached. The control interface's export has no size, and the station's batch has no control
  operation. Its scripted input (`--input-script`) has only pan, zoom and scrub, so it cannot press the station's
  button either.
  - Read in the code: the batch runs the preset's in-memory settings (the mark applied) through the same
    `export_image`, and records through `add_photo_export` and `catalog.save`, which writes the marks. Nothing on
    that path serialises the settings (ARGUED).
  - A small control operation, "export the ticked presets", should be added. It would let a review run the batch
    at the owner's Web preset; today nothing but a click can.
- **The mark is kept in the history:** after the one-file export, `catalog.gain-map.json` holds its id. The catalog
  has no `gain_map` text.

### The round trip with the packaged candidates (VERIFIED)

The sequence: the new build with the switch on (three exports), then unset, then candidate 10 (`04b27bf6...`),
then candidate 7 (`0ca9c8cf...`), then the new build again.
- **Candidates 10 and 7:** each opened with no warning or load error, applied an exposure edit, exported a TIFF and
  shut down cleanly.
- **What every step kept:** both marks files byte-unchanged, the presets file unchanged, every earlier export file
  unchanged, and the history growing 3 → 5 → 8 → 9 with no entry lost.
- **The new build again:** it opened with both edits (exposure 0.2), all 9 entries, and the one-file mark.

### Rule 56 on both marks files (MEASURED, `report-rule56.json`)

Each case started from the same baseline, with the new build and the switch on, and tried a one-file export:

| Both marks files | One-file export | Marks files after | Catalog and presets |
| --- | --- | --- | --- |
| unreadable bytes | refused, with the "could not be read" message; the station shows the line ([crop](d6-gainmap/desktop/pictures/station-unreadable-x1340-y160-s340x400.png)) | unchanged | unchanged, 9 entries, 2 presets |
| half written | refused | unchanged | unchanged |
| a newer format (2) | refused | unchanged | unchanged |
| **format 1 with an extra field** | **written** | **the catalog's marks file rewritten without the extra field** | 10 entries; presets unchanged |
| absent | written | a new catalog marks file with the new id only; the earlier one-file entry is unmarked (its file still tells) | 10 entries; the Web preset reads HDR; nothing rewritten |

- **The failing case:** `MarksFile` ignores unknown fields and `write` rebuilds the file from `format` and `ids`.
  A format-1 file carrying a field from a newer build is therefore overwritten, losing that field. This is what
  rule 56 forbids ("never deleted or overwritten by its next save").
- **The cure:** either treat any unknown field as unreadable (keep the file, offer nothing), or carry unknown
  fields through (`#[serde(flatten)]` into a map). Then record that a later build adding a field must still bump
  `format`.
- Only the switch-on path is affected; no such file exists today.
- **A smaller risk (ARGUED, not run):** the presets' marks are written before the presets file and outside its lock
  and conflict check. A presets save that then fails on "changed in another window" leaves marks for a library that
  was not saved. With two windows both on the switch, one could drop the other's mark.

### Smoothness (one trace each, not a timing)

Offscreen trace on the Export route, the marked preset selected (its line drawn with the switch on). 2 s settle,
then 120 pointer moves at 60 Hz; 254 frames each (`report-framestats.json`):

| | update ms p50 / p95 / max | frame out ms p50 / p95 | interval ms p50 / p95 |
| --- | --- | --- | --- |
| switch unset | 0.49 / 0.66 / 0.78 | 1.03 / 1.29 | 16.67 / 16.92 |
| switch on | 0.47 / 0.76 / 0.93 | 0.95 / 1.41 | 16.67 / 16.99 |

No frame lost. The headless control interface itself renders no frames (`frame_performance.frames` 0), so it
cannot show this.

### Not done

- The lane's 1849 desktop tests were not rerun.
- The station's batch was not clicked: no control operation reaches it.

## Final delta read (282c0711f..743e5660b)

The lane's fixes: marks files keep unknown fields; preset marks are merged under the presets' lock; a "Both"
preset run with the switch unset says it wrote HDR; the summary is shorter; the control operation
`export_ticked_presets` (`export-ticked`); the rule 51 commands.
- **Build:** the desktop was built with the lane's target (`Compiling strehl-edit` and `strehl-gpu` seen,
  `96843197...`).
- **Setup:** headless and scratch as before. The catalog and presets were made here; the owner's were not read.
- Scripts and results are in [d6-gainmap/round5/](d6-gainmap/round5/). Scratch `C:\strehl-scratch\impl\review-d6f\`,
  deleted at the end.

**Verdict: fit to merge behind `STREHL_GAIN_MAP`, off: yes.** No failing case found.

### Rule 56, the failing case and its neighbours (MEASURED, switch on, a one-file export rewrites the catalog's marks)

| Catalog marks file | One-file export | After |
| --- | --- | --- |
| format 1 + a top-level unknown field | written | rewritten with the new id; the field kept, equal to before |
| format 1 + an unknown field nested in an object | written | kept, equal to before |
| an unknown field inside an entry (`ids` as objects) | refused ("could not be read") | file unchanged byte for byte; history 4 → 4 |
| format 2 with known fields only | refused | file unchanged; history 4 → 4 |

The presets' merge under their lock was not exercised by two windows here. The lane's tests cover it.

### Claim 3, with no "Both" preset (VERIFIED)

The switch was unset, with no presets marks file, and only today's Web preset ticked.
- `export-ticked` twice: the result line reads only "Wrote …", with no note, and `one_file` is `hidden`.
- **The two batch files differ in 3 bytes, all inside the Exif item:** the DateTime of writing (14:44:45 against
  14:45:29) (`diffbytes-off-batch-runs.txt`). That is what "except the Exif time" means.
- The station's batch has stamped the export time since before this lane: `date: Some(now)` is on main
  58123f626. So candidate 10's batch differs between two runs the same way. That is ARGUED from the code:
  candidate 10 has no batch operation to run it.
- The control interface's single export carries no time. This build's HDR AVIF equals candidate 10's (`d024b68b...`),
  and candidate 10's two exports of the same photograph equal each other.

### The batch at the owner's sizes (MEASURED, switch on, `export-ticked`)

Four presets were ticked: Web and Full marked "Both", each with an sRGB SDR twin. The result: "Wrote 4 files".
- **Sizes:** Web "Both" 6,415,452 bytes (twin 4,533,603); Full "Both" 49,767,371 (twin 40,756,925). The lane's
  sizes exactly.
- **Each one-file file:**
  - brands `avif mif1 miaf tmap`;
  - my independent strict check passes, with the round-3 design;
  - libavif `avifdec` and `printmetadata` exit 0;
  - its primary decodes to its twin's pixels to 0 codes;
  - its base AV1 payload is found whole in its twin's file and not in the other twin's (the control).
- **The summaries:** they read "AVIF · HDR + SDR · …".
- **No field in the strict files:** neither the catalog nor the presets file names `gain_map`, and the catalog's
  marks file names the two one-file exports.

### The rule 51 commands (read, not run)

They measure the right comparison:
- "Both" against the same preset unmarked (today's HDR file alone);
- at the Web and full sizes, the full size at the default preset's quality 100 and speed 6;
- on a typical photograph and the largest, three runs ABBA;
- wall time from the request to the file's last write, through the owner's path (the station's batch).

One gap: memory. They record only `PeakWorkingSet64`, before the request (after the photograph opened) and after
the batch.
- **Private bytes:** rule 53 asks for peak private bytes as well as the working set, and these have none.
- **The export's own peak:** a process peak that the photograph's opening already set hides it, as the script's
  own note says.
- **The fix:** sample private bytes and the working set during the batch (the 0.25 s poll is already there), and
  report the batch's maximum and its rise over the level before. Then the two arms' memory can be compared.
