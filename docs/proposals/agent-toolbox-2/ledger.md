# Ledger: the history of a photograph that an agent may change as it sees fit

**Status:** Investigation. Nothing here is built. One of six design notes of the round
`agent-toolbox-2-design-2026-12-23`. **Date:** 2026-12-23.
**Probes:** [`experiments/agent-toolbox-2/ledger/`](../../../experiments/agent-toolbox-2/ledger/).

Evidence labels: MEASURED, VERIFIED (read in code or a source), DERIVED, ARGUED, UNVERIFIED. Idea
labels: NEW (nothing like it found in the search of section 12), ADAPTED (from where), KNOWN. All times
are rough: other lanes used the PC. A **code** is one step of an 8-bit picture unless said otherwise.
A **place** is a square of 256 px.

## 1. In short

The agent changes what it likes, at once. The human does not approve changes. He **looks**, and the
program knows what he has looked at. Five ideas carry the rest:

1. **The seen map.** The program records which pixels were on the screen at full size since they last
   changed. Review is a walk through what has changed and has not been seen. (section 4)
2. **A measurement is an entry.** Today a small repair can silently re-measure something that belongs
   to the whole picture, and half the picture moves. That must become a dated, visible change. (section 3)
3. **A yes is a test.** What the owner kept becomes a standing test for the next engine, at that place.
   His taste becomes the project's regression suite. (section 6)
4. **The underlay.** An exported file carries the captured pixels under every retouched or generated
   place, so that anyone can take the edit off again. Honesty by giving back, not by a label. (section 9)
5. **Trust is only ever about code, and it cannot be laundered.** Data from a stranger needs no trust.
   Code does, once per author. Work that the owner's agent made after reading a stranger's text says so.
   (section 8)

![Develop with the Changes tab](../../../experiments/agent-toolbox-2/ledger/mockups/changes.png)

*Mock-up. The photograph is an older screenshot of Develop; every number and name is invented.*

## 2. Develop today, and what breaks first

All VERIFIED in code at d4c1b3ab4.

| Today | Where | What an agent does to it |
| --- | --- | --- |
| Undo is a list of 64 whole recipes, in memory | `EditorState::commit_edit`, `edit-workspace.rs` | **65 changes by the agent push out every undo step of the human.** Opening another photograph empties the list |
| One undo order for both hands | `undo`, `redo`, `app-history.rs` | Ctrl+Z takes back whatever came last, not what *he* did last |
| A command names the revision it was made against | `expected_revision`, `agent-interface.rs` | Any move of a slider makes the agent's next command stale. The two cannot work at once |
| An agent's edit is not told apart from a human's | `apply_agent_command` calls `editor.replace` | Nothing says who made what |
| The recipe refuses unknown fields | `DevelopmentRecipe`, `deny_unknown_fields` | New state needs its own file (rule 56). In a review, an installed build lost a photograph's heals and spots this way |
| A saved version is a whole recipe | `photo-history.rs` | No reason, no author, no difference |

**Sizes** (MEASURED on 23 real recipes): the owner's own edits are 0.3 to 0.7 kB. The fitted Adaptive
field beside them is 138 kB, over 99 % of a file. It packs to 10 to 17 kB.

**A history is cheap** (MEASURED, `tables/history.txt`, 32 threads):

| | 1,000 entries | 10,000 entries |
| --- | --- | --- |
| Size as text, packed | 0.58 MB, 0.15 MB | 5.8 MB, 1.5 MB |
| Read, one thread | 1.4 ms | 20 ms |
| Check every hash and the chain | 0.2 ms | 1.3 ms |
| Check one signature on the head | 0.03 ms | 0.03 ms |
| Check a signature on each entry | 1.4 ms | 16 ms |
| Work out the state; with one entry off | 0.05 ms | 0.9 ms |
| Who moved this place | under 0.001 ms | under 0.001 ms |
| One changed byte in the middle | refused | refused |

So size and speed decide nothing. An entry can carry whatever is useful, and each can be signed.

**A replay of a place is cheap too** (MEASURED, 61 megapixels): 512 px square with 0 / 32 / 125 region
entries takes 29 / 27 / 47 ms. The whole picture takes 1.34 s. Hashing its 14,751 tiles takes 13 ms.
Checking "exact black" on all of them takes 7 ms.

## 3. The entry

### A cascade, not a pile of patches

The obvious design is a stack of patches, as in Git. Then an entry cannot be switched off without
conflicts. **Each entry instead writes to named fields, and each field keeps the list of its writes.**
The last write that is on wins, as in a style sheet. Switching any entry off is always possible, always
defined, and never asks to merge. ADAPTED (the cascade of style sheets; "script" selective undo in
Aquamarine).

**An agent nudges; it does not set.** "0.15 stop more here" and "0.10 less there" can be taken out in any
order. "Set to 1.02" cannot. So numbers are written as nudges, in whole steps of a fixed size. Whole
numbers add up to the same bits in any order; floats do not (DERIVED). ADAPTED (counters in replicated
data, which can be undone in any order for the same reason).

```json
{ "n": 412, "before": "sha256 of entry 411", "at": 1798000000,
  "hand": "agent", "session": "s0031", "cause": "leg in the ground", "stage": "develop",
  "write": [ { "field": "regions.leg-3.exposure", "how": "nudge", "steps": 45 } ],
  "tiles": [ [31, 18, 23] ], "moved": 0.65, "class": "captured",
  "claim": "Skin nearer its sharp plane; ground stays exact black",
  "evidence": [ "measure:light-vs-sharp 0.61 -> 0.94", "crop:sha256..." ],
  "wrong_if": "outline moves over 0.5 px",
  "measured_at": null, "after_reading": [], "undo_ms": 29 }
```

- **The program writes** `tiles`, `moved`, `class`, `evidence`, `undo_ms` and `after_reading`. The agent
  writes `cause`, `claim` and `wrong_if`. It cannot write a measurement about itself.
- **`stage`** is one of plan, frames, fold, develop, export, code. The same history covers a changed
  focus step, a left-out plane, a region's tone and a kernel. For a kernel, `write` names its hash and
  its scope. Widening the scope is a new entry. (The kernels note owns what a kernel is.)
- **Undo is rehearsed.** Before an entry lands, the program takes it off again and compares tile hashes
  with the state before. If they differ, it does not land. For a place this costs about one replay,
  30 to 50 ms (DERIVED). An entry that needs a render keeps the finished tiles from before, so that
  going back never waits for one. ADAPTED (GoEX tests an agent's reversal before it commits).

### The old file stays, as a shadow

`X.strehl-edits.json` is still written, exactly as now. It is the *result* of the history. The history is
its own file, `X.strehl-history.jsonl`, appended line by line, and its head holds the hash of the recipe
file it produced. An installed older build opens, edits and saves as ever. The new build then finds
another hash. It adds an entry, "changed by an older Strehl", with the fields that differ. Nothing is
lost in either direction. That meets rule 56 by construction (ARGUED; the round trip is owed).

### The probe that broke the first design

The first design gave each entry a **footprint**, the pixels it moves. Entries whose footprints do not
touch are independent: undo them in any order, review them apart, promise "nothing changes inside this
mask". The probe took one heal of 40 to 49 px radius off and on (MEASURED, two masters, windows of
4,752 x 3,168, `tables/reach-*.txt`):

| One change | Relief off: pixels moved outside it | Relief on |
| --- | --- | --- |
| One heal, weevil | 11 | **49.8 % of the picture** |
| One heal, green scarab | 0 | **66.9 %** |
| One region half a stop brighter, weevil and scarab | 0 and 0 | **45 % and 73 %** |
| A patch of new pixels, 64 px, with Glints at 0.8 | 24 and 217, within 32 px | 39 % and 63 % (Glints at 1) |

Most of that movement is invisible: beyond 1,024 px, under 0.03 % of the light. Within 64 px of the heal
it was up to 3.6 %. But it is not zero, so "independent" and "unchanged" were both false. Relief reads
the whole picture: its middle tone, its hold, and the coarse levels of its filter. The filter alone,
with the middle tone pinned, still reached far (MEASURED, `tables/pin.txt`; that control used a simpler
input than the product's, so it shows the filter reaches, not how far).

**So: a measurement is an entry.** Everything fitted from the picture (Relief's field, the Adaptive field,
the ground key's level, a tone placement) is written down as "measured at entry 4f2c". It is computed
from the picture *as it was then*, and stays so while local work goes on. No pixels are stored: the
history can make them again, bit for bit. When local work has changed what was measured, the row says
"measured before 31 later changes" and offers to measure again. That is one entry with its own before and
after. NEW as a general rule; the Adaptive field already behaves this way by accident.

It also fixes a fault that nobody has named: with Relief on, each dust dot cleared today moves the tone of
the whole animal by a hair.

**The price:** a stale measurement can be wrong by more than a hair after a large local change. A drift
number on the row (new value against kept value) makes that visible (ARGUED).

## 4. Seeing hundreds of changes

### The seen map

A click on "reviewed" says nothing. The viewer knows better: `ViewportRefinement` already knows which
tiles are painted, at which stride, and whether the view has settled. Add one record: **this tile was on
the screen at full size, settled, for half a second, since its last change.** One time per tile of 64 px,
14,751 tiles: about 60 kB a photograph (DERIVED).

- Everything else follows. "30 places have not been on your screen since they changed."
- **N** walks to the next one. No list, no opening of rows. The human looks at his picture.
- Export says it, without blocking: "Generated: 1 place, not yet seen."
- It never leaves this PC and is never exported. It is about the human, not the picture.
- It measures the screen, not the eye. It can say "certainly not seen". It cannot say "judged".

ADAPTED: viewers for pathology slides record where a specialist looked and at what magnification. NEW:
tied to changes, so that a change makes its pixels unseen again.

### Kinds, not rows

Hundreds of rows cannot be read. Entries with the same cause and the same operation form a **kind**, and
one kind is one row: name, count, light moved, seen, a switch. The row opens to three pairs of crops, not
to a list: **the one that moved most, a typical one, and the oddest** (farthest from the others in size,
light and surroundings). The oddest is where one bad entry hides among 163 good ones.

"Keep these 163" after looking at a few is honest only with a number. If 22 are drawn at random and none
is bad, then with 90 % confidence under 10 % are bad. For under 5 % at 95 % it takes 59 (DERIVED). The
program draws the sample, not the agent. ADAPTED (acceptance sampling from factories).

### Blind pairs

An agent's claim colours the eye. So the walk has a second mode: pairs with left and right shuffled, no
claim shown, one key for "this one" and one for "no difference". **Some pairs are the same picture twice,
and some hold a planted fault.** At the end: "You chose the change 14 times of 20. You saw a difference
in 1 of the 4 equal pairs." That is the placebo and the failing input of this month's lanes, turned on
the review itself. "No difference" on a claimed gain removes the change: rule 57, by hand, in a second.
Planted faults never enter the history. ADAPTED (blind listening tests, catch trials); NEW in an editor.

### The keys

| Key | Does |
| --- | --- |
| **N** | Next unseen place |
| **\\** held | This place without the last change. Again: without the one before it |
| **X** | Turn down: off, and remembered with its reason |
| **H** | Hold here (section 5) |
| **Ctrl+Z** | Takes back *his* last action. The agent's work has its own undo, by change, kind or session |
| **B** | "It got worse here." The program finds the entry |

**B needs no bisection for most faults.** The index names the entries that touched the place, and each is
tried without (30 to 50 ms each). Bisection is left for faults that need two entries together.

**Everywhere, the same ledger:** the Library shows "12 unseen" on a photograph; Stack lists changes to
planes and rules; Capture lists changes to the plan; Export checks the rules. A phone gets the walk as
pairs, with the warning that it cannot judge HDR.

### Both hands at once

`expected_revision` becomes a **read set**: a command names the fields and tiles it looked at. It is
refused only if one of *those* changed. The agent clears dust while the human moves a slider elsewhere.
Where both touch one thing, the human wins, and the agent's entry waits, off, with the reason. ADAPTED
(optimistic transactions in databases). This also needs section 3: without it, every dust dot would
touch everything.

## 5. Rules, and holding a place

A rule is a checked statement. The program owns the measures. An agent may propose rules, not weaken
them.

| Kind | Example | Cost of a check |
| --- | --- | --- |
| Exact | The ground is exact black | 7 ms for the whole picture (MEASURED) |
| Bounded | A glint keeps 95 % of its plane's light | One place's replay |
| Of a place | Nothing changes inside this mask | Tile hashes: 13 ms (MEASURED) |
| Of honesty | Nothing generated on the animal | The class map: no pixels read |

**Who breaks a rule matters.** An agent's entry that breaks one lands *off*, with the number. The human's
own entry always lands, and the rule is marked "set aside here". He is never stopped by his own taste.

**Rules from refusals.** Nobody writes such statements down. But each **X** is evidence. After a few, the
program looks for the simplest measure that parts the refused from the kept: "You turned down 3 that
dimmed glints by over 5 %. Make it a rule?" He answers yes or no. A new agent then starts with his taste,
as checks and not as adjectives. Refusals stay in the history, so that a later agent does not offer the
same thing again. NEW (editors learn styles from what was accepted; the search found none that writes a
checkable rule from what was refused). A rule from three cases can be wrong. So it names the three, and
an agent may argue against it once, with a picture.

**Hold here.** He presses H on a place he likes. The *finished pixels* there are kept, not the recipe. A
new engine, a re-stack or a later edit may change anything else. If what lies beneath has moved, the row
says so and shows both. It is a promise about the result. NEW as a promise; pixels flattened into a layer
are KNOWN.

## 6. A yes is a test

Rule 57 asks for a finished picture. The project's hardest lesson is that a rule that looked finished on
eight pictures broke on the ninth. Meanwhile, each time the owner keeps or refuses a change, he gives the
rarest thing in the project: a verdict at native scale. Today it is thrown away.

**Each verdict is stored as three things: before, after, and which he chose.** A new engine is then asked
at every such place, over the whole library. The answer reads: "Candidate 26 goes back towards what you
turned down at 3 of 412 places." Those three come to the walk. Nothing else does.

**The simple version fails, and the probe shows how** (MEASURED). The simple version is "must look as it
did". The library's older masters, two to four weeks old, were set against candidate 20's, same captures
and recipes, at the 60 to 88 places with light on each picture. The measure is the 99th percentile of
the difference of means of 4 x 4 px.

| Capture | Places that moved by more than 4 codes | Shift between the two, middle 80 % of places |
| --- | --- | --- |
| Weevil | 99 % | under 0.1 px, the measure's own error |
| Green scarab | 94 % | up to 0.24 px |
| Dragonfly | 100 % | **up to 2.9 px, different across the frame** |
| Green-gold scarab | 40 % | under 0.1 px |

A test that fails at 40 to 100 % of places is no test. But later default builds gave **the same bytes**
as candidate 20 on the dragonfly and the green scarab (MEASURED, SHA-256). On the green-gold scarab a
later development build moved 17 % of places by more than 4 codes. Taking out shift and light does not
rescue likeness: the dragonfly's middle place still differs by 18 % of the range, from 34 %. And a lost
feature is seen: with the glint layer switched off, 9, 30, 64 and 85 % of places moved that much. So the
test has three steps:

1. **Equal hash: done, at no cost.** The month spent on "off gives yesterday's bytes" pays here.
2. **Find the place again.** Any edit that is tied to a position needs this too: 2 px is nothing for a
   heal of 50 px and everything for a speck.
3. **Ask the order, not the likeness.** With shift and overall light taken out, is the new picture nearer
   to what he chose, or to what he refused? Only the second comes back.

Step 3 is UNVERIFIED: no such verdicts exist yet. NEW (golden pictures are KNOWN in testing; a test made
of a person's *choice between two*, spread over his own library, was not found).

**The flywheel.** A shared verdict is about 0.6 MB: two crops and a bit (DERIVED from 37 bits a pixel,
MEASURED). It holds no code. Someone who shares verdicts, not tools, already makes the engine better for
their kind of animal, and needs no trust.

## 7. Two cases, replayed on paper

**Heals lost by an older build (2026-12-13, rule 56; found by a review).** An installed build could not
read a new field, fell back, and one slider move saved over the file. With the shadow file the history is
untouched. The next start of the new build shows "changed by an older Strehl: exposure". The heals are
one switch away.

**The green-gold scarab's re-stack (`qf-restack.md`).** One arm removed a pink patch inside a white
highlight and added green speckle along a stripe. A person found the second by looking at chosen crops.
Here the two arms are one entry. Its kind shows most, typical and *oddest*, and the speckle is the oddest.
**B** on it names the entry at once. He keeps the change at the patch and holds the stripe: the honest
"here, not there" that the lane could only write down (ARGUED).

## 8. Who made it

### What the signature can say

An agent of the owner runs as the owner. It can read what he can read, and use any key that he can use
without a touch. **So no signature can prove "a human did this" on his own PC, and the design does not
pretend it.** `hand` is a record against confusion, not a proof. The key says one true thing: *made in
this Strehl*. That is what "my own agent is trusted" needs. ARGUED, and worth stating, since most
schemes for "signed by an agent" leave it out.

| Key | Made | Lives | Says |
| --- | --- | --- | --- |
| **This PC's** | By itself, at the first entry. No question asked | Windows: data protection for the user. macOS: Keychain. Linux: Secret Service, else a file only the user can read | Made here |
| **A session's** | For an agent on another machine, when he connects one. Lasts a day | With that agent | Made for him, by that agent, that day |
| **The person's** (optional) | When he adds a second PC or publishes | A hardware key or the PC's security chip, with a touch | These PCs are mine |

**The method exists: OpenSSH signatures.** The person's key signs a certificate for each PC. An "allowed
signers" file names whom to believe, for which purpose and until when. A revocation list takes one PC
out. Tried with the tools of OpenSSH 10.3 and throwaway keys (MEASURED, `tables/signing.txt`), all nine
cases came out right:

| Case | Result |
| --- | --- |
| This PC, known only through the person's key; another PC of his | accepted |
| After the certificate ran out | refused |
| One letter of the head changed | refused |
| The lost laptop, after its certificate was revoked; the desk PC after that | refused; accepted |
| A stranger's key; the fact that its signature is sound | refused; shown with its fingerprint |
| This PC's signature, made for Git | refused |

A signature takes 837 bytes. `ssh-key` (Apache-2.0 or MIT, by its own page) reads all of it in Rust, so no
program need be called. Hardware keys through Windows Hello are awkward today, by the reports found
(UNVERIFIED here). That is why the person's key is optional.

| Rejected (from general knowledge, UNVERIFIED) | Why |
| --- | --- |
| GPG | Heavy, and hard for a person to keep |
| minisign | Good, but nobody can sign for another key |
| Sigstore | Needs an account, and writes the name into a public log for ever |
| UCAN, Biscuit and the 2026 drafts for agents | Built for asking servers for rights. Here nobody asks |
| Content Credentials for the history | Right for the exported picture (section 9), too heavy for each entry |

### Trust the author

![The trust sheet and the export's account](../../../experiments/agent-toolbox-2/ledger/mockups/trust-and-export.png)

*Mock-ups. Every number and name is invented.*

**Opening a stranger's stack asks nothing and runs nothing.** Entries that only use Strehl's own
operations are data: the receiver's own engine makes them. Entries that need the author's code show
their kept pixels. So the picture is complete before any question.

**The question comes when code must run**, for example after a change of light beneath it. Then once: the
fingerprint, what the code is for, whose other code comes along, and a field for **the name he gives**.
The name in the file is only a claim. Afterwards the same key never asks again. The same name with
another key does, loudly. (KNOWN: trust at first use, own names for keys.)

**The spot check: evidence before trust.** Both folds give equal bits, so a receiver can *remake* the
author's work and compare. Develop needs no sampling: the whole picture takes 1.3 s. Changes in the fold
are remade at places the *receiver* draws. The author cannot know which. If one place in ten is not what
it claims, 20 draws miss it with 12 % (DERIVED). It needs the raw frames, 32 GB for one stack; with only
the master it covers Develop alone. ADAPTED (cut and choose; proofs of edits without the original exist,
at far higher cost). Bit equality, bought for other reasons, becomes a way to check a stranger.

**Trust cannot be laundered.** The likeliest attack is text: a stranger's note that steers the owner's
agent. What that agent then writes is signed by the owner's PC and trusted. So the program, which hands
over all foreign text, writes `after_reading` into every later entry of that session. It asks nothing and
blocks nothing. But the row says "after reading moth-bench", the mark travels with the work, and when
trust in someone is taken back, everything made in his shadow can be listed. NEW as a signed mark;
tracking of tainted input inside agents is KNOWN. It sees only what passes through Strehl. An agent that
reads a file by itself leaves no mark.

**Taking trust back** stops the author's code. His finished pixels stay, marked. A stolen key can sign
with an old date, so the date is not believed: each Strehl notes the head of every history **when it
first saw it**. After a revocation, what was seen before stays, and anything new under that key is
refused.

**A lost key** loses nothing in the past. A new PC makes a new key and adds "I continue this history".
With a person's key, his other PCs and his friends know it at once. Without one, friends are asked once
more.

## 9. Honest pixels, all the way out

### Shares, not classes

A pixel of the Web size is made of about 14 pixels of the plate. "Retouched, yes or no" is then false both
ways. So each pixel carries **shares of its light**: captured, set to black, taken from elsewhere in the
picture, taken from other light, generated. The shares go through the same resize as the light, with the
size of each weight. They round up: a share never becomes nothing by rounding.

**Generated pixels never vote.** They are left out of every measurement of the picture. Otherwise one
generated tip moves the tone of the whole animal by a hair, and then every pixel is partly generated.
Section 3's table shows the case: 39 to 63 % of all pixels moved.

**The dye test keeps the shares true.** Change the pixels under a patch, run the real Develop, and see
what moves. Whatever moves must carry a share. It is a failing input for any new operation, and it
caught Relief and the halo of Glints here. ADAPTED (tests that change an input and watch the output);
NEW as the check of an honesty map.

### What it costs

The probe marked a real picture with 40 planted heals, 0.27 % of its area (MEASURED,
`tables/honesty.txt`; the export itself is 26.1 MB):

| | Size |
| --- | --- |
| Class map of the whole picture, exact | 145 kB |
| Shares at the Web size | 10 kB |
| **Underlay: captured pixels under the heals, 16 bit, exact** | **733 kB** |
| The same as a lossy 8-bit picture | 150 kB |

- A `uuid` box at the end of the real HDR AVIF: two decoders gave the same pixels as before, and the map
  read back equal. The same box before the picture data, without moving the offsets, broke the file in
  both, as it must. In a TIFF it is a second page; the first is unchanged.
- **The underlay must follow the difference, not the mark.** 1,121 pixels outside the heals also differed,
  through the ground key. A file that gives back only what is marked would not give back the captured
  picture.

**The underlay** is the strongest form of "marked as such". The published file itself holds what the
camera saw under each edit. One key in any viewer that knows the box takes the edit off. In twenty years
nobody needs the stack. NEW: the search found no picture format or product that does this in the
exported file. It has a risk: a heal can hide something on purpose, a pin or a label. So it is on for
generated pixels and a choice for the rest, and cropped-away parts never go in.

**On the plate:** a small hatched square beside the scale bar with "part generated", always there while
anything is. Metadata is lost at the first upload; a mark in the picture is not.

### Content Credentials

The standard (version 2.2) names regions as rectangles, circles or polygons (VERIFIED). A map per pixel
does not fit. So the standard part carries the outline as polygons, the actions and the source type, for
readers that exist. Strehl's box carries the exact map and underlay, and the standard's hash covers that
box, since only its own box is excluded (DERIVED from its text). Two gaps. `avif-serialize` writes no such
box, so the file needs a last pass that also moves the offsets (VERIFIED, `metadata.rs`). And a private
key is in no public trust list, so a viewer will likely say that the signer is unknown (UNVERIFIED).

## 10. The two of them

| Only the agent | Only the human | What passes, and where |
| --- | --- | --- |
| Makes 163 small repairs, each with its reason, measure and way back | Sees that the animal has gone dull | The walk (Develop): places, not rows |
| Tries every entry without its neighbours when he says "worse here" | Says "worse here" | **B** on a place; back comes one entry |
| Notices what he keeps turning down, and words it | Decides whether that is his taste or that day's | One line, yes or no (Changes) |
| Sets a new engine against 412 old verdicts | Gave them, one second each | Three places to look at again (Library) |
| Argues once against a rule, with a picture | Has the last word | The rule's row |

He does not supervise. He looks at pictures, which he likes, and each look leaves something the agent can
use.

## 11. What is hard, and what first

**The hardest unknown is attention, not storage.** Will a person who walks unseen places find the bad
change among 150 good ones, better than with a plain list? If not, "everything is revisable" is true and
useless.

**The experiment.** One finished picture, 150 harmless real edits, 12 planted faults of known size in four
kinds, three of them faint. Two halves: the walk with kinds, and a flat list with before and after.
Counted: faults found, false alarms, minutes, and equal pairs called different. Written down before: the
walk must find at least 9 of 12 in no more time than the list, or it is not built further. The faults
come out afterwards by themselves, by their entries. It needs the owner for about half an hour, once.
One person is a weak sample; it can kill the idea, not prove it.

**The first step, small and useful alone:**

1. `commit_edit` and `replace` in `edit-workspace.rs` write an entry with its hand, beside the unchanged
   recipe file. Undo reads from it: per hand, without a limit, still there after a restart.
2. A read-only **Changes** tab beside Layers, by kind, with a switch for regions, heals and spots.
3. The seen map from `ViewportRefinement`, and **N**.

It needs no key, no engine work and no format that an older build reads. It mends today's fault that an
agent can wipe out the human's undo. And it makes the experiment above possible. Rule 51 holds for the
view: smoothness before and after. The order after it: measurements as entries, rules and hold, verdicts,
the underlay, and signing last, when a first stack is really shared.

**What could show this wrong:** kinds that mix good and bad so that "oddest" misses it; pinned
measurements that go stale faster than they are renewed; verdicts whose order flips with each change of
light; an owner who never presses X, so that no rule can be learned.

## 12. Disagreements, and the search

**With the seeds.** *"Bisect when a place got worse"*: rarely needed, the index names the entry.
*"Sorted by how much changed"*: finds what is large, not what is wrong; the oddest matters more, and the
unseen most. *"Whether it was measured, interpolated, relit or generated"*, as one class a pixel: false
after any resize; shares instead. *"Contracts that every edit must pass"*: not the human's own.

**With the first proposal.** The owner has dropped "it proposes, you accept", and this note agrees:
accepting twenty rows was never review. Its "tested again after each engine, switched off if it fails"
would have fired nearly everywhere (section 6); order replaces likeness. Its class per change is kept as
the row's label. "Opening never runs code" stays, as the reason that nothing needs asking.

**With the project's rules.** Rule 57 asks its author for pictures. A second look by the person who will
hang the picture is stronger, and cheap once it is one key.

**Prior art read** (search results and abstracts unless said; full texts mostly not):

- [Nonlinear revision control for images](https://www.doi.org/10.1145/1964921.1965000) (2011): a graph of
  editing operations with diff and merge. The nearest work. It relates operations by place and meaning,
  not by what they *measured*.
- [Aquamarine](https://www.cs.cmu.edu/~marmalade/aquamarine.html) (2015): selective undo for painting.
  [Chronicle](https://www.research.autodesk.com/?p=1833) (2010): a document's history by region.
- [Field-of-view trail for slides](https://patents.google.com/patent/US10878025): a **patent** on recording
  and showing where a pathologist looked. The seen map keeps no trail, only "since the last change". It
  should be read by someone competent before the seen map ships.
- [VerITAS](https://eprint.iacr.org/2024/1066): proofs that only allowed edits were made, without the
  original. [Fides](https://arxiv.org/abs/2505.23643v1) and others: tainted input tracked in agents.
- [Drafts for signed agent delegation](https://datatracker.ietf.org/doc/draft-asor-wimse-agent-delegation-chain/02/)
  (2026), [identity in commits](https://datatracker.ietf.org/doc/draft-morrison-identity-attributed-commits/)
  (2026). [ssh-keygen](https://man.openbsd.org/ssh-keygen.1) (manual, read) and
  [`ssh-key`](https://docs.rs/crate/ssh-key/latest).
- [Content Credentials 2.2](https://spec.c2pa.org/specifications/specifications/2.2/specs/C2PA_Specification.html)
  (sections 18.2 and A.5 read, in part, through a summary).
- [GoEX](https://arxiv.org/pdf/2404.06921), [undoable counters](https://arxiv.org/abs/2006.10494), and
  [masks against pixels](https://arxiv.org/pdf/2603.20193.pdf): real changes often reach outside a mask.
- Searched and not found: original pixels carried under edits in an exported picture; a rule written from
  refusals; an engine tested on a person's choices; a place held through an engine update; the dye test.
  One or two searches each, so "NEW" is weak evidence. **No search of their own:** measurements as entries,
  the seen map's tie to changes, blind pairs in an editor. Their NEW is provisional.

**Not checked:** Windows, macOS and Linux key stores; any phone; a desktop with a real history; whether
viewers for the public keep a `uuid` box; the whole frame with Relief on (it went over the probe's 4 GB
limit, hence the windows); any fold-stage entry.
