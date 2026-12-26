# A pour of focus

![what comes out](preview.jpg)

Focus runs over the animal as if it were poured: from one place it spreads along the surface, over every
rim and down every side, until all is sharp. Every pixel of every frame is light that the stack captured
there. Nothing is merged, and no blur is made.

## Make it of your photograph

```
python scripts/studies.py pour-of-focus --planes WINDOW --master MASTER
```

What each of these files is: `python scripts/studies.py pour-of-focus`, which prints the card, and which
animals it was made of so far. WINDOW is the folder of a kept window, of a stack with four shots a
plane. Without a master of the merge the colours are borrowed from another camera, and `colours` says
so. Was the camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `x, y`: the middle of the place, in pixels of the upright picture
- `from_x, from_y`: where it is poured; without them, from the highest place
- `side`: how wide the place is, in pixels at half size
- `blur`: how many planes out of focus it is before the front comes; 0 lets the study choose
- `lens_at`: 'first' when the first plane is the one nearest to the lens

## How it tests itself

It has no number for a test. Half way through the film all is in focus: that frame must look like the
merge of the same place, and it was made without that merge. Compare the two by eye.

## Where it is weak

Where a rim stands before something deep, the blur of the rim lies over what is behind it, as in the
lens. A glint's focus lies deeper than its skin, so some sharpen late. After the middle of the film the
focus runs off again, and the last frame is blurred like the first.

## Where it comes from

First tried on the green scarab: [the record of that
round](../../experiments/agent-toolbox-4/wild-eyes.md). It was written anew here, so that it asks for
files and holds no number of that animal.
