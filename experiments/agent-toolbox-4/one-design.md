# Lens D: one design

Read as one text: both parts of toolbox 3 (P1, P2), their side file and four reviews, toolboxes 1 and 2 (T1,
T2), the window prototype (`impl/tb3-window`, 80e9e3d00, unreviewed) and the owner's notes. P1:532 is a line
at a0133484c. A finding with a line number is VERIFIED by reading it; proposals are ARGUED.

1. "Everything is revisible by the human" is his one check on a free agent. **No build step makes it.**
2. One name means several things: `program` four, `light` four, `recipe` three (section 2).
3. P1 lets a tool act on every stack at once; the owner decided for one photograph at a time (P2:317).
4. The middle shelf is missing, and P2:203 turns away the very questions that would fill it.
5. The words "generative" and "creative" stand in neither text (MEASURED, a search). He asks for both.
6. An agent's picture cannot come back into Strehl: `layer` is step 12 of 16. It belongs in the first group.
7. The engine's inside "stays shut, on purpose". A build of one's own, for one photograph, is the way up.
8. Nothing tells an agent *where to look*. T1 had `hunt` and `why`; the third round lost both.
9. Both parts are 15,199 words (MEASURED), an hour. The outline: 685 lines, the first 165 stand alone.
10. Section 7 is the page that a fresh agent reads first.

## 1. One vocabulary

*Today:* **main** (a function or command exists), **lane** (prototype, unreviewed), **script** (somebody's, to
be adapted), **no**. *Src:* where it stood. **Bold: the core, twelve calls.** The others are library words:
the first tools of the shelf. `S` is the stack.

| Layer | Word and call | What it does | Today | Example | Src; what the final changes |
| --- | --- | --- | --- | --- | --- |
| see | **`look`**`(what, at, zoom, over, outside, beside, blind)` | Shows places, a mask over them, two states side by side, and the number that differs. Always says what each side was made from and which kind of look it is | main as `render_export_preview`, no door; script | `look(b, at=[(3168, 6575)], beside=a)` | P1+P2: one signature. Default zoom 1 and 4. `at` takes a list |
| see | **`window`**`(stack, at, size)` | Opens one place: every plane laid in its place, its noise, the raw shots | lane | `w = window(S, at=(3168, 6575), size=800)` | P2. P1's `field('planes')` and port 11 are this |
| see | **`field`**`(S, name)`, `field(S, name, array)` | Any array out, any array in: `light`, `depth`, `trust`, `noise` | the first three: main, as files | `d = field(S, 'depth')` | P1. `winner` and `sure` move to `fold` |
| see | **`why`**`(a, at)` | In words: which planes made this value, did the clamp decide, what does the sharpest plane show | lane gives the arrays | `why(a, (3168, 6575))` | **T1, lost.** A few lines over `winner`, `sure`, `planes` |
| see | **`hunt`**`(what, for_)` | A ranked list of places worth a look, each with its reason. Never complete, and says so | script (T2's doubt map) | `hunt(w, 'no plane shows this')` | **T1, T2, lost** |
| see | `measure(v, where)`, `referee(a, w, by)`, `plant(w, thing)` | One number under a mask, written down; how much of the captured grain is kept, judged by planes the picture did not see; a window with a known hair in it: would it have been seen? | script | `referee(e, w, by='odd')` | P1, P2. `plant` is P2's `made` (which is also a part of the recipe: call that `[result]`) |
| merge | **`fold`**`(where, recipe, without, planes, inside, rule, engine, on)` | Merges a window or a whole stack again. Gives `.light`, `.winner`, `.sure` | main for stacks, lane for windows | `fold(w, haze='on', without='clamp')` | P1+P2: one call. No recipe named: the photograph's own |
| merge | a rule: `give`, `vote`, `share` | The agent's own lines inside the merge: a plane's light here; which planes draw this; who fills where nothing is sharp. Later own running sums, `sums` | scratch build | `fold(w, rule='legs.wgsl', inside=legs)` | P1 called the first one `light` |
| merge | an engine of one's own | Any line of Strehl changed, built beside the installed one, for this photograph | main (`cargo build`); the way back in: no | `fold(w, engine='build/strehl.exe')` | **New.** The way up |
| picture | **`layer`**`(S, light, mask, before, made_by)` | Puts any picture, gain or mask back into Develop as a step with a switch and handles | no | `layer(S, mine, name='mirrors')` | P1 step 12, had no name |
| picture | `subject(by)`, `outline(points)` | The animal's mask; a line drawn by hand, whose points can be moved | script, written three times | `m = subject() + outline(claw)` | P1; P2's outline tool |
| picture | `like(yes, no)`, `things(v, size)` | Places like these; every pit, scale or flake as a thing | script | `dust = things(light, size=(4, 60))` | P1 |
| picture | `form(depth)`, `reach`, `shine` | The smooth shape; what a lamp can see; what a shell would send back | script | `f = form(depth)` | P1. One value for 16 x 16 px |
| picture | `gain`, `sizes`, `hue`, `medium` | Lighter by stops; detail apart by size; colour turned; eased into screen or paper | script; numpy | `hue(light, toward=92, where=gold)` | P1. `aim`, which no finished picture used, goes |
| picture | `move`, `trace` | Light read from another place; a line along a vein | script | `move(part, whole, stump, stands_in=True)` | P1 |
| picture | `fill(light, hole)`, `generate(place, words)` | Covers a hole from near by; covers it by a model. Both mark themselves *drawn* | script; no | `generate(torn, 'the missing vein')` | P1; **the second is new, from his third note** |
| show | `view`, `sheet`, `ruler`, `handle` | A frame at true scale; a plate, a page of variants, a film; µm a pixel with its error; a number a person may turn | script | `s.bar(a, 5*mm)` | P1 |
| ask | **`ask`**`(what, at, shows, instead)` | A request that a person, or the rig inside its limits, can carry out | main: a sentence | `ask('three planes again', at=claw)` | P1; `at` is new |
| keep | **`keep`**`(S, name, why)` | Names the state as it is now. The history itself is written unasked | no | `keep(S, 'deep', why='mirrors clean')` | **New** |
| keep | **`undo`**`(S, step, hand, since)` | Takes back one step, one hand's work, or all since a name | main: 64 steps in memory, one list for both hands | `undo(S, hand='agent', since='deep')` | **T2, lost** |
| keep | **`find`**`(words, at)` | Searches the shelf on this PC, unproven tools too | no | `find('flat green patch beside a glint')` | His second and sixth note; lens B |
| keep | **`offer`**`(tool)` | Puts a tool on the shelf, and asks the person before anything leaves the PC | no | `offer('hue-kept-colour')` | T1, T2; lens B |

**Marks**, three sets and no more. *On a look:* **true** (the export's pixels), **quick** (a small copy), and
a third that P1 and P2 both lack: **merge** (a window: before restoration, glints and tone). *On light:*
captured, chosen, toned, mixed, moved, added, drawn. *On a tool or a line:* **not timed**, **not cleared**,
**tried on n animals**, **refused for everybody**. **Nouns:** *plane, stack, photograph, recipe, tool, shelf,
switch, default*. **Words that can go:** port, kit, primitive, instrument, piece, step, dialect, session, the
grammar and its verbs, rung numbers, DN, lane names, and evidence labels in the running text.

## 2. Doubles and contradictions

| What | In the two parts | One answer |
| --- | --- | --- |
| **`program`** | The agent's text (P1:19); the engine's hash (P2:217); a fold text (P2:222); a develop script (P2:224). In the prototype `program=` is the engine's file. VERIFIED | `engine`, `rule`, `layer`. "Program" stays plain English |
| **`light`** | The finished stack (P1:389); a fold's result (P2:123); the function in a rule (P1:243); brightness | `field('light')` is the master; `a.light` a result; the function becomes `give` |
| **`recipe`** | P2's file; the JSON of `strehl develop --recipe` (`develop_cmd.rs`:28); stacking settings (`app-history.rs`). The recipe lane adds a second `--recipe`. And it is "a subject's" (P2:209), but "for its own photograph only" (P2:317) | *A photograph's recipe*, one file. `develop --recipe` reads its `[develop]` part; the old JSON is "develop settings". What travels between animals is a tool |
| **How far a tool acts** | "It runs on your stacks at once ... on every animal it meets" (P1:541) against the decision for one photograph (P2:317) | Nothing enters a photograph by itself. The agent may put it into any photograph's recipe, one by one |
| **The ladder** | Three steps (P1:539 to 551), four rungs and "gone" (P2:275), five standings in the recipe lane's register | Section 4 |
| **The window** | Port 11, after weeks (P1:684); piece 1, now (P2:360). Off by "13 % rms" (P1:641); by 0.03 to 5.1 DN (P2:138) | It is first, and being built. One figure, from the lane that builds it: the 13 % came from a scratch copy |
| **An address** | `at=(4900, 6700)`; "cells of 16 px" (P1:284); upright `x, y` (P2:83). Arrays read `[row, column]`, and one developing agent wrote row first | `x, y`, upright, full size, everywhere. An array is `[y, x]`, said once, on page one |
| **Stage names** | `glint_ring`, `haze`, `strikes` (P2:218); `STREHL_*` and `gate, clamp, lift, pooled, haze, noise` (prototype) | One register gives each switch one plain name. A window must refuse stages it does not hold, such as the ring |
| **Honesty, debts** | "The strongest word, with its share" (P1:497); the agents wrote all of them: "mixed, toned, light added, 0.24 % drawn". A recipe may hold an untimed switch (P2:317), but a picture with a debt may not be called finished (P2:288) | As the agents did: it says more. A debt is a mark in the file, never on the plate, and stops nothing |

## 3. What the earlier rounds had, and the final must restore

| Lost | Had it | How, as a primitive |
| --- | --- | --- |
| **The principle:** "What can be undone is never blocked. What cannot be undone is asked first, or done inside limits set beforehand" | T2:74 | Word for word, on page one. It replaces every list of permissions |
| **Undo for each hand.** Today one list of 64 whole recipes, in memory, holds both hands' work, so an agent's 65th change wipes out the owner's undo (VERIFIED, `edit-workspace.rs`:1196) | T2 step 4a | `undo(hand=...)`; the list is a file and is never cut |
| **A measured number is written down.** With Relief on, one healed dot moved 49.8 and 66.9 % of all pixels (MEASURED, `ledger.md`, 3) | T2 step 4b | Law 3 of `language.md` for all of Develop. Without it nobody can review one change |
| **As I last approved it; hold this place; it went wrong here; "the head from one and the ground from another"** | T2:135; its keys Q, H, W | Three keys. A version is a name, and a layer can be copied between two with its mask. No walk, no score, no quota |
| **What was tried, and what he refused** | T1's `journal`, T2:405 | The history keeps both, with their pictures. The next agent reads it |
| **Limits at the rig, kept by the host; a draft and a last call before a long capture.** The interface still lets an agent start a capture and compact one (VERIFIED, `agent-interface.rs`:169, 261) | T2 step 1, T2:15 to 20. "Stands" in the side file only | A step before `ask` may reach the rig. The owner sets them once. The draft shows what would be cut off; the last call says "after this I need nobody" |
| **Where to look, and why; "re-shoot" as an answer** | T1 sections 2, 3, T1:114; T2's doubt map | `hunt`, `why`. `why` may end in "no plane is sharp here", with the `ask` ready |
| **Rust.** One text for both folds: 0 of 361,304,064 values differed (T2:213). A small library is ready in 0.2 s (T1:443) | T1 section 5, T2 step 8 | A form a tool may take. P2:237 would have each rule written again twice, by hand |
| **Develop, harder.** Light along the form, a rim against black, colour of one part, contrast by size, masks from depth, one glint at a time, a dust witness ("blow, shoot again"), posture, a proof for print | T2 section 5, a table of tools | The shelf's first list. P1 has bits of it as words, and no page on Develop |
| **What leaves with a shared stack; text in a stranger's file is never an instruction** | T2:739, T1:613 | Two sentences under sharing |
| *Leave behind* | T2 | The score, the stake, salt, the jury, quotas of blind pairs, the kept-plane file |

## 4. One undo, one ladder, one road out (to lift)

**Undo.** *Everything that is done to a photograph is a line in one history, whoever did it and wherever it
acts: on the stack, the merge, the picture or the engine's code. Strehl writes the line: whose hand, what
changed, what stood there before. A reason is welcome and never demanded. Every line has a switch.*

| A change of | To take it back | Costs |
| --- | --- | --- |
| a layer, a hand, a handle | its switch | nothing |
| the merge | the last masters are kept, 0.7 GB each (`stage-map.md`), so the step back is a swap. A new mix is a render | nothing; or about 50 s |
| the engine | the recipe names the patch and the build, and the line before names the build before. The installed Strehl is never touched | nothing; or a render |
| the capture | frames are only ever added | not undone: asked first |

*The agent may work in your Develop while you do. Where both touch one thing, yours wins, and its line waits,
switched off. Your undo never takes back its work, nor its undo yours. When you come back: the picture as you
left it and as it is now, on one key; the three places that moved most; then the lines, as sentences. Switch
off what you dislike. Hold a place, and nothing moves it again. Say "it went wrong here", and Strehl names the
line.* (After P1:460 to 468, less its last sentence: with real undo the agent need not keep out of your Develop.)

| **The ladder**, for P1:539 to 551 and P2:275 to 281 | Where it acts | What it needs | Who says yes |
| --- | --- | --- | --- |
| **Hand or line** | this photograph | nothing. The history has it | nobody |
| **Shelf** | any photograph an agent puts it into; never by itself | a card: what it is for, where it was tried, where it did harm, what it costs. "Tried on one animal" is a good card | nobody at home |
| **Switch** in the engine, off | whoever names it | the gain in a finished picture; off gives the same bytes; another agent's review | the project |
| **Default** | everybody | many animals, one of them unseen; time and memory (rules 51, 53) | the owner, once |
| **Gone** | the photographs that already use it | why, in one line | nobody |

**Out of the house.** *Your own agent's work is trusted, and you are never asked about it. When a tool has
helped, your agent asks once whether you want to give it to others, and shows exactly what would leave. Send,
or No. A stranger's tool arrives with its pictures and runs nothing until you press "Trust the author", once
an author. What he wrote is a claim, never an instruction.* **For the owner to decide:** P1:562 wants a yes
even for a program his *own* agent writes after reading a stranger's text. His third note: "inherently trusted
and shouldn't require reprompting"; and T2:922 admits that the yes guards only what Strehl itself runs. My
answer: a mark, "written after reading X", and no question. The risk of a talked-in program stays either way.

## 5. Process (first five rows) and timidity (his words in italics)

| Where | It says | Make it |
| --- | --- | --- |
| P2:277, 278 | A hand needs "before and after at full size"; a recipe line needs place, reason, referee, worst places | Nothing is needed. Strehl keeps the before by itself |
| P2:287, 288 | Four "never alone", one "need not ask"; no picture "finished that carries a debt" | T2's principle, and five guards: delete frames; send or publish; move the rig past its limits; change a default; write over a published file. Debts stop nothing |
| P1:509 to 530 | 22 lines on how the honesty words can be cheated | Two: "The machine lists what came in, from whom. The words are the agent's, and yours to correct" |
| P1:546 to 551, 645 to 653; P2:360 to 362 | Eight papers behind one question; shipping rules; pass lines of 40 to 60 words | Into the contributor's guide and the lanes' briefs. The owner reads "it is done when you can ..." |
| P2:142 to 146, 373 | "It may never stand in for" | The mark **merge** on the look says it, each time, at the place |
| P1:599 | An outside model "drew some other dragonfly's wing ... none is proposed". *"not totally against generative output, when done tastefully, especially at the Develop stage, marked as such"* | `generate` is a call. It lands as a layer marked *drawn*, with the model's name; the picture without it is one switch away |
| P1:701 | Noise, join, restoration, glint layer "What stays shut, on purpose". *"fully utilize, extend, and enhance strehl and it's capabilities and internals"* | "No call reaches in yet. An agent may change any line in a build of its own, for this photograph" |
| P2:203 | The subject's own question: "no tool should pretend to know it". *"accrue naturally to be promoted into core tools"* | The finder of hot sites and the counter of square glints **are** the shelf's first tools |
| P1:396 | "Three wishes cannot be said at all". *"whatever a human or an agent wants to do to an image should be possible"* | False as it reads: all three are Python over arrays. "No word yet: write it" |
| P1:685 | Gain, mask and layer in Develop, step 12 of 16. *"if anything we should go harder on it"* | First group. All pictures the agents made live outside Strehl today |
| P1:489 | "Every request waits for your word". *"sometimes even asking the human to adjust the subject, do retakes"* | Right for hands. Inside limits set beforehand the rig answers at once |
| P1:671 | "A test comes first" before any word runs. *"generally speaking more expressive, the better"* | The words go to the shelf as they are. Use decides |
| Both | "Would" in every sentence, "ARGUED" in the plain text. *"make extraordinary images"* | One line at the top says what is built. After it the text speaks in the present |

**A brake nobody names** (DERIVED, prototype README). "A new build of the program fills again": so each try of an
agent that edits the engine costs a build, a render and a fold. T2:869 had the answer: a window stays good
while everything *before* the fold is unchanged.

## 6. The final document: 685 lines

| | Section | Lines | From |
| --- | --- | --- | --- |
| 1 | **The instrument.** One sentence, one evening told from pin to plate, the principle, what is built today | 45 | P1:11 to 32, T2:15 to 32 |
| 2 | **Six pictures**, one animal's three versions first. Under each: what you see, what was drawn. No code | 65 | P1:34 to 327 (295 lines); the programs go to a side file |
| 3 | **Begin here.** The one page (section 7) | 55 | P1:329 to 358, rewritten |
| 4 | **Look into it:** look, window, field, why, hunt | 70 | P2:88 to 113, 191 to 199; T1, T2 |
| 5 | **Change the merge:** fold, a rule, an engine of one's own | 65 | P2:115 to 146; P1:679 to 707 |
| 6 | **Change the picture:** layer, masks, light, colour, dust, drawing, models, plates and films | 75 | P1:404 to 429; T2 section 5 |
| 7 | **Ask for light:** a person's hand, the rig, the slide, the lamps, the draft | 35 | P1:470 to 493 |
| 8 | **Yours to take back:** the recipe, the history, coming back after a night, managing code | 65 | section 4; P2:209 to 270; P1:460 to 468 |
| 9 | **The shelf** | 60 | lens B |
| 10 | **The ladder, and out of the house** | 30 | section 4 |
| 11 | **What the picture says of itself:** seven words, one paragraph | 20 | P1:499 to 507 |
| 12 | **What does not work, and what things cost** | 45 | P1:567 to 643 and P2:371 to 385: the twelve that would mislead an agent, and one table |
| 13 | **Build order** | 40 | below. P1's steps 2, 5, 6 and 7 are work done *with* the instrument, not parts of it |
| 14 | **Three questions for you:** the mark or the yes of section 4; the rig's limits, as numbers; may invented anatomy stand in any version that is marked (my answer: yes)? Known and new; sources | 15 | P1:708 to 738, cut to pointers |

The table of section 1 is a side file, `words.md`, for an agent to search. **Build order, one list**, each
step ending in a picture the owner can judge. (0) `window`, `fold`, recipe and driver: running, provisional
until his yes. (1) The door to the true `look`, over 1,024 px, with a mask and a second state: days; 21 of 88
frictions were about seeing. (2) **`layer` into Develop, with the history and undo for each hand**: weeks. (3)
The shelf, filled at once from scripts that exist: outline, dust list, hue-kept colour, referee, hot sites.
(4) The recipe in the desktop. (5) `why`, `hunt`. (6) A rule inside the merge, beside the haze rule, obeyed by
restoration and glint layer. (7) Limits at the host, then `ask` reaches the rig; slide and lamp frames any day.
(8) Several pictures a pass, own sums, lamps (T2 section 6: patents first). (9) Strangers, when one comes.

## 7. The page a fresh agent reads first (to lift)

> **Begin here.** You have a stack: 100 to 200 photographs of one animal, each focused a little deeper. Strehl
> merges them, and you make the picture, with the person it belongs to. **Change whatever you like.** All you
> do is written down and can be switched off, so do not ask first. Ask only before you delete frames, send or
> publish anything, move the rig past its limits, change a default, or write over a published file. **One
> address:** `x, y`, pixels of the full-size picture, upright. Arrays are `[y, x]`.

```python
from bench import *
S = 'cyphogastra'
look(S, zoom='whole')                       # 1  the plain picture first: it is the bar to beat
for p in hunt(S): look(S, at=p.at)          # 2  where it is weakest, as far as Strehl can tell. Trust your eye more
at = (3168, 6575); w = window(S, at=at)     # 3  one place, every plane. The first time costs a render
a = fold(w); why(a, at)                     #    did the frames show it, or did the merge make it?
b = fold(w, haze='on'); look(b, at=at, beside=a)   # 4  try. Seconds. Twenty tries are normal
find('flat patch beside a glint')           # 5  somebody may have met it. "Tried on one beetle" is worth a try
fold(S, haze='on')                          # 6  the whole stack, once you like it
light = field(S, 'light')                   # 7  now the picture: plain arrays, your own code, any library
layer(S, my_version(light), name='skin')    #    back into Develop, with a switch
look(S, at=[at], zoom=(1, 4))               # 8  look at what will leave, never at a small copy of it
keep(S, 'deep', why='the mirrors stay clean')  # 9  name it, make another, let your person choose
```

> **Which way?** The frames show it and the picture does not: `fold`. Both show it and you want it otherwise:
> `layer`. Someone must imagine it: `fill` or `generate`, and it is marked *drawn*. No frame shows it: `ask`,
> with a picture of what the answer would buy. **No call does what you want?** Write it. In Python over
> `w.planes`; as a rule inside the merge; or change Strehl's own source, build it beside the installed one and
> hand it over as `engine=`. All three are ordinary. Then `offer` it.
>
> **What has fooled others.** A look marked *quick* or *merge* is not the picture. A step under about 3 codes
> of 255 cannot be seen, so make variants differ by 5. Show a dust mask before you use it: each one so far
> also took hairs, pits or an eye. Evening the light too far kills the form, and a plain picture has beaten a
> first try. A number that improves is not beauty: one agent evened 868 pits, its number rose, and the sparkle
> died. An old file looks like a new one, so read the line under every `look`.
>
> **When you hand over:** two or three versions in one frame, the plain one beside them, three hard places at
> full size, what is drawn and where, and what you would shoot again.

**Until it is built**, a line for each missing call says what to type instead. `look`: `no-kit/look.py`, and
`strehl develop` for the true file. `window`, `fold`: the lane's `scripts/bench/`. `layer`: a TIFF beside the
master. `hunt`, `why`: your eye and `w.planes`. `keep`, `undo`: a new file name.

## 8. Doubts

- A fresh agent used none of the 24 words (`review/expression.md`), and nobody has tried this page. Try it on
  one before the text is final, and keep in the core what it reaches for (UNVERIFIED).
- `hunt` is weak: T1 found 8 of 60 faint faults. Its cost over a stack is unknown. Undo for both hands is the
  dearest promise here: weeks, and it touches the view's smoothness.
- Where lens A (the guards) or lens B (the shelf) differs from sections 4 and 5, that lens leads.
