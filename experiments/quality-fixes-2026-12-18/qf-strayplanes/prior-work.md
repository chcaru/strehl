# Stray planes at the fine sizes: what the records already say

Read before anything was run, as the brief asks. Nothing here is new: the figures belong to the records
named beside them. They were searched by words and read; `research.py` and `prior_art.py` were not run,
since no program was to start before this was told. "Fine" is samples of 2 to 8 px.

**Most of the question is answered, on the same kept windows.** `dragonfly` and `scarab` are the windows
of `qf-lostdrawing`; the three scarab windows are those of `qf-scarabfine`. The lane that gave the lead
(`qf-mends2`) names neither record, nor the pit lane's.

| Question | What stands | Where |
| --- | --- | --- |
| 1. Do stray fine planes go with lost drawing? | **Scarab: yes, and they cause it.** Planes 5 to 40 off left out of the engine's fold: .68 to .87 at the middle cell of one window, .79 to .93 of another; a sham of as many planes does nothing. By level, in a numpy copy of one window: far planes out at 2 and 4 px only, .79 to .92; from 8 px up only, .79. They win at glints where the sharp plane is clipped. **Beetle, older window: no such loss over all its cells**, 1.03 and 1.04. Single pits have it | [qf-scarabfine](../qf-scarabfine.md) 2 and [its review](../reviews/qf-scarabfine.md) 2; [qf-pitdiscs](../qf-pitdiscs.md) 1 |
| 2. How much ground? | Squares with real drawing lost because far planes won at 2 and 4 px: scarab 10 of 248, dragonfly 18 of 2,698, beetle 6 of 1,852. Least figures: haze rule off, "far" is over 8 planes, and a square that the clamp wiped is counted there first. The dragonfly loses mostly by coarse sizes and the clamp, 214 of its 260 lost squares | [qf-lostdrawing](../qf-lostdrawing.md) 5 |
| 3. Does an eye see it? | Scarab: at the 18 largest places the arm that mends it was nearer the shots at all 18, all dense glints. By lot: nothing proved. The reader knew the switches | review of `qf-scarabfine`, 3 |
| 4. Does tying fine sizes to the coarse planes help? | **It is built, off by default:** `STREHL_PYRAMID_PITS=two-reads` weighs a plane at 2 to 16 px by its evidence at larger sizes and by its fit to the first picture. Lost squares back: scarab 35 %, dragonfly 60 % (review: 13 and 68). Price: new smooth patches of light, 18 cells on the dragonfly, 0 on the scarab. At the scarab's clipped cells it gives .21 to .32, `STREHL_PYRAMID_ONE_EXPOSURE=on` .85, with veils on the dragonfly | [qf-pitfit](../qf-pitfit.md), [qf-pitcard](../qf-pitcard.md), `qf-lostdrawing` 4 |

**Decided or refused before.**

- A hard window round the depth map in the fold: a reviewed negative, stopped with the owner's word. At
  the two finest levels alone it took no glare away and still made colour faults
  ([review](../reviews/qf-depthwin.md) 5.7 and 7). It was judged on glare, not on lost drawing.
- A smooth prior on depth (`STREHL_FUSION=prior`): its gates failed (specular plan, GS2).
- One noise floor for each band: refused (SYNTHESIS facts 1809 and 1963). Rule 4 of the ledger: a
  regularised selector is still a selector, so the gated average stays.
- The quality hunt log, Q49 and Q59, names choice by band beside large edges as a common root (ARGUED).

**Traps already met there.** A blurred rim deceives every picker of the sharp plane (`qf-pitdiscs` 7).
Cells whose drawing is still a quarter of the best 10 planes away were left out in `qf-scarabfine`,
half in `qf-lostdrawing`; neither is the rule against ringed cells of `qf-colourplanes`.

**What is not answered.**

1. The dragonfly with the haze rule on: how often fine planes stray by over 3, at places by lot, all px
   counted, with and without ringed cells, at a depth step and away from one.
2. The levels, by the engine: that 2 and 4 px alone carry the scarab's loss rests on a copy, one window.
3. A reader who does not know the switches, on places drawn by lot.
4. The lead's own five places under `two-reads`. No fold of them with it is in that lane's record.
