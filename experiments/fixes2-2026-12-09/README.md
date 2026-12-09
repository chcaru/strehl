# Fix round 2 of 2026-12-09

Owner, 2026-12-09 morning, on the list of next steps (after 8e134ecef): "1. yes fix these.
4. yes. 6. yes."

1. The three bugs the M1 and E1 stacks exposed ([e1m1.md](../fixes-2026-12-09/e1m1.md) section 3
   and "Recommendation"):
   - tone read the subject outline of an earlier session (the butterfly's) on M1 and E1, and the
     desktop files the PLA stack under the butterfly;
   - two planes whose hand-over medians lie outside the fusion's own +-0.03 gate (0.943, 1.041)
     were fused;
   - with the base clipping part of the body (E1 arm B) restoration refuses every tile (its
     near-clip test counts the base's range, not the fused one) and tone sets 37 % of the subject
     aside as highlights and moves white +2.15 stops.
4. A gather that is sharper than Catmull-Rom away from glints and Catmull-Rom beside them
   ([gather.md](../fixes-2026-12-09/gather.md): keys-1.0 keeps about 7 % more B3 detail at matched
   noise on the butterfly, but dark holes beside glints rise 17x and B2 at matched ground noise
   falls about 8 %).
6. The rainbow streaks on the razor bevel of M1: real diffraction from the grind marks, or a
   colour artefact of the pipeline.

| Lane | Ledger row | Record |
| --- | --- | --- |
| outline | fix2-outline-2026-12-09 | [outline.md](outline.md), [outline/](outline/) |
| highlights | fix2-highlights-2026-12-09 | [highlights.md](highlights.md), [highlights/](highlights/) |
| gather | fix2-gather-2026-12-09 | [gather.md](gather.md), [gather/](gather/) |
| razor | fix2-razor-2026-12-09 | [razor.md](razor.md), [razor/](razor/) |
| review | fix2-review-2026-12-09 | [review.md](review.md), [review/](review/) |
| root | fix2-root-2026-12-09 | this file, [root/](root/) |

## Protocol

As the first fix round's ([../fixes-2026-12-09/README.md](../fixes-2026-12-09/README.md)
"Protocol (every lane)"): locks in `C:\strehl-scratch\sw\locks\` (render.lock for every render,
host-quiet.lock for timings, rig.lock while the camera captures), worktrees
`C:\strehl-wt\<lane>` on branch `fix2/<lane>`, CARGO_TARGET_DIR in `C:\strehl-scratch\sw\fix2-<lane>`,
owner-facing crops in `C:\strehl-scratch\sw\shared\fix2-<lane>`. A change that moves pixels of a
stack that does not have the bug is built behind a switch and measured on at least three subjects
with controls first; a correction that only moves pixels where the bug fires may ship on the
lane's evidence and the review. Defaults move only after the review lane and the root's rule-51
timings. The owner is awake and may game in the daytime: no timings while Wow.exe runs. Rig
captures only after 02:30, by the root.
