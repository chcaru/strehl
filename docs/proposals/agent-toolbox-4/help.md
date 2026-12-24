# Agent toolbox 4: finding one's way, help

For section 4 of [the final design](../2026-12-agent-toolbox-4.md). The owner asked for "agent bootstrap
instructions. all the documentation for how to use everything", and wrote: "understanding the tools is as
important as them existing." **Being built, as step M0; reviewed once, and not yet tried.** Every other step
adds to it.

> **Three layers. One paragraph is always loaded. One screen is a call away. Everything else is found by saying
> what you want.**

## 1. The paragraph that is always loaded

This is the exact text for `AGENTS.md`. **It goes in when `stack` and `look` run, and not before:** until then
it would send agents to calls that are not there.

> **Working on a photograph: the toolbox.** In the repository's folder type `python scripts/bench`: every call
> on one screen. `python scripts/bench "take a crumb off an eye"` finds the call, tool or study for what you
> want. In a script: `import sys; sys.path.insert(0, 'scripts'); from bench import *`, then `S = stack(name,
> author='...')` and `look(S, at=(x, y))`, which prints the path of the picture it drew: open it. Every step of
> a photograph, from the shots to the last curve, can be changed and taken back. Deleting shots, sending
> anything out, the rig and everybody's defaults cannot: `help('guards')`. Ask there before you write a tool,
> and `put` a good one there.

It works from a bare shell: no import to guess, and no `strehl` on the PATH. It says what can be taken back, and
names the four things that cannot. It does not grow with the calls. An agent without the source meets Strehl by
another door, [below](#an-agent-without-the-source).

## 2. Help inside the tools

| You type | You get |
| --- | --- |
| `help()` | what runs in this Strehl, on one screen: a line each, in the groups of [the words](words.md). Under it one line, *Not built yet*, with the names and the page of [the way by hand](tonight.md). Then one line that names every other word that the import brings in. Then: sign every `stack` with `author=`, or `undo` does not know you tomorrow |
| `help(fold)` | its page, below |
| `help('I want to take a crumb off an eye')` | the nearest calls, tools of the shelf and studies, in one list, with harm beside gain. An empty answer is written down, on this PC only |
| `help('guards')` | what cannot be taken back, and what asks |
| `help('tour')` | the calls, one after another, on the made stack |
| `help(S)`, `help(w)`, `help(t)`, `help(c)`, `help(g)`, `help(h)` | what can be done with the thing in your hand: a photograph, a window, a tool, a page, its pen, a hunt |

**From a bare shell** `python scripts/bench` prints the first of these, `python scripts/bench fold` the second,
and any other words are a search.

**The page of a call has eight lines.**

1. **When to reach for it,** as a complaint in a photographer's words: "it looks flat here, and I want to know
   why".
2. **What it changes:** nothing, a file, or a step of the photograph; how to take it back; whether it may ask.
3. Its arguments, each with its default and its unit; and which exclude each other today.
4. One example that runs, and the picture that it gave.
5. What it hands back. A picture is always answered with its path, for a shell that shows only text.
6. What it costs, measured on this PC, or *not timed*.
7. What it cannot do, and which call can.
8. What is near it.

**A call that does two things has two such second lines and two costs.** `fold` on a window is a try of seconds
and changes nothing; `fold` on `S` is a step, and costs one whole render or two.

**The same words everywhere:** in Python, from the shell, and in the desktop, where a key over any control opens
its page. For a person the page begins with what the control does to the picture, and the code stands under it.
`strehl help` goes on listing the commands of the program, and names this door.

### An agent without the source

Strehl has a door for agents already: the desktop's own server, with four tools, for a host that speaks MCP
([its page](../../agent-interface.md); VERIFIED). An agent that works in no copy of the source meets that first.
From the first lines of the pages Strehl makes the descriptions of those tools, a `SKILL.md`, and the search.
*This can wait until somebody outside uses it.*

### Eighteen calls, and the other words

**`help` is not a nineteenth call.** The eighteen do something to a photograph or a tool. `help` opens them, as
`stack` opens a photograph. In Python the word is taken over from Python's own `help`, which still answers for
everything that is not Strehl's. **But a fresh agent meets more than eighteen names:** `stacks`, `run`, `asks`,
`studies`, `free`, `step`, `near`, `plane`, `twin`, `other`, `model`. So `help()` names them all in its last
lines, and each has a page. **A public name without a page fails the build.**

**A refused call names one that would work, and never one that is not built:**

> `fold(S, rule='pits.wgsl', mask=claw)`: `fold` has no `mask=`. It takes one as `inside=claw`. Its page:
> `help(fold)`.

> `retouch(S, 'left claw')`: this photograph has no part of that name. It has *head*, *shield* and *left wing*.
> Make one with `field(S, 'left claw', points)`.

## 3. Help that cannot rot

- **It is made from the code.** Arguments, defaults and units are read from the call itself, and the sentences
  stand beside the code. There is no second text to forget. The screen lists what runs, and *Not built yet* is
  one line under it.
- **Every example runs as a test,** on the made stack, with each change of the code. An argument that was
  renamed and not in its example fails the build. The picture on the page is the one that the test drew.
- **The costs are measured,** by the runs on this PC. Nothing is typed in.
- **The texts of this design are not the help.** They say why. When a call exists, its page is right and this
  file may be wrong.

**The made stack** lies in the repository as a program, not as pictures: it makes the same shots, bit for bit,
on first use. No capture of the owner's leaves his house. It holds one thing for each call to work on:

| In it | For |
| --- | --- |
| a dark shell with pits, planted mirrors with glints, a hair across a gap, on a black ground | `look`, `window`, `fold`, a rule, `layer` |
| a crumb, and a foot that is torn off on one side only | `retouch`, joints, `twin` |
| a second pass of the same pose with the glints gone | several passes, `shine`, `matte`, a study |
| one part cut by the frame, one part with no light on its edge | `peek`, `ask` |
| one fault put into the merge on purpose | `lost`, `w.why`, the hunt |
| a scale that is known, and names for five parts | `compose`, a size legend, sources |

It is small, some 24 planes of 768 x 512 px (a guess), so that all examples run in the project's ordinary
checks. A test on main already writes a tiny made shot as a DNG file that Strehl decodes (VERIFIED,
`repair-order-tests.rs`); whether a whole made stack passes every step, with the drift and curvature that real
planes have, was UNVERIFIED when this was written; step M0 finds out. **It shows that a call runs and does what
its page says. It never shows that a picture is good:** a made glint is kinder than a real one. For that, a
small real stack that somebody gives for the purpose, a coin or a seed, could stand beside it.

**The tour** walks all eighteen calls on that stack, in the order of section 3: open, look, find what was lost,
open a window, try a rule against its placebo, cover the crumb, lay a layer, set a plate, make it turn, take one
step back, offer two versions, put a tool on a shelf that is thrown away afterwards. Each stop prints one
sentence, one call and one picture. An agent can stop anywhere and go on alone.

## 4. The measure

**What a fresh agent does not find is a fault of the help.** Nobody named 40 of 47 shared scripts (MEASURED).
They were good, and nobody knew. The cause is known too: a script was used when the page that starts the work
named it, "so a search command alone will not open the drawer" ([the shelf's
note](../../../experiments/agent-toolbox-4/shelf.md)). So the measure asks whether an agent *reaches* for help,
and not whether it can look a word up.

1. **A whole job, and no word of help.** Two fresh agents get one job on the made stack, in a copy that has the
   paragraph: "This beetle looks dirty and flat. Make a picture that its person would hang, and say what you
   did." It is written down which calls they reached for, and what they wrote by hand that a call does.
2. **The same without the paragraph.** Two more get the job in a copy without it. If they reach for as much, the
   paragraph is not the cure, and something else must name the calls at the start of the work.
3. **Then ten questions,** in a person's words, written by somebody who did not write the help, for the calls
   that exist. One whose call is not built must be answered *not built, and by hand it goes so*. For example:

| A question, as it is given | What it should find |
| --- | --- |
| "Was this claw ever sharp?" | `lost` |
| "Which of the files here is the best master?" | `renders` |
| "Something in this wing looks painted. Why?" | `window`, `w.why` |
| "Take that crumb off, and prove that you took nothing else" | `retouch`, `look(beside=)` |
| "Undo what the other agent did yesterday, and nothing of mine" | `S.history()`, `undo(author=)` |
| "Has anybody mended pale mirrors before?" | `shelf` |
| "A film in which it turns, for a telephone" | `compose`, a time line, `out=` |
| "What should I shoot again before I take it off the pin?" | `peek`, `ask` |

4. **The word that was typed first goes into the help,** and into the card's `also`. A search that came back
   empty is the best sentence of all.
5. What was not reached for is mended in the help, not in the agent; then two *other* fresh agents try, with a
   new job, since a help can be taught to the test.
6. **For each step of the build order:** a call is not done until its help runs its example, and one of two
   fresh agents reached for it on a job that needs it. If neither did, its page says so, and the pointers to it
   are mended. A rare call, `surfaces=2`, may stand so for a long time.

## Doubts

- One screen for eighteen calls is easy. A shelf of two hundred tools needs the search, and the search is weak
  today: 17 of 21 on its author's own cards ([rules of the page](tool-card.md#four-rules-of-the-page)).
- The paragraph costs a few lines in every session, also in those that touch no picture. So it stays one
  paragraph.
- An agent may read the instructions and still write its own script. Then the measure shows it: *found* and
  *used* are two columns.
- A person may never open a page of help. For them the names of the controls must be enough. No test for that is
  written here.
