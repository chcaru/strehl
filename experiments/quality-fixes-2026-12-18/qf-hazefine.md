# The haze rule from size 1

> **Status, 2026-12-24: a small prototype behind a switch, off by default. All five pass lines hold.** On two kept
> windows, folded by the engine itself, the rule holds 132 of 204 lost cells instead of 86 on the black jewel beetle,
> and 116 of 466 instead of 58 on the green scarab. Foreign light falls on both and the black ground stays. The flat
> green discs in the beetle's pits stay too. Noise grows in calm places, by 8 % at the median
> on the beetle and up to 1.35 times. No whole picture was rendered and nothing is timed. Not
> reviewed. Not a default and not a control.

Lane `impl/qf-hazefine`, from main `7ebb6dfef`. The rule is [qf-hazerule.md](qf-hazerule.md), its contrast floor
[qf-hazefloor.md](qf-hazefloor.md). The idea is part 1 of the pit-floor lane's proposal, and the measures are its
review's ([reviews/qf-pitfloor.md](reviews/qf-pitfloor.md)). The pass lines were committed before any fold
([expected-before-running.txt](qf-hazefine/expected-before-running.txt), `1ba7263f1`).

Figures are MEASURED on the engine's folds of the two windows unless marked. They are read on the merged planes, before
the glint layer, the restoration and Develop.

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
| 4. The ground's mean within 0.1 DN, from the outline to 150 px | 0.003, 0.000 and 0.000 DN in the three rings | no ground read | PASS |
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
The scarab's window has no outline of ground that this lane could read, so the line is judged on the beetle alone.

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
to do, so an eye that does not should look as well.

**The flat green discs do not change.** The disc in pit P2, the upper disc in P1 and the round one in pit i are as they
were ([discs.png](qf-hazefine/crops/discs.png): today, the rule, from size 1, the plane). Round them a little more grain
comes back, and the false red line on the bright edge beside P2 is gone.

**Where it is worse.** Foreign light grows by over 2 % of a cell's pixels in 5 judged cells of the beetle and shrinks in 85. On
the scarab it grows in 11 and shrinks in 20. The four worst of each are in
[worst.png](qf-hazefine/crops/worst.png). They show patches that the rule had already, a little larger or brighter. I saw
no new kind of fault.

## Not shown

- No whole picture: not its bytes, not its memory, not the finished look after the glint layer, restoration and Develop.
- Only two subjects, one window each. **The review's replay had foreign light rise a little on three other windows** with
  this same part: the dragonfly's two (0.70 to 0.76 %, 0.47 to 0.49 %) and the close weevil (0.06 to 0.15 %). No kept
  window of these was folded here, so line 3 holds for the two named subjects and not in general.
- The windows were filled by another build, so each fold is for a look only.
- The ground of the scarab.
- What would mend the rest: 350 of the scarab's 466 lost cells are still not held.
- Nothing is timed.

## Checks

`strehl-core`: all pass (994, and 218 in the other suites). `strehl-gpu`: 11 on the host, and the self-test, the two rule
tests of `fold` and the two of `relative-evidence-fuzz` on the card. `strehl-cli`: the 34 tests of windows, keys and
switches; its other tests, the byte freeze among them, were not run. Each suite compiled the edited code first. The
programs: main's `ee7fb56154b9d249`, this lane's `bcc17d6a86a6b265`, from the crates of `ed7d9e815`.

Scripts are in `qf-hazefine/scripts/`. `judge.py` is written by `build-judge.py` from the review's `hold.py`, its measure
word for word. The scripts read other lanes' windows, replay and outline on G: and write only to this lane's folder.
