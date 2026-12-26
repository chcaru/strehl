# Portrait of the lens

![what comes out](preview.jpg)

A glint out of focus is a disc, and that disc is a picture of the lens's opening: its edge, its rings,
and whether it leans. One glint also shows the dent that it came from. The middle of many shows only
what they share, and what they share is the lens.

## Make it of your photograph

```
python scripts/studies.py portrait-of-the-lens --planes WINDOW --master MASTER
```

What each of these files is: `python scripts/studies.py portrait-of-the-lens`, which prints the card,
and which animals it was made of so far.

Numbers that you may change, each as `--name=value`:

- `x, y`: the middle of the place, in pixels of the upright picture
- `side`: how wide the place is, in pixels at half size
- `far`: how many planes to each side of focus are shown at the most
- `lens_at`: 'first' when the first plane is the one nearest to the lens

## How it tests itself

The glints are parted into two halves by turns, each half gives a portrait of its own, and `halves
agree` says how alike they are. Near 1 it is the lens; far below it is chance.

## Where it is weak

It tells of this lens at this place of its picture, at this opening. All dents of a shell lit from one
side can lean alike, and then the shell is in the portrait too: take a second animal before you blame
the lens.

## Where it comes from

First tried on the black jewel beetle: [the record of that
round](../../experiments/agent-toolbox-4/wild-stars.md). It was written anew here, so that it asks for
files and holds no number of that animal.
