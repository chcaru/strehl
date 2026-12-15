# Lane avif-exif: AVIF exports that ffmpeg can open

Allocated on 2026-12-14 as `frontier-impl-avif-exif-2026-12-14`.

## Why

Reviewed finding (`reviews/site-sdr.md` on `impl/review-site` b5ee2f6d2, MEASURED there): ffmpeg 8.1.1 on
this PC cannot open any Strehl AVIF export that carries the Exif item. 22 of 22 of the owner's exports with
one fail, and the 4 without one open. ffmpeg says "iloc: extent_count > 1 is not implemented". The cause the
reviewer gives: `avif-serialize` 0.8.9 stores the Exif item in two pieces (the four-byte header and the
block). Browsers and libavif read the files; ffmpeg does not.

What it costs the owner: the site's photo pipeline is built on ffmpeg, so no photograph exported since
2026-11-21 can be built for the site, HDR sizes included. Other programs with the same limit would fail the
same way.

The reviewer's cure, not built and not reviewed: pass an already framed Exif item (four zero bytes, then
the block) to the one `set_exif` call in `crates/strehl-edit/src/avif.rs`, so the crate writes a single
piece. A copy of an export rewritten that way opened in ffmpeg 8.1.1 and decoded to the same pixels.

## The work

1. **Show the fault first.** A test that reads a written export's `iloc` box and fails when any item has
   more than one extent. It must fail on main. Reproduce ffmpeg's refusal on an export from the packaged
   candidate 13 (`C:\strehl-scratch\impl\integration\c13\package\`), made into scratch.
2. **Find the right cure by reading, then build the smallest one.** Read how `avif-serialize` frames and
   places the Exif item (its licence allows reading; say which version and file). Check the reviewer's cure
   against the format's rule for an Exif item (the four-byte offset to the TIFF header, then the block):
   the written item must be framed exactly once. A double header or a missing one is a broken Exif that a
   lenient reader may still accept, so prove the framing by parsing the bytes, not by a reader's silence.
   If a newer `avif-serialize` writes one extent, say so, but prefer the change that leaves `Cargo.lock`
   alone.
3. **Every writer.** Find every place Strehl writes an AVIF (exports in each range and size, the Web sizes,
   the stamp on and off, Artist and Copyright from presets, and the gain-map file behind `STREHL_GAIN_MAP`,
   which has its own boxes). Each must come out with one extent per item, or be shown not to need the
   change. Say which were checked and how.
4. **Switch.** This is a fault repair, so it is on by default, with an off value that gives today's bytes
   exactly (an environment switch, declared in `scripts/check-defaults.py`). Show the off value byte for
   byte against candidate 13 on real exports.
5. **Show that only the container changed.** For each kind of export, new against candidate 13:
   - the AV1 payloads are byte-identical, and the decoded pixels are identical (libavif, every sample);
   - the Exif block is byte-identical as parsed from the file, and independent readers show the same
     fields (the stamp, the date, Artist, Copyright);
   - colour tags, bit depth, size and every other box are unchanged; state the file size difference;
   - ffmpeg 8.1.1 opens the new file and decodes it to the same pixels libavif gives;
   - Edge shows the new file as it shows the old one (headless screenshots, as the earlier reviews did);
   - JPEG, TIFF and PNG exports are byte-identical to candidate 13.
   A failing input for each check before it is trusted (for example a file with the Exif framed twice).
6. **What reads these files back.** Find every place Strehl, an older build, or the site branch reads a
   Strehl AVIF (export history, the gain-map's use of the SDR export's bytes, the site's guard). Show that
   candidates 7, 10 and 13 are not upset by a file the new build wrote, and that the new build is not
   upset by old files.
7. **Cost.** The change is a few bytes of container. No timings while the owner is at the PC; argue the
   cost from the code and note a rough wall time only as a sanity check, marked as not a measurement.
8. **The owner's existing exports stay as they are.** Do not touch them. Say what the owner would do to
   make an old export readable (export again), and whether a small repair of the container alone, with no
   re-encode, would be possible. Do not build that tool.

## Limits

- Work in a hand-made worktree (`wt\avif-exif`, branch `impl/avif-exif`) as the contract in
  `experiments/frontier-impl-2026-12-10/README.md` says. Record in
  `experiments/frontier-impl-2026-12-10/avif-exif.md`.
- Every desktop or host started uses a scratch `--capture-settings`, a scratch library and a scratch cache.
  Nothing reads or writes the owner's settings, store, library, exports or installed copy. The owner's
  exports may be read in place to count and to test opening; nothing is written beside them.
- No install, no rig, no upload, no push. No timings.
- Do not read GPL, LGPL or AGPL sources (the list is in `AGENTS.md`). ffmpeg is used as a program only. If
  an ExifTool program is on the PC it may be run; its source is not to be read.
- Cargo: never `-q`, `--locked`, exit codes captured before filtering, "Compiling" seen. Tests, clippy and
  fmt for the crates touched.
- Stop only what you started. Clean up scratch and `target` at the end; list what is kept for the review.

## Hand-back

Head commit; the cure in one sentence with file and function; on by default and its off value; each check
of item 5 as shown or not shown, with the failing input used; every writer and reader found; test counts
and exit codes; what is not done. Labels MEASURED, VERIFIED, DERIVED, ARGUED or UNVERIFIED. An independent
review follows before the owner is told anything as a conclusion or asked to install.
