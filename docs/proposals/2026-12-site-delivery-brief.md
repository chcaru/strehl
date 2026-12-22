# Brief: what the site needs so that it shows Strehl's pictures

**Status:** Proposal for the owner. Nothing in this document is implemented. The site's pipeline is
outside Strehl's delegation: this brief is for the owner to act on.

Written 2026-12-21 from Strehl's records and a read of the site's code. The checkout read was last
committed on 2026-11-21 (`7b211ee2`). **Not checked:** the live site, whether the remote repository is
ahead, and upload times. Paths in items 1 to 3 start at the monorepo's root. Line numbers are from
before the merge in item 2.

**Do the three together.** Each changes file hashes, so together they need one build and one upload.

## 1. The gallery is built from old files
- **A visitor sees** four subjects: glitter weevil, white scarab, African longhorn, Madagascan flower
  beetle. The weevil is the file of 2026-11-04. The repaired weevil of 2026-12-19 is not there. The
  other four replaced pictures are not on the site at all (VERIFIED in the checkout only).
- **Why:** `tools/photos/build_photos.py`, lines 120 to 128 (`ALBUMS`, `"macro"`), names one file for
  each subject. A new export gets a new name, so it never reaches the site by itself.
- **Change the weevil:** point line 123 at its new HDR export. The replacement of 12-19 is
  `D:\edited\macro\insects\glitter-weevil-result-HDR (4).avif`. After item 2, name its export here.
- **Rescue the beetle first.** Its Strehl folder is gone, so any macro build drops it (VERIFIED). Copy
  `.local-assets\entomology-photos\macro\madagascan-flower-beetle\original.23686d9e.avif` to a lasting
  place, and point line 126 at the copy.
- **To add a subject:** one line in `ALBUMS`, and one entry with the same id in `MACRO_GALLERY` in
  `app/src/lib/macro.ts` (line 109).
- **Build, both commands in this order:** `python tools/photos/build_photos.py macro` and
  `python tools/photos/build_travel_assets.py macro --hdr-only`.
- **Cost:** the weevil's download falls from 57.0 MB to 28.3 MB. The new butterfly's would be 76.4 MB.
- **Check:** `git diff app/src/data/photos.json` shows only the subjects you meant, plus `generatedAt`,
  and the macro count is 4 or more. Preview, upload, then deploy.

## 2. The SDR sizes are not the picture you see in Strehl
- **A visitor sees**, on an ordinary screen, a grey, flat white scarab. The site makes its own tone map
  of the HDR file (`tonemap_to_srgb`, `build_photos.py` line 219).
- **Measured** on the published white scarab (MEASURED, 2026-12-18): 0.646 of the light of Strehl's own
  SDR export, shadows lifted about 2.7 times, the top cut to about 0.62. Score (ssimulacra2, higher is
  better) 10.2 today, 83.4 with the fix, at 1.004 of the light. An earlier review (2026-12-14) gave 0.82
  to 0.85 of the light on three other pictures. The later figure is from a published picture.
- **Change:** merge the local branch `site/sdr-from-strehl-export` (`45575bb2`, never pushed). It sits
  directly on the checkout's last commit and touches only `tools/photos/`. It was reviewed three times;
  its README edits after that were not.
- **Then export SDR partners.** In Strehl's Export, add a preset `SDR`: AVIF, sRGB, HDR off, quality
  100, with the same resize, sharpening and scale bar as your `HDR` preset. Export each site subject
  again with `HDR` and `SDR` ticked in one go. Point `ALBUMS` at the new HDR file and build as in item
  1. The Madagascan beetle cannot be exported again and keeps the tone map.
- **Cost:** one export and one `ALBUMS` line for each subject. The large SDR file is about the same size
  (white scarab 1.50 to 1.27 MB, MEASURED). The build needs `numpy`. The new HDR file also replaces the
  download and the HDR sizes.
- **Check:** the build prints `uses ...-SDR....avif, written by the same Strehl export as ...` for each
  subject exported this way, and never `Stopped before writing anything`. Optional later: read the SDR
  export at 16 bits, because the darkest band keeps only 0.80 of the light.

## 3. The HDR sizes lose fine texture
- **A visitor sees**, on an HDR screen, smeared scale rows and bristles on the white scarab and
  flattened tufts on the longhorn. It is clear on a phone's tile, barely visible on a desktop tile.
- **Change** one filter and one number in `tools/photos/build_travel_assets.py`. Line 62: resize in
  linear light (`zscale` to linear with `npl=10000`, `zscale` Lanczos, back to PQ, `yuv444p10le`). Line
  63: `-crf 25` becomes `-crf 16`. Use 20 if bytes matter more.
- **Measured** scores, today to proposed (MEASURED, white scarab / longhorn): large 59.1 / 71.3 to
  73.5 / 82.1, medium 55.9 / 67.1 to 72.4 / 82.1. The ground stays black.
- **Cost:** 1.5 to 2.7 times the HDR bytes (MEASURED on two pictures). The white scarab's large file
  goes from 0.36 to 0.99 MB. The macro album goes from 2.1 MB to about 3 to 6 MB. The same script serves
  538 travel photographs: 257 MB would become about 390 to 690 MB, all uploaded again (DERIVED). Macro
  can go first.
- **Trap:** lines 52 to 54 keep HDR files already built. For the travel album, give `--output` a new
  folder (VERIFIED by reading).
- **Check:** compare old and new on an HDR screen. That look is still owed: the score ignores highlights
  above 203 nits.

## Smaller ones
- **Denser sizes for phones (Q33), only after item 2.** Sizes at 1280 and 2048 px gain about 3.5 points
  on a phone and little or nothing on a desktop (MEASURED on models, not in a browser). You would add
  both, and a lightbox `srcset` that keeps the large file for zoom. Storage: 1.3 times.
- **The Web file you share by hand (Q5; not used by the site).** It holds only the HDR picture. In Edge
  on an SDR screen two of three pictures showed about half their light (MEASURED). Firefox: about 5.6
  stops dark (ARGUED). You would tick "Both in one file" in the Web preset, for 1.2 to 1.7 times the
  bytes.
- **The Web preset's sharpening (Q3).** At threshold 0.016 the HDR Web file gets 0.79 to 0.81 of the
  sharpening an SDR export gets. 0.009 matches it (MEASURED). You would look at the pairs, then set
  0.009.
- **The Web preset's speed (Q6).** Speed 0 takes 41 s and scores 96.0. Speed 6 takes 5.4 s and scores
  95.9 (MEASURED once). You would set speed 6.
- **Your monitor (Q2).** On 2026-12-18 Windows had HDR and automatic colour management off on a
  wide-gamut screen (MEASURED). Greens may look too strong in Strehl (DERIVED; it depends on the
  monitor's preset). You would compare one sRGB JPEG of a green subject in Strehl's Export preview and
  in Edge. If Strehl's green is stronger, turn on "Automatically manage colour for apps". Turn HDR on to
  judge HDR files.

## Where the evidence is (paths start at `projects/strehl/`)
- **All Q numbers:** `docs/proposals/2026-12-quality-hunt-log.md`, sections 2.1 and 2.6.
- **Item 1:** `experiments/quality-fixes-2026-12-18/qf-restack.md`; for the beetle,
  `experiments/frontier-impl-2026-12-10/README.md`, "Open on 2026-12-15", item 5.
- **Item 2:** `experiments/frontier-impl-2026-12-10/site-sdr.md` ("The owner's steps") and
  `reviews/site-sdr.md` beside it. The branch's `tools/photos/README.md` has the latest steps.
- **Items 2 and 3, Q5, Q6 and Q33:** `experiments/quality-hunt-2026-12-18/reviews/qh-export.md`. Crops
  to look at: `qh-export/owner-pairs/` beside it. Q3's pairs: `qh-code/owner-pairs/`, also there.
- **Q5 in Edge:** `experiments/frontier-impl-2026-12-10/reviews/screen-rest.md`, "Second pass".
