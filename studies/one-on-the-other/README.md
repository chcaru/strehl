# One on the other

![what comes out](preview.jpg)

The skin of one animal drawn on the shape of another, and between them the grid of D'Arcy Thompson:
squares on the first animal, bent on the second. Where the squares stay square, the two are built alike;
where they stretch, one of them grew differently.

## Make it of your photograph

```
python scripts/studies.py one-on-the-other --master A --places a.json --other B --other-places b.json
```

What each of these files is: `python scripts/studies.py one-on-the-other`, which prints the card, and
which animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the
camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `squares`: how many squares the longer side of the grid has

## How it tests itself

Each named place is left out in turn, with those close by, and predicted from the rest: `a place left
out is foretold within percent of the body`. A few per cent say that the bend is real between the
places; much more says that a place was named wrongly in one of the two files.

## Where it is weak

The two files must use the same words for the same places, and eight are the least. Lines may be given
as a list of corners. Name the trunk and leave out the legs: how a leg lies is a pose and not a shape,
and what lies outside the named places is not drawn. One animal says nothing of its whole kind.

## Where it comes from

First tried on Cyphogastra: [the record of that round](../../experiments/agent-toolbox-4/wild-form.md).
It was written anew here, so that it asks for files and holds no number of that animal.
