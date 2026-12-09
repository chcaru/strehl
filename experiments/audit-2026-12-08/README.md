# Audit of 2026-12-08: where does the picture still lose?

The owner asked what comes next, image quality or speed; the root proposed an audit of where
the finished picture still falls short of what the capture holds. Owner, 2026-12-08:
"yes. deep analysis into this."

The question is a **loss budget**, measured, not another list of ideas (two surveys already
hold about 490 items: [survey 1](../../docs/proposals/2026-11-improvement-opportunities.md),
[survey 2](../../docs/proposals/2026-12-improvement-opportunities-2.md)). For each stage from
the subject to the exported file: how much detail, tone, colour or cleanliness it loses on
real stacks, in comparable units, with the controls that make the number believable, so the
next round can go after the largest loss first.

| Lane | Stage | Record |
| --- | --- | --- |
| capture | What the RAWs carry and what limits it: focus sampling against depth of field, aperture and diffraction, the lens and converter, sway and drift inside and across four-shot groups, exposure and noise at the finest bands. What the best single aligned frame holds at each spot. | [capture.md](capture.md) |
| merge | From aligned frames to the linear master: placement residuals, resampling, pixel-shift assembly, demosaic, the fold's selection and averaging, depth edges and halos, the glint layer, highlight fusion, restoration. The master's detail at each spot against the best the frames hold there. | [merge.md](merge.md) |
| finish | From the master to what the owner sees and exports: develop (tone, ground, colour, gamut knee), any sharpening or restoration, the desktop's display path, export encoding; plus a defect census at native crops (halos, banding, zipper, fringes, ghosts, seams) across subjects. | [finish.md](finish.md) |

The root folds the three into one ranked loss budget here (section "Loss budget") and
names the next round's targets. Rig captures needed by a lane are requested from the root,
who runs them on rig nights; lanes do not touch the rig, the Pi or the camera.

Rules as in the software round of 2026-12-07 (locks in `C:\strehl-scratch\sw\locks\`,
render.lock for every render, host-quiet.lock honoured before builds, tests and renders, no
timings while the owner games, capture corpora read-only, scratch cleaned up).
