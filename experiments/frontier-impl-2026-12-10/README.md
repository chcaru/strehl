# Frontier implementation, first hand-off (2026-12-10)

The owner asked on 2026-12-10 for the plan
[docs/proposals/2026-12-image-quality-frontier.md](../../docs/proposals/2026-12-image-quality-frontier.md)
to be built by delegation: the root session is architect and manager, lanes are separate agents. Scope:
steps 0 to 2 of the plan's section 7 (the three bug fixes, the capture-side items, the four-shot work),
then a review with the owner. Section 12 of the plan records what the owner granted.

## State of the machine and the rig at 05:50 on 2026-12-11

Read this first. The on-rig acceptance session stopped at 05:38 and the rig is not as found.

- **Camera:** on and faulted. An acceptance line killed the capture host while a hold was applied; the
  kill fell during a RAW download, and since then every connect fails with "USB write failed: -7".
  The host cannot cut the camera's power while the camera is in that state. A direct cut of the
  camera's plug was refused by the permission system and was not done by any other route. It needs
  its power switched off and on (or unplugging for ten seconds).
- **Pi host:** still the new build (deployed for the session; binaries 3033698822f0 / cdafa90821cc,
  watchdog timer installed). Its rollback refuses while the camera is connected. Once the camera is
  off: `deploy-pi.py 10.0.0.178 rollback --latest` with the usual SSH options; the backup is
  `/root/strehl-before-deploy-1796992742` on the Pi.
- **Desktop and receiver:** rolled back to `desktop-83f6ca522ea01536`, receiver running alone, as the
  owner had it. So the pair is an old desktop with a new host, which was never run on the rig: take no
  capture until the host is rolled back.
- **Host settings lost at its restart, to restore once the camera is back:** marks 55760 and 56780,
  step 8, error correction on (at most 2), managed power on, subject reference 22642. The sequence
  number was 151 and restarted from 0.
- **As found:** thermostat Heat 21 °C, lamp off, no holds on the Pi.
- **Unchanged at 07:38 on 2026-12-11.** The rig and the machine stay as above and wait for the
  owner's answer.
- **Nothing new is installed.** Acceptance did not pass: see `rig-night.md` and `rig-session2.md` on
  `impl/rig-night`. The build that was tried is `desktop-cf60f1419c3aadf9` from 80907831b.

## Lanes

Final state, 2026-12-11. Each lane's record is `<lane>.md` in this folder and its review is
`reviews/<lane>.md`; both were copied here from `impl/integration` at 5f2e63495.

**Where the code is.** The code stays off main until the owner's review. Main holds the documents and
these records. The code is on origin as the branch `frontier-impl-2026-12-10` (the integration). The
reasons: the on-rig acceptance is unfinished, the desktop's per-frame growth is unexplained, and the
owner asked to stop for review after step 2. Nothing new is installed on the PC. The Pi still runs the
new host only because its rollback refuses while the camera is connected (section above). Links from
these records into code that exists only on the code branch do not resolve on main; that is expected.

| Lane | Item | Head | State |
| --- | --- | --- | --- |
| `d1` | D1 black holes in saturated lights | 7dfa11d6c | reviewed ACCEPT; merged in round 2 |
| `c6` | C6 storage admission | dc364b155 | reviewed, reworked by the reviewer, that rework re-reviewed (`rr-lanes`); merged |
| `c5` | C5 lamp steadiness, lamp history, rung rule | f2a031db1 | reviewed ACCEPT WITH FIXES; merged in round 1 |
| `c8a` | C8 holds: the core | bd50bd33b | reworked, second review ACCEPT WITH FIXES; merged in round 1 |
| `p6` | P6 the filled blue rows | 1a0dc6162 | reviewed ACCEPT WITH FIXES; merged in round 1 |
| `c3c2` | C3 stillness from RAWs; C2 the measured step | e9dc36a33 | reworked, second review ACCEPT WITH FIXES; merged inside `c1`; its capture request fixed in `rr-lanes` |
| `c1` | C1 the exposure rule behind `plan.exposure` | c460a7740 | reviewed, reworked twice, re-checked (`rr-lanes`); merged |
| `g1` | A run is read or removed only by its caller | d0444b072 | reviewed ACCEPT WITH FIXES; merged in round 2 |
| `x1` | X1 a lost graphics device; the one-plane hang (h1) | 1bff45d3c | two reviews ACCEPT WITH FIXES; merged in round 3 |
| `p4-proto` | P4 step 8: the prototype's failure (Python) | cf69738f7 | reviewed; merged inside `p4b` |
| `p4a` | P4 steps 1, 2, 6: group report, offsets, the rebuilt red | 396df021d | estimator reworked, second review ACCEPT WITH FIXES; merged inside `p4b` |
| `p4b` | P4 steps 3 to 5: the exact assembly | 7d72cc605 | bars 1 to 6 reviewed, guard re-checked; merged in round 3; the frame-keyed state closed at this head |
| `c8b` | C8 steps 6 to 8 and what the reviews left | 2787e6e41 | reviewed twice; merged in round 3; continued in `c8c` |
| `c8c` | C8 step 6: no unsettled baseline, held first; the trace's record name; a stale reminder | f37f66222 | merged; reviewed inside `rr-final` (no review file of its own) |
| `ctl` | Control operations for the new buttons, and an audit of the lanes' controls | 85a0acbd5 | merged; reviewed inside `rr-final` (no review file of its own) |
| `p4c` | Three group counts that disagreed in the desktop | 3c23a275b | merged; reviewed inside `rr-final` (no review file of its own) |
| `rr-integ` | Independent review of the integration's own code | abdaaba94 | ACCEPT WITH FIXES; merged in round 3 |
| `rr-lanes` | Independent review of reviewer-written reworks (c6, c1); the probe's capture path | 86eb3f406 | ACCEPT WITH FIXES; merged in round 3 |
| `linux` | First Linux build and tests of the host on the Pi; deploy and watchdog | 9c3b6fc84 | reviewed ACCEPT WITH FIXES; merged in round 3 |
| `rr-final` | Final review of the late changes (p4b, p4c, c8c, ctl merges; the member offsets) | b70d8e2ec | ACCEPT WITH FIXES; fixes 9ace379d4, ae710d75a, 51fdee482 merged; see below |
| `accept` | Default pixels, rule 51 timings, the desktop | 14e42d1e5 | part A PASS at 80907831b; part B done; see below |
| `pair` | The rendered equal-time pair (1 s at step 9 against 3.2 s at step 20) | 07ddeaac2 | done; NOT independently reviewed; one subject only |
| `rig` | Day sessions of 2026-12-10 | 8208094be | done; merged in round 1 |
| `rig-night` | Night session 1: the furnace at 1 s; session 2: on-rig acceptance | be8bb52d8 | session 1 done, rig restored 02:29; session 2 stopped at 05:38 (`rig-session2.md`); see below |
| `docs` | Corrections to the research record, the plan and the specifications; the ledger rows | this branch | done |
| `integrate` | One branch for every reviewed lane | bb14d439c (code at 5f2e63495) | every reviewed lane merged; closing checks below |

Details of the late lanes, from their records:

- **`rr-final`** (`reviews/final.md`). The master is `8a3fde3a...` on the GPU fold, the CPU fold
  and after a forced device loss. On the demo host, a hold removed from the list while it is applied
  is still released: at capture end, on cancel, after a host kill (about 2 s later, by the watchdog
  helper) and in "Measure this hold" (tests 010452a63). A graceful Ctrl-C stop was not tried. The review
  covers `ctl`, `c8c` and `p4c`.
- **`accept`** (`accept.md`). With every switch off there is no measurable render cost on either fold or
  stack. Part B's first reading of +1.3 % on the scarab's GPU render pass was withdrawn on re-timing
  (before 34.20 s, after 33.97 s; the probe read-back first blamed moves 0.5 to 0.7 s between runs). The
  per-group record is written after the render pass. The desktop's update stage grew by about 0.15 ms a
  frame (flight 0.45 to 0.51 ms before, 0.61 to 0.72 ms after; plan 0.69 against 0.82 ms); the
  smoothness gate passes; the cause is not found (ruled out: the snapshot clones, the inspector's scroll
  area, the new per-frame polls, the strip's second layout); the next step is a sampling profiler. For
  information: the exact assembly costs 2.3 times the render pass and stays off.
- **`rig-night`** (`rig-night.md`, `rig-session2.md`). Session 2 passed a1, a2, b1, b2, b3, c1, c4 and
  d1. d2 failed: the holds were released in 5 s and 8 s, but the host kill fell during a RAW download
  and left the camera faulted (the kill was the root's test design). e was partial: the calibration
  failed four times on the scarab; the sweep's code is unchanged from the installed build and the subject
  is deeper than the sweep, so it is ARGUED not to be a regression (the old build was not run on it).
  Not run: c2, c3, d3, d4, f, g, g2.
- **`integrate`** (`integration.md`, "Closing"). Head bb14d439c; the code is at 5f2e63495 and the
  commit after it adds only the closing record. Since 80907831b only the capture host and the desktop
  changed (VERIFIED by the diff stat), so the closing checks are scoped to them: host tests 184 passed
  with default features and 184 without (181 at 80907831b; three more from the final review's fixes and
  tests); desktop tests 1813 passed (1811 before); clippy and fmt clean on both; the Pi configuration and
  the Linux cross-build exit 0 with no warning; the product stack's master `8a3fde3a...` on the GPU fold
  at this head. The full check set (CLI 606 passed plus the base line's 13 private-corpus failures; core,
  raw, edit and gpu at the base line) ran at 80907831b, and the engine has not changed since. MEASURED.
- **`pair`** (`pair.md`). Not independently reviewed. One subject; a second is owed. Control (c) was not
  run: the quarter-shutter RAWs no longer exist.

Specification files are in `docs/proposals/2026-12-image-quality-frontier/`. Each lane's brief is in `briefs/`
(later lanes were briefed in their prompts).

## For the owner at the review after step 2

Decisions that are the owner's, collected from the lanes and reviews:

1. **C1 cannot lengthen an exposure at base ISO.** Today's calibration already takes the full
   exposure, and the rule's candidates are capped at 1.02 times it. As built it only shortens the
   shutter when the stand is measurably moving. Either let it expose for the body and leave the lights
   to the highlight groups, or restate C1 as a stillness guard. Plan section 14.1.
2. **The furnace.** It costs 5 to 10 % of the detail while it runs (0.935 ± 0.004 at 1 s at night,
   about 0.90 at 3.2 s by day), as much in a short exposure, and the stand had not recovered 14 minutes
   after it stopped. A heating hold is worth having; its settle wait should come from this evidence.
3. **The exact assembly (P4)** is off. It cuts noise to 0.4 to 0.86 times and removes false colour
   detail, but with restoration on the picture measures slightly softer, because the restoration gates
   on one frame's modelled noise. It cannot be a default before that restoration item is done.
4. **The default gate's scale (P4):** today's witness reads 1.28 to 1.32 times too high, by a factor
   that depends on content, and refuses good groups for that alone. The default is unchanged.
5. **D1 beyond holes:** besides filling the holes, the fix changes pixels on the rims of saturated glints
   (175 on the product stack, 3,619 on the butterfly) by at most one eight-bit code, which is not
   visible. (Corrected: "up to 83 codes" was on the 16-bit scale, 0.32 of an eight-bit code.) It is the
   specified formula. Crops are in `accept.md`.
6. **The ground key and dim violet glints (D1):** the remaining black pits inside a wing are the
   ground key's own doing. A key by connection to the ground is a new item, not built.
7. **The lamp check in every calibration (C5):** built, off by default; it adds twenty frames.
8. **Plug holds made in the UI** can address any plug of that model on the network, for up to 24 h.
9. **Error correction is off for a capture with no desktop open**, and the phone page does not say
   so. Not fixed.
10. **Five test processes** left by a review (`strehl-capture-headless.exe`, from
    `C:\strehl-scratch\impl\wt\c8a\target`): see item 21.
11. **The measured step and the longer exposure as defaults.** The rendered pair at equal capture time
    (one subject): the 3.2 s arm carries 0.32 to 0.36 of the 1 s arm's noise power as shipped; its
    detail is 0.89 to 0.91 as shipped and 1.01 to 1.04 with the restoration off on both arms, over
    both pairs (1.02 to 1.03 on the primary pair); no
    softness between the coarse planes (far over near at least 0.98). MEASURED (`pair.md`). Plan
    section 10 still asks for P4's gate work and a rendered pair before C1's default; a second subject
    is owed. Plan section 14.2.
12. **The restoration was refused on every 3.2 s render of the pair** ("near clipping": too few planned
    tiles clear of clipping), which is the whole of the shipped detail deficit. MEASURED on the pair.
    That it is refused on full exposures in general is ARGUED.
13. **A host that dies during a RAW download leaves the camera faulted**, and the new host cannot
    recover it ("USB write failed: -7"). MEASURED once (`rig-session2.md`, d2). Proposal: at start, if
    the camera does not answer and a managed plug is configured, cycle the plug's power. Generic and
    optional; the owner's decision.
14. **The desktop dying during "Measure this hold"** leaves the hold applied until its cap (90 minutes
    by default) or the next capture that takes it over. ARGUED from the code (`reviews/final.md`).

Open points that are not decisions:

15. The stillness probe's text never says when the engine refused a member, so its drift and worst-member
    words can rest on a refused member (`reviews/final.md`, VERIFIED by reading).
16. `demoted_noise::folded` is still a process-wide map keyed by frame index, behind a switch that is
    off by default (`integration.md`).
17. "Measure this hold": session 1 re-read with the final build gives a false "worse" on the control's
    short arm, in the layout with the disturbed window (MEASURED, `rig-session2.md`).
18. The unexplained shake at 01:09 to 01:13 on 2026-12-11 in session 1, with the furnace off
    (MEASURED; cause UNVERIFIED, `rig-night.md`).
19. The desktop's update stage grew by about 0.15 ms a frame, cause not found (MEASURED, `accept.md`):
    rule 51 asks for the owner's acceptance or a profiler round.
20. The rest of the on-rig acceptance (c2, c3, d3, d4, e, f, g, g2) and the install wait for the owner.
21. Five leftover demo-host processes from the c8a review (IDs 82716, 82684, 76932, 69404, 31332) wait
    for the owner's word; two use about two thirds of a processor each (MEASURED, `accept.md`).
22. X1's stated limits (`reviews/x1.md`, ARGUED): the heartbeat counts only CPU work, so a healthy
    render slowed by a slow disk can be wrongly called stalled; and it cannot see a hang that keeps
    spinning.

Earlier open points: an extension tube fools a probe record's "same conditions" test; a host restart
loses error correction, managed power, the plan step and the subject; capture is about 40 % slower per
plane when the PC is fully loaded (one observation); what is proven only on Windows, only against the
demo host or only on kept frames is listed in `integration.md`; the owner's `capture-lens-memory.json`
had its lamp times rewritten by test instances at 16:38 and 18:04 on 2026-12-10 and corrected by the
root at 18:33.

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
