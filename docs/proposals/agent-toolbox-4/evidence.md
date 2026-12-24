# Agent toolbox 4: figures, code and sources

For [the final design](../2026-12-agent-toolbox-4.md). Nothing was rendered, built or timed for it. All times
below were taken on a busy PC and are for orientation only.

## Figures

| Figure | Value | Label, and where from |
| --- | --- | --- |
| One place merged again, 131 planes, black jewel beetle | 2.1 s on the card, 5.5 s on the processor, 1.5 s of each reading | MEASURED by the window lane; load 23 to 67 % |
| That place against the whole render | 0.03 to 0.035 sensor steps at 99 % of values | MEASURED, same lane, one animal |
| A window on the green scarab, 182 planes, against its whole render, at 99 % of values | 0.035 and 0.083 sensor steps on two places; the worst values 0.1 and 0.2; none over 1 | MEASURED by the window lane, unreviewed |
| The same with the gate left out | 0.52 and 0.38 % of values over 1 sensor step, the worst 35 and 55 | MEASURED, same lane |
| Card against processor on both animals | no value differs | MEASURED, same lane |
| What a window must carry, left out one at a time, on the place itself | its corner 32 sensor steps; the coarse sizes 20; each plane's noise 4.9; the gate's thresholds 0.31, up to 35 in 0.5 % of values; pieces and halves nothing | MEASURED, same lane, one animal |
| The kept window | 3.7 GB for 131 planes; another lane kept 5.3 GB for 181 | MEASURED |
| A whole render | 46 to 57 s on a quieter PC; 108 and 121 s for the black beetle beside the window's own figures | MEASURED, several lanes |
| That beetle's master from its recipe file alone | byte for byte the master that another lane had recorded | MEASURED by the recipe lane, unreviewed |
| The pit at (3970, 3936): what the lower clamp wrote | 94 % of the pixels; 98 and 99 % in two other pits; 81 to 100 % in five | MEASURED by the lane `qf-pitfloor` in a replay; the count confirmed to the bit by its review |
| Grain kept there: today; the floor set only by near planes; the same 24 planes off | 0.47, 0.44, 0.54; 0.64, 0.66, 0.71; under 0.08 | MEASURED, same lane. A copy of one plane reads 1 |
| The same pits without the clamp | 0.08, 0.83, 0.72, and black holes to the eye | MEASURED, same lane |
| The same beside the haze switch: the switch alone; with the floor held near | 0.49, 0.54, 0.64; 0.65, 0.68, 0.76 | MEASURED, same lane, in the replay |
| The rule for pit floors, on 1,755 cells | planes within 4: 390 better, none worse, by likeness alone, which does not see blur | MEASURED by the lane `qf-pitfloor` |
| The same counted again by its review, 2,916 cells where the replay stands | likeness 533 better, 4 worse; grain kept 256 better, 32 worse. In a quarter of the blocks of the largest window the replay is not the engine's picture | MEASURED by the review, `qf-pitfloor.md` on the branch `impl/qf-review-pitfloor` |
| Lost cells where the sizes, summed before the clamp, still hold the grain | 276 of 553; in today's merge 31 of them | MEASURED, same review, on the replay |
| Grain kept with a perfect depth, the least of nine planes | Cyphogastra 0.80, black beetle 0.40 | MEASURED, same review |
| The ground of the black beetle under the haze switch | In the engine it does not rise: 60 to 150 px outside the outline the mean is 3.80 sensor steps without the switch and 3.79 with it, and the 99 % point 9.0 and 8.8, on three whole renders. The replay's 27 to 41 and 29 to 45 came from a mask of which 93 to 98 % lay on dark skin inside the animal. One subject; the last 30 px beside the outline are not measured. On the Cyphogastra in the engine 27 to 29, with a mask that was not looked at again. What brightened on the skin is part detail and part foreign light: of the old mask's pixels up by over 15 steps, 79 and 65 % are brighter than all 17 planes near them under the plain form of the switch, and 39 and 40 % under the form with a contrast floor, which the best masters carry | MEASURED by the lane, which corrects its own earlier table, and again by its review with an outline of its own: from the outline to 150 px out the ground changes by -0.03 to -0.01 steps |
| Floors still flat to the eye at full size with the haze switch | three of the places looked at; with the rule soft shape, no fine grain | the review's eye |
| The same in a made pit under a bright rim | 0.06 kept against 0.47 today; with the pit's own depth 0.93. The pit was too hard: with the numbers of a real pit of the Cyphogastra 0.59 today and 0.92 with the rule; with the black beetle's 0.56 and 0.08, though the real pit there rose from 0.38 to 0.54 | MEASURED, same lane; the real numbers by its review |
| The fine floor on twelve small real things | over a tenth of the light lost at seven | MEASURED, same lane |
| The Cyphogastra's claw, sharpest shot against the master | alike 0.97, in fine detail 0.65; a blurred shot 0.83 and 0.14; the sharp one moved by six pixels 0.42. The shots on both sides of the sharpest read 0.63 in fine detail, so slight blur is for an eye | MEASURED by lens C's review, half size, 8 bits, one shot |
| The same claw under crossed light | the hook whole and sharp in the stack and in planes 80 to 86 | MEASURED by the lane `qf-c27` (branch `impl/qf-c27`, its `crops/cyphogastra-harsh-crossed.jpg` and `crops/cyphogastra-crossed-claw.png`) |
| The plane that the fifth size of detail leans to, at that first pit | 112 under the haze switch, 139 without it; plane 114 is sharp | MEASURED by the lane `qf-pitfloor` |
| A 65 px filter over the whole picture's array | about 10 minutes to over half an hour; read at one value for 32 x 32 px it takes a moment | DERIVED by two reviewers |
| A build of a changed engine | about 5 minutes, 7 to 8 the first time, 18 GB of build folder | MEASURED by two lanes, busy PC |
| A kept layer of the whole picture | 0.36 GB at 16 bits, 0.72 GB as 32-bit numbers | DERIVED from sizes, for these masters of 60 megapixels |
| One photograph in work | three masters, six layers, four windows: about 25 GB | DERIVED |
| A true picture by Strehl's own preview, whole at 1,188 px | 0.26 s; 0.6 s with Relief. A crop at full size 1 to 9 ms | MEASURED by the third round |
| Today's quick view against the export | 4.9 codes of 255 off in the mean; one lit pixel in 100 by more than 62 | MEASURED by a review |
| One placed plane of the whole picture | 723 MB; 131 planes 95 GB, 199 planes 144 GB | DERIVED from sizes |
| A rule on the card | ready in 0.13 s; 0.45 to 0.65 s on a window; 0.5 s more on one pair of renders | MEASURED in a scratch copy |
| A small Rust library | built in 0.2 s; 0.19 to 0.21 ms for a million places | MEASURED by the first round |
| A grade in Python, at 2,250 x 3,000, a ninth of the pixels | 42 s, then 13 s after a rewrite | MEASURED by an agent of the third round |
| A master | 0.7 GB | MEASURED |
| `strehl develop` on one master | 1.9 GB of memory, 5 s | MEASURED by the dragonfly trial |
| Two captures laid on each other | what the fit leaves: 0.08 and 0.16 px rms | MEASURED by the Cyphogastra's lane |
| Ground's share of the light in the darkest quarter of two wings | 0.49 and 0.35 | MEASURED by the dragonfly trial |
| The finished Cyphogastra as merge and seven steps, laid flat | 0 pixels off; with one pane left out 19.8 % | MEASURED by lens F |
| Hunt over a finished picture: 24 planted faults | 18 found at full size, 8 at 2,400 px; steps in light 0 of 3, then 0 of 6; in a second hunt of 12 weak ones 0 | MEASURED by lens K; the finder wrote the hider |
| Real faults in that picture that its record did not name | 5: two of the merge, two of the outline, one of a cover; four by the hunt, one by the blind trial | VERIFIED by lens K's eye against the merge or the other capture |
| Covers told from captured skin, names hidden | 18 of 24 | MEASURED, same lens |
| The scarab in 48 parts, put back | 0 values differ | MEASURED, same lens |
| Scale of the crossed light in the harsh, from two eyes and a foot pad | red 2.87, 2.95, 2.92; green 2.80, 2.88, 2.82; blue 2.22, 1.93, 2.49 | MEASURED by lens J |
| Things that are matte and light on the shell | 9,214; about 36 of 48 drawn by chance were dirt | the count MEASURED, the share ARGUED: its author's eye |
| A pit's glint, bend read before and past focus | r = 0.96; with another glint about -0.1; 56 of 239 were clean enough | MEASURED, same lens |
| Every second plane only | 92 and 99 % of the finest detail kept in the worst tenth, two beetles | MEASURED, same lens |
| Glints crossing within a plane of the sharpest skin | 1 plane off at the median of 161; 6 at places by chance | MEASURED by lens I |
| A painted mask, sent back as text | 0.0005 in the mean, 0.014 at worst; 13 s to repaint at full size | MEASURED in a browser, same lens |
| Ground lit by a gain on the lanternfly's legs | 109,101 px, 79,621 after a mend, 1,789 in the plain picture | MEASURED by its trial |
| Six legs in one pose | 0.8 % drawn, 15 % moved | MEASURED by lens G |
| The picture after one step, whole, 120 megapixels | a second development, about 10 s; 1.4 GB for one float picture, 4.3 GB while three are held | DERIVED by the engine's reviewer; half of it, so 5 s, for these masters |
| One kept step at 16 bits | 0.7 GB at most at 120 megapixels, 0.36 GB for these masters; only the changed pixels are kept. All seven steps of the finished Cyphogastra together: about 0.5 GB | DERIVED, same |
| A slow Python layer over the whole picture | about 2 minutes, from 13 s at a ninth of the pixels | DERIVED, same |
| Dust dot with Relief on | 49.8 and 66.9 % of all pixels move; 0 with Relief off | MEASURED on two masters |
| Planes left out by a weight of nothing | over 1 sensor step at 2.9 % of places | MEASURED by the first round |
| Scripts in `scripts/` that nobody named | 40 of 47, in 1,763 texts of 97 lanes and reviews | MEASURED by lens B |
| Engine patches of the round that still fitted main after one to six days | 8 of 15 | MEASURED by lens B |
| The search over 28 draft cards | 16 of 21 among the first three; 5 of 21 by names alone | MEASURED once, by the cards' author |
| Smallest change that judges always saw | 4.6 codes of 255 in the mean; 1.3 to 2.6 never | MEASURED by the third round, model judges |

**A check that can fail.** A window compared at 99 % of its values, over its whole middle, let a missing gate
through. Compared on the place itself, with no value allowed over 1 sensor step, it does not. That is the check
for step S1.

**A judge that chose what it judged.** The pit lane's first "best possible" merge was picked by the same measure
that then scored it, and was withdrawn. Its five places agreed with it; 734 cells of a grid gave wins, losses
and the worst fall. Tests that had all been skipped ended with "exit 0", so a tool must say how many ran.

## The three pictures

| | Black jewel beetle, B-deep | Green scarab, A2 | Cyphogastra, C finished |
| --- | --- | --- | --- |
| Median lightness of the animal, L* | 7 | 38 | 21 |
| Change from the plain picture, in lightness only, the curve taking all it can: one curve / broad light / the rest | 23 / 28 / 49 % | 86 / 1 / 13 % | 38 / 32 / 30 % |
| Drawn, share of the animal | 0.66 % | 0.14 % | 1.27 % |
| Passed over | two lighter ones, then B, still lighter than B-deep | a computed lamp; a head lifted by hand | the plain light; the black beetle's look |

**The 24 faults that are left** (sorted by hand; DERIVED).

| Made | Count | Which |
| --- | --- | --- |
| on the stage | 8 | a cut end, a blurred lobe at the frame's edge; crusts at joints; a softer band, a violet streak, the claw, scratches, a grey film |
| by the merge | 7 | green patches, a smooth green field, flat blots in a pit, a small ladder; a crumb's blue edge, a mesh; block edges in pits |
| by Develop | 7 | a near-black shield front, a violet smudge; two bristles cut off, blotchy flash cores, a smooth fill; flat brightest facets, less spread in the mirrors |
| not known | 2 | dim patches at the forelegs; coloured points in pits |

## The register of switches

Provisional, from the lane that is building it. The engine reads 289 `STREHL_*` names: 246 are switches, 43 are
read only by tests or builds.

| Standing | Count | | Acts | Count |
| --- | --- | --- | --- | --- |
| default | 46 | | before the merge | 31 |
| cleared, but off | 0 | | in it | 84 |
| not timed | 15 | | after it | 40 |
| not cleared | 7 | | changes no pixel (threads, memory, device) | 91 |
| refused for everybody | 15 | | | |
| experiment | 72 | | | |
| machine | 91 | | | |

The engine must sort each switch into *before, in* and *after* itself, once. "This window as it was filled, and
one switch more" fails otherwise, because a fill also holds switches that act elsewhere (found by the window
lane).

## The desktop's own settings

A plain `strehl stack` is not what the desktop renders. For a four-shot stack at its usual settings the desktop
adds these to the environment (VERIFIED, `crates/strehl-ui/src/jobs.rs`, on main):

```
STREHL_PIXEL_SHIFT=remosaic
STREHL_PIXEL_SHIFT_ASSEMBLY=refused
STREHL_RESTORE_GLINTS=carry
STREHL_ALIGN_TILES=infocus
STREHL_HIGHLIGHT_SHIFT=fallback
STREHL_TONE_GROUND=key
STREHL_GROUND_REGION=robust
STREHL_DEPTH_MAP=on
STREHL_GUIDE_ALIGN=on            only when the capture has guide frames
STREHL_GPU_FOLD=auto
```

It removes every other `STREHL_*` it inherits. A photograph's own stacking settings can change each line. Use a
placement map and a cache folder of your own (`STREHL_WARPMAP`, `STREHL_CACHE_DIR`), outside every capture
folder.

## An engine of one's own, in full

- **What the recipe keeps:** the commit it began from, the change as text, and the built program by its
  fingerprint. The text alone is not enough: 7 of 15 patches no longer fitted main within six days (MEASURED).
- **On a window that another engine filled** a change of placement, decoding or noise does not show.
- **Cost:** about 5 minutes a build, 8 for the first, 18 GB while you work (MEASURED, busy PC), and one render.
  A changed merge gives a new master; a changed Develop gives its picture, and that comes in as a layer.

## The disk, 80 GB

The picture after each step does not change the 80 GB: whole it would add 0.36 GB a step for these masters, 0.7
GB at 120 megapixels, but only changed pixels are kept, and a dust step changes under 1 in 100. A second pass
does count, nearly 25 GB more (DERIVED). So 80 GB hold three photographs in work, or one of two passes and one
more. Not counted: the slow door's 56 GB while it is open, and a stack of one's own arrays, 95 GB for 131 planes
of this size.

## An older Strehl must refuse

An older Strehl does not see a new file beside a photograph and would export without the layers, in silence. A
field it does not know makes it refuse the settings with a warning (VERIFIED by the engine's reviewer,
`recipe.rs`; `edit-workspace.rs`, 574). So rule 56's way, a file of its own, is not enough. The history keeps
its own copy of the settings, since that Strehl may write over what it could not read (UNVERIFIED).

## The project rules, word for word

The owner agreed on 2026-12-24 with the readings of four rules. The reasons stand in [the
ledger](../../agents/engineering-ledger.md) as amendments of that day, under rules 1, 2, 4, 51 and 52.

**Rule 52** ties a cache to the program that filled it. Its new sentences: "A changed engine may fold a window
that another engine filled, for a look and never as a cache hit. The look names both programs, and says that
placement, decoding, noise and the gate's thresholds are the filler's. A finished picture is always one whole
render by one program, with a cache of its own."

**For `AGENTS.md`,** one more point under *Engineering invariants*, after the one on the regularized selector.
The file loads into every session, so its owner puts this in; until then it is only written here:

```
- **One photograph's recipe may step outside, marked.** The bans on an
  aligned-frame volume and on a merge by the single sharpest plane bind the
  engine that everybody gets, not one photograph's recipe
  ([rules 2](docs/agents/engineering-ledger.md#rule-2) and
  [4](docs/agents/engineering-ledger.md#rule-4)). Storage as u16 CFA is not asked
  of a stack made from arrays that a program wrote, for that stack only
  ([rule 1](docs/agents/engineering-ledger.md#rule-1)). Such a recipe may name an
  untimed switch, or an engine changed for that photograph, but never as a
  default or a control ([rule 51](docs/agents/engineering-ledger.md#rule-51)).
```

## What was looked up in the code

VERIFIED on main at `42ced7a0f`, by opening the file. Not run.

| Claim | Where |
| --- | --- |
| Undo keeps 64 states in memory and drops the oldest | `strehl-ui/src/edit-workspace.rs`, 1196 |
| Person and agent share that list, and an agent's undo takes the last step whoever made it | `strehl-ui/src/app-agent.rs`, 1 and 1030 |
| Named versions are kept on disk | `strehl-ui/src/photo-history.rs` |
| An agent can start a capture, hold, set the lamp and compact with only a check of the state's number | `strehl-ui/src/agent-interface.rs` |
| The picture an agent gets through the desktop is 64 to 1,024 px, without the word *true* or *quick* | `strehl-ui/src/agent-interface.rs`, 657 |
| Strehl can already make the export's exact pixels for a preview; the loss of the file format is not in it | `strehl-edit/src/export-preview.rs` |
| A float TIFF with the master's description line opens with every slider | `strehl-edit/src/image.rs` |
| `strehl develop` refuses to write over a file | `strehl-cli/src/develop_cmd.rs`, 295 |
| The desktop renders in a process of its own, with its own engine; another can be named at start with `--engine` | `strehl-ui/src/engine.rs`; `main.rs`, 714; `app.rs`, 424 |
| It strips every inherited `STREHL_*` | `strehl-ui/src/jobs.rs`, 1222 |
| A repaired region is refused beside the haze switch | `strehl-cli/src/merge_cmd/coarse-evidence.rs` |
| The restoration works from two half-stacks and stops without them | `strehl-cli/src/merge_cmd/optical-restore.rs`, 2348 |
| The placement map and the lens fits are not keyed on the program | `strehl-cli/src/align_cmd.rs`, 2326; `optical-cutoffs.rs` (read by a reviewer) |
| `--engine` at start also serves the capture side | `app-station-capture.rs`, `capture-tools.rs` (read by a reviewer) |
| No crate starts Python | a search, by a reviewer |
| A full render with a repaired region turns the restoration and the colour carry off for the whole picture. The desktop repairs the area alone first, and outside it the old bytes stay | `strehl-cli/src/merge_cmd/optical-restore.rs`, `colour-carry.rs` |
| A placement file holds its numbers as 64-bit patterns | `strehl-core/src/warpmap.rs` |
| Micrometres a pixel for each subject, *measured* or *entered* | `strehl-ui/src/catalog-subjects.rs` |
| A bar burnt into an export, in one of four corners | `strehl-edit/src/scale-bar.rs` |
| The Plate tool keeps quarter turns and an angle for a photograph, in a file of its own | `strehl-edit/src/plate.rs` |
| The Layers tab lists regions, repairs, notes, dust, ground and bar, each with an eye | `strehl-ui/src/develop-layers.rs` |
| `strehl session` joins several captures, in eight modes; only with the build feature `multi-stack`; refuses the haze switch | `docs/multi-stack.md`; `strehl-cli/src/session-cmd.rs`, 161 |
| Only `.arw` files and Strehl's archive are read, and only one colour pattern | `strehl-raw/src/lib.rs`, 68 and 697 |
| `relative` and `relative-contrast` are one rule, without and with a floor on contrast | `strehl-cli/src/merge_cmd/coarse-evidence.rs`, 1 |
| No stack records which way it is up before somebody has clicked the head | `strehl-raw/src/`, `strehl-ui/src/source-preview.rs` |

**Checked by running:** see the end of [what to type tonight](tonight.md).

**Taken on trust** from the records named here: every figure above, the refusal of the haze switch by a rule in
the scratch copy, and all that is said about the rig. Two reviewers drew figures by lot or opened the code for
the claims they leaned on; one figure was wrong and is mended (the size at which a grade took 42 s).

## Sources

- **Lens notes of this round:** [agency and expression](../../../experiments/agent-toolbox-4/agency.md), [the
  shelf](../../../experiments/agent-toolbox-4/shelf.md), [the best
  pictures](../../../experiments/agent-toolbox-4/pictures.md), [one
  design](../../../experiments/agent-toolbox-4/one-design.md).
- **After the owner's later notes:** [composition](../../../experiments/agent-toolbox-4/compose.md), [the
  synthetic subject](../../../experiments/agent-toolbox-4/synthetic.md), [other
  situations](../../../experiments/agent-toolbox-4/situations.md), and two trials from the text alone, [two
  wings](../../../experiments/agent-toolbox-4/trial-dragonfly.md) and [a
  butterfly](../../../experiments/agent-toolbox-4/trial-butterfly.md). Each has one author and no reviewer. Then
  four third looks at this text: *one design*, *agency* and *the engine*, as new sections of the reviews below,
  and [a second cold reader](../../../experiments/agent-toolbox-4/review-cold-2.md). Then [a third
  trial](../../../experiments/agent-toolbox-4/trial-lanternfly.md), and lenses
  [I](../../../experiments/agent-toolbox-4/invent-outputs.md),
  [J](../../../experiments/agent-toolbox-4/invent-physics.md) and
  [K](../../../experiments/agent-toolbox-4/invent-agent.md), which built things; one author each, no reviewer.
  Then six more, named at the end of [the gallery](inventions.md#second-wave); their figures stand there.
- **Reviews of this text:** [agency](../../../experiments/agent-toolbox-4/review-agency.md), [the
  shelf](../../../experiments/agent-toolbox-4/review-shelf.md), [the
  pictures](../../../experiments/agent-toolbox-4/review-pictures.md), [one
  design](../../../experiments/agent-toolbox-4/review-one.md), [the
  engine](../../../experiments/agent-toolbox-4/review-engine.md), [a cold
  reader](../../../experiments/agent-toolbox-4/review-cold.md). All six said: fit after the changes listed.
- **The two prototypes:** `window` and its `fold` on the branch `impl/tb3-window`, the recipe, the register and
  the shared driver on `impl/tb3-recipe`. They reach main with steps S1 and S2. Their pages say *provisional*.
- **The pictures and their agents:** the records of [the black
  beetle](../../../experiments/agent-develop-2026-12-24/sternocera/README.md), [the
  scarab](../../../experiments/agent-develop-2026-12-24/scarab/README.md) and [the
  Cyphogastra](../../../experiments/agent-develop-2026-12-24/cyphogastra/README.md), each with a
  `toolbox-replay.md`: the session told again in the toolbox's calls, with what was missing.
- **One look, handed on:**
  [`look-b-deep.md`](../../../experiments/agent-develop-2026-12-24/sternocera/look-b-deep.md).
- **Earlier rounds:** [one](../2026-12-agent-toolbox.md), [two](../2026-12-agent-toolbox-2.md), three in [Part
  one](../2026-12-agent-toolbox-3.md) and [Part two](../2026-12-agent-toolbox-3-part-two.md), with their notes
  in `agent-toolbox-2/` and `agent-toolbox-3/`.
- **The project's rules** by number: [the engineering ledger](../../agents/engineering-ledger.md).
- **The pit floors:** the lane `qf-pitfloor`, on its branch `impl/qf-pitfloor`, and its [review](#figures) on
  `impl/qf-review-pitfloor`: all eight claims hold, five with a change. Twenty lines of its practice went into
  the calls: the map of what wrote each pixel, the placebo, `bounds`, the grid, the walk through the planes
  before any fold, and `lost`.
