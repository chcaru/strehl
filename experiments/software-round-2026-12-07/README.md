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
| review | An independent review of the defaults shipped 2026-12-06 and 2026-12-07 (site lift, green-pair lift, GS3 glint layer, Q13 device group checks, the aperture compare, the warm-up law), reading the code and data, not the lanes' conclusions. | [review.md](review.md) |

Rules as before: defaults on within 5 % of cost (owner: up to 15 %, aim lower); no timings
while the owner games; commit and push incrementally; clean up; no rig contact in this round.
Protocols: the night's ([README](../night-2026-12-07/README.md#protocols-every-lane-follows)),
with worktrees `C:\strehl-wt\<lane>` on `sw/<lane>`, scratch `C:\strehl-scratch\sw\<lane>`,
locks `C:\strehl-scratch\sw\locks\` (`host-quiet.lock` at most 30 minutes, then at least 25
minutes free).
