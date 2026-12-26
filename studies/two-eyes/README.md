# Two eyes inside one lens

![what comes out](preview.jpg)

A wide lens looks at the animal from many places at once. In a stack enough of that is left to part them
again: this study gives one view through the left side of the lens and one through the right. Two such
views are a picture in depth, and the glints twinkle from one to the other as they did in front of the
lens.

## Make it of your photograph

```
python scripts/studies.py two-eyes --planes WINDOW --master MASTER
```

What each of these files is: `python scripts/studies.py two-eyes`, which prints the card, and which
animals it was made of so far. WINDOW is the folder of a kept window, of a stack with four shots a
plane. Without a master of the merge the colours are borrowed from another camera, and `colours` says
so. Was the camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `x, y`: the middle of the place, in pixels of the upright picture
- `side`: how wide the place is, in pixels at half size
- `eye`: how far to the side of the lens each view stands, from 0 to 1
- `stronger`: how many times the depth is stretched; 1 is the true one
- `lens_at`: 'first' when the first plane is the one nearest to the lens

## How it tests itself

`glints differ by stops` says how different the glints of the two views are: near 0 there would be
nothing here that a depth map alone does not give. `apart px` is how far the nearest and the farthest
place move.

## Where it is weak

Only the glints are the lens's own. The skin is moved by its depth map, and where a rim stands before
something deep it is stretched. To view it needs crossed eyes, or red and cyan glasses.

## Where it comes from

First tried on the green scarab: [the record of that
round](../../experiments/agent-toolbox-4/wild-eyes.md). It was written anew here, so that it asks for
files and holds no number of that animal.
