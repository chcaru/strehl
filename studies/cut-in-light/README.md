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
animals it was made of so far.

Numbers that you may change, each as `--name=value`:

- `points`: about how many grooves
- `sheet_high`: the height of the sheet in mm
- `deepest`: how far behind the sheet the farthest place hangs, in mm; set by eye
- `film`: False leaves the film out

## How it tests itself

The finished grooves are read back with two eyes: `test slope` is 1 when the depth that is seen is the
depth that was meant. In the control the depths are dealt out by chance over the same grooves: `control
slope` must be near 0, or the test would pass anything.

## Where it is weak

No sheet was ever cut. `grooves.svg` is for a drag engraver or a cutter, and every machine wants a trial
first. The depth is stretched to `deepest`: the stack has no measured scale.

## Where it comes from

First tried on Cyphogastra: [the record of that
round](../../experiments/agent-toolbox-4/wild-frontier.md). It was written anew here, so that it asks
for files and holds no number of that animal.
