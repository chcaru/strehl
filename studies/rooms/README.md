# Rooms

![what comes out](preview.jpg)

One finished picture holds many others. The study walks over it, picks frames that stand by themselves,
each of another shape and none like another, and hangs them on one black wall.

## Make it of your photograph

```
python scripts/studies.py rooms --master PICTURE
```

What each of these files is: `python scripts/studies.py rooms`, which prints the card, and which animals
it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the camera level,
and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `frames`: how many are looked for
- `side`: a frame's side in pixels of the picture; 0 takes 1,000, or less for a small picture

## How it tests itself

There is no number for a good frame. With `--places` the frames are those that somebody chose: a middle
[x, y], or two corners [[x, y], [x, y]]. The line under the wall says which of the two it was.

## Where it is weak

The rule likes edges, many colours and light beside dark, and knows nothing of what an animal is. Use it
to be surprised, then choose by eye and give the places.

## Where it comes from

First tried on the green scarab: [the record of that
round](../../experiments/agent-toolbox-4/invent-agent.md). It was written anew here, so that it asks for
files and holds no number of that animal.
