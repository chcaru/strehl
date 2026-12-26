# Bent mirrors

![what comes out](preview.jpg)

A shell is full of small round pits, and each is a mirror. A mirror that bends as much one way as the
other sends the lamp's light through one point. Most pits bend more one way. Then the light passes
through two short lines instead, one behind the other and at right angles. A stack has a plane at each.
The study finds the lone glints of a place, follows each through the planes, and draws how far its two
lines lie apart and which way they lie.

## Make it of your photograph

```
python scripts/studies.py bent-mirrors --planes WINDOW --master MASTER
```

What each of these files is: `python scripts/studies.py bent-mirrors`, which prints the card, and which
animals it was made of so far. WINDOW is the folder of a kept window, of a stack with four shots a
plane. Without a master of the merge the colours are borrowed from another camera, and `colours` says
so. Was the camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `x, y`: the middle of the place, in pixels of the upright picture; without them the richest place of
  the window is taken
- `side`: how wide the place is, in pixels at half size
- `film`: False leaves the film out

## How it tests itself

`check turned 90 off by degrees`: each glint is turned by a right angle and measured again, and its
lines must turn too. Near 0 says that the measurement has no favourite direction. `all lie alike` is 0
when the lines lie every way and 1 when all lie one way: near 1, they come from the lamp or the lens,
and not from the pits.

## Where it is weak

It needs forty planes and a dozen glints that stand alone. A long bright edge counts as a glint now and
then. The gap is told in planes, for a stack has no measured scale.

## Where it comes from

First tried on the black jewel beetle: [the record of that
round](../../experiments/agent-toolbox-4/invent-physics.md). It was written anew here, so that it asks
for files and holds no number of that animal.
