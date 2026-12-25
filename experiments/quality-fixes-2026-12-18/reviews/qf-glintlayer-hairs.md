# Does the default glint layer cut real hairs? Judged on the engine's own finished masters

**Verdict: no, on what exists.** With the layer on, hairs that cross a glint are kept as with it off, or
better. In the masters of six stacks I found no hair cut through. One real lit hair is **blunted**. The
layer's true harm is another one, and small: at a few places it paints fine lit structure flat. This
also corrects answer 3 of [my review of qf-glintshape](qf-glintshape.md).

2026-12-25. No render, no fold, no engine: only masters that lay there already, and the three kept
windows. MEASURED unless marked. Scripts, logs and crops:
[`qf-glintlayer-hairs/`](qf-glintlayer-hairs/).

## 1. The pairs are fair

An earlier lane (qf-glintring, and qf-sternocera for the beetle) rendered the same stacks with the layer
off, on by default, and on with `STREHL_GLINT_LAYER_RING=layer`. For the scarab and the dragonfly the
logs' lists of switches differ by `STREHL_GLINT_LAYER` (or `_RING`, with its dump) and by nothing else.
For the others the default run solved its own map and the off run was handed that map; two of them also
set a trace or an alignment word.

| Stack | Off and ring | Default | Is it what ships? |
| --- | --- | --- | --- |
| green scarab | candidate 25 | a later build | the default's bytes are those of candidate 26 |
| dragonfly | candidate 25 | a later build | the same |
| beetle | candidate 25 | candidate 25, the same program | not compared with candidate 26 |
| second jewel beetle, green-gold scarab, night 11 | candidate 25 | near builds, from other lanes' runs (night 11: qf-glintring's own) | not compared; the test below holds |

**Outside the layer's mask no pixel of default or ring differs from off by 0.1 %, on any of the six.**
So nothing but the layer is in the comparison. The layer off also takes away the split of the
restoration for glints; that belongs to the layer. The windows' planes lie on the masters to 0.03 px.
The haze rule is off in these masters, as it is by default.

## 2. The count against the shots

`cross5.py` looks in every second plane for a straight thin line, 41 px long, lit or dark, whose middle
stands on the engine's own core, six planes or more from the glint. No picture is looked at. `tell5.py`
then measures the part on the core in each master. "Held" is half of the line's own plane; "cut" is held
with the layer off and under half of that with it on; "won" is the same turned round.

| | Lines | Off holds | Default holds | Ring holds | Cut by default, ring | Won by default, ring |
| --- | --- | --- | --- | --- | --- | --- |
| scarab, all | 4345 | 2795 | 4281 | 4299 | 52, 58 | 1495, 1502 |
| beetle, all | 6330 | 6262 | 6306 | 6302 | 18, 26 | 40, 42 |
| dragonfly, all | 4609 | 4412 | 4569 | 4568 | 18, 30 | 153, 159 |
| the three, lines in **front** of the glint | 4280 | 3690 | 4242 | 4242 | 27, 39 | 576, 584 |

**Most of these lines are no hairs.** They are edges and folds in and beside glints. So I looked at all
88 cuts of the default, each beside its own plane:

- **Scarab, 52: no hair.** They are the dark px and the rims of swollen glints, which the layer rightly
  takes away.
- **Beetle, 18: no hair cut.** One lit edge is blunted into steps (5294,3247). One lit bristle comes out
  a little thicker (4848,3468); it holds 0.96 of its plane.
- **Dragonfly, 18: one hair.** A lit hair in a comb of hairs, seen at two of the 18, is blunted to a
  short block (1820,5552): 1.23 of its plane with the layer off, 0.49 on, 0.30 with the ring. One fine
  ridge is painted flat (3155,4707): 1.17, 0.13, 0.03.

Among the wins on the dragonfly there are real hairs: a lit hair runs on over its glint where it stopped
at a swollen blot before (2425,4648), and bundles of hairs come apart.

## 3. The whole frames

`frame.py` compares picture with picture over the whole frame: a line of 25 px or more, 8 px of it
outside the mask, with a piece of 5 px or more gone in the other picture.

| Stack | Gone with the layer on | Gone with it off |
| --- | --- | --- |
| scarab | 211 | 54 |
| dragonfly | 53 | 46 |
| beetle | 18 | 11 |
| second jewel beetle | 7 | 1 |
| green-gold scarab | 8 | 9 |
| night 11 | 6 | 17 |

I looked at all 303 places in the first column, most of them small. **I saw no hair cut through.** The
scarab's 211 are nearly all rims of blots that are gone. What is really harmed, in the file's own x and
y:

- dragonfly 8395,2716 and 4798,3156 (the same place as 3155,4707 above): fine structure on a lit rod
  turned into a flat patch;
- scarab 7538,4119: the beads on a lit spine go soft; the ring switch makes it a smear;
- beetle 2679,698: a lit ridge goes soft;
- second jewel beetle 3425,410 and green-gold scarab 5184,585 and 2960,2157: the edge of a **lit hair**
  gets steps, or its end grows wider. **Here the ring switch is plainly worse:** by eye it swells the
  hair to about twice its width at 5184,585.

On the dragonfly two hairs stand over a bright glint only with the layer on (3240,3949; 2770,2530).

## 4. The three cases, and one more

[hair-cases.png](qf-glintlayer-hairs/hair-cases.png): 64 px at native size on the right, the same px
drawn 3 x 3 on the left. One framing and one tone a row. The columns: the line's own plane, the glint's
plane, layer off, default, ring switch.

- **A**, dragonfly 1820,5552: the lit hair that is blunted.
- **B**, dragonfly 2425,4648: the hair that is won.
- **C**, dragonfly 3155,4707: the ridge that is painted flat.
- **D**, beetle 5294,3247: the lit edge that is blunted.

## 5. How this can be fooled

- **For the layer:** a gap between two glints reads as a dark line. The layer un-swells glints, so it
  wins such gaps by the hundred. The "won" column is mostly that and no proof for hairs. The restoration
  sharpens what the layer drew, so a line's strength can read high.
- **Against the layer:** the rim of a blot and the dark px in it read as a line in the picture without
  the layer. Nearly all "cuts" are this.
- **The finder is not blind, but not complete.** On the window with the lane's twelve made hairs it
  names 8. At one of these the line found lies beside the hair and not on it, and that one is the very
  hair that the layer cuts. So a hair of 3 px over a small glint, few planes in front, can be missed. My
  first finder (`hairs.py`) named two of the twelve, both off the core; its counts are kept in the logs
  and prove nothing.
- **Lit hairs that are dimmer than the glint** make no ridge over it. For those only the eye was used.
- I am one judge and knew which column was which.

## 6. Correction to my answer 3 of the qf-glintshape review

There I wrote that the layer cuts six of nine made hairs. **That number is wrong as a statement about
hairs.** I took it with the lane's `cross.py`. It asks how near the light on the hair's px is to the
hair's light, against the glint's own sharp plane. A swollen glint is dimmer than a sharp one, so it
scores as "hair held" with no hair there. Made hair 5 is the proof: 0.79 "held" in today's merge, where
the ridge is 0.13 of 0.85 and the eye sees none.

By the ridge on the core (`made6.py`), of the five dark made hairs that reach a core:

| Made hair | Own plane | Merge | + default layer | + ring | The form (lane's u2) |
| --- | --- | --- | --- | --- | --- |
| 0: 3 px, 8 planes in front | 1.67 | 1.43 | **-0.21** | -0.21 | 1.32 |
| 2: 3 px, 16 planes | 1.27 | 1.10 | 1.13 | 1.04 | 1.29 |
| 3: 5 px, 16 planes | 0.80 | 0.84 | 1.25 | **0.01** | 0.89 |
| 4: 3 px, 30 planes | 1.17 | 0.19 | 0.53 | 0.53 | 0.23 |
| 5: 5 px, 30 planes | 0.85 | 0.13 | -0.08 | -0.07 | **0.83** |

- The merge holds three. The default layer cuts **one** of them, the ring switch **two**. These layers
  are my replay, not the engine; its subject level is the window's (321 DN) and not the whole picture's
  (81.5), so its mask is not the engine's.
- The form holds all three and wins a fourth. It is **better** than I said.
- The six lit made hairs cannot be told by a ridge.

What follows (ARGUED):

- **"The layer cuts hairs" is no strong reason any more to put the form in its place.** The other two
  reasons stand: shape and skin round the glint.
- **Line L of the lane's round 2 uses `cross.py` and rewards blots.** It should be told by the ridge on
  the core, or as the difference between the picture with the hair and the same picture without it.
- **The ring switch owes a look at lit hairs before it becomes a default.** It is the worse one here at
  every harmed hair.

## Not checked

The developed picture at the owner's sizes: I used the linear masters with one tone. The weevil, the
second stack of the beetle and the butterfly. A dark hair close in front of a small glint: a made one is
cut, and I found no real one in these stacks. **One render would settle the made one in the engine,** if
wanted: none exists with hairs drawn into the shots.
