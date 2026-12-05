# The exposure ladder and more from the four-shot path (2026-12-04)

The owner asked to "work on exposure ladder and more from the four-shot path" (survey
`docs/proposals/2026-11-improvement-opportunities.md`, items N13 to N16 and section 4.4).
This is the record: what was built, what each part rests on, and what is owed. Labels as
in `AGENTS.md`. Author-run; nothing here has had independent review.

Stacks as in `experiments/timings-2026-11-29`: **s29** `stack-1795947971615-23060`
(2026-11-29 wing, 216 planes, error correction off), **s28** `stack-1795860804269-14989`
(2026-11-28 wing, 216 planes, retakes taken), **s26** `stack-1795713444768-14989` (2026-11-26
dragonfly, 151 planes), **z** `stack-1795433406862-8651` (188 four-shot planes, no highlight
group). Engines (release builds, `STREHL_BUILD_ID` as named): **ref** = `f6e4b9eb4`
(origin/main before this round, `ladder-ref`); **l1** = this round's engine as first built;
**l2** = l1 plus the reference tiles' early exit; **l3** = l2 with a field cap (dropped,
below); **l4** = the committed engine (l2, rebuilt highlight groups placed without fields,
their weight in the fusion report). Arms: `run-arms.py` (`time-arm.py`, desktop-shaped
render, warm cache per stack, the bench lock, a quiet-CPU wait, decoded-array hashes of the
photograph and master); every arm in `arms.jsonl`. The l3 arms ran while a build compiled
(host load 10-32 %): their times are not evidence, their pixels are.

**The rig was off for this session** (the Pi at 10.0.0.178 answered neither ping nor its
API): nothing here was captured. The ladder's capture side is VERIFIED on the host's
simulator and unit tests only. See Owed.

## The four-shot path

### 1. Slips the assembly rebuilds are not retaken

`pixel_shift_cmd::assembly_rebuilds`: a refused group whose only fault is a shot that slipped
by a whole photosite, every member placed by its whole-frame fit (`measured_assembly::placeable`,
the assembly's own test), levels agreeing, margins enough and no local disagreement the
witness can see. `strehl follow` (the capture's checker) and `strehl pixel-shift --json`
(Calibrate's proof) say `rebuilt: true` and `retake: false` for such a base group when
`STREHL_PIXEL_SHIFT_ASSEMBLY` rebuilds refused groups (`refused`, the default, or `measured`;
not the placebo or `gated`). A slipped group has no witness (its pairs do not share a
lattice), so motion inside a slipped member is not seen at capture; the assembly's robustness
weight refuses that member in the tiles where it moved.

MEASURED, s28 (`strehl pixel-shift --all-groups`, l1): of 279 base tries, 206 passed; of the
67 that asked for a retake under the old rule, **42 were slips the assembly rebuilds** and are
not retaken now (20 local disagreements and 5 other faults still are; 6 failed on the
backdrop only). At about 10.2 s a retake (MEASURED 2026-11-21) that is about 7 minutes of that
48-minute capture. Unit test: `a_slip_the_assembly_rebuilds_needs_no_retake` (a clean slip
is rebuilt; a member past the search window, a level change, local motion the witness reads,
the placebo and `gated` are not).

The desktop: a `rebuilt` line is its own verdict (`Verdict::Rebuilt`): its row reads "Rebuilt
where the shots landed", it is not a failure, not one shot, not offered for a retake, and the
end summary says how many slipped and were rebuilt. The Stack station's "Four-shot planes"
check reads the engine's "assembled from measured positions" lines, so a refused plane the
engine rebuilt counts as four shots ("N of them rebuilt from where their shots landed").
Tests: `a_rebuilt_slip_is_four_shots_not_one`, `the_four_shot_check_counts_planes_from_one_shot`,
`four_shot_demotions_are_counted_from_the_log`.

### 2. Refused highlight groups rebuilt

A highlight group its gate refused was used as its member 1 alone (a demosaiced single shot
at the glints). It is now rebuilt from where its members were measured, as a refused base
group is (`highlight_fusion::rebuild_companion`: the same `assemble_group`), under the same
switch, placed by the members' whole-frame fits without placement fields (below).

| Stack (main pass) | Frames using a refused highlight group's member 1 | Frames with it rebuilt | Frames fused |
| --- | --- | --- | --- |
| s28 | 76 (ref) / 0 | 0 / 86 | 170 / 180 |
| s29 | 52 / 0 | 0 / 58 | 120 / 126 |
| s26 | 4 / 0 | 0 / 4 | 151 / 151 |

(MEASURED, the renders' `highlights` summaries.) More frames fuse: a rebuilt group's shift
against its base measures where its member 1's did not. Output changes only where a highlight
group was refused: z (none) gives the reference's file (`c4830410bf8ccdff` / `bd0f2c5537d81fac`),
and with `STREHL_PIXEL_SHIFT_ASSEMBLY=gated` s28 gives the recorded gated file
(`85d1b0bd8cea8707` / `a46ba0a25175f2b5`). GPU and CPU fold give the same file (l1, l3, l4).

What it does (`companion-crops.py`: the eight 256 px tiles of the s28 masters with the largest
luminance difference, reference left, l1 right, one asinh transform per tile from the
reference tile's p99.5; `crops-s28/` not kept): luminance high-pass energy 3-17 % lower in 7 of
8 tiles, chroma high-pass 5-20 % higher in 7 of 8. By eye (UNVERIFIED beyond that look): the
reference's bright bands have the stair-stepped, blocky texture of a single demosaiced shot;
the rebuilt ones render the same structure finer and cleaner (most visibly the yellow-green
glint of tile 4 and the cyan band of tile 0).

**Fields.** The base groups' placement fields on s29 reach 0.23 px at a corner at the median
and 0.57 px at the 90th percentile; the highlight groups' 0.96 and 1.78 (`field-sizes.py` on
the group journal): taken seconds apart on the same rig, so the highlight groups' are read
from noise (their tiles are mostly dark). Placed by fields against without
(`STREHL_HIGHLIGHT_REBUILD_FIELDS=measure`, diagnostic; `companion-weights.py` on the fusion
report's new `companion_weight`, the placed members' mean robustness weight): s29 0.9788
against 0.9779 (median, 58 frames; higher with fields on 32, lower on 22), s28 0.9825 against
0.9827 (86; 22 higher, 30 lower). No difference; measuring them cost 15 s on s29 (96.4 against
81.0 s): rebuilt highlight groups are placed without fields.

**A field cap, tried and dropped.** Six base members on s29 carry fields of 2.7-5.0 px at a
corner beside members of their group under 0.6 px. A 1.5 px cap changed one placed member
(frame 32's, 2.67 px): its robustness weight fell from 0.81 to 0.78 without its field (l3's
log). The field fitted it better; no cap.

**The restoration's reference tiles skip a companion they cannot use.** A CPU consumer of a
few bands whose sites reach no bright tile of the base group now leaves the companion
unloaded (`bright_spans`, the blend's own test, moved out of `apply_planes` unchanged): exactly
what the blend would leave. Without it each reference frame loaded, decoded and rebuilt its
companion again. VERIFIED: `STREHL_REFERENCE_CHECK=1`, s28 122 and s29 115 reference frames
bit for bit against whole bands; the output files equal l1's. s28 reference tiles 16.1 to
9.9 s (ref 8.9 s).

### Cost (rule 51)

MEASURED, idle PC (other processes 6-8 % of the CPU, 1-5 % before each arm), warm cache, the
desktop-shaped later render; ref against l4 (the committed engine) unless named:

| Stack | Rebuilt highlight-group frames | GPU fold, ref | GPU fold, l4 | CPU fold, ref | CPU fold, l4 |
| --- | --- | --- | --- | --- | --- |
| s28 | 86 (43 groups) | 45.0, 42.7, 44.0, 43.1 s | 59.6, 59.0 s | 248.1 s | 276.9 s |
| s29 | 58 | 63.5, 62.7, 62.6, 63.3 s | 79.2, 79.8 s | 257.0 s | 279.4 s |
| s26 | 4 | 31.0, 32.0, 32.4 s | 32.2 s | | |
| z | 0 | 33.6 s | 33.9 s (the same file) | | |

About 0.4 s of GPU render a rebuilt highlight group (s28: +16 s for 43 groups; each frame of
its two uses the one rebuild), more than a base group's 0.3 s: a highlight group is rebuilt
at each load (the preview pass and the main pass). Where the time goes (s28 fold trace, l1
against ref): the decoders' highlight planning 197 against 76 CPU-seconds, the fold waiting for
decodes 20 against 11 s, the reference tiles 16.1 against 8.9 s before their early exit (9.9 s
after). The cost is the rebuild's own arithmetic, done again per load: it is not proportional
to the irreducible work alone, so **the owner's acceptance is asked** (the option "Rebuild
refused four-shot groups" turns it off with the base groups' rebuild; its hover text says so).
Switched off (`gated`) it costs nothing (s28 l1 gated 40.6 s, the recorded gated file).

**Later the same day:** the assembly's per-tile path was made cheaper
(`experiments/highlight-rebuild-perf-2026-12-04`). It writes the same files and takes about 2 s
less on the GPU fold:

| Stack | base (`f6e4b9eb4`) | After the change |
| --- | --- | --- |
| s28 | 43.1 s | 58.2 s |
| s29 | 62.6 s | 77.9 s |

The rest is the rebuild's own work, done again per load. **The owner accepted this cost on
2026-12-04** ("it's OK. ship it."), with the rebuild on by default.

## The exposure ladder

### N13: more than one highlight shutter

- **Plan** (`strehl_capture::model::Highlight`): `shorter` and `shortest`, up to two more
  highlight groups, each shorter than the one before, validated (timed, ordered, offered by
  the camera); omitted when absent, so older hosts and manifests read as before. Host
  capability `highlight_ladder`.
- **Host** (`worker::highlight_group`): each shutter in turn, the same plane number, the lens
  held until the last group's last exposure, the base shutter back after (also on a stop).
  Test: `a_highlight_ladder_is_taken_in_one_visit_shortest_last` (the simulator: two highlight
  groups after each base group, same focus and plane number, ladder out of order refused,
  camera back at its base shutter).
- **Engine** (`pixel_shift_cmd::highlight_ladders`, `highlight_fusion::merge_ladder`): a
  plane's highlight groups, the last of each shutter, longest first. The fold still takes one
  companion a frame (its GPU path unchanged): the shorter groups are fused into the longest
  when it is decoded. Each rung is measured against the rung before as a companion against its
  base (`measure_shift`; `fit_pair`, the shared ratio estimator with its hand-over gate), and
  every member of the longest is rewritten where its window reaches the ramp (0.75-0.90 of the
  pin, as the base's hand-over): blended toward the shorter rung's own assembled colour at the
  same scene point (Catmull-Rom), times the measured ratio, down the ladder. When the shortest
  rung's range would not fit a u16 the stored companion is divided by a scale above black; the
  ratio the fusion measures carries it, the variance is computed at ratio / scale (exact for
  the longest rung's samples; a shorter rung's is underestimated by the rungs' ratio, ARGUED
  harmless at glints), the writer's headroom is the shortest rung's pin. A rung that cannot be
  measured ends the ladder there, said in the summary. `STREHL_HIGHLIGHT_LADDER=off` uses each
  plane's last highlight group alone, as before. A plane with one highlight shutter is the
  same either way (s26, s28, s29 are).
- VERIFIED on known truth (`a_shorter_rung_restores_what_the_longest_pinned`: a textured body
  with Gaussian glints to 16x its level, the injected model's noise, the shorter rung a quarter
  of the exposure and shifted (0.4, -0.3) px): ratio 4 and shift read back; the pinned sites'
  median error against the truth 25 % in the longest rung, **0.8 % fused**; every site far
  from a glint bit for bit; a sixteen-times-shorter rung scales the stored companion; a rung
  that cannot be read leaves the companion untouched.

### N15: the ladder chosen from the survey

`strehl survey`'s advice gains `ladder` (`ladder_advice`): every confirmed highlight site of
the census (radiance in the long frame's full scale), read in a ladder by the longest shutter
under whose exposure it stays below the fusion's hand-over, at that exposure's single-sample
signal-to-noise under the survey's own noise model. Middle shutters (offered, between the base
and the highlight pass's short shutter) are added one at a time while each brings at least 200
sites a plane and half of those left over a floor of 50; at most two. It reports the sites a
plane under the floor and their median signal-to-noise with one short shutter and with the
ladder, and a histogram of the highlight sites by stops over the base's full scale. Test:
`a_broad_band_over_the_clip_gets_a_middle_shutter` (a broad band 0.4-2.4x and five glints at
30x: a middle shutter, ordered, below-floor sites more than halved, median signal-to-noise
up); five glints alone get none (`census_of_glints`).

The desktop: "Exposure ladder" is offered among the calibration's choices (and suggested in
the highlight pass's place) when the survey found one and the host takes it, with the
histogram drawn under it (quarter-stop bars, the stretch each shutter reads banded beneath);
the calibration's fill uses it. The plan's highlight row has a Ladder control (one, two or
three shutters, each shorter one with its own picker) and the cost of every group. Tests:
`the_calibrations_advice_is_offered_three_ways` (an older host is not offered it),
`a_pass_fills_only_what_the_owner_has_not_set`.

### N16: a shorter group where the shortest still pins

`Highlight.react` (on by default from the desktop where the host takes it; "Still clipped:
Shorter group / Leave" in the highlight row): with error correction, each plane's shortest
highlight group's check is awaited; where it still has 64 or more pinned sites the host takes
one more highlight group about two stops shorter (from the camera's list), between planes,
through the approach as a retake is, once a plane; the ladder fuses it as the shortest rung.
The desktop relays a highlight group's check as its group's own verdict with its tier and
pinned count (the receiver refused a batch carrying a tier name as a verdict, with the base
verdicts in it; no capture shows it having happened); the receiver keeps them. Tests:
`a_still_pinned_highlight_group_gets_a_shorter_one` (host),
`a_highlight_line_is_relayed_as_its_groups_check` (desktop).

### N14: a long tier for the body. Not built

ARGUED: the body needs the long rung on every plane (one borrowed from the next plane brings
another focus into the body's detail), at 4-8 times the base exposure: at the advised 1 s base,
16-32 s more a four-shot plane, roughly tripling a 216-plane capture. The survey names light
(R1 flash, R3 more light) as the same lever at a fraction of the time. The engine's general
ladder could take a longer rung later; not without the owner's choice of that cost.

## Owed

- **The rig.** A calibration with the ladder advice on a real survey; a short stack with a
  two- or three-shutter ladder and the reaction on; its render with the ladder against
  `STREHL_HIGHLIGHT_LADDER=off`, rule 51's arms on it, and the noise of the sites just over
  the base's clip each way. Then install the Pi host (the ladder, the reaction) and the
  desktop (receiver, plan controls).
- An instrument for the rebuilt highlight groups beyond the crops (a half-stack read on glint
  tiles).
- Independent review.

## Files

`run-arms.py` (the arms), `companion-crops.py`, `companion-weights.py`, `field-sizes.py`,
`arms.jsonl`.
