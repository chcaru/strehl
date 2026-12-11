# Frontier implementation, first hand-off (2026-12-10)

The owner asked on 2026-12-10 for the plan
[docs/proposals/2026-12-image-quality-frontier.md](../../docs/proposals/2026-12-image-quality-frontier.md)
to be built by delegation: the root session is architect and manager, lanes are separate agents. Scope:
steps 0 to 2 of the plan's section 7 (the three bug fixes, the capture-side items, the four-shot work),
then a review with the owner. Section 12 of the plan records what the owner granted.

## Lanes

State as of 2026-12-10 21:35. Each lane has a record `<lane>.md` and a review `reviews/<lane>.md` on
its branch `impl/<lane>`; merged lanes are on `impl/integration`.

| Lane | Item | Head | State |
| --- | --- | --- | --- |
| `d1` | D1 black holes in saturated lights | 7dfa11d6c | reviewed ACCEPT; merged in round 2 |
| `c6` | C6 storage admission | dc364b155 | reviewed, reworked by the reviewer; merged in round 1 |
| `c5` | C5 lamp steadiness, lamp history, rung rule | f2a031db1 | reviewed ACCEPT WITH FIXES; merged in round 1 |
| `c8a` | C8 holds: the core | bd50bd33b | REWORK, reworked, second review ACCEPT WITH FIXES; merged in round 1 |
| `p6` | P6 the filled blue rows | 1a0dc6162 | reviewed ACCEPT WITH FIXES; merged in round 1 |
| `c3c2` | C3 stillness from RAWs; C2 the measured step | e9dc36a33 | REWORK, reworked, second review ACCEPT WITH FIXES; merged in round 2 inside `c1` |
| `c1` | C1 the exposure rule behind `plan.exposure` | c460a7740 | reviewed, reworked by the reviewer; merged in round 2 |
| `g1` | A run is read or removed only by its caller (found in the c5 review) | d0444b072 | reviewed ACCEPT WITH FIXES; merged in round 2 |
| `p4-proto` | P4 step 8: the prototype's failure (Python) | cf69738f7 | reviewed ACCEPT WITH FIXES; merged into `p4b` |
| `p4a` | P4 steps 1, 2, 6: the group report, offsets, the rebuilt red | 396df021d | reworked (estimator), second review ACCEPT WITH FIXES; goes in with `p4b` |
| `p4b` | P4 steps 3 to 5: the exact assembly | in progress | bars 1 to 5 reviewed ACCEPT WITH FIXES; the run on real stacks (bar 6) in progress |
| `x1` | X1 a lost graphics device; the one-plane hang (h1) | in progress | two reviews ACCEPT WITH FIXES; a 21.9 s stop after a loss being traced |
| `c8b` | C8 steps 6 to 8 and what the reviews left | in progress | started from integration round 2 |
| `rig` | Day session of 2026-12-10: raw frames with the installed host | 8208094be | done; rig restored and verified; merged in round 1 |
| `integrate` | One branch for every reviewed lane | 59527213e | rounds 1 and 2 done; round 3 = `x1`, `p4b` (with `p4a`), `c8b`, one shared offsets function |
| `accept` | Off-is-identical, rule 51 timings, the Pi compile check, install | | waiting on round 3 |
| `rig` | On-rig acceptance of the built items | | waiting on a deploy |

Specification files are in `docs/proposals/2026-12-image-quality-frontier/`. Each lane's brief is in `briefs/`.

## For the owner at the review after step 2

Decisions that are the owner's, collected from the lanes and reviews:

1. **The lamp check in every calibration** (C5): built, off by default; it adds twenty frames.
2. **The ground key and dim violet glints** (D1): the remaining black pits (603 on one butterfly
   picture) are the ground key's own doing, inside the wing. Giving the key D1's rule would lift specks
   on the true ground. A key by connection to the ground is a new item, not built.
3. **The default gate's scale** (P4): today's witness reads 1.28 to 1.32 times too high, by a factor
   that depends on content, and refuses 4 of 52 groups on the product stack for that reason alone. The
   default is unchanged. The exact assembly does not use it.
4. **C1's cost with its switch on**: a dim subject's calibration is about 100 s longer, and a longer
   shutter means a longer capture unless the step is coarsened (`plan.step`).
5. **Error correction is off for a capture with no desktop open** (found on the rig): a capture from
   the phone page or a schedule runs without it and the phone page does not say so. Not fixed.
6. **Install order**: the desktop no later than the Pi host (lane `g1`).
7. **Five test processes** left by a review (`strehl-capture-headless.exe`, started 17:58 to 18:00 from
   `C:\strehl-scratch\impl\wt\c8a\target`): the root asked whether to stop them and has not.

Open points that are not decisions: the Linux build of the host has never been compiled; the rendered
equal-time pair for C1 needs a second subject; the probe's error floors are this stand's constants;
capture is about 40 % slower per plane when the PC is fully loaded (one observation, cause not
verified); a one-plane stack hung on the GPU fold (fixed in `x1`); `exposure.md` in the research
record lost its sections 2 and 3 in efc56c722 (2725068df last had them) and several of its figures
are corrected by the reviews (furnace blur 0.25 px; one probe ±0.025; the rebuilt red 0.07 px, not
0.47; 520 of 3168 filled rows); the owner's `capture-lens-memory.json` had its lamp times rewritten
by test instances at 16:38 and 18:04 and corrected by the root at 18:33.

## The contract for every lane

1. **Read first:** `AGENTS.md` of this repository (binding, including the list of sources never to
   open), then your item in its specification file, then the records it cites if you need them. The
   specification is the authority. Where it is wrong or cannot be met, say so in your record and take
   the conservative reading. Do not widen your scope.
2. **Your tree.** The root has made you a git worktree at `C:\strehl-scratch\impl\wt\<lane>`, on a
   branch named `impl/<lane>`. Work only there. Your shell starts in the main checkout
   (`C:\dev\blog\death-of-software\projects\strehl`) and returns to it between commands, so begin
   every shell command with `cd /c/strehl-scratch/impl/wt/<lane> &&` (or use `git -C` and absolute
   paths), and read and edit files only under your worktree's path. Never change a file in the main
   checkout. Commit with scoped commits (`git commit -F <message file> -- <paths>`; never `git add
   -A`). Never push, never merge into `main`, never touch another lane's branch. The root merges. Your
   brief is `experiments/frontier-impl-2026-12-10/briefs/<lane>.md` in your worktree.
3. **Switches.** Every new behaviour sits behind a switch that is off by default, and off is
   byte-identical to the commit you started from: prove it with the master's SHA-256 on at least one
   stack, GPU fold and CPU fold (`STREHL_GPU_FOLD=off`), wherever your change can reach the engine. The
   exceptions are the bug fixes the plan names as such (D1, C6, X1).
4. **Evidence.** Every claim comes with the command actually run and its exit code. Labels: MEASURED,
   VERIFIED, DERIVED, ARGUED, UNVERIFIED. Controls first: before a gate, a test or a metric is
   trusted, show an input that makes it fail.
5. **Builds and tests.** Never `cargo -q`. Use `--locked`. Look for "Compiling" to know the edited code
   was built. Capture the exit code before any output filter. For each crate you touch: its tests,
   `cargo clippy --locked -p <crate> --all-targets --no-deps -- -D warnings`, `cargo fmt -p <crate> --
   --check`. Set `CARGO_BUILD_JOBS=8`: other lanes are building beside you.
6. **The machine.** The owner's Strehl window is running (process `Strehl`; it is the capture
   receiver). Never close, restart or attach to it, and never kill a process you did not start. No
   installs. No performance timings: the `accept` lane runs them alone.
7. **The rig.** No lane touches the camera, the lamp, the heater or the capture host on the Pi,
   except the `rig` lane. Host code is tested with unit tests and the fixtures in the tree.
8. **The GPU.** One GPU job at a time across all lanes. Before a render or a GPU test:
   `mkdir C:\strehl-scratch\impl\locks\gpu.lock` (it succeeds only when free), write your lane's name
   into `owner.txt` inside it, and remove the folder when the job ends, also when it fails. If it is
   held, wait and try again every 30 s. If it is older than 45 minutes, report that to the root
   instead of breaking it.
9. **Data.** `D:\StrehlCaptures` is the owner's library: read only. The round's kept test stacks are in
   `C:\strehl-scratch\frontier\caps`: read only too (`captures.json` there and
   `experiments/frontier-2026-12-10/rig.md` say what each is). Isolate alignment maps with
   `STREHL_WARPMAP`; never write into a capture folder. Scratch goes in
   `C:\strehl-scratch\impl\<lane>\` and nowhere else; delete it before your final report (one explicit
   `Remove-Item -LiteralPath` per folder) and keep what the record cites inside the repository. Leave
   your worktree's `target` folder; the root removes it after the merge.
10. **Desktop work** is exercised in the real UI with the control helper (`docs/desktop-control.md`,
    `scripts/strehl-control.py`, its `screenshot` command), in an instance you start from your own
    build, never the owner's. If a second instance cannot run safely beside the owner's, say so and
    stop there. The owner's taste: square, ruled, instrument character; no generic rounded look;
    smoothness matters and is measured.
11. **Equipment features** have an automatic path, a by-hand path with no driver, and nothing that
    assumes a piece of equipment a user may not have. Nothing of this house's set-up is named in the
    product.
12. **Additive interfaces.** Journals, settings and report files gain fields; existing fields are not
    renamed or removed. Other lanes are adding fields beside yours, so keep each change small and
    local, and describe every new field, switch and public function in your record so the lanes of
    the next wave can use them.
13. **Your record:** `experiments/frontier-impl-2026-12-10/<lane>.md`, committed on your branch. What
    was built (files, switches, defaults), the commands and their results, the specification's
    acceptance lines with pass, fail or not run for each, what is not done and why, risks. Plain
    words, short sentences.
14. **Your final message to the root:** at most 200 words. Worktree path, branch and head commit;
    acceptance lines passed, failed, not run; anything that needs the architect's decision. No file
    dumps.
15. **Decisions.** A design choice inside your item: make it and record it. A choice that changes
    what the owner sees, a default, a file format or another lane's code: do not make it; put the
    question in your final message.
16. **Shell.** Windows 11, PowerShell and Git Bash. Write scripts and commit messages to files; do not
    rely on heredocs with apostrophes. `python -X faulthandler` for native crashes.
