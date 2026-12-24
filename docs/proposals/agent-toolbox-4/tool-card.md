# Agent toolbox 4: a tool's card, and the shelf's first stock

For section 12 of [the final design](../2026-12-agent-toolbox-4.md).

## A card, whole

A tool is a folder, `shelf/pure/`, with one file that runs, `pure.py`, one card, `card.toml`, and small pictures.
**The rows below are made up**, to show the form.

```toml
# the author writes this half
answers  = "Mirrors and metal that turn pale or like plaster when they get bright."
form     = "python"                    # recipe line, rule, python, compiled, engine patch, page
station  = "picture"                   # stage, stack, picture
takes    = "the level of a part, and its hue"
gives    = "a new level"
unsure   = "It changes the order of lightness between hues, on purpose."
fails_on = "small/matt-scales.npy"     # an input that shows its harm

# Strehl writes the rest by running it
[from]   tool = ""   hash = "91c2..."   author = "own agent"   first = "Cyphogastra"
[[ran]]  animal = "Cyphogastra"    result = "carried"    picture = "1.jpg"
[[ran]]  animal = "green scarab"   result = "changed"    what = "ceiling 0.82 to 0.74"
[[ran]]  animal = "weevil"         result = "taken out"  why = "matt scales went dull"
[cost]   place = "0.2 s"   whole = "11 s"   word = "slow"   memory = "2.9 GB"
[state]  word = "mixed"   last_ran_on = "engine be80bd67"   test = "passes"
```

- **Only `answers` is needed.** Without `fails_on` the card says "nobody has looked for its harm".
- **The rows come from the recipes.** A recipe names the tool by its hash. When a picture is kept, the row says
  *carried*, *changed* or *taken out*. A tool that was tried and dropped gets its row too, with the reason if one
  was given.
- **No private name goes out.** An animal is named by its kind. The capture's folder never stands on a card.
- **Two tools for one thing** may both stand there. The page puts them side by side. Nobody is asked to merge
  them.
- **A page as a tool.** A look can be written down: what it needs, what carried over, what did not. One was
  passed from beetle to beetle this month, and it said where it failed. Its advice was wrong in one line, and
  the next agent wrote that down. That is the model.

## What each form must do

| Form | Before it is on your own shelf | Before it goes to everybody |
| --- | --- | --- |
| Recipe line | nothing | the switch is in the engine that they have |
| Rule | it runs on a window | time on a small window; the same on card and processor, or the card says *card only* |
| Python over arrays | nothing | a tool that makes pixels: a fast form beside it, with the slow one as its test. A tool that only looks: nothing |
| Compiled code | it builds from its own folder | the same source for all; its licence |
| Engine patch | nothing | seldom worth it: it fits one commit. Better a switch, off |
| Page | nothing | nothing |

For all of them, at the door: somebody reads the code for harm, the licence is one of the project's, no private
path or name stands in it, and it carries its own small test. Nobody asks whether it is good. The card says that.

## The first stock

All of it exists today as an agent's or a lane's file. None has a card on main. The states are read from the
records.

| Tool | Answers | State today |
| --- | --- | --- |
| `parts` | Lift a dark shell without a glow round bright specks | carried: two beetles |
| `pure` | Metal that turns pale or like plaster | new: Cyphogastra |
| `roll-off` | Bright light that ends hard, or in one colour | carried; a fade to white made plaster of rose mirrors |
| `outline` | The animal's edge, dark skin on black | carried, in three different forms; black legs need typed points |
| `dust-list` | Crumbs, fibres, scratches, one row each | carried: three. Finds nothing safely by itself |
| `light-map` | One side darker than the other | new: Cyphogastra |
| `mend` | A coloured or flat patch that the merge left | mixed: made dark blots where a better master had no fault |
| `compare-parts` | "I like yours. How does it differ from mine?" | new: black beetle |
| `peel-glow` | Bright rims that throw a glow on black ground | new: Cyphogastra |
| `look-b-deep` | A page: black lacquer with living mirrors | carried once, with changes |
| `glint-ring` | Square glints with teeth | mixed: eight stacks better, four of them past their glow limit. A switch, not timed |
| `square-count` | How many glints are square? Goes with `glint-ring` | carried: eight stacks |
| `strikes` | Lone bright dots that no plane repeats | carried: 60 of 61 were strikes; it dented one scale. A switch, not timed |
| `hot-sites` | Coloured dots on black that sit in every shot | mixed: 19 false of 104 on a mirror-like beetle before its two guards |
| `haze` | A veil over grain and hairs on dark skin | carried: three beetles; false green patches on one. A switch, not cleared |
| `flake-rank` | Brightest scales that lose their light | refused for everybody: right on the scarab, harmed the dragonfly. Its code no longer fits the engine |
| `referee` | How much of the captured grain is left here? | carried. A copy of one plane gets full marks; a sharpened one gets more; blind to added light |
| `plant` | If a hair were here, would I have seen it? | scripts |
| `hunt` | Places worth a look | weak: strong faults in good places only |
| `focus-chosen` | Sharp where I want it, the rest melting | new: the weevil, in a scratch copy of the engine |

## Three rules of the page

1. `shelf/README.md` is made from the cards by a small script: a line a tool, 60 lines at most. All 28 draft
   cards together are about 2,000 tokens (DERIVED), so an agent can read them all.
2. A search says *nearest*, with the state first and the harm beside the gain.
3. A tool that no recipe names for a long time is not deleted. It moves to the end of the page.
