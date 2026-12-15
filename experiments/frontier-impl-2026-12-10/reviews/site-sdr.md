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
