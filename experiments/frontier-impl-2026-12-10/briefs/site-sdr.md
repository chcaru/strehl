# Lane site-sdr: the site's SDR sizes from Strehl's own SDR export

Allocated on 2026-12-14 as `frontier-impl-site-sdr-2026-12-14`. The owner said yes on 2026-12-14 to this
question: "Prepare the change to the site's photo pipeline on a branch, so the site's SDR sizes come from
Strehl's SDR export, with nothing uploaded or published?" That yes is the whole of the permission. It covers a
branch and its evidence. It does not cover an upload, a deploy, a push of the branch, or any change to the
owner's checkout, library or exports.

## Why

Read `reviews/screen-rest.md`, section "How the owner's pictures reach visitors", first. In short (reviewed,
MEASURED there):

- The site's macro album takes the full-size HDR exports (`result-edited.avif` in the Strehl library folders)
  as its sources (`tools/photos/build_photos.py`, `ALBUMS`, "macro").
- SDR visitors get thumb, medium and large SDR AVIFs. The pipeline makes them by tone-mapping the HDR export
  with ffmpeg (`tonemap_to_srgb`: PQ to linear with `npl=100`, then `tonemap=hable:desat=0`).
- Against Strehl's SDR export of the same edits, that copy has 0.82 to 0.85 of the mean light and 16 to 27 %
  less median chroma. To the eye it is flatter and paler; the harlequin's orange loses its depth.
- HDR visitors get PQ tiers from `build_travel_assets.py --hdr-only`. The download is a byte copy of the HDR
  file. Neither is part of this lane.

So the owner's SDR rendition never reaches SDR visitors. The cure is that the SDR tiers of a Strehl
photograph are resized from Strehl's SDR export of the same edits, and the tone map stays only for sources
that have no such export.

## Where to work

- The site lives in the monorepo `C:\dev\blog\death-of-software`. Its checkout holds the owner's uncommitted
  work. Do not edit, stage, stash or build in that checkout, and do not touch its two other worktrees.
- Make a worktree of the monorepo by hand and work only there:
  `git -C C:\dev\blog\death-of-software worktree add -b site/sdr-from-strehl-export
  C:\strehl-scratch\impl\wt\site-sdr 7b211ee2`. Do not initialise submodules in it.
- The record and its crops belong to Strehl, not to the site. Make a Strehl worktree by hand as the contract
  in `experiments/frontier-impl-2026-12-10/README.md` says (`wt\site-sdr-rec`, branch `impl/site-sdr`, from
  the main commit that holds this brief) and write `experiments/frontier-impl-2026-12-10/site-sdr.md` there.
- All built files go under `C:\strehl-scratch\impl\site-sdr\`. Nothing is written into the Strehl library,
  the owner's export folders, the monorepo checkout, or the site's real output and cache folders.

## Hard limits

- Upload nothing. Do not run `upload_r2.py` or any mode of a build script that uploads. Read each script
  before running it, and say which flag or code path keeps it local. Do not open `tools/.env` or any file of
  credentials, and print no secret. Run the builds with the R2 variables unset.
- Publish nothing and deploy nothing. Do not push either branch. The root pushes Strehl branches; the site
  branch stays local until the owner says otherwise.
- No request to an outside service may carry the owner's name, project or files. None should be needed.
- The Strehl library and the owner's captures and exports are read-only. An SDR export needed as evidence is
  made into scratch, by a scratch desktop or the CLI, with scratch `--capture-settings`, scratch library copy
  (or a read of the photograph in place that writes nothing beside it) and a scratch cache. Never render
  against the product's default cache.
- No timings while the owner is at the PC. A rough wall time for a build may be noted and must be marked as
  not a measurement.
- Do not read GPL, LGPL or AGPL sources (the list is in Strehl's `AGENTS.md`). ffmpeg is used as a program
  only.
- Stop only processes you started. Clean up scratch, caches and test files when the review no longer needs
  them, and list what is kept and why.

## The work

1. **Read.** The monorepo's `AGENTS.md`, `tools/README.md`, `tools/photos/README.md`, `build_photos.py`,
   `build_travel_assets.py`, and how the app picks the SDR and HDR tiers
   (`app/src/components/photography/MacroImmersiveGallery.tsx` and the manifest it reads). Say in the record
   where each tier comes from today, with file and function.
2. **Decide where the SDR master comes from in normal use, and say why.** Find how Strehl names and places an
   SDR export beside an HDR one today (the desktop's export presets and history; read the code, give file
   and function). The owner's taste: no new setting for what existing settings already allow, and a by-hand
   path. Preferred shape unless the code shows a better one: the pipeline looks for the photograph's SDR
   export at a stated place, uses it when it is there, and otherwise keeps today's tone map and prints one
   plain line naming the photograph that still uses it. A pipeline that calls the Strehl CLI itself is a
   second choice; say what it would need.
3. **Guard against a stale pair.** An SDR export made from older edits than the HDR export would put two
   different pictures on the site. Find what can be checked (the export history, the recipe hash, times)
   and make the pipeline refuse or warn in plain words. Plant a stale pair and show the guard fire.
4. **Build it** on the site branch, small. Sources with no SDR export (every other album, and macro
   photographs without one) must build byte for byte as today: show it on the real albums into scratch, old
   script against new. HDR tiers and the download must be byte-identical too.
5. **Show the picture.** For the harlequin, the moth and the scarab (the three in the review), and for each
   other macro photograph where an SDR export can be made into scratch: the site's SDR tiers as built today
   against the new ones, at each tier's own size. Native crops of at most 400 px with origin and size, the
   same display transform, flat-ground control first (the ground must stay pure black in both), then the
   mean light and median chroma ratios against Strehl's SDR export, and file sizes per tier. A failing
   input for each measure before it is trusted. Say plainly if a tier looks no different.
6. **Check the resize itself.** The new SDR tier is a resize of an 8-bit or 10-bit SDR file. Say which
   resampler and in which light (linear or encoded) the pipeline uses today, whether that is right for
   these pictures, and show the finest hairs and glints at the medium tier against Strehl's own Web-size
   SDR export. If the pipeline's resize is plainly worse than Strehl's Web export, say so and give the
   smallest cure; do not rebuild the resize without showing the defect.
7. **Docs.** Update `tools/photos/README.md` on the site branch: what the owner does (which export, where it
   goes), what the pipeline prints, how to fall back. Plain words, short sentences.
8. **Checks.** The tools' own tests if there are any, `python -m py_compile`, and a full local build of the
   macro album into scratch with exit codes captured before any filtering.

## Hand-back

Commit with `git commit -F <msg> -- <paths>` in each worktree, audit with `git show --name-only`, never
`git add -A`. Evidence crops are PNG and git-ignored in Strehl: add them with `git add -f`.

Report: both head commits; what the owner would have to do per photograph; the picture result first (what
changes for an SDR visitor, per tier, with the crops' paths); the identities shown (other albums, HDR tiers,
download); the stale-pair guard; what was not done or not shown; scratch kept and its size. Label each claim
MEASURED, VERIFIED, DERIVED, ARGUED or UNVERIFIED. The work gets an independent review before anything is
told to the owner as a conclusion.
