# The light cut open

![what comes out](preview.jpg)

Every merge keeps the sharp plane and throws the others away. This study keeps them. It lays the planes
of one place on each other like the pages of a book, cuts the book along a line, and shows the cut. Each
glint is a beam: it comes in as a wide cone, crosses at the skin, and opens again.

## Make it of your photograph

```
python scripts/studies.py light-cut-open --planes WINDOW --master MASTER
```

What each of these files is: `python scripts/studies.py light-cut-open`, which prints the card, and
which animals it was made of so far. WINDOW is the folder of a kept window, of a stack with four shots a
plane. Without a master of the merge the colours are borrowed from another camera, and `colours` says
so. Was the camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `x, y`: the middle of the place, in pixels of the upright picture; y is also the line of the cut, and
  one of the two may be left out. Without them the richest line is taken
- `side`: how wide the place is, in pixels at half size
- `lens_at`: 'first' when the first plane is the one nearest to the lens
- `film`: False leaves the film out

## How it tests itself

`light kept`: a beam that spreads does not lose light, so every plane must hold as much as the next.
Near 1 the cones are the lens's own; far below it the lamp or the exposure moved during the capture.

## Where it is weak

The depth is in planes, for no scale was measured. Light far above white keeps its colour and is drawn
as white is. Where the sensor itself was full, the heart of a beam gets a false colour, most often
violet. Fibres in front of the skin throw cones too.

## Where it comes from

First tried on the green scarab: [the record of that
round](../../experiments/agent-toolbox-4/invent-outputs.md). It was written anew here, so that it asks
for files and holds no number of that animal.
