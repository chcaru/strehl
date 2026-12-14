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
