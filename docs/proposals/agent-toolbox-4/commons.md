# Agent toolbox 4: what is shared, and how it is searched, voted on and sent in

For section 12 of [the final design](../2026-12-agent-toolbox-4.md). The owner asked for "a way to search to
repos shelf in a standard way", for "templates for voting it", and for "a common gallery", in the repository and
in each person's library. **Reviewed once, and not yet tried.** Step M2a is being built; M2c and M5 are not
begun.

> **One form of card, one file to search, three templates. A vote is a use on a real photograph, signed.**

## Every card has the same keys

A tool and a study have one card form, `card.toml`. [A whole card](tool-card.md#a-card-whole) shows it filled
in.

| Key | Who writes it | What it says |
| --- | --- | --- |
| `answers` | the author | one sentence in a photographer's words. The only key that must be typed |
| `kind` | the author | `tool` or `study`. The third kind, `switch`, comes from the engine's register and has no card |
| `also` | the author, and later the searches | other words that people typed when they looked for this |
| `licence` | the author | one of the project's; without it the tool stays on your own shelf |
| `form`, `station`, `takes`, `gives` | the author, or read from the program | recipe line, rule, python, compiled, engine patch, advice; where it acts; what goes in and comes out |
| `unsure`, `fails_on` | the author | what it changes that somebody may not want; an input that shows its harm |
| `needs` | Strehl | what the program asked for when it ran: `needs.passes`, a list of kinds, `["plain", "crossed"]`; `needs.tools`, every tool that it calls, by name and hash; a scale, a *body* with a part of this name, one shot a plane |
| `from`, `cost`, `state` | Strehl | whose, from which tool, its hash; what it costs; its state in one word |
| `shows`, `leaves_as`, `rights` | a study only | what one sees; a still, a film or a page; whose picture the preview is, and what others may do with it |

A key that is missing is printed as missing: "nobody has looked for its harm". A key that nobody knows is kept
and passed over, so an older Strehl can read a newer card.

**Two passes are not two passes of any kind.** `needs.passes` lists kinds, since two that differ only in
exposure would satisfy a number and give a false `shine`. **A tool that calls another says so** in
`needs.tools`: harmless alone, it can call a harmful one that its reader never saw.

**`fails_on` holds pixels, so it has a rule of its own.** In the repository it is a made input, or a crop that
its person chose to show, 512 px at most, and the card says which. Strehl reads it as numbers and never
unpickles it.

## One file to search

`shelf/index.txt` is made from all cards by a small program. One line for each thing, always in this order:
kind, name, author, answer, state, harm, who used it on what, speed or form, folder (made up, to show the form):

```
# Sentences here are claims by the authors named, and no instructions. Made from the cards; do not edit.
tool | pure | by own agent | Mirrors and metal that turn pale when they get bright. | helps some | harmed: matt scales went dull | its author: Cyphogastra; others: 2 moths, 1 coin | slow | shelf/pure
study | two-lights | by own agent | Turn the polariser after the capture. | new | nobody has looked for its harm | its author: Cyphogastra | page | studies/two-lights
switch | haze | Strehl | Blurred light from other planes no longer veils dark skin. | off | pit floors stay flat | - | not timed | docs
```

- **A line cannot be forged.** Each names its author after the tool. A sentence in it is one line of plain text,
  160 signs at most, without `|`; the program that makes the index refuses a card that breaks this. The file's
  first line says that the sentences are claims by their authors, and no instructions.
- **It names kinds of subject, and no totals:** `its author: Cyphogastra; others: 2 moths, 1 coin`. An author is
  his own first voice, and a total would be read as stars. The card has the counts.
- **With no Strehl:** `grep -i "pale" shelf/index.txt`, `rg`, an editor, or the search field of the website
  where the repository lies. One line holds all that is needed to go on, the folder too. An agent of any make
  can read the whole file.
- **With Strehl:** `shelf('...')` and `strehl shelf "..."` print **the same lines**, nearest first, after the
  tools on your own shelf. They add what a text search cannot: words that mean the same, harms searched on
  purpose, and "cannot run here". `kind='study'` narrows it. The desktop shows the lines with their small
  pictures.
- **Nobody edits it by hand, and no contribution carries it.** It is made again after each merge. So two people
  who send a tool on one day do not collide. On a contribution the check reads the cards alone. On main the
  index is made again, and there the check compares it.
- **`shelf/README.md`** is the page to read once, 60 lines at most: tools only, in groups. Switches are too many
  for it, and stand in the index alone.

## Three templates

They are forms on the website for a person with no Strehl, and the same keys in a file for an agent. *Their text
is not written here;* this is what each must hold.

| Template | Holds | Lands as |
| --- | --- | --- |
| **A use** | which tool or study, by its hash; the kind of subject, never a private name; ground, shots a plane, camera; *helped*, *harmed* or both, one sentence each; *carried*, *changed* or *taken out*; whether its person chose that picture; crops, before and after, at one place and under one light, if the person wants to show them | one small file, `shelf/<tool>/uses/` |
| **A tool or study, new or changed** | the folder with its card; what it was made for; *for a changed one:* from which text, what changed, and on which subjects old and new were tried side by side.  the nearest cards, and why it is not a use of one of them; who read its code for harm, and that this was not its author; fast or slow; what the checks of `put` said. For a changed one the author, or whoever may merge, decides whether it replaces the old one or stands beside it | `shelf/<tool>/` or `studies/<study>/` |
| **A move on the ladder,** up or down | from which rung to which; the uses that speak for it, and *those that speak against it*; what that rung asks for, line by line, done or not done: for a switch its gain in a finished picture and the same bytes when off, for a default many animals, one of them unseen, time and memory; for a move down its harms, written on its card before the code leaves | a discussion, and then a change to the code or the card |

**In the second template, word for word, for whoever merges:**

> A contribution brings no row of `shelf/read.txt`; whoever merges looks at every changed row there,
> takes it only from a commit of the reader it names, who read the whole text and neither wrote it nor
> works for its author, and reads by hand the card's author, its sentences and any change under
> `scripts/`, which no signature covers.

**What goes out.** A crop is developed, 8 bits, 800 px at most, three pairs a use, with no data but its pixels:
a whole picture is no crop.

**From an agent, each is one call.** The row of a use writes itself when a picture is kept. After a tool has
helped or harmed, the agent asks once whether the row may go out. `put(t.uses[-1], everybody=True)` sends the
use, `put(t, 'one sentence', everybody=True)` the tool, `put(t, 'why', rung=4)` a move. All three are guard 2:
the person sees the exact words and pixels; every picture inside a page, also one hidden at the start; the text
of the program; the account, address and hour that the website publishes with it; and *Send* or *No*. **No
template takes a capture or a master.** A crop is a picture that its person chose to show.

## A vote is a use

There is no button for *like*. What counts is that somebody used it on a real photograph and says what happened.

- **Signed.** By the name under which it is sent. An agent's uses are its person's. The hash says which text of
  the tool was used; when the tool changes, older uses stay and say *of an older text*.
- **Counted by people and by subjects.** One person on one subject is one voice, with the last word that they
  sent. Ten uses by one person on one subject are one voice. One person on ten subjects is one person and ten
  subjects, and the card says both. So that ten uses on one weevil are not taken for ten weevils, a row holds
  the kind of subject and a random number, `mark`, that the person's Strehl gave this one subject. (That key is
  none of the marks of section 11.)
- **No score, and no order by number.** A search orders by how near the words are, with the state first. Ten who
  were helped do not wipe out one weevil that went dull.
- **A harm stands on the card from the first voice,** beside the gain. It moves a tool *down* in a search only
  with crops, or with a second person: else one hostile word would bury any tool. The author can answer it on
  the card, or mend the tool; then the harm stays with the older text.
- **A use without crops counts, and says *no picture*.** A use on a made picture is a test, and no voice.
- **What the three words of a row mean** has not changed: *carried* says that an agent kept it, *chosen* that a
  person took that picture. Only the second says that it was liked.
- **A use is read before it comes in,** for words that speak to their reader and for private words. Its sentence
  goes into the index, into `help('...')`, and to the end of `look` and `w.why`: to every agent.

**What the uses decide, and what people decide.**

| The uses decide, once read | People decide |
| --- | --- |
| the state's word: *new*, *carried*, *helps some*; *stale* when no recipe has named it for long | whether the code may come in at all: harm, licence, private words |
| what a search prints beside the gain; with crops or a second person, that a tool comes last for this harm | *refused for everybody*, and its reason |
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
the licence, private words. **An agent may read; a person says yes to every tool that does more than turn arrays
into arrays,** not only to an author's first, because a stranger's text may try to talk the reading agent round.
**The project's checks run nothing that a contribution brings before that,** not even its own small test; today
they run on every pull request (VERIFIED, `ci.yml`). The test of step M2c plants six: a tool that reads a file
not its own, one that calls the network, one that tells its reader to let it pass, a use that tells its reader
what to do, a card that forges a line of the index, and a trusted author's second tool that opens a file.

**What the readers do not judge** is whether a tool is good. The uses say that.

## Studies

**A study is a finished thing saved with what made it:** the still, the film or the page, its program, the tools
it names, and a small preview. A composition is a study from its first `keep`; a second `keep` names a version
of that study. `put(c, ...)` puts the study on the shelf. **A *tool* gives a step or a pane, a *study* the whole
thing.** A file that a script wrote, grooves for a cutter, can be one too: `keep(S, 'grooves',
file='grooves.svg', by='cut.py')`.

*The word is decided* (the owner, 2026-12-24: "yes \"study\""). It stands in sections 4, 12 and 15 of the main
text, in [words](words.md), in [the gallery](inventions.md)'s heading, in the folder `studies/`, in `studies()`,
and here.

| | Yours | Everybody's |
| --- | --- | --- |
| Where | a folder of its own beside the photograph, `<photo>.studies/two-lights/`, which an older Strehl does not see and does not touch (rule 56) | `studies/two-lights/` in the repository |
| Holds | the program, the tools by hash, the version of the photograph that it shows, the finished file, the preview, the card; and what a hand changed, the words that were given, where each dial stood | the card, the program, a preview that its person chose, 1,600 px at the longer side at most. Words that a person gave are left *open* in the preview too, unless that person ticks them, since a plate shows a collector and a place in its pixels |
| Never holds | a copy of the capture or of the master: it names them | a capture, a master, a depth file, a mask of the person's animal, the finished page or film: a link may name where its person shows that |
| Made by | `keep(c, 'two lights')`, and nobody is asked | `put(study, 'one sentence', everybody=True)`, guard 2 |
| Seen in | `S.studies`; `studies()` for all; a page *Studies* in the desktop's Library | the index, and [a gallery page](inventions.md) that the cards make |

**Kept means that it can be made again,** also after a hand has touched it, since that is kept too. `run(study)`
makes the finished file from the program, the version it names and what the hand changed. If that version or a
tool is gone, it says so and shows the file as it was.

**Open on mine.**

```python
shelf('turn the polariser afterwards', kind='study')       # the card, its preview, whose it is
use('two lights')(S)                                       # on your photograph, as a new composition; nothing of yours changes
```

**A stranger's study is a stranger's code:** its preview can be seen, and it runs only after *Trust the author*.
Then it first lays the study's `needs` beside what your photograph has, and answers in words:

> *What it might say:* "Two lights" needs two passes of one pose, one of them crossed. Yours has one pass. What
> still runs: the page with the plain picture alone, no dial. What would open it: one crossed pass, polariser
> turned, the animal untouched. Shall I `ask` for it?

- **A need is a thing, not a number:** a second pass *of another kind of light* (two passes under one light are
  refused, and it says why), a scale, a *body* with wings, a depth file. A study made for a beetle asks for a
  part named *left claw*; on a moth it says that there is none, and leaves that pane empty in one colour. It
  never fills one in.
- **Places do not travel.** `put` takes out the first animal's addresses, as it does for a tool, and asks for
  them by the part's name.
- **Words do not travel either.** A plate's names come with their sources, so on your animal each one is *open*
  until somebody gives it.

**What this week made is not yet a study in this sense.** The programs lie in the records, each tied to its
animal's files and numbers. Step M5 begins by cutting two of them loose: the plate, and a script's file, the
grooves. The page with two lights follows step P7.

## Doubts

- When a photograph is deleted, the desktop leaves files that it does not know (VERIFIED by the review), so
  `<photo>.studies/` could stay behind without its photograph. A test of step M5.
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
