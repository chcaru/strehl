# Lane screen-rest: which of the remaining items would show in a picture

Allocated by the root on 2026-12-14. Read the contract in [the README](../README.md) ("The contract for
every lane") first; it binds this lane. This lane builds nothing in the engine.

## Why this lane exists

Of the plan's 33 items, five that were built or prototyped this week turned out measurable and not
visible in a finished picture at the owner's settings: D5, P2, F3, F4 and the glint cost of a long
exposure. Each cost most of a day. Engineering rule 57 now asks for the defect or the gain to be shown
at native scale, in a finished picture, at the owner's real settings and export sizes, before an item is
built into the engine. This lane applies that rule to every item that is not yet built or not yet on, so
the next lanes are chosen by what the owner would see.

## The items

From section 14.5 of [the plan](../../../docs/proposals/2026-12-image-quality-frontier.md), with their
specs in `docs/proposals/2026-12-image-quality-frontier/`:

- Not started: C4, C7, P5, F5, R2, R4, R5, D3, D4, D6, D7, D8, D9.
- Unbuilt after a first look: P3 (the gather), the refusal near clipping ((R), `restore-bright.md`).
- Built and off, never shown to the owner as a picture: P6 (`STREHL_FILLED_SITES=noise`), P4's exact
  assembly (`STREHL_PIXEL_SHIFT_ASSEMBLY=exact`), P1 (a prototype on its branch, see
  `matched-fusion.md`), C2 and C3 (capture planning: say what a picture would gain, from the records).

Leave alone: F1 and F2 (stopped by the owner's "not now"), and everything 14.5 marks on, parked or
stopped with a row in 14.6.

## What to do for each item

1. One line: the defect the item claims to remove, and where in a picture it would show.
2. Look for that defect in the owner's finished pictures: at least three, across subjects, at native
   scale, with one display transform for every crop, at the sizes the owner exports (the full-size master
   and the Web preset, an HDR AVIF 2546 px wide, sharpened). The owner's library and `D:\StrehlCaptures`
   are read-only. The stacks of rig nights 4 and 5 are in `C:\strehl-scratch\impl\rig\caps\`.
3. Where a best case is cheap (an existing switch, or a correction worked on a crop outside the engine in
   under an hour), show it as an A/B crop. Use the installed build's command line, a scratch copy of
   `C:\strehl-scratch\impl\integration\c10\package\strehl-cli.exe`.
4. Controls: a crop where the defect must be absent, and a planted defect of the claimed size to show that
   the measure, and an eye, can see it. Flat regions first for anything about detail or noise.
5. A verdict, with its evidence label: visible and worth building (with the size of the work and its risk
   to speed); measurable and not visible; absent; or needs a capture (name the shortest rig capture that
   would decide it; do not run it).

## Rules that bite here

- Never render against the product's default cache; use a scratch copy of the owner's store. Isolate
  alignment per arm with `STREHL_WARPMAP`. Outputs and caches in your scratch folder only.
- `locks\gpu.lock` and 35 GB of available memory before a GPU render of a full stack; no CPU-fold render
  of a full product stack. Two other lanes are rendering night 5's captures; share the lock.
- No timings. Build only if a switch you need is not in the packaged build; lean cargo settings, never
  `-q`, and delete the target folder at the end.
- Never open GPL, LGPL or AGPL sources (the list is in `AGENTS.md`).
- Crops at most 400 px, native, with origins recorded; `git add -f` for the pictures.
- Scratch budget 10 GB under `C:\strehl-scratch\impl\screen-rest\`. Delete it at the end, except what an
  independent review would need to re-measure; say what is kept.

## Wanted

`experiments/frontier-impl-2026-12-10/screen-rest.md`: one table row per item (defect, where looked,
what was seen, best case, verdict, label, size of work), then the three items most worth building next
with what the owner would see in each, and the items to close with their evidence. Commit with
`git add -- <paths>` and `git commit -F <file> -- <paths>`; do not push.

Reply to the root in at most 250 words: the top three, the count per verdict, and the paths of the six
most telling crops.
