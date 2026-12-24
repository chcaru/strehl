# Agent toolbox 4: finding one's way, help

For section 4 of [the final design](../2026-12-agent-toolbox-4.md). The owner asked for "agent bootstrap
instructions. all the documentation for how to use everything", and wrote: "understanding the tools is as
important as them existing." **Designed, not built, and tried by nobody.** Step M0 builds it, and every other
step adds to it.

> **Three layers. One paragraph is always loaded. One screen is a call away. Everything else is found by saying
> what you want.**

## 1. The paragraph that is always loaded

This is the exact text for `AGENTS.md`. **It goes in when the first call exists, and not before:** until then it
would send agents to calls that are not there. The person who owns that file puts it in.

> **Working on a photograph: the toolbox.** Every step of Strehl is open to you, from the shots to the last
> curve: look into it, change it for one photograph, lay pictures, words or films over the result. What you do
> is a step and can be taken back. Begin with three calls: `help()` prints every call on one screen;
> `stack(name)` opens a photograph and lists what was done to it; `look(S, at=(x, y))` shows a place at full
> size. `help('I want to ...')` searches the calls, the shared tools and the studies; `strehl help` prints the
> same. Search before you write a tool, and `put` a good one on the shelf.

It says what the toolbox is, the first three calls, and where help is. It names no other call, so it does not
grow with them. A person's agent that works in no copy of the source gets the same paragraph from `strehl help`.

## 2. Help inside the tools

| You type | You get |
| --- | --- |
| `help()` | every call that exists in this Strehl, on one screen: a line each, in the groups of [the words](words.md) |
| `help(fold)` | its page, below |
| `help('I want to take a crumb off an eye')` | the nearest calls, tools of the shelf and studies, in one list, with harm beside gain. An empty answer is written down, on this PC only |
| `help('tour')` | the calls, one after another, on the made stack |
| `help(S)`, `help(w)`, `help(t)` | what can be done with the thing in your hand: a photograph, a window, a tool |

**The page of a call has seven lines:** what it is for, in a photographer's words; its arguments, each with its
default and its unit; one example that runs, and the picture that it gave; what it hands back; what it costs,
measured on this PC, or *not timed*; what it cannot do, and which call can; what is near it.

**The same words everywhere.** In Python, on the command line (`strehl help fold`; today's `strehl help` lists
the commands, and goes on doing so), and in the desktop, where a key over any control opens its page. For a
person the page begins with what the control does to the picture, and the code stands under it.

**`help` is not a nineteenth call.** The eighteen do something to a photograph or a tool. `help` opens them, as
`stack` opens a photograph. In Python the word is taken over from Python's own `help`, which still answers for
everything that is not Strehl's.

**A refused call names the one that would work:**

> `fold(S, rule='pits.wgsl', mask=claw)`: `fold` has no `mask=`. It takes one as `inside=claw`. Its page:
> `help(fold)`.

> `retouch(S, 'left claw')`: this photograph has no part of that name. It has *head*, *shield* and *left wing*.
> Make one with `field(S, 'left claw', points)`.

## 3. Help that cannot rot

- **It is made from the code.** Arguments, defaults and units are read from the call itself, and the sentences
  stand beside the code. There is no second text to forget. A call that is not built is not listed.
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
planes have, is UNVERIFIED. **It shows that a call runs and does what its page says. It never shows that a
picture is good:** a made glint is kinder than a real one. For that, a small real stack that somebody gives for
the purpose, a coin or a seed, could stand beside it.

**The tour** walks all eighteen calls on that stack, in the order of section 3: open, look, find what was lost,
open a window, try a rule against its placebo, cover the crumb, lay a layer, set a plate, make it turn, take one
step back, offer two versions, put a tool on a shelf that is thrown away afterwards. Each stop prints one
sentence, one call and one picture. An agent can stop anywhere and go on alone.

## 4. The measure

**What a fresh agent does not find is a fault of the help.** Nobody named 40 of 47 shared scripts (MEASURED).
They were good, and nobody knew.

1. An agent that has seen nothing is told one thing: "read the instructions". It gets ten tasks, in a person's
   words, with no call named. Somebody who did not write the help writes the tasks. For example:

| A task, as it is given | What it should find |
| --- | --- |
| "Was this claw ever sharp?" | `lost` |
| "Which of the files here is the best master?" | `renders` |
| "Something in this wing looks painted. Why?" | `window`, `w.why` |
| "Take that crumb off, and prove that you took nothing else" | `retouch`, `look(beside=)` |
| "Undo what the other agent did yesterday, and nothing of mine" | `S.history()`, `undo(author=)` |
| "Has anybody mended pale mirrors before?" | `shelf` |
| "A film in which it turns, for a telephone" | `compose`, a time line, `out=` |
| "What should I shoot again before I take it off the pin?" | `peek`, `ask` |

2. For each task it is written down whether the call was found, after how many tries, and what was typed first.
   **The word that was typed first goes into the help.** A search that came back empty is the best sentence of
   all.
3. What was not found is mended in the help, not in the agent. Then two *other* fresh agents try. The step is
   done when both find every call, and the tasks are new each time, since a help can be taught to the test.
4. **For each step of the build order:** a call is not done until its help runs its example, and a fresh agent
   has used it unprompted, on work that needed it.

## Doubts

- One screen for eighteen calls is easy. A shelf of two hundred tools needs the search, and the search is weak
  today: 17 of 21 on its author's own cards ([rules of the page](tool-card.md#four-rules-of-the-page)).
- The paragraph costs a few lines in every session, also in those that touch no picture. So it stays one
  paragraph.
- An agent may read the instructions and still write its own script. Then the measure shows it: *found* and
  *used* are two columns.
- A person may never open a page of help. For them the names of the controls must be enough. No test for that is
  written here.
