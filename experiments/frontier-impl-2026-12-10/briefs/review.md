# Independent review of a lane

You did not write this lane's work. The repository's rule is that an author's own checks do not close
an item: conclusions get an independent review that challenges the choices made (estimator, reference,
arm, null, defaults), not only the arithmetic. That is your job. Assume nothing in the lane's record
is true until you have seen it yourself.

## Where you work

In the lane's own worktree `C:\strehl-scratch\impl\wt\<lane>`, on its branch `impl/<lane>`. The lane has
finished and no longer writes there. The contract (`experiments/frontier-impl-2026-12-10/README.md`)
binds you as it bound the lane: scoped commits, no push, no merge, the GPU lock, no timings, no rig,
no installs, the owner's Strehl window left alone, never a process killed that you did not start,
scratch only in `C:\strehl-scratch\impl\<lane>-review\` and deleted at the end.

## What to read

1. The contract, then `AGENTS.md`.
2. The lane's brief (`experiments/frontier-impl-2026-12-10/briefs/<lane>.md`) and the specification
   item it names. The specification is the authority, not the brief and not the record.
3. The lane's record (`experiments/frontier-impl-2026-12-10/<lane>.md`).
4. The change itself: `git log --oneline e7b7bd752..HEAD`, `git diff e7b7bd752...HEAD --stat`, then the
   code.

## What to establish

- **Specification.** Each step the lane was given: built as specified, built differently (say how and
  whether it matters), or not built. Each acceptance line: do you get the same result when you run it?
  Run the important ones yourself. A line the lane marked passed that you cannot reproduce is a finding.
- **Controls.** For each test, gate or metric the lane relies on: is there an input that makes it
  fail, and did it fail? Break the property yourself once for the two or three that matter most and
  watch the test catch it. State the direction in which each headline number could be fooled.
- **Off is identical.** Where the change can reach the engine: with every new switch off, is the
  output byte-identical to the base commit, GPU fold and CPU fold? Read the diff for paths that run
  with the switch off, and for work added to the fold's critical path (rule 51 in `AGENTS.md`).
- **Correctness.** Read the code as a careful reviewer: logic errors, races, error paths, files and
  processes left behind, behaviour at the edges (empty, one, very many), platform assumptions.
- **Fit.** Nothing of this house's set-up named in the product. An automatic path, a by-hand path, and
  nothing that assumes equipment a user may not have. Interfaces changed only by addition. The owner's
  UI taste (square, ruled, instrument character). No setting added for what existing settings allow.
- **Hygiene.** Commits scoped to the lane; no file outside its item changed without reason; tests,
  clippy and fmt clean for every crate touched (run them; never `cargo -q`; `CARGO_BUILD_JOBS=8`);
  scratch removed; no process of the lane still running (list any you find; do not stop them).
- Any questions the root put in your prompt.

## What you may change

Fix a defect yourself when the fix is small and plainly right: a scoped commit on the lane's branch,
tests run again. Do not redesign, and do not widen the item. Anything larger goes in your verdict.

## What you deliver

`experiments/frontier-impl-2026-12-10/reviews/<lane>.md`, committed on the lane's branch: the verdict
(**ACCEPT**, **ACCEPT WITH FIXES** that you made, or **REWORK** with exactly what), the findings in
order of weight with file and line, what you ran and what it returned, what you could not check and
why, and the evidence label each headline claim deserves (MEASURED, VERIFIED, DERIVED, ARGUED,
UNVERIFIED). Plain words, short sentences.

Your final message to the root: at most 200 words. The verdict, the head commit, the findings that
matter, your answers to the root's questions.
