# The haze rule from size 1

> **Status, 2026-12-24: a switch for one photograph's recipe, chosen by looking. Off by default, never a default or a
> control.** On two kept windows, folded by the engine itself, the rule holds 132 of 204 lost cells instead of 86 on the
> black jewel beetle, and 116 of 466 instead of 58 on the green scarab, and foreign light falls on both. **It is not a
> gain on every subject: read the next section first.** The black ground stays, and so do the flat green discs in the
> beetle's pits. Noise grows in calm places, by 8 % at the median on the beetle and up to 1.35 times. No whole picture
> was rendered and nothing is timed. Reviewed: fit to merge behind its switch (`reviews/qf-hazefine.md`,
> on the branch `impl/qf-review-hazefine` until it is merged).

Lane `impl/qf-hazefine`, from main `7ebb6dfef`. The rule is [qf-hazerule.md](qf-hazerule.md), its contrast floor
[qf-hazefloor.md](qf-hazefloor.md). The idea is part 1 of the pit-floor lane's proposal, and the measures are its
review's ([reviews/qf-pitfloor.md](reviews/qf-pitfloor.md)). The pass lines were committed before any fold
([expected-before-running.txt](qf-hazefine/expected-before-running.txt), `1ba7263f1`).

Figures are MEASURED on the engine's folds of the two windows unless marked. They are read on the merged planes, before
the glint layer, the restoration and Develop.

## Before you turn it on

The figures of this section are the reviewer's, MEASURED. This lane folded only the last two windows of the table.

| Subject | Foreign light in judged cells, size 2 to size 1, % of px | Cells worse, better | Lost cells held |
| --- | --- | --- | --- |
| Dragonfly, large window | 0.675 to **0.709** | 34, 36 | 277 to 322 of 772 |
| Dragonfly, small window | 0.499 to **0.523** | 6, 4 | 17 to 23 of 104 |
| Weevil, close | 0.064 to **0.150** | 11, 0 | |
| Weevil | 0.030 to 0.031 | 0, 0 | |
| Black jewel beetle | 1.36 to 0.67 | 5, 85 | 86 to 132 of 204 |
| Green scarab | 0.70 to 0.59 | 11, 20 | 58 to 116 of 466 |

- **The dragonfly and the close weevil get a little more foreign light.** On the dragonfly the rise lies inside its error
  bars, and more lost cells are held. On the close weevil it does not, and no cell gets better. The amounts are small: at
  most a trace of haze between the scales is seen.
- **On the scarab the gain is at the glints only.** They get tighter. Its plain skin does not gain: foreign light there
  goes from 0.85 to 0.91 % (inside its error bars). On the beetle plain skin gains too, from 0.87 to 0.65 %.
- **So look.** Make the same place with 2 and with 1, and compare at full size. It is meant for a dark, shiny animal
  with flat green patches or a lost grain beside bright rims.
- More lost cells held is no proof by itself: the count rises on every window, also where foreign light rises.

**In a recipe**, the haze rule from size 1 is these two lines, and the second is refused by the engine without the first:

```toml
[merge]
haze = "relative-contrast"
haze_from = "1"
```

The register ([`switches.toml`](../../crates/strehl-cli/src/switches.toml)) has it as `haze_from`, stage *merge*, NOT
CLEARED and NOT TIMED. A picture made with it carries both marks and its debts.

## The switch

`STREHL_PYRAMID_COARSE_EVIDENCE_FINEST` is `1` or `2`: the finest size at which the rule acts. Unset, it is 2, the
constant of before. Without `STREHL_PYRAMID_COARSE_EVIDENCE` it is refused, and so is any other number. At 1 the
evidence of size 0 is used at size 1 as it stands there, before it is brought down to size 2. The choice at sizes 2
and up is the same as without the switch, bit for bit (VERIFIED by a test of the core).

On the card, size 1 takes much more room than size 2, so the slots of the second half of a stack no longer fit the
workspace in one go when the halves are joined. They are now joined in parts. For a whole four-shot render the slots of
size 1 take about 1.4 GB in each of the two accumulators, 2.7 GB in all (DERIVED from the layout, and from
the 174 MB more that the beetle's window takes; no whole render was made).

## The pass lines

| Line | Beetle | Scarab | Result |
| --- | --- | --- | --- |
| 1. Unset gives today's bytes: off, `relative`, `relative-contrast`; card and processor | equal to main's program in 6 of 6 folds | equal in 6 of 6 | PASS |
| 2. Card and processor agree with the new switch | 0 of 11,725,344 values differ | 0 of 10,821,600 | PASS |
| 3. Foreign light over all skin not higher | 1.36 to 0.67 % | 0.70 to 0.59 % | PASS |
| 4. The ground's mean within 0.1 DN, from the outline to 150 px | 0.003, 0.000 and 0.000 DN in the three rings | 0.0000 DN, read by the review | PASS |
| 5. More lost cells held | 86 to 132 of 204 | 58 to 116 of 466 | PASS |

**Line 1.** Main's program was built from the same tree with main's `crates`, and both programs folded the same
windows ([folds.txt](qf-hazefine/tables/folds.txt)). `2` written out gives the same bytes as unset. This is shown on the
two windows only: no whole render was allowed to this lane.

**Line 2.** The made stacks agree too: two with size 1 in the device's self-test, more in the fold tests, and 6 to 18
of the drawn ones in each run of the fuzz test. Four broken versions of the new device code were built, and the self-test
refuses each one ([broken.txt](qf-hazefine/tables/broken.txt)).

**Line 3.** The table gives the review's measure, over its judged cells. Over every pixel of skin, judged or not, foreign
light falls from 1.69 to 1.04 % on the beetle and from 0.55 to 0.44 % on the scarab
([skin.txt](qf-hazefine/tables/skin.txt)). A haze of 2 % added on purpose raises all four figures.

**Line 4.** The outline is the review's, drawn from fine detail and not from a light level. The rings are 0 to 20, 20 to
60 and 60 to 150 px ([ground.txt](qf-hazefine/tables/ground.txt)). Half a DN added on purpose reads as 0.500 in each.
This lane had no outline for the scarab. The
review drew one: 13 to 16 % of the window is ground, and its mean moves by 0.0000 DN in every ring.

**Line 5.** The old folds give the review's own figures back, 86 and 58. The review's replay had expected 132 and 121
([judge.txt](qf-hazefine/tables/judge.txt)).

## Noise

Every kept plane got its own noise once more, the engine folded both, and the difference is the noise
([noise.txt](qf-hazefine/tables/noise.txt)). From size 1 against the rule of today:

| Cells of 96 px | Beetle: median, 90 %, most | Scarab: median, 90 %, most |
| --- | --- | --- |
| the ten calmest | 1.08, 1.22, **1.35** | 1.00, 1.05, **1.33** |
| the ten busiest | 1.00, 1.02, 1.02 | 1.01, 1.01, 1.03 |
| every judged one, 254 and 193 | 1.02, 1.16, 1.64 | 1.01, 1.10, 1.43 |

So the price is real and lies in few places. It is near the 1.39 that the pit-floor lane saw, and it comes on top of the
rule's own: on the beetle's calm cells the rule already has 1.10 times the noise of today's default. This has no pass
line. I guessed under 1.2 for the calm cells, which is wrong for the worst one on each subject.

## By eye

![The beetle's lot, rows 1 to 6](qf-hazefine/crops/blind-beetle-1.png)

Twelve places a subject were drawn by lot and shown without names:
[beetle 1](qf-hazefine/crops/blind-beetle-1.png), [beetle 2](qf-hazefine/crops/blind-beetle-2.png),
[scarab 1](qf-hazefine/crops/blind-scarab-1.png), [scarab 2](qf-hazefine/crops/blind-scarab-2.png). Left and right are
old and new in an order drawn by lot, and the third column is the cell's sharp captured plane. The key is
`qf-hazefine/crops/blind-key.json`. **A reviewer should not read the rest of this section before looking.** Half of the
places come from all judged cells, half from the cells where the two folds differ.

I wrote [what I saw](qf-hazefine/tables/blind-verdict.txt) before I opened the key. In 17 of the 24 places I saw no
difference. In the other seven I preferred one side, and each time it was the new one: three on the beetle, where a flat
green patch or smear goes, and four on the scarab, where a swollen glint becomes tighter. I knew what the change is meant
to do. The reviewer looked without knowing which side was which: the new one better at 9 places, the old one at 1,
weakly, and 14 alike. All six of the sure choices were the new side.

**The flat green discs do not change.** The disc in pit P2, the upper disc in P1 and the round one in pit i are as they
were ([discs.png](qf-hazefine/crops/discs.png): today, the rule, from size 1, the plane). Round them a little more grain
comes back, and the false red line on the bright edge beside P2 is gone.

**Where it is worse.** Foreign light grows by over 2 % of a cell's pixels in 5 judged cells of the beetle and shrinks in 85.
On the scarab it grows in 11 and shrinks in 20. The four worst of each are in
[worst.png](qf-hazefine/crops/worst.png). They show patches that the rule had already, a little larger or brighter. I saw
no new kind of fault.

## Not shown

- No whole picture: not its bytes, not its memory, not the finished look after the glint layer, restoration and Develop.
- Line 3 as a general truth: it holds on the two named windows, not on every subject (above).
- The windows were filled by another build, so each fold is for a look only.
- What would mend the rest: 350 of the scarab's 466 lost cells are still not held.
- Nothing is timed.

## Checks

`strehl-core`: all pass (994, and 218 in the other suites). `strehl-gpu`: 11 on the host, and the self-test, the two rule
tests of `fold` and the two of `relative-evidence-fuzz` on the card. `strehl-cli`: the 34 tests of windows, keys and
switches; its other tests, the byte freeze among them, were not run. Each suite compiled the edited code first. The
programs: main's `ee7fb56154b9d249`, this lane's `bcc17d6a86a6b265`, from the crates of `ed7d9e815`.

**After main `238a7d860` was merged in** (the recipe of one photograph and the shelf), with the program
`97860ca00e2b4ff0`, all MEASURED:

- **Unset bytes once more**, on the beetle's window (key `e8327911bbe7`; another lane's copy, for the owner of the
  first had tidied it away): off, `relative` and `relative-contrast` give the same bytes as the program of main
  `7ebb6dfef`, on the card and on the processor. The merge brought no change to `strehl-core` or `strehl-gpu`. Size 1
  gives the bytes that were judged above ([folds-merged.txt](qf-hazefine/tables/folds-merged.txt)).
- `strehl-core` passes as before, and so do the host and card tests of `strehl-gpu` named above.
- `strehl-cli`, all library tests, with both capture folders named and absent: 819 pass and 13 fail. The 13 are those
  known to fail on main: 2 in `gatefloor`, 5 in `joint_pupil_bridge`, 6 in `noise_pupil_bridge`. The register's own tests
  pass, and one new one holds the word `haze_from` and its marks.
- The driver's 20 checks pass, and the driver and the engine now agree on 159 switches.
- The engine's `--recipe-check` takes the switches of the recipe below on a made-up stack, and refuses it without
  its `haze` line.
- Clippy and the formatter say nothing about a line of this lane. In shared files both have remarks, as on main.

## The whole render that is owed

[black-jewel-beetle-size-1.recipe.toml](qf-hazefine/black-jewel-beetle-size-1.recipe.toml) is the best master's recipe
of 2026-12-24 with the one line `haze_from = "1"` more. It has not run. One command makes it, and it refuses to start
with less than 38 GB of commit room:

```
python -B experiments/quality-fixes-2026-12-18/qf-hazefine/scripts/whole-render.py <strehl program>
```

Scripts are in `qf-hazefine/scripts/`. `judge.py` is written by `build-judge.py` from the review's `hold.py`, its measure
word for word. The scripts read other lanes' windows, replay and outline on G: and write only to this lane's folder.
