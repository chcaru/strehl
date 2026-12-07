# The owner's decisions of 2026-12-07, built

After the [night's build](../night-2026-12-07/README.md), the owner answered its open questions
(2026-12-07, about 11:00):

> 1. warm-up should be configurable with the tradeoff (information) shown about the effect.
>    continuous slider preferred.
> 2. f/8 looks good as the default. the dropdown looked broken though (smooshed width-wise), so
>    fix that. not sure if there are ever cases when f/8 or some other aperature would be better
>    -- would be good for calibration to auto select correctly based on all this.
> 3.1. [focus-creep compensation] if it's worth it and gives an image quality improvement, yes.
> 3.2. [a warm-up that keeps shooting] no -- nothing that cossts shutter wear. it sounds like the
>      live preview is sufficient -- this is great.
> 3.3. [measuring the aperture offset at calibration] if it's worth it and gives an image quality
>      improvement, yes.
> 3.4. [GS4, the faint grey discs] if it's worth it and gives an image quality improvement, yes.

Standing rules carried from the night: defaults on when the cost is within 5 % (owner: up to
15 %, aim lower; more needs the owner's sign-off); commit and push incrementally; clean up;
rig use only late at night when the household is asleep; no timings while the owner games;
**no feature may spend shutter actuations on frames that are not kept** (3.2).

## Lanes

| Lane | Items | Record |
| --- | --- | --- |
| ui | 1 the warm-up as a continuous slider with its trade-off shown; 2 the aperture picker's width | [ui.md](ui.md) |
| aperture | 2 f/8 as the default and calibration choosing the aperture; 3.3 the offset measured at calibration, as a by-product if the choice's measurement yields it | [aperture.md](aperture.md) |
| gs4 | 3.4 the specular plan's GS4 veil subtraction: its gate first (the veil between beads against the through-focus minimum; under 10 % of the body level ends it) | [gs4.md](gs4.md) |
| ratio | found by the gs4 lane: the butterfly's render log reads a highlight ratio of about 24 where the frames read 10 and 100; a log artefact or a mis-scaling | [ratio.md](ratio.md) |
| root | 3.1 focus-creep compensation: is it worth it; 3.2 recorded; integration, installs | this file |

## Root: 3.1, focus-creep compensation is not worth it (not built)

The night's rig lane measured best focus creeping about 0.27 units a minute, not settled at 40
minutes ([rig.md](../night-2026-12-07/rig.md); +13.1 units in 40 minutes while capturing, +14.4
idle). Compensating it means adding `rate x elapsed` to each plane's commanded position. Where
could the creep cost image quality?

- **Plane spacing.** Over a 19-minute f/8 stack of 99 planes (1155 s) the creep is about 5
  units, 0.05 a plane: the planes sit 8.05 units apart instead of 8 (0.6 %). The worst distance
  from a depth to its nearest plane grows from 4.00 to 4.03 units. Even on the finest band (its
  through-focus peak about 17 units wide; the specular plan's level widths, 3.5 frames at the
  scarab's 5-unit step), that is 0.864 against 0.862 of the peak at the worst depth (DERIVED,
  Gaussian peak). Nothing to see.
- **Retakes.** A retake is taken within seconds of its plane, not at the stack's end. In the
  owner's f/5.6 butterfly stack, 8 retakes were asked 14-50 s after their plane's first focus
  move, and on the green scarab 8 were asked 18-31 s after: at most 0.3 unit of creep (MEASURED
  from `events.jsonl`, `retake_intent` against the plane's first `focus_complete`,
  `D:\StrehlCaptures\stack-1796590004308-2293` and `stack-1796268703331-23913`).
- **The stack's ends.** The whole set moves against the subject by about 5 units by the last
  plane. A calibrated range carries two survey intervals of margin beyond the half-height
  crossings (`crates/strehl-capture/src/bounds.rs`), far more than 5 units, and 5 units is under
  a plane. Marks set by hand at the very last in-focus feature would lose up to about 5 units at
  the far end, which the last plane's own peak still covers at 0.95 of the 0.06-0.15 band's
  height (peak about 69 units wide, DERIVED).
- **The model's own error is as large as the effect.** The rate was 0.27-0.35 units a minute in
  the arms (on a night the heater was off and the room cooled from 21 to 19.5 C), and 0.15 a
  minute on the middle sentinel 41-60 minutes after switch-on. The lens's own move-to-move
  scatter is about +-1.5 units a plane (the sentinels: plane 98 re-shot after 36 s read 0.6 px
  and -18 ppm). A compensation built on a rate known to a factor of two corrects about half of a
  shift that is already smaller than the lens's scatter over a third of the stack.

Verdict: **no image quality to gain on this rig; not built** (ARGUED from the numbers above, all
MEASURED or DERIVED as marked). It would matter for a much finer step (planes under about 3
units apart) or a stack hours long; the night's walk law and the warm-up rule are where the
drift is handled.

## Root: 3.2, recorded

No warm-up by shooting, and no feature that spends shutter actuations on frames that are not
kept. A camera that is only on, with the host's live view running, warms nearly as a capturing
one does (rig lane).

Protocols are the night's ([README](../night-2026-12-07/README.md#protocols-every-lane-follows)),
with paths moved: worktrees `C:\strehl-wt\<lane>` on branch `day/<lane>`, scratch
`C:\strehl-scratch\day\<lane>`, locks `C:\strehl-scratch\day\locks\` (`host-quiet.lock`: at most
30 minutes, then at least 25 minutes free; `rig.lock`: granted by the root, not before 03:00).
The owner lifted the 03:00 rule for the aperture lane's test calibration ("you can probably do
a test calibration run right now"); it ran 14:06-14:21 without the thermostat.

## Outcome

| Lane | Result | Default |
| --- | --- | --- |
| ui | warm-up slider per mode (Drift 1 to 0.05 px/min, By hand 1 to 45 min) showing wait, drift then and walk to come; picker lists as wide as their field (they had been laid out about 38 px wide, one character a line) | shipped default kept (drift under 0.2 px/min) |
| aperture | `strehl aperture-check`; calibration works at f/8 and compares f/5.6 and f/11 on the subject; on the rig the pass chose f/8 as the direct sweeps did (f/8 1.37x f/5.6's fine detail, f/11 a tie); +52.5 s a calibration; ShutterCount stays 2 (the camera shoots electronically) | f/8; the compare on |
| 3.3 | the offset is measured by each compare and used inside the pass; storing it gains about 0.2 % (DERIVED), so it is not stored | n/a |
| gs4 | gate failed: the veil between beads is 0-4.6 % of the body (under 10 %); the visible faint discs are in the single frame at the glint's own focus (lens halo and the lit bead, ARGUED) | nothing built |
| ratio | the logged 24 was the ladder's stored multiplier; the log now gives 10 and 100; masters unchanged | n/a |
| root | 3.1 not worth it (above); 3.2 recorded | nothing built |

Installed: `desktop-e131c4b9426028a2` (source 4871e95f3); the receiver restarted from it and
listens on 8789. The Pi host is unchanged (no deploy needed).
