# Review of lane site-sdr: the site's SDR sizes from Strehl's SDR export

Independent review, 2026-12-14, of the site branch `site/sdr-from-strehl-export` (4488f3ca on 7b211ee2)
and the lane's record [site-sdr.md](../site-sdr.md) at Strehl 4ceffda5b. Brief:
[briefs/site-sdr.md](../briefs/site-sdr.md). My scripts are in [site-sdr/scripts/](site-sdr/scripts/),
measures in [site-sdr/results/](site-sdr/results/), crops in [site-sdr/pictures/](site-sdr/pictures/).
Nothing was uploaded, published, deployed or pushed. No build or render was timed.

**Verdict: fit to offer after named changes.** The code does what it says. On real records written by
the packaged candidate 13 the guard took the right pairs and refused every wrong one. Photographs without
an SDR file build byte for byte as before. But on this PC the branch cannot yet be used for its purpose.
This PC's ffmpeg cannot open any Strehl export made since 2026-11-21. So the HDR sizes of a new paired
export cannot be built, and a refused or unpaired new export stops the whole build. The README does not
say so, and its fallback advice fails for new exports. The changes are in section 9.

## 1. What an SDR visitor would see change

My own measure (`rv_measure.py`, [results/tiers.json](site-sdr/results/tiers.json)), on the lane's
builds of six photographs. The reference at each size is Strehl's full-size SDR export, decoded at
10 bits and reduced to that size's exact grid by an area average in linear light. That is the owner's
SDR picture at that size with no light lost to the resize, so the ratios separate the rendition from
the resize. Estimators, each a ratio to the reference at the same size:

- **light**: mean linear luminance of the whole frame;
- **mid**: median per-pixel luminance ratio where the reference is between 0.01 and 0.7 (no ground, no
  clip): the tone curve and texture, not the glints;
- **bright**: mean luminance where the reference is above 0.35 (glints, pale hairs, white scales);
- **chroma**: median OKLab chroma over one fixed set of lit pixels (reference luminance above 0.005).

Controls first (harlequin medium): a linear gain of 0.8 reads light 0.800 of the size's own; a
desaturation to 0.8 reads chroma 0.776 of its own; the size lifted by 3 codes reads 0 % black ground,
largest code 6; a field of 1-pixel white dots on black, reduced 2.5 times by the site's resize, keeps
0.137 of the light of an area average. Each measure moves when it should.

Ground first (MEASURED; ground = blocks of the export that are exactly black, eroded 2 px at the size):

| Size | Today: exactly black, largest code | New: exactly black, largest code |
| --- | --- | --- |
| thumb 640 | 62.0 to 99.5 %, up to 4 | 85.3 to 99.7 %, up to 4 |
| medium 1600 | 94.8 to 99.8 %, up to 6 | 99.3 to 100 %, up to 3 |
| large 3200 | 80.0 to 99.9 %, up to 6 | 99.7 to 100 %, up to 4 |

The site's resize alone (the same Lanczos on 8-bit codes, no AVIF) leaves that ground 100 % black,
largest code 0, at all 18 sizes. So what is not black comes from the AVIF encoder, not from Lanczos
ringing. A code of 4 on black is not visible; today's ground is the worse of the two everywhere.

Per size, the review's three photographs (harlequin, moth, scarab), today then new (MEASURED):

| Size | Light | Mid | Bright | Chroma |
| --- | --- | --- | --- | --- |
| thumb | 0.72-0.77 / 0.78-0.93 | 0.80-0.86 / 0.75-0.90 | 0.60-0.65 / 0.86-0.98 | 0.83-0.96 / 0.95-1.01 |
| medium | 0.79-0.81 / 0.92-0.96 | 0.86-1.04 / 0.90-0.95 | 0.64-0.68 / 0.97-1.00 | 0.87-1.00 / 1.00-1.03 |
| large | 0.81-0.84 / 0.97-0.99 | 0.89-1.17 / 0.96-0.98 | 0.63-0.68 / 1.00-1.01 | 0.88-1.03 / 1.03-1.04 |

Over all six, today's light is 0.63 to 0.84 and the new large size's 0.97 to 1.00.

- **Large.** The new size is the owner's SDR picture: light, mid-tones, glints and colour within a few
  per cent. Today's keeps only 0.60 to 0.68 of the light in the bright parts at every size, while its
  mid-tones are held or lifted (moth 1.14, scarab 1.17 at large). That is the flat, milky look: the
  highlights pushed down, the dark and middle tones pulled up. To the eye today's is plainly duller and
  the new one matches the export
  ([harlequin](site-sdr/pictures/rv-harl-large-x1896-y544-s400-sdrexport-linear-vs-today-vs-new.png),
  [moth](site-sdr/pictures/rv-moth-large-x416-y0-s400-sdrexport-linear-vs-today-vs-new.png),
  [scarab](site-sdr/pictures/rv-scarab-large-x1504-y864-s400-sdrexport-linear-vs-today-vs-new.png),
  [weevil](site-sdr/pictures/rv-weevil-large-x1600-y728-s400-sdrexport-linear-vs-today-vs-new.png)).
- **Medium.** The same, with the new size a little darker in fine texture (mid 0.90 to 0.95). To the eye
  the new one matches the export and today's is flat
  ([harlequin](site-sdr/pictures/rv-harl-medium-x840-y184-s400-sdrexport-linear-vs-today-vs-new.png),
  [moth](site-sdr/pictures/rv-moth-medium-x0-y0-s400-sdrexport-linear-vs-today-vs-new.png),
  [scarab](site-sdr/pictures/rv-scarab-medium-x704-y312-s400-sdrexport-linear-vs-today-vs-new.png)).
- **Thumb.** Still clearly closer to the export than today's in contrast, glints and colour. But the
  site's resize darkens textured mid-tones by 10 to 25 % (mid 0.75 to 0.90), so on the moth and the
  scarab the new thumb's middle tones are darker than today's lifted ones. Side by side with the
  export, the scarab's punctures and the moth's scales are visibly dimmer
  ([harlequin](site-sdr/pictures/rv-harl-thumb-x96-y0-s400-sdrexport-linear-vs-today-vs-new.png),
  [moth](site-sdr/pictures/rv-moth-thumb-x224-y0-s400-sdrexport-linear-vs-today-vs-new.png),
  [scarab](site-sdr/pictures/rv-scarab-thumb-x104-y0-s400-sdrexport-linear-vs-today-vs-new.png)).

Each crop is three native panels, 6 grey pixels apart, at most 400 px: the export reduced in linear
light, today, new. The window is the one with the most bright detail. Display transform: the decoded
sRGB codes as they are, the same for all three. The file name gives the origin and size.

## 2. The lane's claims

- **Light: today 0.65 to 0.84 at large; new 0.97 to 1.00 at large, 0.92 to 1.00 at medium, 0.78 to
  0.96 at the thumb. Stands.** Reproduced to two decimals. An area reduction keeps the mean, so my
  "light" is the lane's estimator in effect; "mid" and "bright" are my independent ones.
- **Against the earlier 0.82 to 0.85. Stands, reconciled.** The earlier figure is the tone map at full
  size on harlequin, moth and scarab. Their large sizes read 0.81 to 0.84 (the resize costs 1 to 3 %).
  The lower figures come from the weevil (0.66 to 0.73) and the white scarab (0.63 to 0.65), which were
  not in the earlier review, and from the smaller sizes.
- **Chroma today 0.74 to 0.88. Corrected.** That estimator takes each image's own lit pixels, and
  today's lifted shadows add dark grey pixels to its set. On one fixed set of pixels today keeps 0.83
  to 1.03 (scarab 0.96 to 1.03, harlequin 0.85 to 0.88, moth 0.83 to 0.89, white scarab 0.83 to 0.86).
  The loss of colour is real on four of six, smaller than stated, and none on the scarab.
- **Ground at medium and large: 99.5 to 100 % black today, largest code 4 today and 2 new.
  Corrected:** today 80.0 to 99.9 %, largest 6; new 99.3 to 100 %, largest 4 (my mask; table above).
- **Thumb ground lost to "Lanczos ringing". Overturned.** The resize alone leaves it 100 % black; the
  AVIF encoder makes the stray codes.
- **No size looks the same as today. Stands.**
- **File sizes -4 to +20 %. Stands** (the same files).
- **"Today" through a libavif stand-in, within a code of the site's ffmpeg (DERIVED). Stands, now
  MEASURED on these files.** A copy of a Strehl export with its Exif item rewritten as one extent opens
  in this PC's ffmpeg. The site's tone map from it differs from the stand-in by at most 1 code, mean
  0.02 to 0.04 (harlequin, white scarab; [results/ffmpeg-cure.txt](site-sdr/results/ffmpeg-cure.txt)).
- **ffmpeg 8.1.1 cannot open any Strehl export with the Exif stamp. Stands.** 22 of 22 of the owner's
  exports with an Exif item fail; the 4 without one open (MEASURED, read only,
  [results/ffmpeg-owner-exports.jsonl](site-sdr/results/ffmpeg-owner-exports.jsonl)).
- **The `iref` box is the cause (ARGUED). Overturned.** ffmpeg says why: "iloc: extent_count > 1 is
  not implemented". `avif-serialize` 0.8.9 stores the Exif item as two extents (4 bytes of TIFF
  offset, then the block). The same file with that item as one extent opens (MEASURED).
- **The stale-pair guard, shown on planted records. Stands on real records** (section 4).
- **"A refusal never makes the site worse than today". Corrected.** On this PC a refused new export
  falls back to the tone map, ffmpeg cannot open it, and the build stops with a traceback (MEASURED,
  [results/log-real-native.txt](site-sdr/results/log-real-native.txt)). It holds only for exports made
  before 2026-11-21.
- **The `(2)` naming trap. Stands, but understated.** It is the normal case for every photograph the
  owner has already exported (section 5).
- **Identity, macro 31 of 31. Stands, reproduced** in my own scratch, both scripts unchanged, real
  ffmpeg (31 of 31, manifests equal; [results/cmp-macro.txt](site-sdr/results/cmp-macro.txt)).
- **SF 437 of 437, Stockholm 945 of 945. Not re-run.** Reading agrees (section 6).
- **Spain sample 225 of 225. Weaker than stated.** The kept logs show 55 of 56 photographs "cached" in
  both arms. Only the SDR source (`dsc00861-654`) was encoded in the logged runs, so the other 55 rest
  on an earlier run that was not kept. Reading agrees that nothing can differ.
- **HDR sizes and the download identical. Stands** for sources without an SDR file (unchanged code).
- **The resize keeps 0.76 to 0.96 of the light at 640 px, and today has the same fault. Stands.**
- **It darkens "fine bright detail over black". Corrected.** It darkens all fine texture: at the
  thumb the median mid-tone pixel is 6 to 25 % darker (section 7).
- **The 15-line linear-light cure. Right in light, wrong kernel** (section 7).
- **Nothing uploaded; the owner's folders untouched. Stands** (section 8).
- **The Madagascan flower beetle's source is gone. Stands** (section 8).

## 3. What the owner can build today

**Since when.** Strehl's AVIF export gained the Exif item in bf65ac8c6 (2026-11-21, "P7 edit model ...
a staged export"). From 8765d617e (2026-11-22, "stamp every file") every AVIF carries it
(`crates/strehl-edit/src/avif.rs`, `container.set_exif`). The owner's three macro sources on the site
(`result-edited.avif` of 2026-11-04, -08 and -09) predate it and open. Every HDR and Web file since,
from the green-gold scarab of 2026-11-21 on, does not (MEASURED).

**With the old script** (7b211ee2), on this PC:
- the macro album as it stands builds: its three sources, their HDR sizes and downloads. The Madagascan
  flower beetle drops out (source gone);
- no Strehl export made since 2026-11-21 can be built at all. `build_photos.py` stops at its tone map;
  `build_travel_assets.py` stops at its HDR sizes.

**With the new script** (4488f3ca), on this PC:
- the same three build byte for byte as before;
- a new photograph exported with `HDR` and `SDR` in one batch, with matching names, builds its SDR
  sizes and its download (MEASURED, real pair from candidate 13). Its HDR sizes cannot be built.
  `build_photos.py` writes the album without `hdrSizes`, and `build_travel_assets.py` stops at the first
  failure before it writes the manifest. So the whole macro album would be left with no HDR sizes, and
  HDR visitors would get the SDR sizes for every macro photograph (ARGUED from reading both scripts);
- a new export that is refused, or has no SDR file, stops the build (MEASURED).

**The smallest cure** (not built; it is Strehl's, so another lane's and the owner's call): hand
`avif-serialize` an Exif item that is already framed, that is, the 4 zero bytes of TIFF offset followed
by the block, at the one `set_exif` call in `crates/strehl-edit/src/avif.rs`. The crate then writes one
extent (its documented behaviour). A copy rewritten that way opens in ffmpeg 8.1.1 and decodes to the
same pixels in libavif, with the Exif still readable (MEASURED, `one_extent.py`). It changes the bytes
of every AVIF export, so the switch rule and the owner's yes apply. Exports already made need a
re-export, which the new SDR workflow asks for anyway. The site-side alternative is a libavif decode
before ffmpeg in both scripts, as the lane's `ffshim.py` does, at the cost of a new dependency
(`imagecodecs`). Whether a newer ffmpeg reads two-extent items is UNVERIFIED.

## 4. The stale-pair guard on real exports

The packaged candidate 13 (`C:\strehl-scratch\impl\integration\c13\package\Strehl.exe`, desktop
9a32c7ee), headless through `scripts/strehl-control.py`, with a scratch `LOCALAPPDATA`, a scratch catalog,
scratch presets (`HDR`: Rec.2020 HDR AVIF, full size; `SDR`: sRGB SDR AVIF, full size; both quality 100,
speed 6), a dead-end `--capture-settings` file and a scratch copy of the white scarab's run (`desk.py`,
after the d6-gainmap round 5 method). Four batches through `export-ticked`, each exit 0, each process
gone after `shutdown` ([results/desk-*.json](site-sdr/results/)):

| Batch | Ticked | Wrote | Version |
| --- | --- | --- | --- |
| 1 | HDR, SDR | `run-result-HDR.avif`, `run-result-SDR.avif` | 0bf93344 |
| 2 | HDR | `run-result-HDR (2).avif` | c19e9342 |
| 3 | SDR | `run-result-SDR (2).avif` | a7a0e478 |
| 4 | SDR, exposure +0.3 in the run's edits file | `run-result-SDR (3).avif` | 936988fc |

Every batch saves a new version (`save_version`, `app-develop.rs`). Batch 2's HDR file has the same size
as batch 1's but different bytes: the Exif date differs. So no re-export can match an earlier record by
content. The site's history was a copy of that catalog and its `photo-history`, read as
`LOCALAPPDATA\Strehl\projects.json`. The new script, one curated album of eight scenarios (`make_arm.py`,
[results/log-real-shim.txt](site-sdr/results/log-real-shim.txt), exit 0):

| Scenario | Files | Verdict |
| --- | --- | --- |
| pair | batch 1, as written | used |
| separate | batch 2 HDR with batch 3 SDR (names match by luck) | refused: same edits, separate exports |
| HDR again | batch 2 HDR, batch 1 SDR renamed to match | refused: separate exports |
| SDR again | batch 1 HDR, batch 3 SDR renamed | refused: separate exports |
| edited | batch 1 HDR, batch 4 SDR renamed | refused: different edits |
| renamed | batch 1 pair under new names in another folder | used |
| copied | batch 1 pair, byte copies with new times | used |
| numbered | batch 2 HDR as `HDR (4)`, an SDR file without the counter | not found; tone map |

The pair, renamed and copied cases are the same pictures, so using them is right. I found no way to
make the guard accept a wrong pair. Two weak spots remain, both minor. A preset may differ in output
settings (sharpening, a burnt-in scale bar, a larger resize) and still pass, because only the edits
are checked. A cached verdict is not re-checked when only the history changes (`--force` does it, as
the README says). With this PC's ffmpeg the same album stops at the first refused photograph
([results/log-real-native.txt](site-sdr/results/log-real-native.txt), exit 1).

## 5. Names

`sdr_twin_path` replaces the last `HDR` in the stem, case-sensitive, or adds `-SDR`
([results/names.txt](site-sdr/results/names.txt)). Strehl names a file `{subject}-{view}-{preset}`
(`DEFAULT_TEMPLATE`, `expand_name`), with ` (n)` from `available_path` counted per name, and preset
names are unique ignoring case. Found:

- **Counters.** The owner's folder already holds `glitter-weevil-result-HDR.avif`, `HDR (2)` and
  `HDR (3)`. The next batch would write `HDR (4)` beside `SDR`, and the build looks for `SDR (4)`. The
  same holds for every photograph already exported once, so it is the usual case, not a trap. The
  history already shows it: one batch wrote `Web (4)` with `HDR (3)`.
- **Own names** (`{subject}-{view}-{preset}-2`, as for the green scarab) pair correctly.
- **A subject containing `HDR`** pairs correctly, because only the last `HDR` changes.
- **Case.** Presets named `hdr`, `Hdr` or `HDR full` beside `SDR` do not pair.
- **Two HDR exports of one photograph** (`Web` and `HDR` are both HDR): only the file named in `ALBUMS`
  is paired, which is right.

A renamed SDR file still passes the guard (it matches by content), so the README's "rename" advice
works. A history-based lookup would remove the trap: find the SDR record that shares the HDR file's
version, with a size prefilter so that only files whose size is recorded get hashed. That costs one
hash of the HDR file, which `check_sdr_twin` already pays.

## 6. Identity of everything else

By reading 4488f3ca against 7b211ee2: for a source with no SDR file, the new code adds only a
`source_is_hdr` header read (it cannot raise), a filter that removes sources named as an HDR
source's twin, a freshness term that is true when both twins are absent, and printed lines. No file
in the folder albums (SF 109, Stockholm 236, Spain 541, Destin 9) has `SDR` or `HDR` in its name, so
the filter removes nothing. `PARAMS_VERSION`, `encode_avif`, `copy_original` and
`build_travel_assets.py` are unchanged. So photographs without an SDR file, their HDR sizes and their
downloads cannot change (VERIFIED by reading). My macro builds, old against new: 31 of 31 files
identical, manifests equal apart from `generatedAt`, the cache included (MEASURED).

The lane's method was sound: separate fresh trees, SHA-256 of every file, the manifests compared, and a
failing case shown. The Spain caveat is in section 2.

## 7. The files and the resize

**Tags** (MEASURED, `ffopen.py`): today's and the new sizes are alike. Both are 8-bit 4:4:4, `nclx`
1/13/6 full range, no ICC profile, quality 72 / 80 / 84. One difference: **the new sizes carry an Exif
item**. Pillow copies it from the SDR export (`im.info["exif"]` survives `convert` and `resize`). It
holds Software "Strehl" and the date, plus Artist and Copyright where the preset ticks them, as the
owner's do. The site's SDR sources in other albums already keep their Exif this way. The owner should
know; `exif=b""` in the save would keep today's behaviour.

**In a browser** (MEASURED, headless Edge with a scratch profile and the network closed, `rv_edge.py`,
[results/edge.json](site-sdr/results/edge.json)): harlequin medium and scarab thumb, today and new, each
show as their libavif decode within 1 code (93 to 97 % of pixels equal). A PNG control shows exactly.
Every decoded black pixel stays black on screen.

**Dark gradients beside the black ground** (`rv_dark.py`, codes x4 for all three panels): no banding is
visible in the new sizes
([weevil](site-sdr/pictures/rv-dark-weevil-large-x2352-y1216-s400-x4-sdrexport-linear-vs-today-vs-new.png),
[harlequin](site-sdr/pictures/rv-dark-harl-large-x80-y1552-s400-x4-sdrexport-linear-vs-today-vs-new.png)).
A crude flat-step score is higher in the new sizes (3 to 15 % of 2x2 blocks flat where the reference
changes, against 0.4 to 3 % in the reference). That is the encoder smoothing near-black noise, and it is
not visible. Today's tone map shows a grey glow around the legs instead.

**The resize** (`rv_resize.py`, [results/resize.json](site-sdr/results/resize.json)). Three arms from the
same 8-bit decode: the site's Lanczos on sRGB codes (gamma), the lane's cure (Lanczos in linear light),
and the cure with Pillow's bicubic. Against the area reference, moth, scarab and weevil:

| Size | Light: gamma / lin Lanczos / lin bicubic | Mid: gamma / lin Lanczos / lin bicubic |
| --- | --- | --- |
| thumb | 0.78 to 0.86 / 1.00 to 1.03 / 1.00 to 1.01 | 0.75 to 0.85 / 1.00 to 1.02 / 0.99 to 0.99 |
| medium | 0.92 to 0.95 / 1.00 to 1.01 / 1.00 | 0.91 to 0.94 / 0.99 to 1.00 / 0.98 to 1.00 |
| large | 0.97 to 0.99 / 1.00 / 1.00 | 0.97 to 0.98 / 0.99 / 0.98 to 0.99 |

- The defect is real and visible at the thumb, side by side: a dimmer, flatter subject
  ([scarab](site-sdr/pictures/rv-resize-scarab-thumb-x104-y0-s400-area-vs-gamma-vs-linlanczos-vs-linbicubic.png),
  [moth](site-sdr/pictures/rv-resize-moth-thumb-x224-y0-s400-area-vs-gamma-vs-linlanczos-vs-linbicubic.png);
  panels: area, gamma, linear Lanczos, linear bicubic). At medium it is hard to see
  ([weevil](site-sdr/pictures/rv-resize-weevil-medium-x608-y272-s400-area-vs-gamma-vs-linlanczos-vs-linbicubic.png)).
- The lane's cure restores the light but overshoots by up to 3 % at the thumb: clipped negative lobes
  add light. At the large size it raises the share of lit pixels 25 % darker than the area reference from
  5.4 to 6.3 % to 8.8 to 10.2 %: ringing. This count also rewards blur, so it is not a quality score, and
  I saw no halo at native scale. Bicubic in linear light keeps the light (1.00 to 1.01) with fewer such
  pixels (5.2 to 6.0 % at large), closer to the linear Mitchell that Strehl's own Web export uses.
- Cost: float planes of the full SDR export, about 0.7 GB for a 61 MP picture, and some seconds per
  paired photograph, on the paired path only. Today's tone-map path and every other album keep their
  bytes if the change sits behind the SDR-file check. It changes what visitors see at the thumb, so it
  is the owner's call. The HDR sizes have the same family of fault: ffmpeg's Lanczos on PQ codes. That
  is outside this lane.

## 8. Limits and side findings

- **No way to upload.** `build_photos.py` and `build_travel_assets.py` import no network module and
  nothing from `r2_env.py`. Uploading is `upload_r2.py`, a separate script (VERIFIED by reading). A
  build stays local because `PHOTOS_STAGING_DIR` names the staging folder, the manifest is written
  beside the script's own repository root (a scratch copy in the lane's `run_build.py`), and
  `build_travel_assets.py` was given `--source` and `--output` in scratch (`run-hdr.ps1`).
  `run_build.py` drops every `R2_`, `CLOUDFLARE_` and `AWS_` variable.
- **Credentials.** No lane script names `.env` or a credential file. The last-access time of
  `tools/.env` is 19:22 today, after the lane's last file (19:05). My own metadata listing of that file
  may have set it. NTFS updates the stamp at most hourly, so it cannot show whether the file was read
  earlier: inconclusive, not evidence either way. I did not open it.
- **Owner's folders.** `D:\edited\macro\insects`, the Strehl library run folders, `D:\edited\_web`, the
  site's `.local-assets` and `%LOCALAPPDATA%\Strehl`: no file or folder in them changed after 17:30
  on 2026-12-14, the hour before the lane's first log (VERIFIED, `find -newermt`). The last writes
  were the owner's desktop's alignment caches, at 06:56. The catalog, `photo-history` and presets
  date from 2026-12-07. The lane's worktrees are clean. My scratch desktops wrote only to
  `C:\strehl-scratch\impl\review-site`.
- **The Madagascan flower beetle.** Its run folder
  (`C:\Users\chris\Pictures\Strehl\strehl-1794113292153-63956-0`) does not exist and is not in the
  catalog. My macro builds, old and new, hold three photographs (VERIFIED). A real build would drop it
  from the manifest. `macro.ts` still lists it.
- **Height.** A paired photograph's large size is 3200 x 2133 where today's is 3200 x 2134 (ffmpeg's
  `-2` rounds to even). The manifest changes with it. Harmless.

## 9. Changes needed before offering it, and the README

1. **Decide the ffmpeg cure first** (section 3). Without it, no new export can get HDR sizes on this
   PC, and one refusal stops the build. The branch is still safe to merge, because nothing old changes.
2. **README, `tools/photos/README.md` on the branch.** What is there is correct for the paired case and
   plain. It needs:
   - that this PC's ffmpeg cannot read Strehl exports made since 2026-11-21, so their HDR sizes
     cannot be built. The fallback ("move or rename its SDR file and build again") then stops the
     build rather than falling back;
   - that pointing `ALBUMS` at a new HDR file changes the download and the HDR sizes too. "The HDR
     sizes and the download still come from the HDR file, unchanged" reads as if they stay as they are;
   - that numbered names are the usual case for photographs exported before. Give the rename as the
     normal step, for example `glitter-weevil-result-HDR (4).avif` with `...-SDR.avif` renamed to
     `...-SDR (4).avif`;
   - that the SDR sizes carry the SDR export's Exif (Artist and Copyright if the preset ticks them).
3. **The printed lines.** The per-photograph verdicts are clear and plain (MEASURED on real records). The
   album line on today's macro build reads "still tone-mapped ... (looked for result-edited-SDR.avif)",
   on every build, for a name no Strehl batch writes. It would help to say "no SDR export beside it"
   when the file is absent, and to name the HDR file.
4. **Optional:** the history-based lookup (section 5), and the linear-light resize with a softer kernel
   (section 7), the latter only with the owner's yes.

None of these changes was written into the site branch. This review commits no patch.

## 10. Not shown

- SF and Stockholm identity, and 55 of the 56 Spain photographs, by a run of my own (reading only).
- The clipping figures (0.0 to 1.0 % of the export at the top code) and the lane's comparison with
  Strehl's own Web-size export (`resize_check.py`): not re-measured.
- Firefox, Safari and a real HDR screen.
- An interactive desktop: the batches ran headless. The edit between exports was made in the run's
  edits file between launches, not through the Develop controls.
- A newer ffmpeg; the Strehl-side Exif change itself (only its effect, emulated on copies).

## Scratch

`C:\strehl-scratch\impl\review-site\` holds the candidate 13 exports and scratch history (`desk\`,
about 0.8 GB), the scenario folders (hard links), the scratch arms and their builds, the single-extent
copies, the crops and logs. It is kept for whoever reads this review and can then go (about 1.5 GB). The
lane's scratch was left as it was.

## Round 2 delta review (2026-12-14)

Re-read of the site branch at 34038912 (round 1 was 4488f3ca) and the lane's record at Strehl ecb80e77b
([site-sdr.md](../site-sdr.md), section "Round 2"). My round-2 scripts, measures and crops are in
[site-sdr/round2/](site-sdr/round2/). Nothing was uploaded, published, deployed or pushed; the R2
variables were removed from every build; no credentials file was opened; no build was timed.

**Verdict: fit to offer to the owner as it stands.** The thumb and medium sizes now hold the light of
Strehl's SDR export, the ground is no less black than round 1's and blacker than today's, the partner
lookup took no wrong file in any real attack, the build stops before writing when a file cannot be
read, and every photograph without a Strehl SDR export builds byte for byte as before. Three small
follow-ups are worth doing but do not change a picture (R2.10). On this PC a paired new export still
cannot be built until Strehl writes the Exif item in one piece; the build says so and writes nothing.

### R2.1 The thumb and the medium size, in my own measurement

My estimators and reference as in section 1 (area-reduced 10-bit export at each file's own grid), on the
lane's round-2 build by the committed script (`round2/staging-lin`; its script equals 34038912 apart from
`ALBUMS`), against round 1 and today (`r2_measure.py`, [tiers.json](site-sdr/round2/results/tiers.json);
MEASURED). Six photographs:

Light and mid-tones, today / round 1 / round 2:

| Size | Light | Mid |
| --- | --- | --- |
| thumb | 0.63-0.77 / 0.78-0.96 / 1.00-1.01 | 0.66-0.87 / 0.75-0.94 / 0.99-1.01 |
| medium | 0.64-0.81 / 0.92-1.00 / 1.00 | 0.70-1.04 / 0.90-0.98 / 0.96-1.00 |
| large | 0.65-0.84 / 0.97-1.00 / 1.00 | 0.72-1.17 / 0.96-1.00 / 0.97-1.00 |

Bright parts and chroma, round 1 / round 2:

| Size | Bright | Chroma |
| --- | --- | --- |
| thumb | 0.86-1.02 / 0.97-1.00 | 0.95-1.06 / 1.01-1.11 |
| medium | 0.97-1.02 / 1.00-1.01 | 0.99-1.05 / 1.00-1.05 |
| large | 1.00-1.02 / 1.00-1.01 | 1.01-1.04 / 1.01-1.05 |

- **Thumb.** The new thumb has the export's light, in the mid-tones as in the glints. Round 1's thumb
  was visibly dimmer on finely textured subjects; round 2's is not
  ([scarab](site-sdr/round2/pictures/r2-soft-scarab-thumb-x160-y24-s400-ref-vs-r1-vs-r2.png),
  [moth](site-sdr/round2/pictures/r2-soft-moth-thumb-x216-y0-s400-ref-vs-r1-vs-r2.png),
  [white scarab](site-sdr/round2/pictures/r2-soft-white-scarab-thumb-x120-y16-s400-ref-vs-r1-vs-r2.png);
  panels: export area-reduced, round 1, round 2). Median chroma reads up to 11 % above the export at the
  thumb (moth 1.10, scarab 1.11): a bicubic size keeps more texture contrast than an area average, which
  is soft. To the eye the colour matches the export in these crops.
- **Medium.** Light 1.00, mid 0.96 to 1.00: the export at that size.
- **Large.** Light 1.00 (round 1: 0.97 to 1.00); to the eye as round 1.

### R2.2 The ground

Per photograph, over the export's exactly black ground at each size (blocks of the export wholly at
code 0, no erosion), per cent exactly black and (largest code), today/round 1/round 2 (`r2_ground.py`,
[ground.json](site-sdr/round2/results/ground.json); MEASURED):

| Photograph | Thumb | Medium | Large |
| --- | --- | --- | --- |
| harlequin | 96.0/97.9/98.1 (10/7/8) | 97.5/99.7/99.7 (7/5/5) | 98.0/99.98/99.98 (6/3/3) |
| moth | 94.1/96.4/96.6 (6/8/5) | 97.7/99.5/99.5 (6/6/5) | 98.7/99.9/99.9 (6/3/3) |
| scarab | 98.0/98.7/98.6 (7/6/9) | 99.1/99.8/99.8 (10/4/5) | 99.5/99.9/99.9 (8/4/3) |
| weevil | 72.6/95.6/96.8 (5/3/3) | 82.8/99.9/99.9 (6/2/2) | 73.6/99.9/99.9 (9/2/3) |
| white scarab | 73.4/86.5/88.7 (7/7/8) | 84.9/98.7/98.6 (7/6/4) | 81.8/99.4/99.4 (8/6/7) |
| longhorn | 44.5/72.3/75.0 (10/9/8) | 48.7/91.4/91.7 (10/9/11) | 18.8/97.1/97.6 (11/9/13) |

- **Round 2 is no less black than round 1, and blacker than today, on every photograph and size.** The
  largest stray code moves by -3 to +4 between the rounds, both ways.
- **Where the stray codes are.** By distance from the nearest pixel that is not exactly black ground:
  4 to 6 px out, round 2's ground is 88.0 to 100 % exactly black at the thumb (white scarab lowest) and
  99.2 to 100 % at medium and large; beyond 6 px it is 100 % to one decimal (largest code 2).
  The stray codes sit in the 1 to 3 px beside the subject. Before the AVIF encoder, the committed
  `linear_sizes` leaves that band blacker than
  round 1's resize did (thumb: 99.4 to 100 % exactly black against 89.9 to 99.96 %; `r2_prencode.py`,
  [prencode.json](site-sdr/round2/results/prencode.json)). So the encoder makes the strays, as in round
  1, and linear bicubic does not lift the ground beside the subject. The worst single pixel before
  encoding is a code of 20 on the longhorn's large size, touching the subject's edge.
- **The 85.7 %** is the longhorn's thumb with the 2 px eroded mask (my run: 85.9 %; not eroded: 75.0 %). The
  longhorn's export itself is not a black ground: 49 % of its pixels are exactly 0 and 18 % sit at
  8-bit codes 1 to 3. The weevil's export is 13 % exactly 0 and 52 % at codes 1 to 3, the white
  scarab's 11 % and 29 %. At thumb scale few blocks of those exports are wholly black, so the mask is
  thin specks one to three pixels from near-black ground, where the encoder's small codes fall. It
  measures the export's own ground and the encoder, not the resize. Those three were developed from
  November edits without a ground key; a new export from current edits should have a black ground.
- **To the eye**: nothing shows at native scale, and at codes x4 round 1 and round 2 look alike while
  today's carries a grey glow beside the legs
  ([longhorn thumb](site-sdr/round2/pictures/rv2-ground-longhorn-thumb-x40-y88-s200-x4-groundmask-vs-today-vs-r1-vs-r2.png),
  [scarab thumb](site-sdr/round2/pictures/rv2-ground-scarab-thumb-x48-y112-s200-x4-groundmask-vs-today-vs-r1-vs-r2.png);
  panels: ground mask in green, today, round 1, round 2, all codes x4).
- **Smallest cure, if the owner wants code 0 up to the pixel beside the subject:** not in the resize,
  which already leaves that band black. The strays come from lossy AVIF at quality 72 to 84, as they do
  today; a higher quality for the SDR sizes would reduce them at a cost in bytes (not measured). For the
  weevil, white scarab and longhorn the first cure is a black ground in the export itself. I would leave
  the site as it is: the strays are codes of a few units within 3 px of a lit edge.

### R2.3 Softness

Detail (mean squared Laplacian of coded luminance) in the 400 px window with the most fine detail of
the reference, per photograph (`r2_soft.py`, [soft.json](site-sdr/round2/results/soft.json); MEASURED).
Controls first: a 64 px window of black ground reads 0 in every arm; round 2 blurred by 0.7 px keeps
0.12 to 0.22 of its detail, so the measure sees softening. It also rewards noise and halos, so it is not
a quality score.

- Round 2 against round 1: thumb 0.75 to 1.30, medium 0.79 to 1.13. It is softer on the harlequin, the
  white scarab and the longhorn (0.79 to 0.84 at medium) and crisper on the moth and the scarab, where
  round 1's darkening also flattened the texture.
- Round 2 against Strehl's own 1600 px Web rendition: 1.00 to 1.07 of the sharpened one, 1.56 to 1.78
  of the unsharpened one. It is not softer than what Strehl itself makes for the web.
- **To the eye**, at native scale: side by side with round 1 on the harlequin's pale hairs, round 2 is a
  shade softer and a shade brighter; on its own it does not look soft, and it matches the Web rendition
  ([harlequin, 200 px](site-sdr/round2/pictures/r2-soft-harl-medium-x966-y350-s200-r1-vs-r2-vs-web.png):
  round 1, round 2, Strehl Web;
  [harlequin, 400 px](site-sdr/round2/pictures/r2-soft-harl-medium-x816-y200-s400-ref-vs-r1-vs-r2-vs-webplain-vs-web.png),
  [weevil](site-sdr/round2/pictures/r2-soft-weevil-medium-x752-y352-s400-ref-vs-r1-vs-r2-vs-webplain-vs-web.png),
  [longhorn](site-sdr/round2/pictures/r2-soft-longhorn-medium-x584-y328-s400-ref-vs-r1-vs-r2-vs-webplain-vs-web.png);
  panels: area reference, round 1, round 2, Strehl Web unsharpened, Strehl Web). "No difference at
  native scale" is **corrected** to: a slight difference side by side on pale hairs, none on its own.
- **The kernel.** Bicubic is a fair choice. Lanczos in linear light rang (section 7). Round 2 already has
  the detail of Strehl's sharpened Web rendition, so the owner gives up nothing he publishes elsewhere.
  If he wants round 1's crispness back on hairs, the smallest step is Strehl's own Web sharpening applied
  to the SDR sizes, not a sharper kernel. ARGUED; not built.

### R2.4 The history lookup

Read in full (`find_sdr_partner`, `_locate`, `strehl_history`). The partner is an sRGB SDR AVIF record
of the same version as a record of the HDR file's exact bytes, with the same `resize`, `sharpen` and
`scale_bar`; it is found by size and SHA-256 beside the HDR file, then at its recorded path. Strehl
saves a new version for every batch and for every single export (`save_version` in `app-develop.rs`
and `app-photo-history.rs`; VERIFIED by reading), and the Exif date makes each export's bytes unique,
so two exports can only share a version if one batch wrote them.

Real records, attacked (the packaged candidate 13, headless, scratch state as in section 4; two more
batches: 5 = `HDR`, `SDR` and `SDR sharp` with the owner's Web sharpening; 6 = `HDR` and `SDR sharp`).
The history copy moves every recorded path to a scratch folder (a moved library), leaves batch 5's
`SDR (4)` out of it, and holds batch 3's bytes at batch 1's SDR path (a file replaced at its recorded
place). Round-2 script, `r2_make_arm.py`, [log](site-sdr/round2/results/log-scen-shim.txt), exit 0;
MEASURED:

| Scenario | Verdict |
| --- | --- |
| batch 1 pair, beside each other (recorded SDR path replaced) | used, from beside |
| batch 5: HDR, SDR and SDR sharp beside | used: the plain `SDR (4)`, not the sharpened one |
| batch 5 HDR with only the sharpened SDR beside, plain one gone | refused: missing or changed |
| batch 5 HDR with batch 1's SDR renamed `SDR (4)` beside it | refused: missing or changed |
| batch 6: HDR with only a sharpened SDR | refused: differs in sharpen |
| batch 1 HDR alone; its recorded SDR replaced | refused: missing or changed |
| batch 2 HDR (exported alone) with batch 3's SDR | refused: another export |
| batch 2 HDR with batch 5's SDR renamed to match | refused: another export |

No wrong partner was taken. Three small points:

- **One bad record disables all pairing.** `strehl_history` needs `bytes`, `sha256` and `version` in
  every record; a single record without `sha256` makes the whole history "cannot be read", and every
  Strehl photograph falls back to the tone map (MEASURED, `r2_oldhist.py`,
  [oldhist.txt](site-sdr/round2/results/oldhist.txt)). The owner's real history parses (the lane's and
  my identity runs read it). Skipping a malformed record would be a one-line change.
- **Reading the history can make a Strehl save fail.** The build only reads `projects.json`, and takes no
  lock. But Strehl saves it by writing a temporary file and renaming it over the old one, and on Windows
  that rename is refused while another process has the file open: a rename over a file Python holds
  open for reading failed with "Access is denied" (MEASURED in scratch, `r2_sharing.py`,
  [sharing.txt](site-sdr/round2/results/sharing.txt)). The build holds it for one read, milliseconds, once
  per build; if the owner's Strehl saved in that instant, it would report "Saving photograph history"
  once. Round 2 reads it on every build of an album with HDR sources (round 1 only when an SDR file sat
  beside one). ARGUED to be rare; a retry on Strehl's side or a copy-then-read is not a cure, since the
  copy opens it too.
- The "came from another export" line names Strehl's newest SDR export of the photograph, which can be a
  file the site would never use (here `SDR sharp (2).avif`). Harmless wording.

### R2.5 Stop before writing

- **It works.** On this PC, with the real ffmpeg, the scenario album stops with one line per Strehl export
  made since 2026-11-21 and `Stopped before writing anything: nothing was built or changed.`; no staging
  folder is created and the manifest is byte for byte as before (MEASURED,
  [log-scen-native.txt](site-sdr/round2/results/log-scen-native.txt)). The lane's plant of the round-1
  loss (HDR sizes on 0 of 4 after round 1; 4 of 4 kept by round 2) reads as stated in its logs.
- **What is checked:** Pillow opening each source to be encoded and its partner (the header only), and
  ffmpeg opening each HDR source to be encoded or paired (a stream copy). **What is not:** numpy (R2.6);
  a partner file damaged after its header (Pillow reads only the header in the plan); the macro album's
  focus-stack demo (`build_stack`, ffmpeg on TIFFs), which runs after the album is written, as before;
  and anything that fails while encoding. Those still stop part way, as every build could before.
- **Builds that work today.** The committed `ffmpeg_cannot_open`, with this PC's ffmpeg, on every HDR
  source of every album in `ALBUMS` (SF 109, Stockholm 236, Spain 540 of 541, Destin 9, macro 3): it
  refuses none, and the tone map's own decode opens every one (MEASURED, `r2_probe_all.py`,
  [probe-all.json](site-sdr/round2/results/probe-all.json)). So a full rebuild of any album that builds
  today is not stopped by the new check.

### R2.6 numpy

Declared in the README's prerequisites, which is where the tools declare their packages (there is no
requirements file under `tools/`); imported only inside `linear_sizes`. Without it (numpy made
unimportable, `r2_nonumpy.py`, [nonumpy.txt](site-sdr/round2/results/nonumpy.txt); MEASURED) the plan
passes, the build prints the photograph's "uses ..." line, creates its staging folder and ends in a
traceback, `ModuleNotFoundError`. The manifest is untouched; the staging folder is left half made, and
any photograph encoded before it in that album stays written. It does not reach the site, but it is
not the plain stop the README promises. Cure: one check in `plan_album` when any partner is used, with
one plain line. numpy is installed on this PC.

### R2.7 The off value and identity

- **Off value.** `PHOTOS_SDR_LINEAR=off` on candidate 13's batch-1 pair decodes to round 1's pixels at
  thumb, medium and large; the files are 135 bytes smaller, the Exif item round 1 carried. The download
  is the same file in round 1, off and on (MEASURED, [off-vs-r1.txt](site-sdr/round2/results/off-vs-r1.txt)).
- **Identity, my own sample, encoded in both arms.** A different tenth from the lane's: every tenth file
  by name from the sixth (`files[5::10]`) of SF (11), Stockholm (24) and Spain (54, plus its one SDR
  source), copied with their times into scratch, and the macro album's three real sources. Old script
  (7b211ee2) against round 2 (34038912), each into an empty staging folder, this PC's ffmpeg, the R2
  variables removed, and a scratch copy of the owner's `projects.json` as the history (one read of the
  owner's file). Both arms: 11 + 24 + 55 + 3 encoded, 0 cached. Result: 394 of 394 files identical,
  caches included, manifests equal apart from `generatedAt` (MEASURED,
  [cmp-ident.txt](site-sdr/round2/results/cmp-ident.txt)). The new script read the real records of the
  macro sources and printed "Strehl wrote no SDR export together with result-edited.avif" for each.

### R2.8 The README

Read against the code at 34038912. It is right on: what to set in Strehl, that no rename is needed,
how the partner is found, the three conditions, that the download and HDR sizes change with a new HDR
file, the ffmpeg limit and its message, the stop line, the resize and `PHOTOS_SDR_LINEAR=off`, the Exif,
and how to fall back. Corrections:

- "Only HDR files whose size Strehl recorded are read in full, so other albums cost no more" is true of
  the history lookup, but every HDR photograph about to be encoded is now also opened once by ffmpeg
  for the check. A full rebuild of a large album costs that much more (not timed here).
- "the build only reads it" is true; it could add that a build run at the moment Strehl saves can make
  that save fail once (R2.4).
- The numpy line says only that it is needed; it could say that without it the build stops part way
  with a traceback (R2.6), until the plan checks it.

### R2.9 The lane's round-2 claims

- **Thumb light 1.00 to 1.01 and mid 0.99 to 1.01; medium light 1.00, mid 0.96 to 1.00. Stands**
  (my run, R2.1).
- **Linear-light bicubic only for sizes from a Strehl export; off gives round 1's pixels. Stands.** My
  own off build of candidate 13's batch-1 pair decodes to round 1's pixels at all three sizes; the bytes
  differ by the 135 bytes of Exif round 1 carried (MEASURED,
  [off-vs-r1.txt](site-sdr/round2/results/off-vs-r1.txt)).
- **Needs numpy. Stands**; what happens without it is not a plain stop (R2.6).
- **Ground 85.7 to 99.6 % at the thumb, largest code 5 against 4; no halo. Stands, explained** (R2.2):
  the low figures are the export's own near-black ground and the encoder; the resize leaves that band
  blacker than round 1's.
- **Medium not softer than Strehl's Web rendition, 0.80 to 0.84 of round 1 on three subjects. Stands**
  (my figures: 1.00 to 1.07 of the sharpened Web rendition; 0.79 to 0.84 of round 1 on the same three).
  **"No difference at native scale": corrected** to a slight difference side by side on pale hairs (R2.3).
- **Partner from the history by content with a size prefilter; the name rule gone; the twelve names
  pass; a lone HDR file is refused in every pairing. Stands** (the lane's 14 tests pass on my run, exit
  0; my real-record attacks in R2.4).
- **The guard also compares `resize`, `sharpen`, `scale_bar`; the cache keyed on the records and the
  file. Stands.** Real batch 6 was refused and batch 5 took the plain file. A second build was 8 of 8
  cached; with batch 5's used SDR file removed, the next build re-encoded that photograph alone, with
  the tone map and the reason, without `--force` (MEASURED,
  [log-scen-again.txt](site-sdr/round2/results/log-scen-again.txt),
  [log-scen-removed.txt](site-sdr/round2/results/log-scen-removed.txt)).
- **The argued failure reproduced; round 2 stops before writing, with one plain line. Stands** (R2.5),
  with the gaps named there.
- **New SDR sizes carry no Exif; the download keeps it. Stands** (my files: no Exif item in round 2's
  sizes; downloads identical across round 1, off and on).
- **Identity 435 of 435, nothing cached. Stands**, and reproduced on a different sample: 394 of 394,
  every photograph encoded in both arms (R2.7).

### R2.10 Changes needed, and what remains unshown

Follow-ups, none blocking, none changing a picture:

1. Check for numpy in `plan_album` when a partner is used, with one plain line (R2.6).
2. Skip a malformed history record instead of losing the whole history (R2.4).
3. README: the ffmpeg open check's extra cost on full rebuilds, the numpy stop, and the rare failed
   Strehl save (R2.8).

Not shown:

- A paired new export built with this PC's real ffmpeg end to end, HDR sizes included: impossible until
  the Strehl change; every paired build here used the libavif stand-in.
- The remaining nine tenths of SF, Stockholm and Spain built by round 2 (my sample and the lane's
  differ, so about a fifth of each is now shown); the full-album open check below covers the risk that
  the new check stops a build that works today.
- HDR sizes from round-2 builds (`build_travel_assets.py` is unchanged and its input, the download, is
  identical in every comparison).
- An interactive desktop; Firefox, Safari and real HDR screens; the cache across a Strehl reinstall.
- Higher AVIF quality as a cure for the strays beside the subject (bytes not measured).

Scratch for round 2 is under `C:\strehl-scratch\impl\review-site\r2\`, with two more candidate 13
batches in `desk\` and the scenario folders in `scen2\`; kept with round 1's for whoever reads this.

## Round 3 delta review (2026-12-14)

A short re-read of the site branch at 1090475e (round 2 was 34038912) and the lane's record at Strehl
742302883, section "Round 3". The five points of round 2, and the root's two extra checks. No picture
work: round 3 changes no pixel. Evidence in [site-sdr/round3/](site-sdr/round3/). Nothing uploaded,
published or pushed; no credentials opened; the owner's files read only and never held open.

**Verdict: fit to offer to the owner after one README change.** The code is right on all five points,
and the history read no longer blocks the real Strehl's save. But the owner's step 5 check fails on
every macro build as things stand, because the Madagascan flower beetle's source is gone and the build
drops it; the README must say what to do (R3.3).

### R3.1 The five points

1. **The history is read without holding it. Stands, now on the real product.** Strehl saves its
   catalog in `Catalog::save` (`crates/strehl-ui/src/workspace-history.rs`, `save` then
   `save_with_limit`): it takes `<catalog>.lock`, reads the file back to check nobody changed it, writes
   `<catalog>.<pid>.tmp`, then `std::fs::rename` over the catalog. Test (`desk3.py`): the packaged
   candidate 13, headless, on the scratch desktop of section 4 (scratch `LOCALAPPDATA`, catalog,
   capture settings and run copy). Six "Save version" operations per arm, each of which saves the
   catalog, while a reader process held the scratch catalog open about 94 % of the time (open, read,
   hold 20 ms, close, in a loop). MEASURED ([saves.log](site-sdr/round3/results/saves.log)):
   - round 3's own `open_without_holding`, imported from 1090475e: 6 of 6 saves succeeded, no error in
     `photo_history`, the catalog on disk went from 6 to 12 versions; 333 reads, 0 read errors;
   - round 2's read (Python's `open`): 6 of 6 saves failed, "Saving photograph history: Access is
     denied. (os error 5)", and the catalog on disk stayed at 12 versions (the test can fail). Strehl
     wrote them on its shutdown, once the reader had stopped.
   The owner's real file was not used. The retry on a half-written read cannot be met in practice,
   since Strehl replaces the file whole; it does no harm.
2. **A bad record is skipped. Stands.** With one record lacking `sha256` added to the real candidate-13
   history, the build prints "1 of 11 export records could not be read and were skipped" and batch 1
   still pairs (MEASURED, `r3_points.py`, [points.txt](site-sdr/round3/results/points.txt)).
3. **numpy is checked in the plan. Stands.** With numpy unimportable, the plan of a paired photograph
   reports the one line ("numpy is not installed ... python -m pip install numpy ...") and no staging
   folder exists; with `PHOTOS_SDR_LINEAR=off` the plan has no problem (MEASURED, same file).
4. **"Another export" names only a usable file. Stands.** For batch 2's HDR file it now names
   `run-result-SDR (3).avif`, a plain full-size sRGB SDR export, where round 2 named a sharpened one.
   That file is batch 4's, made from other edits; the line says it "may be a different picture", which
   is right.
5. **README. Corrected:** right except step 5 (R3.3).

Tests: 17 of 17 pass on my run, exit 0 ([tests.txt](site-sdr/round3/results/tests.txt)). Identity: the
lane's uncached 435 of 435 is accepted and not re-run. By reading, round 3 changes only the history
read, the numpy check (only when a photograph is paired) and printed lines, and my round-2 sample on a
different tenth was 394 of 394.

### R3.2 Check B: step 1 against the guard

The owner's real presets, read only, the three settings the guard compares:

| Preset | Ticked | resize | sharpen | scale_bar |
| --- | --- | --- | --- | --- |
| `Web` (HDR AVIF) | yes | long edge 2546, Mitchell | amount 0.5, radius 0.8 px, threshold 0.016 | none |
| `HDR` (HDR AVIF) | yes | none | none | none |

Step 1's `SDR` preset ("full size, no sharpening, no scale bar") matches `HDR` in all three, so a batch
with `HDR` and `SDR` ticked gives a pair the guard accepts, as batch 1 in section 4 did with the same
three settings (MEASURED there; quality and speed are not compared). `Web` stays ticked and is harmless:
step 3 points `ALBUMS` at the `HDR` file, and a `Web` file would be refused (its size and sharpening differ). Step 1 can stay
as written. If a wording is wanted that survives a later change to the `HDR` preset, the exact one is:

> Once, in Strehl's Export: add a preset named `SDR`: AVIF, sRGB, SDR (HDR off), quality 100, and the
> same resize, output sharpening and scale bar as your `HDR` preset (today: no resize, no sharpening, no
> scale bar). Leave it ticked beside `HDR`.

### R3.3 Check B: the other steps, run

Step 4's two commands as written, round 3's scripts with `ALBUMS` as committed, in a scratch repository
root, this PC's ffmpeg, the history copied with round 3's own sharing open (`r3_steps.py`,
[steps.log](site-sdr/round3/results/steps.log), [manifest-diff.json](site-sdr/round3/results/manifest-diff.json);
MEASURED):

- `python tools/photos/build_photos.py macro`: exit 0. For each of the three it prints "Strehl wrote no
  SDR export together with result-edited.avif.", then the album line, the stack demo, `Wrote ...`. The
  "uses ..." line of step 5 appears only for a paired photograph, as the README says.
- `python tools/photos/build_travel_assets.py macro --hdr-only`: exit 0, `Built 9 HDR derivatives for
  macro; ...`, the text step 5 looks for.
- **Step 5's check fails, with no photograph changed.** `git diff app/src/data/photos.json` against the
  committed manifest shows `generatedAt`, `"count": 4` becoming 3, and the whole Madagascan flower beetle
  entry removed (58 lines). Its run folder is gone (round 1, section 8), so every macro build drops it,
  and the owner, following step 5, would stop with no way forward in the README.
- **The cure, for the README (not built).** The exact source file still exists on this PC:
  `.local-assets\entomology-photos\macro\madagascan-flower-beetle\original.23686d9e.avif`, 61,333,069
  bytes, SHA-256 beginning `23686d9e`, which is the size and hash the manifest records for its download
  (the download is a byte copy of the source; VERIFIED). Suggested text, before step 3:

  > The Madagascan flower beetle's Strehl folder no longer exists, so a macro build drops it. Copy
  > `.local-assets\entomology-photos\macro\madagascan-flower-beetle\original.23686d9e.avif` to a lasting
  > place, for example `D:\edited\macro\insects\madagascan-flower-beetle-result-edited.avif`, and point
  > its `ALBUMS` line there. Its download keeps the same hash.

  That the rebuilt sizes then equal the published ones is ARGUED (the same bytes through the same tone
  map; identity elsewhere), not shown.
- Step 5 should also say that the `generatedAt` line always changes.

### R3.4 Not shown

- A paired export end to end with this PC's ffmpeg (needs the Strehl Exif fix).
- The Madagascan cure built (it writes into the owner's folders).
- A Strehl save colliding with a real build's single read (the loop held the file far longer than a
  build does, which is the harder case).
- Round 3 identity by my own run (accepted from the lane, and by reading).

Scratch: my round-1 and round-2 builds, scenario folders and copies are removed (see the hand-back);
what is kept is listed there.
