# Brief: lane `f4-proto` (plan rank 8: F4, the front layer at depth edges; prototype and crops only)

Read the contract in `../README.md` ("The contract for every lane") and `AGENTS.md` first. Base: main
`a057e090c` (candidate 7's code). Worktree `C:\strehl-scratch\impl\wt\f4-proto`, branch `impl/f4-proto`.
Record: `experiments/frontier-impl-2026-12-10/f4-proto.md`.

The owner said yes on 2026-12-13 to "a prototype for hairs at depth edges, crops only, no engine work yet".
Five other plan items built this week turned out measurable and not visible. This lane exists to find out,
on pictures, whether F4 is different, before anything is built in the engine.

## The question

Where a hair or bristle crosses detail that lies behind it, the fold can follow the back layer, so the
hair is drawn broken, thinned or see-through. Does the owner see that in today's pictures, and can a
front-layer rule draw those hairs whole without making new faults?

## What is known

- The plan: `docs/proposals/2026-12-image-quality-frontier.md`, row 8 of "The items, ranked", the F4 and
  F5 sections in "4. The fold", build-order step 7. The specification:
  `docs/proposals/2026-12-image-quality-frontier/fold.md` (F4) and `open-points.md`.
- The research round's measurement: 11 to 24 % of lit pixels in hairy regions hold two layers, and the
  master follows the back one on 17 to 20 % of those. It had no validated control, and its prototype
  used crude mattes. Its record and scripts are under `experiments/frontier-2026-12-10/`.
- F1 (the depth product) was stopped (`matched-fusion.md`). Whatever depth you need, compute it in the
  prototype from the planes.

## Work

1. The defect, first. On today's installed build (the packaged candidate 7 CLI,
   `C:\strehl-scratch\impl\integration\c7\package\strehl-cli.exe`; copy it to scratch, record its
   SHA-256, do not build), render or reuse masters of two or three of the owner's hairy subjects and
   find the places where hairs cross detail behind them. Count the broken hairs with a counter that a
   planted break makes fail and an unbroken hair does not. Cut native crops of the worst places. If you
   cannot find the defect at native scale in the finished picture, say so plainly and stop: that is a
   result.
2. A control with a known truth. For example, a real hair from one region laid at a known depth over a
   real background from the same stack's planes, so the right answer is known pixel by pixel. And a
   placebo arm (the wrong depth) that must do worse.
3. The prototype, in Python, on the planes: a front-layer rule for the regions where two layers overlap.
   Show it on the control, then on the real places of step 1.
4. Its faults, shown: halos, doubled edges, a front layer invented where there is none, texture lost
   behind the hair. Crops of the worst case it makes.
5. What an engine version would need and cost, in a short section. No engine code.

## Hand back

- The record, with a plain answer at the top: would the owner see the change, yes or no, and where.
- For the owner, native crops (at most 400 px, one display transform, origins recorded, PNG added with
  `git add -f`): three places, today against the prototype; and one place where the prototype does
  harm. One line each on what to look at.

## Limits particular to this lane

- Python only; no cargo build. `python -X faulthandler` for native crashes; copy `raw_image_visible`
  inside the `RawPy` context; filter 2-D planes explicitly.
- `D:\StrehlCaptures` and the kept captures under `C:\strehl-scratch` are read-only; read them in
  place. Scratch in `C:\strehl-scratch\impl\f4-proto\` only, at most 12 GB; a fresh cache per render,
  deleted after; never the product's default cache.
- A GPU render of a full stack needs the GPU lock and 35 GB of free memory, checked first. No CPU-fold
  render of a full stack.
- While `C:\strehl-scratch\impl\locks\quiet.flag` exists, start no render or other heavy process.
- Keep what you measure until a review has read it (rule 55).
