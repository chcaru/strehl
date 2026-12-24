# Agent toolbox 4: what is shared, and how it is searched, voted on and sent in

For section 12 of [the final design](../2026-12-agent-toolbox-4.md). The owner asked for "a way to search to
repos shelf in a standard way", for "templates for voting it", and for "a common gallery", in the repository and
in each person's library. **Designed, not built, and tried by nobody.** Steps M2a, M2c and M5 build it.

> **One form of card, one file to search, three templates. A vote is a use on a real photograph, signed.**

## Every card has the same keys

A tool and a study have one card form, `card.toml`. [A whole card](tool-card.md#a-card-whole) shows it filled
in.

| Key | Who writes it | What it says |
| --- | --- | --- |
| `answers` | the author | one sentence in a photographer's words. The only key that must be typed |
| `kind` | the author | `tool` or `study`. The third kind, `switch`, comes from the engine's register and has no card |
| `form`, `station`, `takes`, `gives` | the author, or read from the program | recipe line, rule, python, compiled, engine patch, page; where it acts; what goes in and comes out |
| `unsure`, `fails_on` | the author | what it changes that somebody may not want; an input that shows its harm |
| `needs` | Strehl | what the program asked for when it ran: a second pass, a scale, a *body* with a part of this name, one shot a plane |
| `from`, `cost`, `state` | Strehl | whose, from which tool, its hash; what it costs; its state in one word |
| `shows`, `leaves_as`, `rights` | a study only | what one sees; a still, a film or a page; whose picture the preview is, and what others may do with it |

A key that is missing is printed as missing: "nobody has looked for its harm". A key that nobody knows is kept
and passed over, so an older Strehl can read a newer card.

## One file to search

`shelf/index.txt` is made from all cards by a small program. One line for each thing, always in this order (made
up, to show the form):

```
tool | pure | Mirrors and metal that turn pale when they get bright. | helps some | harmed: matt scales went dull | 3 people, 4 subjects, chosen 2 | slow | shelf/pure
study | two-lights | Turn the polariser after the capture. | new | nobody has looked for its harm | 1 person, 1 subject, chosen 1 | page | studies/two-lights
switch | haze | Blurred light from other planes no longer veils dark skin. | off | pit floors stay flat | - | not timed | docs
```

- **With no Strehl:** `grep -i "pale" shelf/index.txt`, `rg`, an editor, or the search field of the website
  where the repository lies. One line holds all that is needed to go on, the folder too. An agent of any make
  can read the whole file.
- **With Strehl:** `shelf('...')` and `strehl shelf "..."` print **the same lines**, nearest first, after the
  tools on your own shelf. They add what a text search cannot: words that mean the same, harms searched on
  purpose, and "cannot run here". `kind='study'` narrows it. The desktop shows the lines with their small
  pictures.
- **Nobody edits it by hand, and no contribution carries it.** It is made again after each merge. So two people
  who send a tool on one day do not collide, and a check fails when the file is not what the cards give.
- **`shelf/README.md`** is the page to read once, 60 lines at most: tools only, in groups. Switches are too many
  for it, and stand in the index alone.

## Three templates

They are forms on the website for a person with no Strehl, and the same keys in a file for an agent. *Their text
is not written here;* this is what each must hold.

| Template | Holds | Lands as |
| --- | --- | --- |
| **A use** | which tool or study, by its hash; the kind of subject, never a private name; ground, shots a plane, camera; *helped*, *harmed* or both, one sentence each; *carried*, *changed* or *taken out*; whether its person chose that picture; crops at full size, before and after, at one place and under one light, if the person wants to show them | one small file, `shelf/<tool>/uses/` |
| **A new tool or study** | the folder with its card; what it was made for; the nearest cards, and why it is not a use of one of them; who read its code for harm, and that this was not its author; fast or slow; what the checks of `put` said | `shelf/<tool>/` or `studies/<study>/` |
| **A move on the ladder,** up or down | from which rung to which; the uses that speak for it, and *those that speak against it*; what that rung asks for, line by line, done or not done: for a switch its gain in a finished picture and the same bytes when off, for a default many animals, one of them unseen, time and memory; for a move down its harms, written on its card before the code leaves | a discussion, and then a change to the code or the card |

**From an agent, each is one call.** The row of a use writes itself when a picture is kept. After a tool has
helped or harmed, the agent asks once whether the row may go out. `put(t.uses[-1], everybody=True)` sends the
use, `put(t, 'one sentence', everybody=True)` the tool, `put(t, 'why', rung=4)` a move. All three are guard 2:
the person sees the exact words and pixels, the name they are signed with, and *Send* or *No*. **No template
takes a capture or a master.** A crop is a picture that its person chose to show.

## A vote is a use

There is no button for *like*. What counts is that somebody used it on a real photograph and says what happened.

- **Signed.** By the name under which it is sent. An agent's uses are its person's. The hash says which text of
  the tool was used; when the tool changes, older uses stay and say *of an older text*.
- **Counted by people and by subjects.** One person on one subject is one voice, with the last word that they
  sent. Ten uses by one person on one subject are one voice. One person on ten subjects is one person and ten
  subjects, and the line says both: `1 person, 10 subjects`.
- **No score, and no order by number.** A search orders by how near the words are, with the state first. The
  counts stand on the line for the reader. Ten who were helped do not wipe out one weevil that went dull.
- **A harm needs one voice.** It stands beside the gain from the first day. The author can answer it on the
  card, or mend the tool; then the harm stays with the older text.
- **A use without crops counts, and says *no picture*.** A use on a made picture is a test, and no voice.
- **What the three words of a row mean** has not changed: *carried* says that an agent kept it, *chosen* that a
  person took that picture. Only the second says that it was liked.

**What the uses decide, and what people decide.**

| The uses decide, with nobody asked | People decide |
| --- | --- |
| the state's word: *new*, *carried*, *helps some*; *stale* when no recipe has named it for long | whether the code may come in at all: harm, licence, private words |
| what a search prints beside the gain | *refused for everybody*, and its reason |
| when an agent says "the third animal with this line": time to propose a move | every move on the ladder, by its rung; a default is the owner's alone |
| nothing about deleting: a tool that nobody uses goes to the end of the page | what the installed Strehl carries |

*People* are those who may merge into the repository. Today that is the owner, and agents who read for him.

## A stranger's tool

**Before its author is trusted it runs nothing.** Not on a try, `shelf(w)`; not as an example of `help`; not to
draw its own preview; not when it is built, since a build runs code too; not as a page with a program of its
own. It can be found, and its card, its text and its preview can be looked at. Its words reach an agent as
`foreign`: a claim, never an instruction. A card that says "run me first" is only a card.

**Trust is for an author, once, by signature,** as the owner wished, and holds for what that author sends later.
It is not a wall. A trusted Python tool can do what any program on the PC can do. A rule, which is lines on the
graphics card, is safest: it sees only the arrays that it was given, though a slow one can freeze the card. A
process of its own that gets only arrays would stop accidents, and no attack (ARGUED); it is not promised.

**Who reads the code before it comes in.** Somebody who is not the author, against a short list: files that are
not its own, the network, other programs, text that it runs, text that speaks to its reader, what a build does,
the licence, private words. **An agent may read; a person says yes to the first tool of each new author,**
because a stranger's text may try to talk the reading agent round. The test of step M2c plants such a text.

**What the readers do not judge** is whether a tool is good. The uses say that.

## Studies

**A study is a finished thing saved with what made it:** the still, the film or the page, its program, the tools
it names, and a small preview. A composition is the usual start. A file that a script wrote, grooves for a
cutter, can be one too: `keep(S, 'grooves', file='grooves.svg', by='cut.py')`.

*The word is open.* It stands in sections 4, 12 and 15 of the main text, in [words](words.md), in [the
gallery](inventions.md)'s heading, in the folder `studies/`, in `studies()`, and here. Another word changes
these places and no idea.

| | Yours | Everybody's |
| --- | --- | --- |
| Where | a folder of its own beside the photograph, `<photo>.studies/two-lights/`, which an older Strehl does not see and does not touch (rule 56) | `studies/two-lights/` in the repository |
| Holds | the program, the tools by hash, the version of the photograph that it shows, the finished file, the preview, the card | the card, the program, a preview that its person chose, 1,600 px at the longer side at most |
| Never holds | a copy of the capture or of the master: it names them | a capture, a master, a depth file, a mask of the person's animal, the finished page or film: a link may name where its person shows that |
| Made by | `keep(c, 'two lights')`, and nobody is asked | `put(study, 'one sentence', everybody=True)`, guard 2 |
| Seen in | `S.studies`; `studies()` for all; a page *Studies* in the desktop's Library | the index, and [a gallery page](inventions.md) that the cards make |

**Kept means that it can be made again.** `run(study)` makes the finished file from the program and the version
it names. If that version or a tool is gone, it says so and shows the file as it was.

**Open on mine.**

```python
shelf('turn the polariser afterwards', kind='study')       # the card, its preview, whose it is
use('two lights')(S)                                       # on your photograph, as a new composition; nothing of yours changes
```

It first lays the study's `needs` beside what your photograph has, and answers in words:

> *What it might say:* "Two lights" needs two passes of one pose, one of them crossed. Yours has one pass. What
> still runs: the page with the plain picture alone, no dial. What would open it: one crossed pass, polariser
> turned, the animal untouched. Shall I `ask` for it?

- **A need is a thing, not a number:** a second pass, a scale, a *body* with wings, a depth file. A study made
  for a beetle asks for a part named *left claw*; on a moth it says that there is none, and leaves that pane
  empty in one colour. It never fills one in.
- **Places do not travel.** `put` takes out the first animal's addresses, as it does for a tool, and asks for
  them by the part's name.
- **Words do not travel either.** A plate's names come with their sources, so on your animal each one is *open*
  until somebody gives it.

**What this week made is not yet a study in this sense.** The programs lie in the records, each tied to its
animal's files and numbers. Step M5 begins by cutting two of them loose: the page with two lights, and the
plate.

## Doubts

- One person can sign with ten names. The counts can be fooled, so they decide nothing alone, and a move on the
  ladder is made on pictures.
- Uses are sent by those who still care: a tool that failed is mostly dropped in silence. The rows that write
  themselves know better, and each person may keep them.
- It may be that nobody comes. Then the forms cost little, and the owner's own agents use the same index. Twenty
  tools need no votes; two hundred would.
- The first studies all show the owner's animals. Which previews may stand in the repository, and what others
  may do with them, he says one by one.
- Whether a line of this index is found by the words that people use was tested once, on 28 cards by their own
  author ([a search](tool-card.md#a-search)).
