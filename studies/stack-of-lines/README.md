# The stack as lines

![what comes out](preview.jpg)

One line for each position of the focus, where that position cut the animal, as on a map of a mountain.
The width of a line carries the light of the place and the photograph shines inside it. Near by it is a
drawing; from across the room it is the photograph.

## Make it of your photograph

```
python scripts/studies.py stack-of-lines --master PICTURE --depth DEPTH
```

What each of these files is: `python scripts/studies.py stack-of-lines`, which prints the card, and
which animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the
camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `high`: the height that is worked at, in pixels
- `lines_at_most`: a deeper stack gets a line for every second plane, or third
- `tilt, turned, lift`: how the standing view is seen, and how high it stands
- `lens_at`: 'first' when the first plane is the one nearest to the lens

## How it tests itself

`likeness seen small` compares the lines with the photograph after both were made very small: 1 is the
same picture. `light seen small` says how much of the light the lines carry.

## Where it is weak

The height of the standing view is set by eye. On flat dark skin the depth map wavers and so do the
lines. `lines.svg` has the lines alone, for a plotter.

## Where it comes from

First tried on Cyphogastra: [the record of that
round](../../experiments/agent-toolbox-4/invent-outputs.md). It was written anew here, so that it asks
for files and holds no number of that animal.
