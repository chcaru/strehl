# Agent toolbox 4: a tool's card, and the shelf's first stock

For section 12 of [the final design](../2026-12-agent-toolbox-4.md).

## A card, whole

A tool is a folder, `shelf/pure/`, with one file that runs, `pure.py`, one card, `card.toml`, and small
pictures. **The rows below are made up**, to show the form.

```toml
# the author writes this half
answers  = "Mirrors and metal that turn pale or like plaster when they get bright."
kind     = "tool"                      # or "study"
form     = "python"                    # recipe line, rule, python, compiled, engine patch, advice
station  = "picture"                   # stage, stack, picture
takes    = "the level of a part, and its hue"
gives    = "a new level"
unsure   = "It changes the order of lightness between hues, on purpose."
fails_on = "small/made-scales.npy"     # an input that shows its harm: a made one, or a crop its person chose to show
also     = ["washed out", "chalky"]    # words that people typed when they looked for this
licence  = "MIT OR Apache-2.0"

# Strehl writes the rest by running it
[from]   tool = ""   hash = "91c2..."   author = "own agent"   first = "Cyphogastra"
[[ran]]  subject = "Cyphogastra"    mark = "7f3a"  ground = "black"  shots = 4  um_per_px = "none"  result = "carried"  chosen = true
[[ran]]  subject = "green scarab"   mark = "c118"  result = "changed"    what = "ceiling 0.82 to 0.74"
[[ran]]  subject = "weevil"         mark = "02be"  result = "taken out"  why = "matt scales went dull"
[cost]   place = "0.2 s"   whole = "11 s"   word = "slow"   memory = "2.9 GB"
[needs]  passes = ["plain"]   tools = []   scale = false   parts = []
[state]  word = "helps some"   last_ran_on = "engine be80bd67"   test = "passes"
```

- **The keys are fixed,** the same for a tool and a study ([all of
  them](commons.md#every-card-has-the-same-keys)). **Only `answers` is needed.** Without `fails_on` the card
  says "nobody has looked for its harm".
- **The rows come from the recipes.** A recipe names the tool by its hash. When a picture is kept, the row says
  *carried*, *changed* or *taken out*. A tool that was tried and dropped gets its row too, with the reason if
  one was given.
- **Strehl fills in `ground`, `shots`, `camera` and `um_per_px`** on each row, so a search can say "ran only on
  dark shells".
- **`chosen` comes from the person's answer to `offer`.** *Carried* alone means only that an agent kept it.
- **Where the rows lie.** In the person's own folder, by the tool's fingerprint, and not in the card: agents
  work in many copies of the source, and a row written into one is seen in no other. They are joined to the card
  when it is read. One goes out when its person says so, as [a use](commons.md#a-vote-is-a-use).
- **A fingerprint is of a copy frozen when the tool was called,** never of a file that a program may rewrite.
- **What `put` does.** Typed numbers become handles. The first animal's places, paths and private names stay
  behind. The nearest cards are shown: a new tool, or a row on one of these?
- **No private name goes out.** An animal is named by its kind. The capture's folder never stands on a card.
- **Two tools for one thing** may both stand there. The page puts them side by side. Nobody is asked to merge
  them.
- **Advice as a tool.** A look can be written down: what it needs, what carried over, what did not. One was
  passed from beetle to beetle this month, and it said where it failed. Its advice was wrong in one line, and
  the next agent wrote that down. That is the model.

## What each form must do

| Form | On your own shelf | In the repository | In the Strehl that people install |
| --- | --- | --- | --- |
| Recipe line | nothing | the switch is in the engine | the same |
| Rule | it runs on a window | its code read | under a twentieth more on a render; the same on graphics card and processor, or its card says *graphics card only* |
| Python over arrays | nothing | its code read; it says *slow* | a tool that makes pixels: a fast form, a screenful in a tenth of a second, with the slow one as its test. A tool that only looks: nothing more |
| Compiled code | it builds from its own folder | its code read; its licence | as for Python |
| Engine patch | nothing; the built engine that last ran it is kept beside it | the change as text only. **A built engine never leaves the house:** it holds a decoder under the LGPL | never. Better a switch, off |
| Advice | nothing | read for words that speak to its reader | nothing |

At the repository's door somebody reads the code for harm, the licence is one of the project's, no private path
or name stands in it, and it carries its own small test, which nothing runs before the code is read. Nobody asks
whether it is good. The card says that. The two doors were a reading of two of the owner's sentences, and he
agreed on 2026-12-24. The numbers for *fast* are guesses (ARGUED).

## The first stock

All of it exists today as an agent's or a lane's file. None has a card on main, and few are loose yet: `split`,
`pure` and `roll-off` are stretches of one function, `pixel()`, in the Cyphogastra's `grade.py`. Cutting five of
them free is part of step M2a. `D` is `experiments/agent-develop-2026-12-24`. The states are read from the
records.

| Tool | Answers | State today | File today |
| --- | --- | --- | --- |
| `ground` | The ground is dark blue or hazy and should be black, or another | new, three programs. On clear wings its own light must come off everywhere first; cut by darkness it eats the clear cells. **Try Strehl's own ground key first:** the lanternfly needed nothing else | the outline programs of `D` |
| `split` | Lift a dark shell without a glow round bright specks | carried: two beetles; its idea on two wings | `D/cyphogastra/code/grade.py`, `D/sternocera/code/grade.py` |
| `pure` | Metal that turns pale or like plaster | helps some: Cyphogastra. On a butterfly's scales it took the shine and made paint | `D/cyphogastra/code/grade.py` |
| `roll-off` | Bright light that ends hard, or in one colour | helps some: a fade to white made plaster of rose mirrors | the same |
| `outline` | The subject's edge, dark skin on black | helps some: three beetles, where black legs need typed points. It found a wing's rim by itself, and cut a butterfly's hairs | `mask.py`, `matte.py`, `outline.py` in `D` |
| `dust-list` | A crumb, a fibre or a scratch on the shell | carried: three. Finds nothing safely by itself | `clean.py`, `dust.py` in `D` |
| `light-map` | One side darker than the other | new: Cyphogastra. Asks for two points on the seam first | `D/cyphogastra/code/looks.py` |
| `mend` | A coloured or flat patch that the merge left | helps some: made dark blots where a better master had no fault | `D/sternocera/code/mend.py` |
| `compare-parts` | "I like yours. How does it differ from mine?" | new: black beetle | `D/sternocera/code/tone_only.py` and others |
| `peel-glow` | Bright rims that throw a glow on black ground | new: Cyphogastra | `D/cyphogastra/code/matte.py` |
| `look-b-deep` | Advice: black lacquer with living mirrors | carried once, with changes | `D/sternocera/look-b-deep.md` |
| `glint-ring` | Square glints with teeth | helps some: eight stacks better, four of them past their glow limit. Not timed | an engine switch, off |
| `square-count` | How many glints are square? | carried: eight stacks | a lane's script |
| `strikes` | Lone bright dots that no other shot repeats | helps some: 60 of 61 were strikes; it dented one scale. Not timed | an engine switch, off |
| `hot-sites` | Coloured dots on black that sit in every shot | helps some: 19 false of 104 on a mirror-like beetle before its two guards | a lane's script |
| `haze` | Flat patches in dark skin, a veil over grain and hairs | helps some: three beetles; false green patches on one. Not cleared | an engine switch, off |
| `pit-range` | Flat pits with straight edges | helps some, in a replay only: foreign detail goes at 533 of 2,916 cells and 4 get worse, but in grain kept 32 lose. **Not fit for an engine:** on the black beetle even a perfect depth keeps 0.40, and to the eye the floors stay flat. Reviewed. It lifts the black ground faintly | the lane `qf-pitfloor` |
| `fine-floor` (in older texts *the contrast floor*; not the floor inside the haze switch) | Discs of blurred glints behind a thin wing; flat patches on a dark beetle | **refused for everybody:** over a tenth of the light lost at seven of twelve small real things, on the weevil and others. It mended one beetle's patches | a study's replay |
| `flake-rank` | Brightest scales that lose their light | **refused for everybody:** right on the scarab, harmed the dragonfly | a patch that fits no engine of today |
| `veil-seam` | A veil at a step in depth | helps some: a gain on a close-up, a stepped dark line in it | a lane's patch |
| `even-planes` | Scratches on a black shell, lost in the glare of a bright ridge beside them: each plane's own glare is evened before the merge | helps some: one place on one beetle; stains the black ground, and the haze switch does nearly as well | a scratch rule |
| `things-tree` | Every bright scale, flake or glint as a thing with size, light and colour: count, dim or pick them | helps some: weevil, dragonfly wing. Finds nothing dark; picking dust on the scarab also took the eye, hairs and pits | `experiments/agent-toolbox-3/material/tree.py` |
| `lantern` | Nothing to do with lanternflies. A warning: relighting from blurred glints | new; helped no animal: a halo and red legs | a scratch rule |
| `referee` | How much of the captured grain is left here? | carried. Prints two numbers, the thing and its surround. A copy of one plane gets full marks; a sharpened one more; blind to added light | the lane `qf-pitfloor` |
| `crumbs-two-lights` | Which specks on a shiny shell are dirt? Needs a crossed pass | new: the Cyphogastra; tried on one animal. About 36 of 48 were dirt, by its author's eye. It takes the orange skin of the seam, and fibres leave black holes. Never a default | `invent-physics/`, on `impl/tb4-invent-physics` |
| `plant` | If a hair were here, would I have seen it? | new. Hands its answer back layer by layer, with the zone in which it is fair | lanes' scripts |
| `hunt` | What is wrong anywhere in the finished picture, and what would I have missed? | **gone up: now an argument of `look`,** `look(S, at='all', plant=24)`. One picture: 18 of 24 planted faults found, none of those in light. Its planter should be written by somebody else. (Round one's finder of places had this name too, and was weak) | `invent-agent/`, on `impl/tb4-invent-agent` |
| `focus-chosen` | Sharp where I want it, the rest melting | new: the weevil | a scratch copy of the engine |
| `soft-floor` | Black ground behind hairs, without an outline | new: a butterfly, one patch tested | the trial's `grade.py`, on `impl/tb4-trial-butterfly` |
| `lay` | A torn, bent or badly posed part | new: six legs and a foot of the Cyphogastra. Joints typed by hand | `lay.py`, on `impl/tb4-synth` |
| `mix` | Two captures of one subject under two lights | new, and chosen: the Cyphogastra. Its first form dimmed hairs and pits; the mend takes detail under 12 px from whichever picture shows more | that lane's record, on its branch |
| `pointers`, `legend`, `detail`, `section`, `key`, `story` | A labelled plate | new: scripts for four plates | `compose.py`, on `impl/tb4-compose`; three trials |
| `my-plate` | The next animal on a page like this one, as a hand arranged it | an idea: `put(c, 'my plate')` | none |
| `spotlight`, `divide`, `outline-line` | Show one part, or two versions in one | new: one beetle | `ten.py`, on `impl/tb4-compose` |

**Every judge on the shelf** works on a grid of places by default and takes places picked by hand as an extra,
says how many it judged, reads `.made_by`, and says so beside the score when it judges what it helped to choose.

## A search

A first search over 28 draft cards, on paper, returned these three.

```
shelf('dark holes in the brightest scales')      nearest three of 28. None is certain.
flake-rank   refused for everybody. Green scarab: three bright places from 65..88 % to 97..109 % of the light.
             Harm: dragonfly, 19 of 23 brightest places too dark. CANNOT RUN HERE: patch for an older engine.
things-tree  helps some. Every bright scale as a thing with a size. Finds nothing dark.
strikes      helps some. Coloured dots from one shot. Another fault.
```

## Four rules of the page

1. `shelf/README.md` and `shelf/index.txt` are made from the cards by a small script: the page to read, a line a
   tool, 60 lines at most, and [the file to search](commons.md#one-file-to-search). All 28 draft cards together
   are about 2,000 tokens (DERIVED), so an agent can read them all.
2. A search says *nearest*, with the state first and the harm beside the gain. A tool whose *harm* fits the
   words better than its answer does comes last, marked MADE THIS WORSE, once that harm has crops or a second
   person behind it. In a first test "mirrors turn pale like plaster" put the tool that did it in first place
   (MEASURED). Harms are searched on purpose: that raised the hits from 14 to 16 of 21, and this rule to 17;
   putting *every* tool whose harm matches last dropped them to 6 (MEASURED on its author's own cards).
3. The search also finds every engine switch that changes pixels, from the register. They stand in the index.
   There are too many for the page, which names only `S.switches`.
4. A tool that no recipe names for a long time is not deleted. It moves to the end of the page.
