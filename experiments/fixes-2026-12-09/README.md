# Fix round of 2026-12-09: the audit's losses

The audit of 2026-12-08 ([loss budget](../audit-2026-12-08/README.md#loss-budget-root-2026-12-08))
ranked where the picture still loses. Owner, 2026-12-09 ~00:50: "work through fixes to the
issues you found, as you proposed." Permission given for the rig, the Pi controller, the
camera, the light and the heater ("make sure the heater is turned back on when done and that
the camera and light are both off when done"), and to install and update anything on this
machine and the Pi. "The house should be still after 2:30am."

Staged by the owner for the rig: a matte black PLA 3D-printed part (fine print lines) and a
new cleaned razor blade on the right of the view, both angled at different degrees, with the
lens brought as close as it goes (closest focus).

| Lane | Item | Record |
| --- | --- | --- |
| review | Independent review of the audit's estimators, references and conclusions (phase 1); then each lane's candidate default before the root flips it (phase 2) | [review.md](review.md) |
| finish | Ground pure black without a recipe key (toe reaching 0, key seeded when measured, the engine photograph), TPDF dither in the desktop's 8-bit view and 8-bit exports, a hue-keeping gamut blend before the HDR export's clamp, Lanczos 3 export rims | [finish.md](finish.md) |
| placement | Local correction of adjacent-plane placement residuals before the fold; re-measure the fold's loss, the seams on smooth curved surfaces and the scarab | [placement.md](placement.md) |
| gather | A sharper gather kernel for four-shot (pixel-shift) assembly than Catmull-Rom; B3 kept against noise and ringing at glints | [gather.md](gather.md) |
| edges | Restoration at depth edges (bead rims lose B3 under restoration) and restoration's noise budget | [edges.md](edges.md) |
| exposure | How the base exposure is chosen today; expose the base for the body and let the highlight tiers carry the glints; what it gains, what it risks | [exposure.md](exposure.md) |
| rig | The rig night: warm-up idle-law check, R1 aperture sweeps on the matte target at closest focus, M1 through-focus stack, R2/R3 exposure-time series (sway inside the exposure against signal), requests from the exposure lane | [rig.md](rig.md) |

## Outcome (root, 2026-12-09 ~06:00)

Defaults flipped after the review lane's phase 2 ([review.md](review.md), 835bcdeba) and the
root's rule-51 timings (scripts and logs: [root/](root/), `finish/quiet_slot.py` variant
`root/quiet_slot_ground.py`, `edges/timing.py`). Build: main 61a428e6e plus the flips, release,
`CARGO_TARGET_DIR=C:/strehl-scratch/sw/timing/target`; host quiet (CPU under 4 % before each
render, 50 GB free, no Wow.exe, rig off, no other lane running).

| Switch | Was | Now | Review | Cost (MEASURED, medians of 3 unless stated) | Identity |
| --- | --- | --- | --- | --- | --- |
| `STREHL_GROUND_REGION` | off | **robust** | FLIP WITH CONDITIONS | s650 (key on 61 % of the frame): GPU fold 19.84 -> 19.78 s, CPU fold 151.13 -> 152.02 s; desktop develop drag frame time p50 10.1 -> 1.0 ms, latency p50 22 -> 13 ms (the key is now seeded: 0.28 s once on opening) | new default photograph = timed robust arm pixel for pixel |
| `STREHL_RESTORE_NOISE_GATE` | off | **on** (lambda 1) | FLIP WITH CONDITIONS | close weevil GPU 17.74 -> 17.87 s (+0.7 %), CPU 146.64 -> 146.45 s; butterfly GPU 35.66 -> 36.95 s (+3.6 %); restoration phase +0.6-1.0 s | life-size weevil master: default = reviewed gate arm `75eed9c8198d`, `off` = old default `3558eff305e1` |
| `STREHL_HDR_GAMUT` | off | **blend** | FLIP | +45 ms per 60 MP HDR export (clamp-and-PQ loop 3.02 -> 3.06 s, release, 5 reps); the AV1 encode takes minutes | 12 HDR AVIF cases of `strehl-edit/tests/export-freeze.rs` re-recorded; with `off` all reproduce their old bytes; no SDR case moved |
| `STREHL_LANCZOS_CLAMP` | off | **on** | FLIP (optional Lanczos 3 only) | 9504x6336 -> 2048 px 30 -> 62-85 ms; -> 4752 px 50 -> 118-133 ms (release, 5 reps) | Mitchell (the default filter) never clamps; no freeze case uses Lanczos 3 |
| `STREHL_DITHER` | off | off | DO NOT FLIP | - | - |

Byte-freeze (`strehl-cli/tests/byte-freeze.rs`) holds 5/5 with the new defaults (no row restores
or keys a photograph); the three new variables joined its `RENDER_ENV`. One SDR Display P3 case of
the export freeze differs under `--release` only, with every switch off (pre-existing; the freeze is
recorded under `cargo test`).

Each flip is one environment variable away from the old behaviour: `STREHL_GROUND_REGION=off`,
`STREHL_RESTORE_NOISE_GATE=off` (or `0.5` if dim surfaces look flattened),
`STREHL_HDR_GAMUT=off`, `STREHL_LANCZOS_CLAMP=off`.

**For the owner to look at (review condition of the ground flip):** the key now also acts on the
butterfly, striped scarab and life-size weevil, and takes some faint subject light at codes 1-3
beside keyed ground to black (a dim seta cut into dashes, specks in dark cuticle bands), visible
only at 8x gain: `C:/strehl-scratch/sw/shared/review/bfly-brightest-x9020-y5336-before-after-x8.png`
and `wlife-brightest-x4018-y4242-before-after-x8.png`. If that is not acceptable, the next change
is to stop the key acting on keyed areas not connected to the measured region (0-13 % of keyed
pixels). A planted test now records the same behaviour: under the robust rule, isolated cells as dark and
flat as the ground join the region (`tone-subject.rs`
`the_robust_region_also_takes_isolated_cells_at_the_grounds_level`; the first rule is pinned in
`the_ground_is_the_background_and_not_the_cells`).

Checks on the flipped tree (VERIFIED): `cargo test -p strehl-edit` all pass; `cargo test -p
strehl-cli --lib` 509 pass, 8 fail, all private-data or environment tests (`gatefloor`,
`known_scene_benchmark`) that fail the same way on main; `cargo test -p strehl-ui` 1701 pass;
byte-freeze 5/5 (release); clippy finds nothing in the changed files (the `native-cfa-develop`
example fails to compile on main already); fmt clean in the changed lines;
`scripts/check-defaults.py` the same 14 undeclared + 1 quality-off failures as before, none of
them these switches.

| Lane | Result |
| --- | --- |
| review | Phase 1: audit rows 1 and 2 refuted (exposure size a tile-selection artefact; fold loss about 1.00 against the RAW reference), row 3 confirmed, row 5 is 12-16 % not 25 %, row 7 confirmed but its mechanism refuted. Phase 2: the verdicts above. |
| finish | Four switches built; three flipped (above), dither not. |
| placement | Stopped under the stop rule: gain at most about 0.5 % of B2. Code kept on branch `fix/placement` (11e539bf6), not merged. |
| gather | Stopped, no candidate: Catmull-Rom loses 15-21 % of B3 before restoration, only 0-8 % is recoverable after it, and sharper kernels ring at glints. Code kept on branch `fix/gather-kernel` (b1c64f3db), not merged. |
| edges | Row 9 refuted as a restoration loss (halos untested); the noise gate flipped (above). |
| exposure | The calibration already exposes for the body; at closest focus light, not time, is the lever. "Body first" and its stillness hold are on main behind a default-off switch. E1 ([e1m1.md](e1m1.md)): no hand-over seam or step above about 2 %, but with the body clipped restoration is refused on every tile, tone moves white +2.15 stops, and the second rung hands over early and noisier; Body first is not a candidate until those read the fused ceiling. The stillness hold is untested beyond 1 s. |
| e1m1 | R2 completed to 150/150 groups (results unchanged within 0.004). M1 rendered with the new defaults for the owner (crops in `C:/strehl-scratch/sw/shared/e1m1/`); open: tone read a stale subject outline from an earlier session, two planes fused outside the hand-over gate (0.943, 1.041), the base about 7 stops under full scale on the PLA, rainbow streaks on the razor bevel (diffraction or artefact, unverified). |
| rig | Warm-up did not settle in 35 min at closest focus (room cooling with the heater off is a candidate cause, not separated); f/8 is the best aperture (B2 x1.75 over f/5.6; f/11 x0.71); from 1/8 s to 1 s at f/8 nothing is lost to sway; M1 and E1 kept on D:. Camera, light off and heater Heat 21 C verified by the root at 04:44. |

## Protocol (every lane)

- **Locks** in `C:\strehl-scratch\sw\locks\` (README.txt there): render.lock for every strehl
  render (CreateNew, one render per hold); host-quiet.lock for timings (at most 30 min, then 25
  min free; no other cargo, rustc or strehl process but the receiver; Wow.exe gone for at least
  5 min); next-slot.txt to queue for host-quiet. Check host-quiet.lock before every build, test
  and render. **New: rig.lock** is held by the rig lane while the camera captures; no timing
  (host-quiet) run starts while it exists, because the receiver writes RAWs to disk.
- **Defaults.** A fix that changes pixels is built behind a switch, measured on at least three
  subjects with controls first (flat ROI, planted inputs that make the metric fail), and timed
  by rule 51 if it costs time (GPU and CPU fold, `STREHL_FOLD_TRACE=1`, interleaved medians of
  3, off against on on the same build). On by default within 5 % of cost (owner accepts up to
  15 %, aim lower). Defaults move only after the review lane's phase-2 check; the lane reports
  the candidate and the root flips it. A requirement failure (ground not pure black) may ship
  with the lane's evidence and the root's check.
- **Pixels.** A speed-up keeps pixels (hash the whole master.tiff with sha256). A quality
  change re-baselines byte-freeze only when its default flips, by the root.
- **Worktrees** `C:\strehl-wt\<lane>` on branch `fix/<lane>` from origin/main; then
  `git -C <wt> config --worktree core.worktree <wt>` (extensions.worktreeConfig is on).
  CARGO_TARGET_DIR in the lane's scratch `C:\strehl-scratch\sw\<lane>`; owner-facing crops in
  `C:\strehl-scratch\sw\shared\<lane>`. NASM = `C:/Users/chris/AppData/Local/bin/NASM/nasm.exe`.
- **Commits**: `git commit -F <msg> -- <paths>` only; no `git add -A`, no bare commit, no
  history rewrite. Records go to main as they grow; code goes to main when the lane's checks
  pass (rebase the branch on origin/main, rerun the checks, fast-forward push). Trailers as
  the root gives them.
- Never cargo `-q`; capture `$LASTEXITCODE` before filtering. Capture corpora read-only
  (`D:\StrehlCaptures`); isolate with `STREHL_WARPMAP` / `STREHL_CACHE_DIR`. Never kill a
  process you did not start; never touch the owner's Strehl window or the receiver (port 8789)
  unless the root says so. Clean up scratch, targets and worktrees at the end.
