# Lane d6-gainmap: one Web file that looks right on every screen

Allocated by the root on 2026-12-14. Read the contract in [the README](../README.md) ("The contract for
every lane") first; it binds this lane. This lane is research and a prototype. It changes no default and
installs nothing.

## The defect, already shown

The screen of the plan's remaining items and its review
([screen-rest.md](../screen-rest.md), [reviews/screen-rest.md](../reviews/screen-rest.md), second pass)
found, in a real browser:

- The owner's Web export is an HDR AVIF (PQ, Rec.2020) with no gain map. Edge 159 on an SDR screen shows
  it at 0.41 to 0.53 of the light of Strehl's own SDR export of the same edits on two pictures whose
  peaks reach about 1,000 nits, and their highlights lose their white.
- The owner's site builds its gallery from the full-size HDR export. Its SDR sizes are made by a generic
  tone map and carry 0.82 to 0.85 of the light and 16 to 27 % less chroma than Strehl's SDR export.

So Strehl already knows how each picture should look on an SDR screen (its SDR export) and on an HDR
screen (its HDR export), and no file it writes today carries both.

## The question

Can Strehl write one file that an SDR viewer shows as Strehl's SDR rendition and an HDR viewer shows as
Strehl's HDR rendition, and that the browsers people use today honour? If yes: which container, written
how, at what cost in size and export time. If no: what is the best the owner can do today.

## What to do

1. The facts first, from primary sources (specifications, browser release notes and bug trackers, the
   libraries' own documentation), with the date and version of each: which browsers and system viewers
   honour a gain map today, in which containers (an AVIF with a gain map item; a JPEG with a gain map,
   ISO 21496-1 and the older Ultra HDR and Adobe forms), on SDR and on HDR screens, on Windows, macOS,
   iOS and Android. What each shows when it does not honour it. Keep a table with a source per cell and
   mark what you could not confirm. Send no detail of the owner or the project in any request.
2. What Strehl has: how it writes AVIF and JPEG today (crates and encoders), what the SDR and HDR
   exports are in its own pipeline (where the two renditions exist as pixels, in which colour spaces),
   and what a gain map would need from it. Read the code; change none of the export defaults.
3. A prototype outside the product: from one picture's SDR and HDR exports (three of the owner's
   pictures, read-only, or scratch exports made with the installed build's command line), compute the
   gain map and write the candidate files with a permissively licensed tool or library. If a tool must be
   installed, a pip package or a prebuilt binary under MIT, BSD or Apache terms is fine; say what you
   installed and remove it at the end if it is not wanted.
4. Test the files in a real browser: Edge is installed. Run it headless from local files, with a fresh
   profile folder in your scratch, no network, never the owner's profile or windows, and stop every
   process you start by its id. Compare the screenshot with Strehl's SDR export at native scale: the
   target is that an SDR viewer of the new file sees the SDR export, within what a viewer could notice.
   The HDR side cannot be photographed headless (the review found a headless shot is SDR whatever the
   display's mode): verify it by decoding the file with the gain applied and comparing with the HDR
   export, and say plainly that the on-screen HDR look is not verified.
5. The costs: file size against today's Web file and the SDR export, and the time to make it.
6. What the site would need to serve it (read `C:\dev\blog\death-of-software\tools\README.md` and the
   photo build script it describes, read-only): would its pipeline pass such a file through or strip it?

## Rules that bite here

- Never open GPL, LGPL or AGPL sources (the list is in `AGENTS.md`). libavif and libultrahdr are
  permissively licensed; check a licence before reading any other source.
- The owner's library and exports are read-only. Outputs in `C:\strehl-scratch\impl\d6-gainmap\` only,
  at most 5 GB, deleted at the end except what a review needs.
- Never start, close or touch the installed desktop or its receiver. No rig, no Pi, no thermostat.
- No timings beyond the wall time of your own prototype commands, reported as rough.
- Crops at most 400 px, native, origins recorded; pictures need `git add -f`.

## Wanted

`experiments/frontier-impl-2026-12-10/d6-gainmap.md`: the support table with sources; the prototype
files' results (the SDR match as numbers and crops; the HDR decode check); sizes and times; and a
recommendation in three parts: what the owner should do today with existing settings, what Strehl should
build (container, where in the export path, size of the work, risks), and what the site's build needs.
Commit with `git add -- <paths>` and `git commit -F <file> -- <paths>`; do not push.

Reply to the root in at most 250 words, leading with the recommendation.
