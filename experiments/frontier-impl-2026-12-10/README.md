# Frontier implementation, first hand-off (2026-12-10)

The owner asked on 2026-12-10 for the plan
[docs/proposals/2026-12-image-quality-frontier.md](../../docs/proposals/2026-12-image-quality-frontier.md)
to be built by delegation: the root session is architect and manager, lanes are separate agents. Scope:
steps 0 to 2 of the plan's section 7 (the three bug fixes, the capture-side items, the four-shot work),
then a review with the owner. Section 12 of the plan records what the owner granted.

## Lanes

| Lane | Item | Specification | Wave | State |
| --- | --- | --- | --- | --- |
| `d1` | D1 black holes in saturated lights | finish.md, D1 | 1 | open |
| `x1` | X1 a lost graphics device must not cost a render | the plan, section 8.5 | 1 | open |
| `c6` | C6 storage admission | capture.md, C6 | 1 | open |
| `c5` | C5 lamp steadiness, lamp history, rung rule | capture.md, C5 and its closing block | 1 | open |
| `c3c2` | C3 stillness from RAWs; C2 step from the measured width | capture.md, C3 and C2 | 1 | open |
| `c8a` | C8 holds: settings, routes, sequence, release, watchdog, journal, UI | capture.md, C8 steps 1 to 5, 9, 10 | 1 | open |
| `p4-proto` | P4 step 8: run down the exact-assembly prototype's failure (Python) | before-the-fold.md, P4; exact-assembly.md | 1 | open |
| `p4a` | P4 steps 1, 2, 6: the report, offsets from the group's own structure, the rebuilt red | before-the-fold.md, P4 | 1 | open |
| `p6` | P6 the filled blue rows: site map and noise model | before-the-fold.md, P6 | 1 | open |
| `c1` | C1 the exposure rule behind its switch | capture.md, C1 | 2, after `c3c2` | waiting |
| `c8b` | C8 steps 6 to 8: "Measure this hold", the stillness trace | capture.md, C8 | 2, after `c3c2`, `p4a` | waiting |
| `p4b` | P4 steps 3 to 5: the exact assembly | before-the-fold.md, P4 | 2, after `p4-proto`, `p4a` | waiting |
| `accept` | Integration, off-is-identical, rule 51 timings, install | the plan, section 7.2 | 3 | waiting |
| `rig` | Day session of 2026-12-10 (the owner is away until 19:00): raw frames for C1, C3, C5, C8, P4, P6 with the installed host | briefs/rig.md | 1, day | open |
| `rig` | On-rig acceptance of the built items (C3, C5, C8, the equal-time pair) | capture.md; rig.md | 3 | waiting |

Specification files are in `docs/proposals/2026-12-image-quality-frontier/`. Each lane's brief is in `briefs/`.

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
