# Lens B: the middle shelf, shared tools

**In short.**
1. The shelf already exists, and it is not `scripts/`. It is *the last agent's folder*.
2. Shared scripts were used when the page that starts the work named them. 40 of 47 were never named.
3. One tool, a look, was passed from beetle to beetle. Its page, with what carried, is the model for a card.
4. **The change to fight for: the fourth layer becomes the shelf.** The 24 words are its first stock.
5. A tool goes on with one file and one sentence. Strehl writes the rest of its card by running it.
6. An agent reads one page, asks in words, or *tries every tool at one place*.
7. A tool that failed somewhere stays, and says where. "Refused for everybody" is a reason to keep it here.
8. Strehl measures the speed. Nothing slow runs inside a render. Unused, the shelf costs nothing.
9. Trust: your own agent, never asked; the repository, read at its door; anybody else, one press, once.
10. The shelf is a home and not a waiting room. Some tools climb into the engine. Most need not.

Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. Nothing was rendered. The counts are by three small
scripts in this lane's scratch folder.

## 1. Findings

**F1. Tools are used where the work begins.** The 47 scripts of `scripts/` were searched by path in 1,763
texts of 97 lanes and reviews, and by name in 55 briefs (MEASURED, `use.py`). `strehl-control.py` is named by
21 lanes and reviews: it stands in `AGENTS.md` and in 7 briefs. `check-defaults.py` is named by 18: every new
switch must pass it. Five others have 1 to 4. **The other 40 have none, and no brief names them**, `crops.py`
and `second-subject.py` among them. One lane names `research.py`, a good local search that stands one page
behind `AGENTS.md`. **So a search command alone will not open the drawer.**

**F2. Agents do reuse: they copy a neighbour.** 121 files say that they were copied, and `render.py` was
copied 15 times (MEASURED, `bench/README.md`). A copy worked yesterday, cannot change under you, and may be
altered. The shelf must keep that, and add what a copy loses: where it came from, and what the next one
learned (ARGUED).

**F3. One tool has been shared for real.** The look of the black jewel beetle was put on the Cyphogastra by
another agent. Its page, `look-b-deep.md` (branch `impl/agent-develop-sternocera`), now marks its steps:
*carried*, *changed*, *did not fit* (VERIFIED). The split into level, shapes and grain carried; the fade to
white made plaster of rose mirrors. Its author now asks (`toolbox-replay.md`): "A shared tool should gain a
line from everybody who uses it".

**F4. What is refused is lost, and one animal pays.** One rule brought three of the green scarab's brightest
places from 65 to 88 % of the captured light to 97 to 109 %. It darkened the dragonfly, so nobody has it (Part
two, section 1). Part two promises that such code "stays within reach of that animal's recipe". Today it does
not: of the nine choices that did not get in, eight have no switch in main's code, and the ninth name has
another value there (VERIFIED by search). This one lives on a side branch.

**F5. An engine patch goes stale in days.** The round's records keep 20 patches of engine code. 15 fitted the
tree they were committed to. One to six days later **8 of those 15** still fit main (MEASURED, `rot2.sh`; it
does not say that they build). The fold port's own patch is one of the other 7.

**F6. Words find a tool, if the card speaks of symptoms.** MEASURED once, by the author of the cards
(`find.py`). 28 draft cards were frozen, then 41 complaints taken from other agents' logs. 21 had a card that
fits. By names only it came among the first three 5 times (chance: about 3); with a sentence of symptoms 14
times; **with where it held and where it failed, 16 times.** Python's own SQLite did it, in under a
millisecond. **It cannot say "nothing fits":** the other 20 scored much the same. So the shelf says "nearest",
never "found".

**F7. A small shelf is read, not searched.** All 28 cards are 8 kB, about 2,000 tokens (DERIVED). Studies of
agents' skill libraries (VERIFIED in the abstracts only): past some size the wrong one is picked
([one](https://arxiv.org/abs/2605.24050)), look-alikes do more harm than size
([two](https://arxiv.org/abs/2601.04748)), and it helps to retire by what happened
([three](https://arxiv.org/abs/2605.19576)).

**F8. `strehl-plugin` is the wrong door and the right rule.** Its operators are compiled in, and `--focus` is
refused on the default merge (VERIFIED, `docs/ARCHITECTURE.md`, section 8). But there a focus measure *has no
way to declare its own noise*: the host measures it. **So for the shelf: the author says what a tool is for,
Strehl writes what it did.**

## 2. For the final text: the shelf (may be lifted)

**The shelf holds what one animal taught and another may need.** A tool is a folder: one file that runs, one
card. Your agent reads the page when it begins, takes a tool in one line, changes it, puts back what it made.

```python
shelf()                                    # the page: one line a tool, by the stage it works at
shelf('flat patches with straight edges')  # the same page, nearest first, and what is unsure
shelf(w)                                   # try every tool that can run on this window: one sheet
hold = use('hue-ceiling')                  # loaded now and not before; name and hash go into the recipe
hold = use('hue-ceiling', mine=True)       # a copy beside the recipe, yours to change; it knows its origin
put(hold, 'mirrors that turn pale or like plaster when they get bright')
```

**What a tool may be.** All take and give the plain arrays of the fields, with Part two's one address.

| Form | Where it runs | Measured so far, on a busy PC | What it may promise |
| --- | --- | --- | --- |
| **A line of a recipe** | the engine | nothing of its own | the switch's own cost |
| **A fold program** | in the merge, on the card | in the scratch port: ready in 0.13 s; 0.45 to 0.65 s on a window; 0.5 s more on a render, one pair (`engine-ports`, 5) | near the engine's speed, on whole stacks |
| **Python over arrays** | beside the engine | a grade of a whole picture: 42 s, later 13 s (`eye-and-hand`) | quick at a place, slow on the whole |
| **Compiled code**, such as Rust | beside the engine, in its own process | built in 0.2 s; 0.2 ms a million places (first toolbox, 5) | near the engine's on the processor |
| **A change to the engine**, a patch | an engine built for this photograph | none | the engine's speed, the shortest life (F5) |
| **A look or a method**, a page | the agent's hands | none | nothing: it is advice |

**Whatever runs inside a render runs at the engine's speed. Whatever is slow runs beside it. Both print their
cost.** Strehl times a tool each time it runs. *Fast* means: under a twentieth more on a render, or a
screenful in a tenth of a second (guesses). Slow tools are welcome at home. Before one goes to other people
your agent writes a fast form, with the slow one as its test. **Unused, the shelf costs nothing:** a render
loads a tool only when its recipe names it. A test holds this: none named, the same bytes and no file read.

**The card has two halves, and only the first is written by hand.** (An example. The rows are made up.)

```toml
answers = "Mirrors and metal that turn pale or like plaster when they get bright."
takes = "level of a part, hue"   gives = "level"   form = "python"   stage = "develop"
unsure = "It changes the order of lightness between hues, on purpose."
fails_on = "small/matt-scales.npy"     # an input that shows its harm
# from here on Strehl writes
[[ran]]  animal = "Cyphogastra"    result = "carried"    picture = "1.jpg"
[[ran]]  animal = "green scarab"   result = "changed"    what = "ceiling 0.82 to 0.74"
[[ran]]  animal = "weevil"         result = "taken out"  why = "matt scales went dull"
[cost]   place = "0.2 s"   whole = "11 s"   word = "slow"   last_ran_on = "engine be80bd67"
```

**The rows come from the recipes. Nobody fills in a form.** When a picture is finished its recipe is read. A
tool used as it was: *carried*. With another number: *changed*, and which. Tried and removed: *taken out*,
with the reason. *How sure is it?* One word, worked out from the rows: **new** (only the animal it was made
for), **carried** (another animal too), **mixed** (helped some, harmed others, all named), **refused for
everybody** (kept for those it helps), **stale** (its small case comes out differently now), **gone up** (use
the engine's). No score.

**What comes back when nothing is certain.** Each line says why it came up, what is different on this animal,
and what it costs to find out. A tool that cannot run is listed too: its idea may be what is needed. A search
that ends with nothing taken is kept: it tells which words and tools are missing.

```
shelf('dark holes in the brightest scales')      nearest three of 28. None is certain.
flake-rank   refused for everybody. Green scarab: three bright places from 65..88 % to 97..109 % of the light.
             Harm: dragonfly, 19 of 23 brightest places too dark. Here: metallic scales, short exposures.
             CANNOT RUN: a patch for an older engine. Read its idea.
glint-ring   mixed. Square glints on eight stacks. The same places, another fault.   try: 0.5 s
hue-ceiling  new. For pale mirrors, not for holes.                                   try: 0.2 s
```

**The surest search is to try.** At half a second each, `shelf(w)` can run twenty fold programs on a window in
about ten seconds (DERIVED). They lie on one sheet, today's picture first. It shows where each moved something
and picks none. The recipe then says "one of twenty tried", since twenty tries find luck too.

**Where it lives.** `shelf/<name>/` in the repository (`tools/` holds the camera's programs). The installed
Strehl carries the same folder. Your own shelf is a second folder beside your library, and is read first. The
page, `shelf/README.md`, is made from the cards, 60 lines at most. **It will not be another drawer:** (1) *It
is named where work begins*: in `AGENTS.md`, in every brief, on the toolbox's first page; for agents that read
[skills](https://agentskills.io/specification), as one skill of about 100 tokens. (2) *The instruments point
to it*: when `referee` reads low, its answer ends with one line of the shelf. (3) *Taking is easier than
copying a folder, and changing is allowed.* So do laboratories on
[protocols.io](https://journals.plos.org/plosbiology/article?id=10.1371/journal.pbio.1002538): a fork stays
linked to its original. (4) *It opens full* (section 3). An empty shelf is visited once (ARGUED).

**Putting a tool on it.** `put` asks for the file and one sentence in a photographer's words. The rest it does
itself. It runs the tool where it came from, and the picture must come back. It turns typed numbers into
handles, leaves the animal's typed places behind, and takes out paths and private names. It shows the three
nearest cards: a new tool, or a row on one of these? No review and no count of animals stands in the way.
*New* is an honest word.

**When the engine changes.** A new version is a new hash, and an old recipe keeps the old one. Nothing is
tested by calendar. A tool used on an engine it has not met runs its small case first: *same*, or *moved,
look*. For a fold tool that case is the few planes that show its fault: four took 26 MB and met nine settings
in a second (`lab.md`, 7). In the repository one should stay under 2 MB, or be planted.

**What your agent says.** To put a tool on *your* shelf it asks nothing: you see it and can take it away. To
send one out it speaks once, when a picture is done: *"The colour rule from the Cyphogastra has now helped on
three of your beetles, and it made the weevil dull. It could go to the shelf that everybody has: these 90
lines and four crops. Send it?"* A no is kept. Part one lists what lies behind the question.

**Trust.** *Is it safe to run?* is asked once, at a door. *Does it help here?* only the card can say.

| Whose tool | Before it runs |
| --- | --- |
| Your own agent's | Nothing. It "is inherently trusted and shouldn't require reprompting of trust" (his third note) |
| On the repository's shelf | Nothing more: Strehl itself comes from there. So somebody of the project **reads the code** before it goes in, for harm to a PC and not for merit |
| Came with a stranger's stack or recipe | If its hash is on your shelf already, nothing. Else "Trust the author", once for each author |
| Your agent wrote it after reading a stranger's words | One yes, as Part one says |

Each Strehl signs its tools and rows silently, with its own key (proposal 2 tried the method: nine cases of
nine). Other people's rows show as *their claim*. A signature says who, never good.

| Up, down and out | When |
| --- | --- |
| **Up**, to a switch | It stands in a third animal's recipe, or it mends a fault of Strehl. Then rule 57's picture, both folds, an unseen animal. Its rows start that proof and do not finish it: a tool is kept where it helped |
| **Down**, from a switch | Refused as a default. **Before its code leaves main it goes on the shelf**, with its harms |
| **Off the page**, still found by asking | It has gone up, another replaces it, or it did not run at its last use and nobody mended it. Little use is no reason: a tool for dragonflies waits for a dragonfly. Only its author, or harm to a PC, deletes it |

## 3. What would stand on it on the first day

All of it exists as files, none with a card. Part one's words are in *italics*.

| Tool | Held on | Harm, or doubt |
| --- | --- | --- |
| Level, shapes and grain apart; colour ceiling by hue | two beetles; one | a plain blur makes glows; by pixel it flattens mirrors |
| *`fill`* by light and hue; outlines by structure, by colour | three animals; one each | never finds the dust; black legs need typed points |
| The look "B-deep", a page | made on one, tried on a second | several steps belong to the first animal |
| *`like`*, *`things`*, *`sizes`*, *`aim`*, *`medium`* | small trials | on the scarab dust took the eye and hairs too |
| *`form`*, *`reach`*, *`shine`*; *`sheet`*, *`view`*, *`ruler`* | smooth shells; the weevil | wrong on fine relief; the scale is good to 4 in 100 |
| Fold programs `focus`, `sheet`, `even`; `lantern` as a warning | one animal each; none | need the port; `even` stains the ground |
| Haze rule with its floor, glint ring, strike rejection | the best masters of three beetles | their debts, as in Part two |
| `flake-rank`, the veil at a step, the depth window | one animal each | refused, parked, stopped; the code no longer fits |

## 4. Exact changes for the final author

1. **"Four layers: the eye, the fields, the ports, the shelf."** One fresh agent wrote that the 24 words
   "added nothing"; one who developed a beetle would have used seven. The text keeps `look`, `measure`,
   `field`, `window`, `fold`, `ask`, and a call that runs one's own function at a place. The other words
   become cards, and the table of 24 leaves the text.
2. **The ladder gets its missing rung**, between a recipe line and a switch: *"A tool on the shelf. Shown: it
   runs from the shelf and gives its own picture back. Checked by: the machine. Said to you: nothing at home,
   one question before it leaves the house."* The rung *Gone* becomes *Back to the shelf*.
3. **Section 2 replaces Part one, section 9.** Decided: `shelf/`, and a second folder of one's own. The bar
   there ("helped on animals of the same kind and its harms are known") is for *sending*, not for shelving.
4. **The recipe names its tools** in order, as `[[tool]]`: name, hash, stage, numbers, inside, why.
5. **Drop from proposal 1:** three stacks and a review before the shelf (by its own words its best case "would
   have failed step 1"), ten tools at most, WebAssembly. **Keep:** one folder a tool, the input that makes it
   fail, no ratings, equal bits inside the fold.
6. **Mend the port first.** A fold program is refused beside the haze rule, and the best masters of three
   beetles carry that rule. Until then the fastest form cannot touch them.
7. **Build it small, right after `window`:** the folder, the first cards, `shelf`, `use`, `put`, the page.
   *Done when* a fresh agent with a new animal and no hint takes a tool, changes it, and leaves a row. *Stop*
   if after five animals no tool was taken twice: then the last agent's folder was enough.

## 5. What I doubt

**The search test is weak:** one person wrote cards and answers, had read similar complaints, and mended the
script after its first run. **A row can mislead:** *carried* means that an agent kept it. The person's choice
between finished pictures should mark the rows of the one he chose. **The repository's door is a person's
time.** That will limit his "big flywheel" more than any format. **Python from the repository runs with full
rights.** No sandbox is claimed. The limits named here are guesses.
