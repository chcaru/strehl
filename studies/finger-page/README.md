# A page answered with a finger

![what comes out](preview.jpg)

One small page for a telephone with two captures of the same pose in it: plain light, and light with the
shine held back. A finger rubs the one away and the other in. Then the page gives a few lines of text.
Give the study that text, and it paints a large picture as the finger said, up to 4,800 pixels and cut
to the animal.

## Make it of your photograph

```
python scripts/studies.py finger-page --master PLAIN --crossed CROSSED
```

What each of these files is: `python scripts/studies.py finger-page`, which prints the card, and which
animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the camera
level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `answer`: a file with the text that the page gave: then the large picture is made, and no page
- `long`: the height of the pictures inside the page, in pixels

## How it tests itself

The page draws its dabs with the numbers that the program uses, so what was seen is what comes out. The
text is read as numbers and nothing else: any other line in it is refused.

## Where it is weak

The answer is a mask of 460 pixels: good for a mix of two lights, too coarse for a retouch. The page
holds two small pictures of the animal: whoever has the page has those.

## Where it comes from

First tried on Cyphogastra: [the record of that
round](../../experiments/agent-toolbox-4/invent-outputs.md). It was written anew here, so that it asks
for files and holds no number of that animal.
