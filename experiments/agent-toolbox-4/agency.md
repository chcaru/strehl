# Lens A: agency and expression, "can I?"

**One** and **Two** are the two parts of toolbox 3; `One:701` is a line at a0133484c.

1. **The design hands nearly everything out and takes little back**: a picture, a map, a placement file.
2. Of 60 wishes 18 are served, 30 by half, 12 not at all. Many halves live outside Strehl, with no undo.
3. **"Only these planes, in the eye" is not what the printed program does.** The others still take part.
4. **No way up.** Nothing lets an agent change Strehl's own code for one photograph.
5. Of 140 rule words about 20 guard something and 14 limit expression. Seven guards are enough.
6. **The ban on the owner's Develop stands in for a missing undo.** Build the undo, drop the ban.
7. A recipe's old version is kept, but not the files it names. So an undo can give another picture.

## 1. The wishes

ARGUED, none tried. *Did* = agents of the round did it by hand; *owner* = his notes; *brief* = this
round's. **Half**: to be had, but outside Strehl or at the price named. **No**: refused, or no call for
it. Cost: instant; region (a second); picture (seconds); render (about 50 s); shoot.

| # | Wish | From | Can I? | Through, calls, cost | What stands in the way |
| --- | --- | --- | --- | --- | --- |
| 1 | Why is this pixel this colour: which plane gave how much, what the clamp added | did | half | `window`, `fold(on='processor')`, `winner`, `sure`: 2, render, then region | names a winner, not the shares, and nothing after the merge. Round 2's receipt was dropped |
| 5 | Stop just before the clamp and give me that | did | no | | no "stop here"; the prototype's page says so itself |
| 6 | Which of my animals have this fault? | mine | no | | no word for "all my stacks" |
| 7 | One place in seven renders on one sheet | did | half | `fold(w, [r1, r2])`, or `look` with one `beside` | `beside` takes one picture |
| 8 | Look five stops up, in false colour, as height | did | half | `look` of an array made by hand: 2 | `look` answers "3 stops up" and has no way to ask for it |
| 9 | Hair or fibre? How high does it stand? | did | half | `w.planes` and own code, region | depth has one value for 16 px; no call for "height here" |
| 10 | Would the merge keep a hair 3 px wide? | did | half | `made`, `fold`: 2 | `fold` takes no changed planes (finding 1) |
| 11 | My own detector over the whole stack, at full size | did | no | | planes come for a rectangle only |
| 12 | How will it look on paper, or on an HDR screen? | owner | half | `medium`: 1 | no paper profile; no agent sees HDR, only its numbers |
| 14 | Merge planes 40 to 90 only, inside the eye | brief | half | `[fold]` with `inside`: 3, render | the others still act (finding 2); no soft join; restoration off |
| 15 | My own rule for which plane wins on the hairs | brief | half | `vote` and a mask, port: 3, region, then render | not beside the haze rule, not with restoration, not on one-shot stacks |
| 16 | A focus measure of my own | brief | no | | `vote` sees the engine's detail only; `strehl-plugin` reaches the old merge only |
| 17 | This leg from plane 71, as I paint it | did | half | today's depth brush: render | turns restoration and colour carry off for the whole picture |
| 19 | Move plane 57 by half a pixel, by hand | brief | half | edit the placement text: render | it works today; numbers stand as 64-bit patterns, and no call does it |
| 20 | Bend the planes, the antenna swayed | did | no | | port 15, last but one |
| 21 | A clamp of my own for the pit floors | did | no | | the clamp can be left out and not replaced |
| 22 | The haze rule on the wing cases, today's rule on the legs | did | half | two renders and `where`: 4 | `[merge]` is for the whole animal; the recipe has no word for a mix |
| 23 | Glint layer off in the eyes, stronger in one mirror | mine | half | two renders and `where` | "stays shut, on purpose" |
| 24 | Restore only the legs, at half strength, or restore *my* picture | mine | no | | shut |
| 25 | Relight from two captures, polariser crossed and turned | brief | half | `stack('b')`, `move(onto=)`, `where`: 4, picture | two votes leave seams; one shared vote is port 16 |
| 26 | Median, maximum, or something nobody has named, over all planes | mine | no | | `sums` holds running sums only; on a window numpy does it |
| 27 | My own merge, in Python, slow, whole picture, once | mine | no | | no call gives the planes one after another |
| 28 | Change Strehl's Rust and shader for this photograph | brief | no | | no rung for it; the desktop renders with its own program only |
| 31 | One wing without the other in front | did | half | `sums`: picture | on crops, with ghosts |
| 34 | Dodge and burn with a soft brush, by either of us | did | half | `gain` and a mask | the person has no brush before port 12 |
| 35 | Put my picture back, so that he can go on with his sliders | did | half | write a float TIFF with the master's description | **works today**, and One:357 says "not there yet"; as a layer: port 12 |
| 37 | An outline with soft hairs, whose points he can drag | did | half | `subject`, `outline` | wished for by three agents of three; one row of Two:351 and no word |
| 39 | Let an image model draw the lost claw, marked | owner | no | | One:601 "none is proposed"; `fill` takes no source of light |
| 40 | Moss, water or a letterpress sheet under it | brief | half | `reach`, `sheet`: 4, picture | black legs on black have no outline |
| 42 | His version, with the head from mine | owner | half | `where(mask, a, b)` | a recipe has one parent; the mix has no file |
| 43 | An HDR version in which only the glints pass white | owner | half | numpy, Strehl's own HDR export | One:660: only after he has seen one |
| 44 | Same look on seventy animals, each still itself | did | half | a loop in Python | "cannot be said at all" (One:394). It can: Python has loops. It lacks the list of stacks |
| 45 | He drags a slider while I work | owner | no | | one revision for both: my next command is refused |
| 46 | Take back last night's step 7 of 12, keep the rest | owner | half | a switch for each step (One:465) | works for words; an agent's own script is one lump |
| 48 | Do any of this with no agent, by hand | brief | half | handles | the merge half has nothing for a hand: no window, no brush, no line to switch |
| 50 | A print 600 mm high, right the first time | brief | half | `sheet(600*mm)` | the TIFF carries no size in mm; no proof |
| 52 | A walk through focus, as a film | brief | half | `field('planes')` made small, `sheet(film=)` | script; no film leaves Strehl |
| 55 | Shoot planes 12 to 14 again, now | brief | half | `ask`: 1, shoot | "every request waits for your word" (One:492), against decision 6 |
| 56 | Merge the new frames only where the dust was | did | half | second stack, `move`, `where` | no word adds frames to an old stack at a place |
| 57 | Another lamp, or exposure, for some planes | owner | half | `ask` | port 16; the fold does not know what a plane was lit by |
| 59 | Use a tool somebody wrote for a moth, unsure if it fits | owner | half | Two's ladder | no shelf, no search (lens B) |
| 60 | Run my unfinished rule on every stack he shoots from now on | owner | half | "yours" (One:541) | a recipe belongs to one photograph |

**Served**: as written, once built, or by arrays tonight.

| # | Wish, from | Through | # | Wish, from | Through |
| --- | --- | --- | --- | --- | --- |
| 2 | Is this mark in the raw shots?; *did* | `window`, `w.shots`: 1, render once (the prototype of `window` has no `shots` yet) | 3 | Walk through the planes here, the merge's pick marked; *did* | `w.planes`, `winner`, `look`: 3 |
| 4 | Take one stage out and look; *did* | `fold(w, r, without='clamp')`: 1, region (stages after the merge need a render) | 13 | Try 500 merges of the eye tonight, keep the best ten for him; *mine* | `fold(w, [...])`: 1, minutes (the choice needs an eye; 0.2 to 0.7 s each, MEASURED in a scratch copy) |
| 18 | Leave three planes out, the animal moved there; *did* | `fold(stack, r, planes=[...])`: 1, render | 29 | Focus where I want it, the back melting; *did* | `fold(vote, share)`, port: 1, render (restoration off) |
| 30 | Glints as pearls, from planes behind the shell; *did* | `field('planes')`, `things`: 4 (script today) | 32 | Metal that keeps its hue as it brightens; *did* | numpy: picture (then it lives outside Develop) |
| 33 | Even the two wing cases; *did* | numpy or `gain`: picture (the same) | 36 | Take 53 crumbs off, keep the list and the mask; *did* | `fill`: 1, region (script today) |
| 38 | Redraw the broken antenna, marked; *brief* | `move(stands_in=True)`: 2 | 41 | The scarab as a cathedral at night, colours wrong on purpose; *mine* | numpy |
| 47 | "Not that. Darker, here"; *owner* | point and say: 1 (prototype only) | 49 | A true scale bar; *brief* | `ruler`, `sheet`: 2 (the slide) |
| 51 | A stereo pair, a slow turn; *brief* | placement file, two renders | 53 | All beetles at one true scale; *did* | `sheet`, `ruler`, `stack`: 3 (the slide) |
| 54 | A relief for a 3-D printer; its glints as music; *mine* | `field`, own code (16 px a cell; dust becomes a hill) | 58 | "Turn her 12 degrees: this is what you would gain"; *owner* | `ask(shows=)`: 1 |

## 2. What stands in the way

1. **Fields go one way.** VERIFIED: `fold` in the prototype (`tb3-window`, `scripts/bench/__init__.py`)
   takes switches and no planes. Yet `made` is "an edit of `w.planes`, so the engine need give nothing
   more" (Two:186). Wishes 5, 10, 16, 21, 24 and 26 fall together once stages take arrays back.
2. **No weight is not "left out".** VERIFIED in the head of `region-repair.rs`: excluded sources still
   come in "through the mean fallback, the base residual, and the reconstruction hull". MEASURED by the
   first proposal's review: over 1 DN apart at 2.9 % of places, 12,914 DN at most. So "only planes near
   the true depth may draw" (Two:230) promises more than its three lines do.
3. **The brush costs the picture.** VERIFIED: any region repair turns colour carry and the restoration
   off for the whole picture (`colour-carry.rs:183`, `optical-restore.rs:1297`). Neither part says so.
4. **The way down ends at a rectangle** of about 2,000 px. No call gives the whole picture's planes.
5. **The way up ends at main.** VERIFIED: the desktop renders with its own executable (`find_engine`). A
   small program built with Strehl took 41 s (MEASURED, first proposal, rough).

## 3. The rule words, sorted

DERIVED: 140 uses of *must, never, only, refuse, gate, before, may not, cannot, forbid, shut, wait*,
sorted by hand. The other 106 are facts, quotes, needs of the engine or advice.

**Guards: keep these seven, in one place.** Each protects what no undo gives back.

| Guard | Where | What the person sees |
| --- | --- | --- |
| Captured frames are read, never written; deleting asks | Two:211, 289 | one question, with the list |
| Nothing leaves the house unasked | One:547, Two:287 | the exact pixels, *Send* or *No* |
| The rig moves inside limits set beforehand, kept by the rig | decision 6 | one form before the session |
| What everybody gets: defaults, controls, main (rules 51, 57, a review) | Two:279, 280, 332; One:649 | one yes |
| A stranger's code; own code written after reading a stranger's | One:556, 562 | one press an author; one yes |
| The installed program, and any version a person made, are not overwritten | Two:266, 287 | nothing |
| The PC: a new card program is timed on a small window; disk and memory have ceilings | One:683, 703 | nothing, or "needs 144 GB, there are 90" |

**Limits: these go.** Some use none of the words counted.

| Limit | Where | Becomes |
| --- | --- | --- |
| "Stays shut, on purpose": noise, short exposures, restoration, glint layer | One:701 | open by arrays, all of them (4.1); own code inside comes later |
| "Never the whole" of a stack | One:703 | a cost: one plane after another is free of it, the rest is a disk ceiling |
| A program with the haze rule, or on the processor: "refused" | One:697, Two:344 | the first thing to mend: the best masters carry that rule. Until then the reason, and the nearest call that runs |
| *Added* "never exported"; HDR "only after you have seen one" | One:275, 660 | both made whenever wished, with a mark |
| No outside model "is proposed" | One:601 | `fill(by=model)`, always *drawn*; its terms checked first. The owner's third note allows it |
| Light nobody declared "counts as *drawn*" | One:519 | *from the agent's own code*. Every agent of the round worked in numpy: captured light would be stamped *drawn* |
| "Must never touch your saved Develop" | Two:268, One:468 | true until section 5's undo exists; then the agent works in it too, by name |
| Rung 2 "must be shown" a referee | Two:278 | nothing, for one's own photograph; the check is offered. A pearl has no referee |
| Never "call a picture finished that carries a debt"; "need not ask to try" | Two:288 | a mark; it need not ask to **finish** either. All three finished animals carry a debt (VERIFIED, their records) |
| "Every request waits for your word" | One:492 | requests to a person wait; the rig follows its limits |

**The rule under both:** a refusal is allowed where the engine cannot do the sum, or where a guard
stands. Never for quality, taste, debt or proof. *Not cleared* (Two:330) is the pattern: a mark that
travels and blocks nothing. An agent's own merge may even copy the sharpest plane, which the project bans
in its engine. It is marked, and never climbs.

## 4. Exact changes

**4.1 Two doors at every stage: the change to fight for.** In place of One:701 to 706:

> **Whatever Strehl hands out, it takes back, at the same door, and goes on from there.** The shots, the
> placement, the placed planes, their noise, the weights, the sum before the clamp, the restoration, the
> glint layer, the master, each step of Develop. An agent may stop after any stage, change the array with
> its own code, and let Strehl do the rest. Nothing of the agent's runs inside a stage. What comes back
> is named.

```python
s = fold(w, recipe, stop='sum')                      # before the clamp; every stage has a name
fold(w, recipe, sum=my_clamp(s.light, w.planes))     # goes on from there
fold(w, recipe, planes=mine)                         # `made`; a plane with its dust taken out, or relit
fold(w, recipe, weights=my_rule(w))                  # any measure of focus, in any language
restore(my_picture, inside=legs, strength=0.5)       # stages after the merge are calls too
place('scarab', plane=57, right=0.5)                 # px; a new placement, the old one kept
for p in planes('scarab'): ...                       # the whole picture, one placed plane after another
```

> The last line is always open: slow, for a merge that nobody thought of. A port is the same made fast.

Order: planes and weights on the window (with piece 1), the running planes, then the stops.

**4.2 A place in the merge.** Replaces the example at Two:230:

> `fold(stack, recipe, inside=eye, planes=range(40, 91))`. The place is folded twice, as it is and as you
> wish, from separate sums, so that planes left out are truly out. The difference is laid in with a soft
> edge, before the restoration, in the whole and in both halves. Any `[merge]` line may carry `inside`.

No repaired place has gone through the restoration yet (first proposal, 4). It would cure the brush too.

**4.3 An engine of its own.** A new rung between Two's 2 and 3:

> **2b. A changed Strehl, for one photograph.** The agent changes Strehl's code in its own copy of the
> source and builds it. The recipe keeps the commit it began from, the change as text, and the program's
> fingerprint, so the program can be made again. You see one sentence, "merged by a changed Strehl, 43
> lines: pits keep their sharp plane", and a switch: *installed* or *changed*, side by side. Rules 51 and
> 57 speak of what everybody gets, and not of this.

**4.4 Marks, not locks.** Opens the honesty section: "A picture may be anything. It says what it is. A
mark never blocks, and one line holds them all." And `fill(light, hole, by=None)`: "`by` may be grain
from near by, a part from elsewhere, a painted array or an image model. It comes in through the hole's
mask, so it is *drawn*, and its maker is named. The planes are asked first." Beside it: the one trial of
such models drew another animal's wing (`drawing.md`, 4).

**4.5 Small words.** `look(..., lift=5, as_='height', beside=[a, b])`. `stacks(kind='beetle')`: what
there is, so that wishes 6, 44 and 60 are a loop. `outline(...)` with points a hand can drag. `[[mix]]`
in the recipe: two parents and a mask. Section 3 of One gains: "**Your picture goes back tonight.** Write
a float TIFF, linear BT.709, with the master's own description line, as a new file. Strehl opens it, and
every slider works on it" (VERIFIED, `strehl-edit/src/image.rs`).

**4.6 The same for a person**, and a line for the front page: "Whatever an agent can do to a picture, a
person can do by hand: open a place, move through its planes, paint which plane, paint a gain, switch a
line, ask for frames." "Ask for anything. If a plane holds it, Strehl finds it. If code can make it, the
agent writes it. If only the lens can, it asks you. If nobody can know it, it is drawn, and says so."

## 5. Everything revisable by the human

Five acts on **one list**: see what changed, compare, take one out, change it, hand it back with a word.

| Kind of change | In the design | Lacks |
| --- | --- | --- |
| **Stack**: frames added, a plane moved or left out | `[stack]` | new frames join as a named set and replace nothing; a moved plane is a line, old and new |
| **Merge**: switches, programs, places | text versions; `look(v3, beside=v4)` | in the desktop a switch for each line, and the three places it moved most |
| **Develop**: steps, hands, fills | steps as sentences with a switch (One:465) | true for words only; an own script is one lump |
| **Code**: tools, a changed engine | nothing | the text, the sentence and the switch of 4.3 |

**Undo today is one list of 64 whole recipes, in memory, for both hands** (VERIFIED,
`edit-workspace.rs:1196`). The agent's 65th change drops the owner's last one. Mend this before the agent
works in his Develop. To lift:

- "**Every file a recipe names is kept by its fingerprint.** Changing a mask makes a new file, so an undo
  gives the picture back and not only the text." Today they are bare names (Two:223).
- "An agent marks its steps, one line each: `with step('the mirrors evened by half'):`. Each can be left
  out, and the rest runs again. A script without steps is one step, and that is allowed."
- "A handle, a stroke or an outline that a person set is his. The agent may write the program anew round
  it. If it cannot keep his value, it says which one and shows both."
- "Beside each version stands how far away it is: *here*, *a render*, *a build*, *gone with its frames*."
- "**The agent works in the photograph itself. Its changes carry its name and yours carry yours. Undo
  takes back your own last act; each of the agent's has a switch; *as you left it* is one press. A place
  you hold it leaves alone.**"

## 6. What is doubtful

- **Arrays put back in the middle may give halos**: each stage trusts the one before (`engine-ports.md`,
  10). The doors make a wish possible, and not good.
- **The slow door may be too slow to be loved.** A plane is 723 MB; 131 in Python: not measured.
- **Changed engines rot,** and builds eat disk. Perhaps three a year are made. I would keep the rung.
- **One line of marks** has been shown to nobody. **One author** wrote the wishes and judged them.
