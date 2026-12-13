# Brief: lane restore-gear (R1, the restoration without a cliff)

Written by the root on 2026-12-11 (evening of day 2). Software only. Round 1 ends with a hand-back
for an independent review; nothing here becomes a default in this lane.

## Why this lane exists

Two results of day 2 point at the same weakness, and it is the restoration's own.

1. **The longer exposure is blocked by it** (`restore-bright.md` and its review). The restoration
   plans a tile only when half its cells have a confident focus peak, and it needs eight such tiles.
   The scarab has five to eight. At 3.2 s the glints put four to six of them near clipping, the plan
   comes up short, and the stack is not restored. An honest evidence measure (confident mass, limit
   12.0) refuses every scarab pair stack; the standing stacks read 27.9, 34.2 and 53.0.
2. **The four-shot fix exposed the zero margin** (`gate-windows.md`, round 5, and the third pass of
   its review). Today the two 1 s scarab stacks pass on exactly eight tiles, the eighth at 128 of 256
   confident cells, which is the limit. Planned from member-1 data they read 122 and 124, and the
   stack flips to not restored: detail 0.83 to 0.93 of today's where round 3 (restored) had 1.02 to
   1.12. On the scarab the target sigma moves from 0.70 to 0.53 when the tile choice changes. The
   reviewer's words: fragile to tile choice, in both arms; such stacks need the stored fit of their
   gear when tiles are short.

The plan already asks for the cure: item R1, "fit the cutoff once per gear, and fall back to a stored
fit rather than to none" (`docs/proposals/2026-12-image-quality-frontier/restoration.md`; the plan's
section 7 step 6; section 14 row 12 and the day-2 rows). A stored fit and a 16 000 focus unit rule
exist in the code today (`crates/strehl-cli/src/merge_cmd/optical-restore.rs`,
`optical-cutoffs.rs`). They did not save these stacks. Find out why first.

## Read first

- `AGENTS.md` (the licence table before anything else) and "The contract for every lane" in
  `experiments/frontier-impl-2026-12-10/README.md`.
- The restoration specification named above, all of R1 and what R2 to R4 say R1 must leave open.
- `experiments/frontier-impl-2026-12-10/restore-bright.md`, `reviews/restore-bright.md`,
  `gate-windows.md` (round 5) and `reviews/gate-windows.md` (third pass).
- Read the plan, the specifications and the records at their versions on `main`, from the main
  checkout (`C:\dev\blog\death-of-software\projects\strehl`), read only. Do not merge `main` into
  the lane; integration does that.

## Part 1: the decision as it is (before any design)

State from the code, with file and line, every way a stack ends as "restored on its own fit",
"restored on a stored fit" and "not restored": the tile test, the eight-tile limit, the near-clip
test, the joint residual limit, the 16 000 unit rule, the noise gate, and where the store is read
and written. Then explain, by running them, why these came out not restored instead of restored on
a stored fit: B5 and B6 under windows-first with the member-1 plan, and the 3.2 s pair stacks. That
explanation is the lane's first failing input. If the answer is "the store was empty or isolated in
those runs and the product would have used it", say so plainly and show what the product would have
done; the rest of the brief then changes weight, so report to the root before building.

## Part 2: what the restoration must do (requirements)

Build R1 as the specification has it. Where the specification and these requirements disagree,
stop and report the disagreement; do not pick silently.

1. **No cliff.** A change of a few cells in one tile must not flip a stack between restored and not
   restored, and must not move its target by tens of per cent. State the bound the design reaches
   and the null it is judged against.
2. **The cutoff belongs to the gear.** Lens, converter, aperture, focus position and four-shot mode
   define it, read from what the capture records, with nothing of this house's set-up named in the
   product. A stack's own evidence refines the gear's value only in proportion to its weight. Say
   what the estimator is, what a stack with strong evidence that disagrees with its gear does (the
   subject can matter: glints under-fill the pupil), and what is reported.
3. **A first stack of a new gear.** With no stored fit and thin evidence the stack is not restored,
   and the report says why in plain words. With strong evidence it is restored and the gear gets its
   fit. No new setting and no by-hand step: the store fills from the user's own stacks.
4. **The plan must not depend on the four-shot gate.** Under windows-first the plan comes from
   member-1 data already; keep that property and prove it again.
5. **Behind one default-off switch.** Off is byte-identical: `8a3fde3a` (product), `3b5c42fe`
   (butterfly), `7b7dcaf4` (scarab), and the round 5 masters with windows-first on. GPU fold and CPU
   fold reach the same decision and the same bytes as each other where they do today.
6. **The store is never the owner's in a test.** Find where stored fits live. Every run of the lane
   uses a store in scratch; never write the owner's store, a capture folder or a shared sidecar. Say
   how the isolation is done.

## Part 3: evidence the review will ask for

- **A fitted constant cannot validate its own model.** Judge a stored fit only on stacks that were
  not used to make it: leave one stack out per gear, and say how far the stored value lands from the
  held-out stack's own strong fit. Say which gears have enough stacks for that and which do not.
- **Stability.** Repeat restore-bright's thinning control and the member-1 against today's planes
  comparison under the new rule: the decision never flips, and the target's spread is stated.
- **End to end**, same measure as gate-windows round 5, flat-ROI control first: B5, B6, the rig
  stack g and B7 under windows-first, against today's render, round 5 (B) and round 3 (C). The aim
  is C's detail without C's planning pass. Then the 3.2 s pair stacks: restored or not, and the pair
  figure against 1 s.
- **Harms, measured before benefits are claimed.** Noise in flat regions. The ground: its level and
  banding (the owner's ground must stay pure black). Overshoot and ringing at glints and along the
  subject's outline, against today's. A stack restored on a stored fit that is wrong for it: plant
  one (a fit from the wrong aperture) and show what the picture does and whether anything notices.
- **Pictures.** Native crops of at most 400 px, one display transform, origins and sizes recorded,
  a letter in the corner of each panel and no other text.
- **No timings.** State the added work piece by piece in the terms of rule 51 in `AGENTS.md`. The
  specification expects none at render; confirm or correct it.

## Not in this lane

The rig. R2's transfer ladder, R3's edge and R4 need the stage and the owner's set-up; write what
each would add to R1 as a request for a later session, and do not run them. Any change to a default.
The noise model's factor of two on lifted planes (recorded by lane matched-fusion): note where it
touches the restoration's noise gate, and leave it.

## Hand-back

Record `experiments/frontier-impl-2026-12-10/restore-gear.md` with its folder. A refuted design is a
valid result: if R1 as specified fails its own evidence, say so and say what the evidence asks for
instead.
