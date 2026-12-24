# Review of the five additions to the agent toolbox (pass D), and of the rule changes

Lane `tb5-review-additions`, 2026-12-24, on main `fa63f3752`, by a reader who wrote none of it. Read: the main text and
the side files on the additions, the diff of pass D, both rule commits, the briefs of M0, M2a and P1. Nothing was run.
VERIFIED: read in a file or on a named page. DERIVED: follows by reasoning or sum. ARGUED: a judgement.

## Verdict

| | Part | Verdict | Blocks |
| --- | --- | --- | --- |
| 1 | Compositions that move and answer | **Fit with a change.** The promise is right. The model holds about half of this week's films, and its own example computes something else | P7 |
| 2 | One search, templates, votes, strangers | **Fit with a change.** The form of the card and of the index line must change now, while M2a writes it | **M2a**, M2c |
| 3 | Studies | **Fit with a change.** The word is good. `keep` and `put` each mean two things on a page | M5 |
| 4 | Help | **Fit with a change.** The paragraph does not get a fresh agent to the first call, and the test can hardly fail | **M0** |
| 5 | Functions replaced at run time | **Fit after one sentence.** "Nothing is claimed" follows a claim | nothing |
| 6 | Decisions and rules | **Fit with a change.** No default is freed in words. One amendment can be read as freeing analysis scripts | nothing |

## Help (M0 is running)
- **H1. BLOCKS M0. The paragraph says to type `help()` and not where.** No import, no folder; a plain Python opens its
  own help (DERIVED). `strehl help` "prints the same" there, but in `help.md` it "goes on" listing the commands, and
  `tonight.md` says that no `strehl` is on the PATH (VERIFIED). And "what you do is a step and can be taken back" is
  false for the guards. The whole paragraph, new, for the day when `stack` and `look` run too: "**Working on a
  photograph: the toolbox.** In the repository's folder type `python scripts/bench`: every call on one screen. `python
  scripts/bench "take a crumb off an eye"` finds the call, tool or study for what you want. In a script: `import sys;
  sys.path.insert(0, 'scripts'); from bench import *`, then `S = stack(name)` and `look(S, at=(x, y))`, which prints the
  path of the picture it drew: open it. Every step of a photograph, from the shots to the last curve, can be changed and
  taken back. Deleting shots, sending anything out, the rig and everybody's defaults cannot: `help('guards')`. Ask there
  before you write a tool, and `put` a good one there."
- **H2. BLOCKS M0. The measure tests the lookup, not the cause.** The lens note found the cause (VERIFIED, `shelf.md`
  F1): scripts were used when the page that starts the work named them, "so a search command alone will not open the
  drawer". The test tells its agents to read, then asks for one of eighteen lines on one screen; most would pass
  (ARGUED). At M0 only `window` and `fold` exist. For the last two sentences of M0's last cell put in: "In a copy with
  the paragraph two fresh agents get a whole job on the made stack, and nobody tells them of help. It is written down
  which calls they reached for, and what they wrote by hand that a call does. Two more get it in a copy without: if they
  reach for as much, the paragraph is not the cure. Ten questions follow, for the calls that exist; one whose call is
  not built must be answered *not built, and by hand it goes so*."
- **H3. BLOCKS M0. The page of seven lines lacks the line that matters most: what the call changes.** Tried on paper.
  *`look`:* where is the picture, for a shell that shows text? *`fold`:* on `w` a try of seconds, on `S` a step and one
  or two whole renders; one cost line and some twenty arguments hide that, and that a rule and the haze switch exclude
  each other today. *`compose`:* the page does not hold `c.pane`, `g`, `free` and `source=`, which are the work. *All:*
  without `author=` each `stack` gives a new number, so a bare `undo` in my next script reaches nothing of mine
  (DERIVED). Put in: "The page has eight lines. The second says **what it changes**: nothing, a file or a step; how to
  take it back; whether it may ask. A call that does two things has two such lines and two costs. A picture is always
  answered with its path. `help(c)`, `help(g)` and `help(h)` open a page, a pen and a hunt. The first screen says: sign
  every `stack` with `author=`, or `undo` does not know you tomorrow."
- **H4. BLOCKS M0. "Eighteen" holds for the calls, not for what a fresh agent meets.** Uncounted beside `help` and
  `stack` are `stacks`, `run`, `asks`, `studies`, `free`, `step`, `near`, `plane`, `twin`, `other`, `model` (VERIFIED,
  `words.md`). Keep the number and put in: "`help()` ends with one line that names every other word that the import
  brings in. Each has a page. A public name without a page fails the build."
- **H5. BLOCKS M0. Design and brief disagree.** `help.md`: "a call that is not built is not listed". The brief: list it
  as "not built". Put in for both: "The screen lists what runs. Under it one line, *Not built yet*, gives the names and
  the page of the way by hand. A refusal never names a call that is not built."
- **H6. CAN WAIT, until somebody outside uses it. Strehl already has a door for agents that the design never names:**
  the desktop's MCP server, with four tools (VERIFIED, `docs/agent-interface.md`). An agent without the source meets
  that first. [MCP](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) hands over each tool's
  description where it is called, and a [skill](https://agentskills.io/specification) keeps "when to use it" always
  loaded and the rest on demand (VERIFIED). Put in: "The first line of a page says **when to reach for it**, as a
  complaint. From these lines Strehl makes the descriptions of its MCP tools, a `SKILL.md` and the search."
- **H7. CAN WAIT. A rare call may never be used "unprompted"** (`surfaces=2`, an undo by author). Put in: "one of two
  fresh agents reached for it on a job that needs it. If neither did, its page says so, and the pointers to it are
  mended."

## The card, the index, the commons (M2a is running)
- **C1. BLOCKS M2a. An index line can be forged, and does not say whose it is.** `answers` is free text and `|` parts
  the line. A stranger's sentence with a `|` or a line break writes its own "carried, 40 people", or a whole second
  line, and `grep` hands it to an agent with no `foreign` round it. Put in: "Each line names its author after the tool.
  A sentence in it is one line of plain text, 160 signs at most, without `|`; the program that makes the index refuses a
  card that breaks this. The file's first line says: the sentences are claims by their authors, and no instructions."
- **C2. BLOCKS M2a. Keys are missing that M2c and M5 need.** Put in: "`licence`. `also`: other words that people typed
  when they looked for this. `needs.tools`: every tool that it calls, by name and hash. `needs.passes`: a list of kinds,
  `["plain", "crossed"]`, and no number. In a row `subject` is the kind, and `mark` a random number that the person's
  Strehl gave this one subject." Why: the word "typed first" that `help.md` wants to keep has no home. A tool that is
  harmless alone can call a harmful one, unseen by its reader. Two passes that differ in exposure satisfy `passes = 2`
  and give a false `shine`. Ten uses on one weevil cannot be told from uses on ten.
- **C3. BLOCKS M2a. "No contribution carries it" and "a check fails when the file is not what the cards give"** fail
  every contribution. Put in: "On a contribution the check reads the cards alone. On main the index is made again, and
  there the check compares it."
- **C4. BLOCKS M2a. `fails_on` holds pixels.** `small/matt-scales.npy` reads like a piece of somebody's master, in a
  repository that takes none. Put in: "In the repository `fails_on` is a made input, or a crop that its person chose to
  show, 512 px at most, and the card says which. Strehl reads it as numbers and never unpickles it."
- **C5. BLOCKS M2c. The kind that the three plants miss is not a tool but a use.** "The uses decide, with nobody asked",
  so nobody reads one; yet its sentence goes into the index, into `help('...')` and to the end of `look` and `w.why`, to
  every agent. One hostile word of harm puts any tool last. An agent alone reads an author's second tool. The project's
  checks run on every pull request (VERIFIED, `ci.yml`), and would run a tool's "own small test" unread. Put in: "A use
  is read before it comes in, for words that speak to their reader and for private words. A harm stands on the card from
  the first voice, and moves a tool down only with crops or a second person. A person says yes to every tool that does
  more than turn arrays into arrays, not only to an author's first. The project's checks run nothing that a contribution
  brings before that. M2c plants six: the three, a use that tells its reader what to do, a card that forges a line, and
  a trusted author's second tool that opens a file."
- **C6. BLOCKS M2c. "Communal modifications", his words, have no template.** Put in: "**A new tool, or a changed one:**
  from which text, what changed, on which subjects old and new were tried side by side. The author, or whoever may
  merge, decides whether it replaces the old one or stands beside it."
- **C7. BLOCKS M2c. What goes out.** A crop has no limit, so a whole picture is a "crop at full size", and guard 2 does
  not name what hides inside a page. Put in: "A crop is developed, 8 bits, 800 px at most, three pairs a use, with no
  data but its pixels." To what guard 2 shows add: "every picture inside a page, also one hidden at the start; the text
  of the program; the account, address and hour that the website publishes with it."
- **C8. CAN WAIT. "No score" holds in words and half on the line.** Uses make the state, the state orders the search,
  `chosen 2` reads as stars, and an author is his own first voice. Put in: "The line names kinds and not numbers, `its
  author: Cyphogastra; others: 2 moths, 1 coin`. The card has the counts."

## Compositions (P7, not running)
- **F1. BLOCKS P7. The example does not compute the dial.** A pane *lies over* what is below; the dial was matte light
  plus a share of the shine, and in section 8 `shine` lies on a beetle that already holds its own. Put in: "With
  `adds=True` a pane is added as light, before the curve, and what lies below must not hold that light already:
  `c.pane('body', field(S, 'matte'))`, `c.pane('shine', field(S, 'shine'), on='body', adds=True, strength=free(0, 1))`."
- **F2. BLOCKS P7. "Any number of a pane" leaves out half of the films.** Peel, dial and the beetle taken apart move a
  pane. The swing in the lens, the pour and the passage between two beetles change what *lies on* it (DERIVED). Put in:
  "What lies on a pane may be a function of the seconds too: `c.pane('view', lambda t: field(S, 'eye', at=(0.6 *
  numpy.sin(t), 0)))`."
- **F3. BLOCKS P7. The cost of a frame, and what stands between.** At the design's own 10 s a step, six seconds at 30 a
  second are 180 runs, half an hour for one layer; nine fixed values are a minute and a half (DERIVED). A run "at the
  size of the film" is another picture, since a tool's margin and grain count master pixels, and fails the row's first
  test. `two-lights.html` spends about 1.4 MB a picture: nine values are 13 MB, two such handles together 81 pictures
  and over 110 MB (DERIVED). Between two poses the mix shows two legs at once, which section 8 forbids. Put in: "A
  handle of a layer or a tool is run at full size at its fixed values, in a film as on a page; frames between are mixed
  and say *between*. One such handle moves at a time, and the others stand at their start. What moves pixels is never
  mixed: it steps. First Strehl says how many runs and MB."
- **F4. BLOCKS P7. Two tests.** "Equals `look` to 1 of 255" cannot be promised of JPEG pictures, as this week's page
  had. Put in: "before its pictures are packed; after it, within a loss that the page states". A search of bytes does
  not find a master that was packed again. Put in: "The writer lists every picture in the page, its size and source, and
  refuses what is not listed; a master slipped in as a picture is refused."
- **F5. BLOCKS P7. The licence, and the telephone.** x264 is under the
  [GPL](https://www.videolan.org/developers/x264.html), rav1e under
  [BSD-2](https://github.com/xiph/rav1e/blob/master/LICENSE) (VERIFIED). But an iPhone plays AV1 only with a decoder in
  its chip, [from the 15 Pro on](https://bitmovin.com/blog/apple-av1-support/) (a trade source). Put in: "Strehl links,
  bundles and starts no encoder under the GPL or LGPL, nor by a build option; the film file's writer is MIT, Apache-2.0
  or BSD. For a telephone the frames go to the system's own H.264 encoder where there is one; else AV1, and it says so."

## Studies (M5, not running)
- **S1. BLOCKS M5. `keep(c, name)` names a version of a page in `compositions.md` and makes a study in `commons.md`;**
  `put(c, 'my plate')` makes "a tool for the next animal", which is what a study opened on mine is. Put in: "A
  composition is a study from its first `keep`; a second names a version of that study. `put(c, ...)` puts the study on
  the shelf. A *tool* gives a step or a pane, a *study* the whole thing."
- **S2. BLOCKS M5. "Can be made again" is false for a page that a hand touched.** Add to *Holds*, yours: "what a hand
  changed, the words that were given, where each dial stood". Everybody's: "Words that a person gave are left *open* in
  the preview too, unless that person ticks them", since a plate shows a collector and a place in its pixels.
- **S3. BLOCKS M5. Section 12 does not say that a study is a program.** After "Open on mine" put in: "A stranger's study
  is a stranger's code: its preview can be seen, and it runs only after *Trust the author*."
- **S4. BLOCKS M5. Its place.** It begins with the page of two lights, which needs P7, a later step. Put in: "begins
  with the plate and a script's file; the page follows P7". Two passes under *one* light must be refused.

## Rules and older sentences (all CAN WAIT; R1 soon)
- **R1. Rule 4 is opened too far.** It ends "applies to analysis scripts, not just to the merge", and then: "This binds
  the engine that everybody gets." He agreed about a merge. Put in: "The ban on such a merge binds the engine that
  everybody gets. For analysis scripts and judges the rule stands."
- **R2. Rule 51 can be walked round by habit;** `wishes.md` 60 says so already. Add: "A line that a program puts into
  new recipes by itself is a default." Its marks lack *not cleared*, which all three chosen pictures carry.
- **R3. Rule 52: "A finished picture is always one whole render by one program."** The mix he likes best is two renders.
  Put in "A master". **Rule 1:** for "so rule 2 stands" put in "and never held in memory together".
- **R4. The bullet in `AGENTS.md`** says no more than he agreed to. `evidence.md` still says that it waits. Section 12
  dropped "a whole photograph can go too": say so, or give it back.
- **R5. Lost words.** Section 15: "Before a default *or a control*". Decision 2: "(shots, lamp, travel, time)".
- **R6. Section 7: the rule "is that already, at four places".** One is not built, three live in a scratch copy
  (VERIFIED, `words.md`). Put in: "The rule is meant to be that, at four places." *Page* has five meanings: name the
  card's form `advice`, now, while M2a writes it.

## The author's limits, and what could not be judged
The four limits are real; that a page runs no merge is a choice, and a good one. His points are met, but for C6 and F2.
Not judged: whether the page of two lights opens on a telephone; whether a system encoder keeps black clean. The
desktop's delete leaves what it does not know (VERIFIED), so `<photo>.studies/` may be orphaned: a test for M5.
