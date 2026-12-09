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

## Outcome (root, 2026-12-09 ~12:10)

| Lane | Result | Default |
| --- | --- | --- |
| outline | Root cause: the Pi host kept the plan's subject outline until a new plan; rig scripts started M1/E1 without one, and no reader checked it. Fixed on host, engine and desktop: an outline drawn more than 2000 focus units outside the capture's planes is dropped (56 outlined captures surveyed by the review: 32 refused, all from another framing; none of their own). A parentless rig folder no longer files under the selected subject. Correct captures byte-identical. | on (a correctness fix) |
| highlights | A: the hand-over gate works as designed (>= 400 sites, own companion); the report now says which planes were gated. B: `STREHL_RESTORE_CLIP=step` restores E1 arm B (was refused on 200/200 tiles). C: `STREHL_TONE_PIN=step` returned to `base` by the root (bbd3717c9): the review's planted sheen moves white +3.06 stops and, with the outline fix, `step` no longer changes E1. | B on; C off |
| gather | `keys-1.0-glint` removes keys-1.0's glint rings but loses B3 on the scarab (-3.7 % at matched noise). Stopped; branch `fix2/gather`. | off |
| razor | Real colour in the light (each single exposure has it; consistent across time, ISO, focus; rises with f-number); restoration adds about 10 % chroma. No pipeline fix. | - |
| review | [review.md](review.md): A, outline ship as is; B with conditions (a second subject before bases are raised; per-rung noise variance); C condition led to the root's revert; razor confirmed. | - |

**Rule-51 timing of `STREHL_RESTORE_CLIP` (MEASURED,
[root/quiet_slot_clip.py](root/quiet_slot_clip.py), [root/results/quiet.jsonl](root/results/quiet.jsonl)).**
Package build of main 0baee2293 (`strehl-cli.exe` of desktop-39abbbac2b1bdffb), s650
(`D:\StrehlCaptures\stack-1796516720085-650`, four-shot with highlight groups, where `step` does not
fire), desktop environment, `STREHL_FOLD_TRACE=1`, interleaved, medians of 3 after one warm-up, host
quiet (no Wow.exe, no cargo, about 49 GB free): GPU fold base 21.37 s, step 21.64 s (+1.3 %; one step
run at 27.2 s, the others 21.1-21.6); CPU fold base 155.46 s, step 157.06 s (+1.0 %). master.tiff
identical in every arm (`b409bcde0e0d8cb5...`). Within the 5 % rule; the outline check is a few
comparisons per render and was not timed separately.

**Installed** desktop-39abbbac2b1bdffb (source 0baee2293) at about 12:05; receiver restarted, listening
on 8789. **Not deployed:** the Pi host's half of the outline fix (restarting the controller clears its
in-memory plan, error correction and managed power, and restoring them needs the camera on); the engine
and desktop already refuse stale outlines on read. Open: the review's conditions on B, a desktop line
for the host's `subject_left_out` event, per-rung noise variance in the fold, diffraction vs thin film
on the razor (an optional capture).
