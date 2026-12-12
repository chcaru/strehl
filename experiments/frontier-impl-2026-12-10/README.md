# Frontier implementation, first hand-off (2026-12-10)

The owner asked on 2026-12-10 for the plan
[docs/proposals/2026-12-image-quality-frontier.md](../../docs/proposals/2026-12-image-quality-frontier.md)
to be built by delegation: the root session is architect and manager, lanes are separate agents. Scope:
steps 0 to 2 of the plan's section 7 (the three bug fixes, the capture-side items, the four-shot work),
then a review with the owner. Section 12 of the plan records what the owner granted.

## State of the machine and the rig at the end of 2026-12-11 (day 2)

Read this first. Source: [rig-day2.md](rig-day2.md), "The owner's standing heating hold" to the end.

- **Rig, as found** (read back at 16:2x): camera plug off, lamp plug off, thermostat Heat, target
  21 °C. Host settings as the owner's: marks 55760 and 56780, step 8, error correction on (at most 2),
  managed power on, subject 22642.
- **Installed:** host `strehl-capture-headless` e899e438 (bridge `strehl-sony-ptp` fa00af42), desktop and
  receiver `desktop-1ad57166b2e10e96`. Their code is main's at 8eb96da28 (`integration.md`, "Day 2,
  closing"). The rig re-test of this build passed every step.
- **Managed power now survives a host restart** (MEASURED after the deploy and after a kill). With it
  on, a host that dies has the camera and the lamp cut: by the restarted host in about 6 s, or by the
  watchdog timer in about 19 s ([camera-safe.md](camera-safe.md), "On the real rig").
- **The owner's standing heating hold** (desktop side): during a capture it keeps the heater on Heat with
  a target of 15 °C; it settles 120 s, is capped at 90 minutes, and its release sets Heat 21 °C. If it
  fails, Start is refused. Files: `%LOCALAPPDATA%\Strehl\holds.json` with its programs in
  `%LOCALAPPDATA%\Strehl\hold-programs\` on the PC, and `/etc/strehl-capture/holds.json` on the Pi.
  It needs a desktop open: with none, a capture is refused, but only after the camera's warm-up.
- **Rollbacks kept:** host `deploy-pi.py 10.0.0.178 rollback --latest` (back to 9521f8a7; older
  backups named in `rig-day2.md`); desktop `desktop-rollback.ps1 -Backup Strehl-backup-20261211-pre-9b60`
  (or `-pre-fixed`, `-pre-acceptance`). **Before any rollback, remove both `holds.json` files**: the
  owner's hold needs this build.
- **The camera fault of day 1:** "USB write failed: -7" after a host kill. It was cleared by a power
  cycle before the morning (the plug read off at 10:15). The same fault came back on day 2 with the
  camera idle, so a download in flight is not its cause. Since `camera-safe` the host cuts the camera's
  power when it dies, and "Shut down camera" cuts a camera that does not answer.
- **Captures kept on C:** about 221 GB, the round's and the implementation's test captures, none of them
  library stacks: `C:\strehl-scratch\frontier\caps` (53 GB) and `C:\strehl-scratch\impl\rig\caps` (168
  GB, of which `day2\` is 63 GB). MEASURED at 16:27 (apparent size). The owner may keep or delete them.

## Lanes

Each lane's record is `<lane>.md` in this folder and its review is `reviews/<lane>.md`. The day-1 lanes
were copied here from `impl/integration` at 5f2e63495; the day-2 lanes and the integration's day-2
rounds are on main at 8eb96da28.

**Where the code is.** On main. The day-1 code stayed off main until the rig passed; the rig re-test of
2026-12-11 passed every step, and the root landed the code on main (8eb96da28) and left that build
installed under the owner's standing permission. Code of lanes still open (`restore-bright`,
`gate-windows`, `matched-fusion`, and `hold-state` after faa993d55) is on their branches, not on main and
not installed.

| Lane | Item | Head | State |
| --- | --- | --- | --- |
| `d1` | D1 black holes in saturated lights | 7dfa11d6c | reviewed ACCEPT; on main, installed |
| `c6` | C6 storage admission | dc364b155 | reviewed, reworked by the reviewer, that rework re-reviewed (`rr-lanes`); on main, installed |
| `c5` | C5 lamp steadiness, lamp history, rung rule | f2a031db1 | reviewed ACCEPT WITH FIXES; on main, installed |
| `c8a` | C8 holds: the core | bd50bd33b | reworked, second review ACCEPT WITH FIXES; on main, installed |
| `p6` | P6 the filled blue rows | 1a0dc6162 | reviewed ACCEPT WITH FIXES; on main, installed |
| `c3c2` | C3 stillness from RAWs; C2 the measured step | e9dc36a33 | reworked, second review ACCEPT WITH FIXES; merged inside `c1`; its capture request fixed in `rr-lanes` |
| `c1` | C1 the exposure rule behind `plan.exposure` | c460a7740 | reviewed, reworked twice, re-checked (`rr-lanes`); on main, installed, off by default |
| `g1` | A run is read or removed only by its caller | d0444b072 | reviewed ACCEPT WITH FIXES; on main, installed |
| `x1` | X1 a lost graphics device; the one-plane hang (h1) | 1bff45d3c | two reviews ACCEPT WITH FIXES; on main, installed |
| `p4-proto` | P4 step 8: the prototype's failure (Python) | cf69738f7 | reviewed; merged inside `p4b` |
| `p4a` | P4 steps 1, 2, 6: group report, offsets, the rebuilt red | 396df021d | estimator reworked, second review ACCEPT WITH FIXES; merged inside `p4b` |
| `p4b` | P4 steps 3 to 5: the exact assembly | 7d72cc605 | bars 1 to 6 reviewed, guard re-checked; on main, installed, off by default |
| `c8b` | C8 steps 6 to 8 and what the reviews left | 2787e6e41 | reviewed twice; continued in `c8c`; on main, installed |
| `c8c` | C8 step 6: no unsettled baseline, held first; the trace's record name; a stale reminder | f37f66222 | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `ctl` | Control operations for the new buttons, and an audit of the lanes' controls | 85a0acbd5 | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `p4c` | Three group counts that disagreed in the desktop | 3c23a275b | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `rr-integ` | Independent review of the integration's own code | abdaaba94 | ACCEPT WITH FIXES |
| `rr-lanes` | Independent review of reviewer-written reworks (c6, c1); the probe's capture path | 86eb3f406 | ACCEPT WITH FIXES |
| `linux` | First Linux build and tests of the host on the Pi; deploy and watchdog | 9c3b6fc84 | reviewed ACCEPT WITH FIXES; on main, deployed |
| `rr-final` | Final review of the late changes (p4b, p4c, c8c, ctl merges; the member offsets) | b70d8e2ec | ACCEPT WITH FIXES; fixes 9ace379d4, ae710d75a, 51fdee482 on main |
| `accept` | Default pixels, rule 51 timings, the desktop | 14e42d1e5 | part A PASS at 80907831b; part B done; see below |
| `pair` | The rendered equal-time pair (1 s at step 9 against 3.2 s at step 20) | 07ddeaac2 | done; NOT independently reviewed; one subject only |
| `rig` | Day sessions of 2026-12-10 | 8208094be | done |
| `rig-night` | Night session 1: the furnace at 1 s; session 2: on-rig acceptance | be8bb52d8 | session 1 done; session 2 stopped at 05:38 at d2 (`rig-session2.md`); the rest of the acceptance ran on day 2 in `rig-day2` |
| `docs` | Corrections to the research record, the plan and the specifications; the ledger rows | bfc6d01d2, then `impl/docs2` | done |
| `integrate` | One branch for every reviewed lane | 8eb96da28 (day 2; code at 9f312011b) | day 1 closed at bb14d439c; day 2 below |
| `camera-safe` | The host cuts the camera's power when it dies or the camera does not answer (rig failure d2) | b6bf79b5d | first review REWORK of one piece, second pass ACCEPT, third pass one case fixed (d52aa046d); rig-proven; on main, installed |
| `hold-state` | A desktop-run hold whose desktop was lost (rig failure d3): honest state, Release now, Dismiss | faa993d55 with the reviewer's a6453a463 | reviewed ACCEPT WITH FIXES (76ed45c4a), then a fourth and a fifth reading; rig-proven; on main, installed. Later commits (to dc890abb4) and one open case are not merged or installed: on a takeover, the first desktop's restore token is never run (`reviews/hold-state.md`, "Still open") |
| `restore-bright` | Restoration refused on a well-exposed stack ("near clipping") | 55726ebd8 | a finding; round 1 reviewed ACCEPT WITH FIXES, round 2 (an evidence gate of mass 12) not reviewed; code not merged |
| `gate-windows` | Windows-first offsets for the default four-shot gate | ed89edf5c (round 3) | round 3 ACCEPTED (`reviews/gate-windows.md`, "Second pass"); behind its switch, off byte-identical; not a default yet (one render, rule 51, the owner); code not merged, record on main |
| `rig-day2` | Rig recovery, the final build, the rest of the acceptance, the settle curves, the owner's hold | 21c166ed2 (records on main from 636daf3ab and this branch) | done: every case of the acceptance run; d2 and d3 failed, were fixed in `camera-safe` and `hold-state`, and passed on re-test |
| `hold-picture` | What a heating hold is worth in a finished picture | 7e7716094 | done; NOT independently reviewed |
| `step-gap` | Whether a coarser step leaves thin structures soft between planes | 20077dd99 | done; NOT independently reviewed |
| `matched-fusion` | Plan steps 3 and 4, first round: P1, F1, F2 on green | 3dc8bcaa9 | CLOSED, "not now"; reviewed twice (`reviews/matched-fusion.md`); code not merged, record on main (`matched-fusion.md`) |
| `review-camera` | Review of `camera-safe` | d0878d38d | three passes (`reviews/camera-safe.md`) |
| `review-day2` | Review of `hold-state` | f57e2cab0 | five readings (`reviews/hold-state.md`); fix a6453a463 on main |
| `review-restore` | Review of `restore-bright`, round 1 | ae68dee7b | ACCEPT WITH FIXES |
| `review-gate` | Review of `gate-windows`, rounds 2 and 3 | 14776554e | round 2: the gate ACCEPT, the two downstream fixes REWORK; round 3: ACCEPT, default after a rule 51 timing with one change first |
| `review-fusion` | Review of `matched-fusion`, two passes | f2209cb9d | the first harness not fit; the repaired harness sound with limits; F-A fails; matched fusion not worth engine work now |

Details, from the records:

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
  d1; d2 failed (the camera faulted after the host kill); e was partial; the rest was not run that night.
- **`rig-day2`** (`rig-day2.md`). e, c3, g, f, c2, g2 and d4 passed; d3 and d2 failed and passed on the
  re-tests of the fixed builds (696f7c774, then 9b60eddc4). Also measured: a dense stack (151 planes at
  step 4), two settle curves after a furnace run, a held and a furnace-running stack for `hold-picture`.
- **`integrate`** (`integration.md`). Day 1 closed at bb14d439c: host tests 184 (both configurations),
  desktop 1813, the product stack's master `8a3fde3a...`; the full check set (CLI 606 passed plus the base
  line's 13 private-corpus failures) ran at 80907831b. Day 2 at 9b60eddc4 (code 9f312011b), the installed
  build: host tests 214 in both configurations (one known wall-clock test failed once at 4.05 s against
  4 s and passed on reruns), desktop 1817, clippy and fmt clean, the Pi and Linux builds without warnings;
  the engine unchanged (master `8a3fde3a...` at 625fc01b4). MEASURED.
- **`pair`** (`pair.md`). Not independently reviewed. One subject; a second is owed. Control (c) was not
  run: the quarter-shutter RAWs no longer exist.

Specification files are in `docs/proposals/2026-12-image-quality-frontier/`. Each lane's brief is in `briefs/`
(later lanes were briefed in their prompts).

## For the owner at the review after step 2

### Decided on 2026-12-11

1. **The heater is held during every capture.** The owner's words, relayed by the root: "definitely hold
   heater during every capture". Built as the standing hold above (`rig-day2.md`).
2. **The owner prefers the render that uses all four shots**: he preferred the windows-first side in
   the A/B crops of 2026-12-11 (relayed by the root; no record holds the owner's words; the crops are in
   `gate-windows/`).
3. **The code is on main and the build stays installed.** The root landed it (8eb96da28) and left the
   build installed under the owner's standing permission, after the rig re-test passed.

### Open

Each with its evidence label and source.

1. **The default four-shot gate.** Windows-first (the default gate reading the windows estimator) is
   sound and accepted, behind its switch, off byte-identical. On 1 s stacks, end to end with the
   restoration on: detail 1.020 / 1.059 / 1.124 of today's in the first three rings and noise power 0.39
   to 0.57. The restoration's tiles and decision equal today's on eight stacks. Lateral colour judged in
   camera colour is better on the 1 s stacks (B5 red 0.04 / 0.09 px at mid-field / corner down to 0.01
   / 0.03) and within 0.03 px elsewhere; in output colour it is a wash (worst, case g's red 0.22 px
   worse at the corner with blue 0.15 px better). MEASURED by the lane, VERIFIED by its review
   (`gate-windows.md`, round 3; `reviews/gate-windows.md`, "Second pass"). Not a default yet: (1) it
   borrows today's restoration plan by running today's whole path first, about a second render, and the
   lane is making it one render; (2) a rule 51 timing is owed; (3) then the owner's word. Today's witness
   reads 1.28 to 1.32 times too high and refuses good groups.
   - **A finding, and its own open point:** today's lateral-colour refinement measures on single-shot
     demosaiced planes, which already copy green, so it has been cancelling most of the shipped profile's
     correction (red -465 ppm; the net applied correction about -36 ppm on B5). Harmless for those planes;
     the few truly assembled planes of such stacks are left nearly uncorrected, about 1 px at mid-field
     (MEASURED by the lane and the reviewer, agreeing with the profile; the 1 px DERIVED, not
     inspected). The reviewer's earlier lateral-colour objection is withdrawn: it was measured in output
     colour, which mixes channels.
2. **The longer exposure.** At equal capture time the 3.2 s arm has level detail only with the restoration
   off on both arms (1.01 to 1.04 over both pairs). The restoration is refused on 3.2 s scarab stacks for
   lack of unclipped evidence: mass 4.5 against a threshold of 12 (`restore-bright.md`, round 2, not
   reviewed). The pair's "a third of the noise" was mostly the 1 s arm's groups folded as one shot: once
   every group is assembled the 3.2 s arm carries 0.72 to 0.77 of the noise power, about the light's 0.7
   (`pair.md`, "The exact assembly"; MEASURED). C1 as built cannot lengthen at base ISO (plan section
   14.1). A second subject is owed.
3. **The restoration's decision is fragile on the scarab.** Every 1 s render ran on exactly 8 tiles, the
   minimum, and the evidence mass of those stacks is 11.1 to 11.4, just under the proposed 12
   (`restore-bright.md`; MEASURED).
4. **The step.** Step 20 keeps thin structures within 3.4 % at the worst phase; the 5 % line is crossed
   between step 20 and step 40; the measured-step rule is about twice as careful as 5 % needs (DERIVED)
   (`step-gap.md`; not independently reviewed).
5. **The furnace.** In its first two minutes it costs 5 to 12 % of mid-band detail; in its steady phase a
   1 s frame keeps only 0.12 to 0.18 of it. After it stops the detail is back within 5 % in 2 to 5 minutes
   and within 2 % in 18 to 28 (two runs, one position; cause not established). A stack in its first two
   and a half minutes kept 96 % of mid-band and 91 % of the finest detail (`rig-day2.md` part 3,
   `hold-picture.md`; MEASURED). The hold's settle of 120 s covers the 5 % level only.
6. **Error correction goes off when the desktop's checker is late on a loaded PC**: once, by 1 to 2 s
   against the host's 15 s limit, with highlight groups queued ahead of a base group (`rig-day2.md`, step
   8; the load as the cause UNVERIFIED). Error correction is also off for a capture with no desktop open.
7. **Start with the desktop closed is refused only after the camera's warm-up** and the lamp, though the
   host knows at Start that no desktop runs the hold (`rig-day2.md`; MEASURED; VERIFIED in code).
8. **A PC crash during a capture leaves the heater at the hold's 15 °C** until Strehl is started again:
   the thermostat offers no timed hold (`rig-day2.md`; ARGUED; the thermostat's service read MEASURED).
9. **Matched fusion: not now** (lane closed). The cheap arm A8 was dropped. The full arm with the
   noise-limit gate fails criterion 0 on the repaired harness: flat 0.95 against a bar of 0.85 and an
   oracle of 0.70, rough 1.34, dim 1.09, unequal planes 3.11. On the plant, true plane variances fix the
   unequal row (3.11 to 0.88); true depth helps dim (1.09 to 0.77) and rough (1.34 to 1.20) but hurts
   flat (0.95 to 1.13). A perfect estimator takes about 30 % off the finest band's error, a third of its
   noise power, not half. P1 (one level per plane) works on both folds behind its switch. Later only
   depth-guided, after the depth product and the plane variances exist and a real subject is shown to
   hold enough noise-limited fine detail (`matched-fusion.md`, "Conclusion" and round 3;
   `reviews/matched-fusion.md`; MEASURED on a plant).
   - **The injected noise model reads about twice too high for the lifted planes**: on real stacks the
     typical lifted coefficient reads 0.43 to 0.61 of the noise unit; the in-focus mean of 32 to 70 comes
     from a tail of edges and glints (`matched-fusion.md`, round 3, question 1; MEASURED). The
     restoration's gate reads the same injected model, so it may be affected too (ARGUED, not measured).
10. **The desktop's update stage grew by about 0.15 ms a frame**, cause not found (MEASURED, `accept.md`):
    rule 51 asks for the owner's acceptance or a profiler round.
11. **The exact assembly (P4)** is off: it cuts noise but measures softer after the restoration, which
    gates on one frame's modelled noise.
12. **C1** cannot lengthen an exposure at base ISO (plan section 14.1).
13. **D1 beyond holes:** pixels on glint rims change by at most one eight-bit code, not visible
    (`accept.md`).
14. **The ground key and dim violet glints (D1):** a key by connection to the ground is a new item.
15. **The lamp check in every calibration (C5):** built, off by default; it adds twenty frames.
16. **Plug holds made in the UI** can address any plug of that model on the network, for up to 24 h.
17. **The captures kept on C:** about 221 GB (top section), to keep or delete.
18. **Five leftover demo-host processes** from the c8a review (IDs 82716, 82684, 76932, 69404, 31332) wait
    for the owner's word; two used about two thirds of a processor each on day 1 (`accept.md`).

Smaller open points: the stillness probe's text never says when the engine refused a member
(`reviews/final.md`); `demoted_noise::folded` is still a process-wide map, behind a default-off switch;
"Measure this hold" gives a false "worse" on the control's short arm in session 1's re-read
(`rig-session2.md`); the unexplained shake at 01:09 to 01:13 on 2026-12-11 (`rig-night.md`); X1's stated
limits (the heartbeat counts only CPU work, so a healthy render slowed by a slow disk can be wrongly
called stalled, and it cannot see a hang that keeps spinning; `reviews/x1.md`); on a hold takeover the
first desktop's restore token is never run (`reviews/hold-state.md`; the owner's script releases to Heat
21 °C whatever the token, ARGUED from `rig-day2.md`); an extension tube fools a probe record's "same
conditions" test; capture is about 40 % slower per plane when the PC is fully loaded (one observation);
the owner's `capture-lens-memory.json` had its lamp times rewritten by test instances on 2026-12-10 and
corrected by the root.

Closed on day 2, from the day-1 list: the rest of the on-rig acceptance (run, with d2 and d3 fixed and
re-tested); the host that left a faulted camera on (`camera-safe`); the desktop dying with a hold applied
(its watchdog releases in 7 to 12 s, MEASURED three times, and a lost hold can be released or dismissed);
managed power lost at a host restart (now kept; whether error correction, the plan step and the subject
survive was not re-checked); "the install waits for the owner" (installed). The furnace and the rendered
pair are carried forward in items 2 and 5.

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
