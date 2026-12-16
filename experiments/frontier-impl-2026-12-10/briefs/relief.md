# Lane relief: Relief as an optional control in Develop (plan item D4)

Allocated on 2026-12-15 as `frontier-impl-relief-2026-12-15`.

## The owner's word

The owner was shown the matched pair on the harlequin and the scarab at 100 %
(`screen-rest/pictures/d4-harl-full-x6800-y3000-s400-today-vs-specstage-relief0.6-unmatched-vs-matched.png`
and the scarab's; panel 1 today, panel 3 Relief at matched brightness) and asked whether to have it as an
optional control. The answer, 2026-12-15: "I would make it an option in Develop. it's a tradeoff. but yes,
my feedback still stands, but some other parts I do like. hence the optionality."

"My feedback still stands" is the standing refusal of a body lift: the ground renders pure black, and no
lift of the body's darks is ever a default. So: an option, off by default, that the owner turns on per
photograph when the trade is worth it. Never on by default, never in a preset by default.

## What to build

Read first: the spec, `docs/proposals/2026-12-image-quality-frontier/finish.md`, "D4. Relief: a local
Laplacian step (optional, off by default)"; the screen of it, `screen-rest.md` section 3 with its scripts
(the stage in the finish where the spec puts it, the matched version, and the two risks named in the
verdict); and its review, `reviews/screen-rest.md`. The picture the owner judged is the matched version at
the spec's stage with strength 0.6. That picture is the reference: the control at that strength must give
that look.

1. **One control in Develop, named Relief,** from 0 (off) upward, with the strength the owner saw marked or
   easy to reach. At 0 every preview and every export is byte-identical to candidate 14, in every format and
   range, with the gain-map file included. Show it.
2. **Matched brightness is part of the control,** not a second setting: turning Relief up must not change the
   picture's overall light the way the unmatched panel did. Say exactly what is held (the measure and the
   region) and show it on the four photographs.
3. **The ground stays pure black** at every strength. Flat-ground control first: the share of the ground
   exactly at code 0 with Relief on against off, on the four photographs, at 100 % and at the Web size, SDR
   and HDR. Any lift of the ground is a failure, not a trade.
4. **Say plainly what it does to the body's darks,** since that is the trade the owner is choosing: how many
   stops the darkest body tones rise at the reference strength, where, and what happens to noise there (the
   lift shows noise that was hidden). Show the worst place at 100 %, not only the best.
5. **Halos and edges.** A local Laplacian step can ring at the subject's edge against the black ground and
   around glints. Show the edge of the subject and the brightest glints at 100 % at the reference strength
   and at the control's maximum. Choose the maximum so that the control cannot be pushed into a broken
   picture.
6. **Where it runs.** In the finish, at the spec's stage, the same in the preview and in every export, for
   SDR and HDR. If the preview has to approximate (a reduced size), say how far the preview is from the
   export at 100 % and at fit, and make the export the truth.
7. **Saved state, rule 56.** The recipe, the export records and the presets are strict formats: a new field
   in them is lost or breaks a rollback. Keep Relief's value in its own file beside the photograph's edits,
   or behind a loader that older builds tolerate, as the dust tool did. Show the round trip with candidates
   7, 10 and 14 (`C:\strehl-scratch\impl\integration\c7`, `c10\package`, `c14\package`): they open, edit and
   save a library that has Relief set, nothing of theirs breaks, and the new build still finds the value
   afterwards. Say what happens to Relief when an older build exports the photograph (it is absent, and the
   file says nothing false).
8. **Cost, rule 51.** With Relief at 0 it costs nothing: show the code path is not entered. With it on:
   Develop must stay smooth (measure the interaction before and after with `scripts/check-smoothness.py`,
   its A/A noise first), and the export's added time and peak memory must be stated against off for a
   full-size and a Web export. No timings while the owner is at the PC: check
   `C:\strehl-scratch\impl\root\idle.ps1` and wait for the root's word for the timing cells; everything else
   can be done at any time.
9. **The desktop.** The control follows the owner's taste: square, ruled, instrument character, no rounded
   generic look, no new panel if an existing group fits. Exercise it through `scripts/strehl-control.py` with
   the helper's screenshots. Undo, reset, copy of edits between photographs, and the queue must treat it as
   they treat the other look controls, or the difference must be stated.
10. **For the owner.** At the end: native crops (at most 400 px, identical display transform, origin and
    size recorded) of today against Relief at the reference strength from the build itself, on the
    harlequin, the scarab, the moth and the weevil, each with one best place and one worst place, plus the
    same at the Web size. These go to the owner.

## Limits

- Hand-made worktree `wt\relief`, branch `impl/relief`, from the main commit that holds this brief; record
  `experiments/frontier-impl-2026-12-10/relief.md`.
- The owner's captures, library, store and settings are read-only. Photographs are developed from scratch
  copies of the stacked results, with a scratch `--capture-settings`, scratch library and scratch cache.
  Never render against the product's default cache. A full-stack GPU render needs 35 GB of free memory and
  `locks\gpu.lock`; a re-stack should not be needed, since Relief acts in the finish.
- No install, no rig, no push. Cargo: never `-q`, `--locked`, exit codes captured before filtering,
  "Compiling" seen. Tests, clippy and fmt for the crates touched.
- Do not read GPL, LGPL or AGPL sources (the list is in `AGENTS.md`); that includes other programs' local
  contrast and local Laplacian code. Work from the spec and published papers.
- Storage u16, arithmetic f32. No private noise estimate: if the step needs the noise level, take it from
  the injected model.
- Clean up scratch and `target` at the end; say what is kept for the review.

## Hand-back

The picture first: what Relief does at the reference strength on the four photographs, best and worst
place, with the crop paths. Then: off is byte-identical (how shown), the ground, the body's darks and noise,
halos, where it runs and how far the preview is from the export, the saved state and the rollback round
trip, cost, the control and its screenshots, tests with exit codes, what is not done. Labels MEASURED,
VERIFIED, DERIVED, ARGUED or UNVERIFIED. An independent review follows before it is merged or shown as
finished.
