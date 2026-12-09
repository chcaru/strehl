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
