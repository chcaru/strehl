# Brief: lane `spot-tool` (a by-hand tool in Develop to clear dust dots on the ground)

Read the contract in `../README.md` ("The contract for every lane") and `AGENTS.md` first, then the
desktop's own guide `crates/strehl-ui/README.md` and `docs/desktop-control.md`. Base: main `a057e090c`
(candidate 7's code). Worktree `C:\strehl-scratch\impl\wt\spot-tool`, branch `impl/spot-tool`. Record:
`experiments/frontier-impl-2026-12-10/spot-tool.md`.

The owner said yes on 2026-12-13 to "a click-to-clear dust spot tool in Develop". It is not an item of
the plan. It comes from lane p2-hits: a finished picture carries 4 to 8 faint dust dots on a ground the
owner wants pure black, most of them beside bristles and loose scales, where no automatic rule is safe.
So the owner chooses each dot by hand.

## What the owner should get

- In Develop, a tool to clear a dot: click on it and it becomes ground (pure black), in the preview at
  once and in every export, full size and reduced, SDR and HDR.
- Each cleared spot belongs to the photograph's develop state: kept with it, undone with it, removable
  one by one (click it again, or a list), and all at once. Nothing is written into the master.
- It clears to ground only. It does not repair dust lying on the subject; say so in the tool's own
  words, briefly.
- It cannot eat the subject by accident: a click clears the small bright island under the pointer, up
  to a stated size, and stops at the subject. A click on the subject itself does nothing and says so.
- It looks and behaves like the rest of the desktop: square, ruled, instrument character; no rounded
  generic look; no new panel if an existing one will carry it. Interaction stays smooth: measure frame
  times in Develop before and after, with spots present.

## What is known

- Where the ground is keyed for a photograph and how preview and export share it: lane p2-hits found
  and used it (`experiments/frontier-impl-2026-12-10/p2-hits.md` on branch `impl/p2-hits`, the section
  on the island clean-up; its code is `git diff a057e090c impl/p2-hits -- crates/strehl-edit`). That
  branch is not merged. Reuse its island finding where it fits; do not depend on its switches.
- The develop model lives in `crates/strehl-edit`; the desktop in `crates/strehl-ui`.

## Work

1. Say in the record, before building, where a spot lives in the develop state, how it reaches the
   preview and each export path, and what an old photograph file without spots and an old build reading
   a file with spots will do (additive fields only).
2. Build it. No environment switch is needed for a tool that does nothing until used, but a photograph
   with no spots must export byte-identically to the base build: prove it on three masters, each
   export format.
3. Tests that can fail: a spot clears exactly its island and nothing connected to the subject; the size
   limit; a click on the subject; remove one; clear all; undo and redo; preview and export agree on the
   same pixels; a reduced export clears the same place.
4. Exercise it in the real desktop from your own build, with a scratch `--capture-settings` file and a
   scratch library copy, by `scripts/strehl-control.py`. If the helper lacks a command you need (a
   click at image coordinates in Develop, for instance), add it and document it. Screenshots of the
   tool in use, before and after, with the helper's `screenshot` command.
5. Smoothness: Develop frame times before and after, with 0, 8 and 50 spots.

## Hand back

- The record with the acceptance lines: passed, failed, not run.
- Two screenshots and two native crop pairs (a dot beside a bristle before and after; PNG added with
  `git add -f`).
- What you would want the owner to decide (wording, where the tool sits, the size limit).

## Limits particular to this lane

- Lean builds: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=line-tables-only`,
  `CARGO_PROFILE_TEST_DEBUG=line-tables-only`.
- Any desktop or capture host you start gets a scratch `--capture-settings` file: an instance that
  reads the owner's settings could switch the house heating. Never attach to the owner's running Strehl
  window; never write to the owner's library, settings or the product's default cache. Stop every
  instance you started, by its process id, before you report.
- While `C:\strehl-scratch\impl\locks\quiet.flag` exists, start no build, test, render or desktop
  instance.
- Scratch in `C:\strehl-scratch\impl\spot-tool\` only, at most 6 GB.
