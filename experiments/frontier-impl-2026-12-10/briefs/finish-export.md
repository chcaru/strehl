# Brief: lane `finish-export` (plan ranks 16 and 17: D5 first, then D2 measured)

Read the contract in `../README.md` ("The contract for every lane") and `AGENTS.md` first. Base: main
`be54380fd` (candidate 7's code). Worktree `C:\strehl-scratch\impl\wt\finish-export`, branch
`impl/finish-export`. Record: `experiments/frontier-impl-2026-12-10/finish-export.md`.

## The goal

Part 1, D5. A reduced export (a web copy) is toned first and resized afterwards. That loses 6 to 8 % of
luminance and up to two thirds of the peak of a glint (measured on a prototype). Build the reduced
export so that it is resized in linear light and toned afterwards, behind a switch that is off by
default.

What the owner should see: web copies whose glints sparkle as the full-size picture's do, the same
overall brightness as the full-size picture, the ground still pure black with nothing rung into it.

Part 2, D2, measurement only. The plan says the roll-off was never rendered without a lift, and that
the band beside the silhouette is to be measured first. Measure both on existing masters and hand back
before building anything.

## What is known

- The plan: `docs/proposals/2026-12-image-quality-frontier.md`, rows 16 and 17 of "The items, ranked",
  the D items in "6. Finish", build-order step 8.
- The specification: `docs/proposals/2026-12-image-quality-frontier/finish.md` (D5, D2, D3).
- Decided by the owner: no Body control, no default body lift, the ground pure black.
- The owner's taste: no setting for what existing settings already allow. Use an environment switch
  for the A/B. Whether the new export becomes the behaviour is the owner's choice from the crops.

## Work, part 1 (D5)

1. Find every path that writes a reduced picture: the desktop's export, the CLI, previews if they
   share the code. State the order of operations in each today, from the source.
2. Build the linear-light path behind one switch. Off is byte-identical: hash the exported files
   before and after on three masters, each export format the product offers.
3. Controls: a planted one-pixel glint of known energy (the reduced copy must keep its energy to
   within the resize kernel's known response); a flat field (unchanged to one code); the black ground
   beside a bright silhouette (count the pixels above zero in a 16 px band before and after: the
   kernel's negative lobes must not ring into the ground or clip).
4. Measure on three finished pictures at two reduced sizes: mean luminance against the full-size
   picture, the peak of the 200 brightest glints, the ground's level. SDR and HDR exports both.
5. Exercise the desktop's export in an instance from your own build with scratch settings (see the
   limits below), by the control helper.
6. Cost: export time before and after, with the host load beside it. Not a rule 51 timing.

## Work, part 2 (D2, measure and prototype only)

Render the proposed roll-off on existing masters without any lift, beside today's shoulder. Measure the
band beside the silhouette. Say whether D2 changes a picture the owner would make today, with crops.
Stop there.

## Hand back

- The record with the acceptance lines: passed, failed, not run.
- For D5, three sets of crops at the reduced copy's native scale (at most 400 px, one display
  transform, origins recorded): today's reduced copy, the new one, and the full-size picture's same
  region for reference. One line each saying what to look at. PNG files are git-ignored: `git add -f`.
- For D2, the measurement and two crops, and your advice: build, or leave.

## Limits particular to this lane

- Lean builds: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=line-tables-only`,
  `CARGO_PROFILE_TEST_DEBUG=line-tables-only`.
- Any desktop or capture host you start must be given a scratch `--capture-settings` file. An instance
  that reads the owner's settings could switch the house heating. Never use the owner's library or
  the product's default cache for writing; work on copies of masters in your scratch folder.
- A GPU render of a full stack needs the GPU lock and at least 35 GB of free memory, checked first.
  Prefer existing masters; this lane should need few renders.
- Keep every file you measure until the review has re-measured it (rule 55).
