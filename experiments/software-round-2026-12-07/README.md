# Software round of 2026-12-07 (afternoon)

The owner asked what to do next for image quality, performance or the rest of the list; the
root recommended a software round, then a rig evening (matte target, converter on and off,
f/8 near closest focus, polariser film), with light and the rigid frame left as the owner's
hardware decisions. Owner, 2026-12-07 ~15:00: "sounds like a plan. go for it."

## Lanes

| Lane | Item | Record |
| --- | --- | --- |
| perf | Profile a default render as it now ships (site lift, green-pair lift, glint layer, highlight rebuild, depth map and highlight report from the desktop, Q13 group checks): first and later renders, GPU and CPU fold, butterfly and scarab. Then optimise the largest item that keeps the pixels. | [perf.md](perf.md) |
| a23 | Survey 2's A23 and A24: short-exposure highlight members get a free affine field fitted to a local row-time slope; compare a translation alone and a bounded row-only displacement against it on the rebuilt groups, then build the winner behind a switch. | [a23.md](a23.md) |
| fixes | The review's follow-ups (not GS3): the warm-up offered when the camera's age is a lower bound and stored rules checked; the aperture compare's 10 % rule and controls; Q13's device-loss fallback and slot release; the site-lift and green-pair checks the review found missing | [fixes.md](fixes.md) |
| gs3b | GS3's glint layer reworked after the review found ghosts (the root turned it off by default, 80fada102) | [gs3b.md](gs3b.md) |
| gs3c | One bounded try at the glint layer's open trade-off: restore the layered picture with a split at the layer's own peaks (`STREHL_GLINT_LAYER_RESTORE=split`), stop if it fails | [gs3c.md](gs3c.md) |
| pi-deploy | The host change of `f90c9ee24` installed on the studio Pi with a backup | [pi-deploy.md](pi-deploy.md) |
| review | An independent review of the defaults shipped 2026-12-06 and 2026-12-07 (site lift, green-pair lift, GS3 glint layer, Q13 device group checks, the aperture compare, the warm-up law), reading the code and data, not the lanes' conclusions. | [review.md](review.md) |

Rules as before: defaults on within 5 % of cost (owner: up to 15 %, aim lower); no timings
while the owner games; commit and push incrementally; clean up; no rig contact in this round.
Protocols: the night's ([README](../night-2026-12-07/README.md#protocols-every-lane-follows)),
with worktrees `C:\strehl-wt\<lane>` on `sw/<lane>`, scratch `C:\strehl-scratch\sw\<lane>`,
locks `C:\strehl-scratch\sw\locks\` (`host-quiet.lock` at most 30 minutes, then at least 25
minutes free).


## Outcome (root, 2026-12-08 ~02:15)

| Lane | Result | Default | Commits |
| --- | --- | --- | --- |
| perf | Profile of the shipped default (butterfly later render 62 s GPU: preview 9.4, fold 37.3 decoder-bound, gather 10.5, restoration 2.4). The reference-tile gather now skips tiles the restoration refuses and the preview predicts the cool tiles (`STREHL_REFERENCE_PREDICT=cool`): butterfly GPU 62.3 -> 55.4 s later (-11 %), 89.8 -> 80.3 s first; scarab -5 to -7 %; CPU fold -2 to -5 %. Output bit-identical on both folds, first and later. Q13 fallback (e052b34da) costs nothing resolvable (about +-2 %) | on (pixels unchanged) | d73d0e3dd, 81855eaf4, 7c7e8fb6c, a4d868cf2 |
| a23 | Short members are already placed by translation by default (the survey's premise was stale). A bounded row term measures better at the glints (0.11-0.17 px at 1/200-1/100 s) but moves no image metric that can see an error that size, and costs +35 % wall | off | c6a3a1dbe, f99166c00, 1ed2f2285, 208a17988 |
| fixes | Warm-up offered for a lower-bound camera age; aperture compare needs 10 %; Q13 device fault falls back to the CPU; site-lift and green-pair checks hold | as before | f90c9ee24, 15754fa69, e052b34da |
| gs3b | Ghosts 0 on five subjects, nothing outside the mask moves, tone white unchanged, CPU = GPU. Fails glint size (scarab 1.23 against 1.10) or display fine band (wing core 0.913 unrestored), never both passing; +6.0 % GPU, +9.6 % CPU on the scarab | off | 28449542d, 1ff756911, 3b7dc1391, ea3c11b88 |
| gs3c | `split` at caps 1-16: fine band below 0.98 at every cap (best wing core 0.972); glint size passes only at cap 2 where the fine band collapses. Stopped by its stop rule. Cap 4 is the best of the restoration choices if the layer is ever turned on. Open question is the gate itself (disc rims against detail) | off | 4156742d8 |
| review | GS3 did not hold (turned off); the rest hold with caveats | - | e65e4d83d |
| pi-deploy | Controller `42416bab...` installed (bridge unchanged), backup `/root/strehl-before-night-capture-1796724370`. The restart cleared plan step, subject outline, highlight groups and managed power; restoring them needs the camera connected, which this round's permissions did not allow: `pi-deploy/rig.py` does it | - | f85dfcaec, 7ab2f7675 |

**Site lift, the review's owed look (root, MEASURED).** The installed build's CLI
(`target-ui`, a4d868cf2), S2 butterfly `stack-1796590004308-2293`, `STREHL_SITE_LIFT=off` against
`on`, everything else default (glint layer off), via `fixes/site-lift/render.py`.
[`root/site-lift-crops.py`](root/site-lift-crops.py) picks the six smoothest 256 px subject tiles
on the off sRGB result and reads display-luma band power on/off: 0.05-0.25 cycles/px 0.999-1.002,
above 0.25 0.981-1.012. Native crops off | on, plain and with an identical x4 stretch, are in
`C:\strehl-scratch\sw\shared\root-site-lift\`; the two cannot be told apart. The linear 12-14 %
mid-band noise rise is not visible after restoration and tone. Default holds.

**Installed.** Desktop `desktop-20356938d2afc34d` from a4d868cf2 (2026-12-08 02:10), receiver
restarted and listening on 8789; backups rotated (kept -20261207-pre-decisions and
-20261208-pre-sw-round). Pi controller as above.

**Next, from the lanes.** Highlight planning on the decoder threads is the largest remaining
render cost (321 of 496 decoder-seconds on the butterfly; halving it saves about 8-12 s, DERIVED);
a per-plane highlight-plan journal across renders (owner decision: disk). For the glint layer, an
independent check of rims against detail before any further restoration choice.
