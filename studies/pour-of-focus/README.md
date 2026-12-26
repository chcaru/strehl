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
animals it was made of so far.

Numbers that you may change, each as `--name=value`:

- `x, y`: the middle of the place, in pixels of the upright picture
- `from_x, from_y`: where it is poured; without them, from the highest place
- `side`: how wide the place is, in pixels at half size
- `blur`: how many planes out of focus it is before the front comes; 0 lets the study choose
- `lens_at`: 'first' when the first plane is the one nearest to the lens

## How it tests itself

The last frame is all in focus and must look like the merge of the same place. It is made without that
merge, so it is a second opinion of it.

## Where it is weak

Where a rim stands before something deep, the blur of the rim lies over what is behind it, as in the
lens. A glint's focus lies deeper than its skin, so some sharpen late.

## Where it comes from

First tried on the green scarab: [the record of that
round](../../experiments/agent-toolbox-4/wild-eyes.md). It was written anew here, so that it asks for
files and holds no number of that animal.
