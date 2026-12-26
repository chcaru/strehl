# Cut in light

![what comes out](preview.jpg)

Thousands of short grooves in a black sheet. A groove shines where it is square to the lamp and the eye,
and that point wanders as the eye moves. The study bends each groove so that its point stands at the
captured depth of one place of the animal. Two eyes then see the animal behind the sheet, and it turns
as one walks by.

## Make it of your photograph

```
python scripts/studies.py cut-in-light --master PICTURE --depth DEPTH
```

What each of these files is: `python scripts/studies.py cut-in-light`, which prints the card, and which
animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the camera
level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `points`: about how many grooves
- `sheet_high`: the height of the sheet in mm
- `deepest`: how deep the animal is behind the sheet, from its nearest place to its farthest, in mm, set
  by eye; the nearest hangs 6 mm behind
- `lens_at`: 'first' when the first plane is the one nearest to the lens
- `film`: False leaves the film out

## How it tests itself

The finished grooves are read back with two eyes: `test slope` is 1 when the depth that is seen is the
depth that was meant. In the control the depths are dealt out by chance over the same grooves: `control
slope` must be near 0, or the test would pass anything.

## Where it is weak

The test cannot see an animal that is turned inside out: if the far parts come forward, `lens_at` is the
other one. No sheet was ever cut. `grooves.svg` is for a drag engraver or a cutter, and every machine
wants a trial first. The depth is stretched to `deepest`: the stack has no measured scale.

## Where it comes from

First tried on Cyphogastra: [the record of that
round](../../experiments/agent-toolbox-4/wild-frontier.md). It was written anew here, so that it asks
for files and holds no number of that animal.
