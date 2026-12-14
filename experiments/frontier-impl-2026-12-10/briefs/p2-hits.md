# Brief: lane `p2-hits` (plan rank 13: P2, photosite hits and the noisy-site map)

Read the contract in `../README.md` ("The contract for every lane") and `AGENTS.md` first. Base: main
`be54380fd` (candidate 7's code). Worktree `C:\strehl-scratch\impl\wt\p2-hits`, branch `impl/p2-hits`.
Record: `experiments/frontier-impl-2026-12-10/p2-hits.md`.

## The goal

A finished picture carries 9 to 26 lone coloured pixels, most visible on the black ground. They come
from single photosites hit or noisy in one frame. Build P2 so that they are gone, behind a switch that
is off by default, on the GPU fold and the CPU fold.

What the owner should see: no lone coloured specks on the ground or in dark body areas; every real
glint as it was; the ground still pure black.

## What is known

- The plan: `docs/proposals/2026-12-image-quality-frontier.md`, row 13 of "The items, ranked", the P2
  section in "3. Before the fold", build-order step 3.
- The specification: `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md` (P2).
- P6 (`p6.md`): 520 blue rows of the active area hold values the camera computed, with about 0.54 of a
  plain site's noise. Built behind `STREHL_FILLED_SITES=noise`, off. A hit test that assumes plain
  noise on those rows misreads them. State how P2 behaves with P6 off and on.
- The four shots of a group see one scene point through different photosites. That is the evidence
  that separates a hit from a real point of light. Groups the engine folds as one shot have less.

## Work

1. Count the specks first, on three standing stacks, with a counter that a planted speck makes fail
   and a planted real glint does not. Say where they sit (ground, dark body, lit texture) and trace
   three of them back to the frame and photosite that made them.
2. Build P2 by the specification behind one switch. Off is byte-identical on at least one stack, GPU
   fold and CPU fold.
3. Controls: a planted hit in one frame is removed; a planted point of light present in every shot of
   a group survives at its full value; a hot site present in every frame is handled by the noisy-site
   map and not by the per-frame test; a flat ROI keeps its noise statistics.
4. Count again: specks before and after; the peak value of the 200 brightest glints before and after
   (none may fall); the ground's level.
5. Cost: the fold trace and rough wall times with the switch on and off, with the host load beside
   them. These are not rule 51 timings; those wait for the root's word and an idle machine.

## Hand back

- The record with the acceptance lines: passed, failed, not run.
- Three A/B pairs of native crops (at most 400 px, one display transform, origins recorded) that show a
  speck gone, and one of a field of glints unchanged. PNG files are git-ignored: `git add -f`.
- Whether you would make it a default, and what stands in the way.

P3 (the gather) follows in this lane on the root's word. Do not start it.

## Limits particular to this lane

- Lean builds: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=line-tables-only`,
  `CARGO_PROFILE_TEST_DEBUG=line-tables-only`.
- Nothing per site listed, sorted or uploaded per frame; no serial per-frame CPU stage on the thread
  that feeds the device (AGENTS, "Shipping performance").
- A GPU render of a full stack needs the GPU lock and at least 35 GB of free memory, checked first. A
  CPU-fold render of a full stack holds about 40 GB: run one only with 45 GB free, under the GPU lock,
  and use a small stack for CPU-fold identity checks where one will do.
- Never render against the product's default cache: use a scratch cache.
- Keep every frame and render you measure until the review has re-measured it (rule 55).
