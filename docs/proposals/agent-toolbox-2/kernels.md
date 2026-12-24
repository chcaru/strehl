# Kernels: one text, many readings

**Status:** Investigation. A probe was built; no product code was changed.
**Date:** 2026-12-23. **Topic 2 of six** in the second round on the agent toolbox.
**Ledger row:** `agent-toolbox-2-design-2026-12-23`.
**Probe:** `experiments/agent-toolbox-2/kernels/`, results in its `tables/`.

Labels: MEASURED, VERIFIED (read in code or in a source), DERIVED, ARGUED, UNVERIFIED.
Ideas: NEW (nothing like it found in the searches of section 11), ADAPTED (from where), KNOWN.
**Place** is one position of one level of the merge. **Megaplace** is a million of them.
**DN** is the sensor's own number. A **plane** is one focus position. The **fold** is the merge.
**All speeds here were taken on a busy PC.** They compare arms of one run. They are not rule 51 timings.

## 1. The answer in short

**A kernel should be written once, as ordinary Rust, and read many times.** One reading runs it on the
processor. One prints the shader. Others never compute a picture: they say how far it reaches, what it
costs, whether it can divide by zero, which tests it lacks, and **whether what it makes is still a
photograph**. No new language and no parser are needed.

What the probe showed:

- Three pieces of the engine were rewritten this way: the level kernel with its weight, the rule of
  relative evidence, and the hot-site search. **0 values differ from the engine's in bits.** On the
  device the level kernel, the sums and the relative rule's finish were printed; the slots and the hot
  sites were not.
- The contrast floor, the rule that came from the dragonfly's glint discs, is a patch of a few lines.
  Put into an empty socket it runs inside the kernel, on both folds, from the one text.
- **On the device the printed kernels run at the engine's own speed**: 1.05 ms against 1.04 for a whole
  merge grid. The contrast floor joined in adds 0.07 ms. A changed rule is ready to run in about 70 to
  80 ms.
- An exact, reversible form of the fold's sums works. **A plane can be taken out again, and the result
  has the same bits as a fold that never saw it.** On the processor the summing takes three to four
  times as long.
- Two favourite ideas died. Keeping the few strongest planes of each place does **not** let every rule
  be changed afterwards (section 6). A rule **cannot** learn from one animal where to act on the next.
  In its place came a lead: let the firm places of each stack vote on the rule (section 7).

**What it means for the owner.** An agent can change the merge itself, not only what goes into it. The
change runs at the engine's speed, on both processors, and can be taken out without a trace.

**What it does not give.** Equal bits do not make a rule right. All quality gates stay.

## 2. What is there now

Read in the code (VERIFIED):

- The fold exists twice. `crates/strehl-core/src/pyramid.rs` is the processor's form.
  `crates/strehl-gpu/src/fold.wgsl` is the device's: 2,176 lines, 48 entry points. They agree bit for
  bit because people copied every operation in order.
- `crates/strehl-gpu/src/strict.rs` makes that possible. It compiles the shader and forbids the driver
  to merge a multiply and an add. This is good work and stays.
- Division in 32 bits goes through 64 bits on the device, since the driver's own division is not exact.
  This is done even for `/ 65536.0` and `/ 64.0`, which are exact multiplications.
- Logarithm and exponential have a fast form and a slow exact form. The fast one knows when it cannot be
  sure and calls the slow one (`screen_census` proves it).
- Sums are made in 32-bit floats. So the result depends on the order of the planes and on where chunks
  begin. A test says so: `chunked_folding_is_close_but_proves_why_boundaries_must_be_canonical`.
- The processor's weight is computed one place at a time.
- Broken copies, to test the tests, are written by hand: seven, nine and eleven for the relative rule
  alone.

The double text costs more than typing. **An idea must be finished before it can be tried at full
size.**

## 3. The kernel text and its readings (ADAPTED, with NEW readings)

A kernel is a Rust function over a type `V` it knows nothing about:

```rust
pub fn accumulate<V: Val>(w: V, l: V, num: V, sum: V) -> [V; 2] {
    [num.add(w.mul(l.div(V::k(65536.0)))), sum.add(l)]
}
```

`V` decides what running it means. The trick is known in programming languages as "tagless final", and
running a program on something other than numbers is "abstract interpretation". Both are ADAPTED. Using
them to question a photographic kernel is NEW as far as the searches show.

| `V` is | What running the kernel gives | State |
| --- | --- | --- |
| a number | The reference | built |
| sixteen numbers | The processor's fast form | built, AVX-512 |
| a line of a recording | The kernel as data; from it the shader text | built |
| a block of numbers, from the recording | A run with **no compiler at all** | built |
| a range | Where it can overflow or divide by zero | built, weak (below) |
| "what is this made of" | **The honesty class** (section 4) | built |
| a recording with one thing wrong | What the tests are worth | built |
| places, slopes, or contributors | Its reach; which knob moves this place; the receipt | **not built** |

**None of these can drift.** This month reviewers wrote their own ports of the fold in Python to ask
such questions. A port is a second text. A reading is not.

### Measured: the processor

Beetle, plane 60, a real region repeated to a whole merge grid of 4,752 by 3,168 places. Milliseconds a
megaplace. "Engine" is a copy of the private engine function, compiled in the same program.

| The level kernel | 1 thread | 16 threads |
| --- | --- | --- |
| Engine, built for any PC, as the product is | 12.0 | 1.27 |
| One source, built for any PC | 10.6 | 1.22 |
| Engine, built for this processor | 8.0 | 1.44 |
| **One source, sixteen at a time** | **1.9** | **1.24** |
| The same with the contrast floor joined in | 2.2 | 1.32 |
| No compiler: the recording run in blocks | 9.1 | 1.43 |
| The same with the contrast floor | 14.1 | 1.88 |

- **0 of 361,304,064 values differ** from the engine's, over four settings of the kernel (MEASURED). The
  run with no compiler agrees on all 10,567,680 values tried.
- One thread gained 3 to 6 times in three runs as the load of the PC changed. **Sixteen threads gain
  almost nothing:** the memory is then the limit (ARGUED).
- **The surprise is the last pair of rows.** With 16 threads a kernel that was never compiled takes 1.0
  to 1.3 times the engine's time. An agent's first try needs no compiler.

Two more real pieces:

| Piece | Engine | One source | Differ |
| --- | --- | --- | --- |
| Hot-site search, four shots, ms a megapixel, 1 thread | 31.3 | **2.6** | same list, same bits |
| Relative evidence, one plane into the slots, ms a megaplace, 1 thread, the engine's layout | **28.9** | 37.0 | 0 of 10,127,360 |
| The same, sixteen at a time, another layout | **28.9** | 111.9 | 0 of 10,127,360 |

The hot-site frames were made ones, with planted sites. The other two rows are defeats. **Equal bits do
not bring equal speed.** The slots of a place lie side by side in memory. Sixteen places at once then
gather from sixteen spots. So **how data lies in memory must be a separate choice from what the kernel
says**, and it must be timed for each kernel. Halide separates the two in the same way (KNOWN).

### Measured: what the other readings find

- **Broken copies** (KNOWN as mutation testing; made from the kernel by the machine). The level kernel
  gave 56 in 0.08 s. One real plane caught 48, and made edge values caught the other 8. With the
  contrast floor there were 129 in 0.20 s. 124 were caught and **5 were not**. Two of them give the same
  result by their nature (ARGUED). The other three change one number: the least light of 1 DN. **No test
  input was that dark.** A person had not noticed that hole. This was the probe's own test set, not the
  lane's.
- **Ranges** (KNOWN as interval arithmetic). The level kernel is clean: nothing leaves 32 bits and no
  divisor reaches zero. The contrast floor raised five alarms. **All five look false** (ARGUED): the
  method forgets that two values depend on each other. Writing the width once removed the worst. The
  square root should be a primitive with its own proven range. Until then this reading warns; it does
  not judge.
- **Cost.** The level kernel needs 47 steps, 52 bytes a place, two quotients, one logarithm and one
  exponential. The floor adds 49 steps but reads only one more array, 4 bytes. That is why it costs so
  little (ARGUED).

## 4. The honesty class, proven from the text (NEW)

The seeds want a channel that says, per pixel, what was measured and what was made. Someone must fill it
in. Today that would be the author's word. **The kernel's text can answer instead.**

Every value gets one of four classes. The rules are small:

| Class | Meaning | Rule |
| --- | --- | --- |
| **Free** | A weight or a mask, no light in it | Made of numbers and evidence only |
| **Chosen** | A sum of captured lights, each times a factor of 0 or more | Add two chosen values; multiply by a free value that cannot be negative |
| **Mixed** | The same, but a factor can be negative | Any light subtracted |
| **Added** | Something no plane captured | A free number added to light |

The probe ran it on seven small kernels (MEASURED). **Chosen:** the fold's own sums, a gain for one
plane, two folds joined by a soft mask. **Mixed:** sharpening, a veil taken away. **Added:** a level
lifted by 12 DN, a hole filled with 37 DN.

**Why it matters.** An author can forget a label or lie in it. The class follows from the text, provided
the inputs are what they claim: a generated picture handed in as "light" would pass, so the host must
name the inputs, never the patch. The ledger topic can then sign the class and the export can carry it.
A pixel's class is the worst class of the kernels that touched it.

**Its limits.** It knows the operation, not the intent. A rule that always chooses the wrong plane is
"chosen". A gain of 40 is "chosen" too, so the class must carry the total of the factors as well. Seven
small kernels are not a proof of the rules; the whole fold, with its gate and clamp, was not read. A
noise gate that subtracts is "mixed", which is true. Native code and trained models cannot be read, so
they are "added" unless shown otherwise. That is the right default.

## 5. Equal bits by meaning, not by recipe (ADAPTED)

Today "equal" means that both sides perform the same steps. That forbids each side its own fast road.
The better contract is: **each operation has one right answer, the exact result rounded once. How a
machine gets there is its own affair.** Correctly rounded maths libraries work this way (CORE-MATH,
RLIBM). The engine's logarithm works in the same spirit: its fast form must agree with the slow one.

The probe applied it to division on the device. The driver divides quickly and a little wrongly. The
kernel computes the exact remainder, and accepts the quotient only if it is proven right. If not, it
takes the old road through 64 bits.

Measured on the device by its own clock, middle of 15 runs, the engine's text against the printed text
in one shader, on a grid of 15 million places:

| Kernel | Engine's text | One source, printed | Values that differ |
| --- | --- | --- | --- |
| Level, with its weight | 1.044 ms | 1.051 ms | 0 of 90,326,016, against the processor |
| The same, contrast floor joined in | n/a | 1.115 ms | 0 of 90,326,016, against the one source on the processor |
| Sums, one weight and four planes | 1.810 ms | 1.803 ms | 0 of 135,489,024, against each other |
| The relative rule's finish, a grid of 0.94 million | 0.911 ms | **0.521 ms** | 0 of 1,881,792, against the processor |

- **These printed kernels are as fast as the ones written by hand.** Where division is the work, they
  are faster and the bits stay. Where memory is the limit, as in the level kernel, the new division
  gains nothing.
- The relative finish runs once a fold, so its gain saves about 0.4 ms at one level. It is a proof, not
  a product. The engine's version was changed in one respect: it writes its two sums and not their
  quotient.
- Of 1,024 million made pairs, **the driver's own quotient differed from the right one for 30 %.** The
  proven quotient differed for none (MEASURED). Very small and very large numbers were not in that set.
- From a changed kernel to words for the card: 2 ms. To a finished pipeline: 68 to 80 ms, three tries.

**A certificate for each device (NEW in this use).** A kernel is only as equal as its dozen primitives.
So the primitives are tested once on each graphics card and driver, in a minute or so (ARGUED). The
certificate is kept. After that, every kernel ever written inherits it. Nobody proves a new kernel equal
again. Tests of kernels then look for wrong rules, not for wrong bits. `selftest.rs` is the seed of
this.

**What this cannot promise.** A card that lacks 64-bit numbers, or whose driver ignores the strict flag,
gets no certificate and folds on the processor. The printer itself can have faults: a wrong printer
breaks all kernels at once. That is better than one kernel broken quietly, but it needs its own tests.

## 6. A fold that can be run backwards (ADAPTED, NEW in stacking)

Float sums forget. An exact sum does not. The probe holds each light in steps of 1/256 DN, each weight
in fifteen bits and a power of two, and each sum in 256 bits. Addition is then exact. The order of the
planes does not matter. **Subtraction is exact too.** Exact summation is known (Kulisch), and so are
sums from which old items are removed. No stacker found does either.

Beetle, 107 planes, 1,280 by 1,376 places, green light, compared in the merged picture (MEASURED):

| Question | Differ in bits | 99 % within | Most |
| --- | --- | --- | --- |
| Today's sums, planes in the other order | 67 % | 0.000 DN | 0.0 DN |
| Exact sums, planes in the other order | **0 %** | 0 | 0 |
| Exact sums against today's | 80 % | 0.003 DN | 0.0 DN |
| **Exact sums, plane 53 taken out, against never folded** | **0 %** | 0 | 0 |
| Today's sums, plane 53 subtracted, against never folded | 36 % | 0.000 DN | **8.7 DN** |

On the dragonfly (151 planes) and the weevil (199) a plane taken out of the exact sums also left every
bit equal to never folded. Subtracted from today's sums it left errors of up to **1,718.8 DN** on the
dragonfly and 0.0 on the weevil. Exact against today's: 0.006 DN at 99 % and 0.5 at most on the
dragonfly, 0.002 and 0.0 on the weevil.

**What it buys:**

- **Undo inside the merge.** Leave a plane out, put it back, or replace a retake, at the price of one or
  two planes, not of the whole stack. Taking it out of the sums took 4 to 7 ms a region on the
  processor.
- **"Which plane did this?" as an answer, not a guess.** Take each plane out in turn. The place that
  moves names the plane. The spread is also an error bar that needs no model of the noise (the
  jackknife, KNOWN in statistics).
- **No canonical chunks.** Cards, threads and chunk sizes stop mattering. Planes whose placement is
  settled can be folded while the capture runs, in any order, and end with the same bytes.

**What it costs.** On the processor 2.1 to 2.7 against 0.7 ms a megaplace for the summing alone. On the
device 0.54 ms for a weight and one plane, where the engine's kernel takes 1.81 ms for a weight and four
planes. So the device seems able to afford it. But only 15 % of places had a weight in that run, and the
exact kernel does little where there is none. **Its worst case was not timed.** Processor and device
made the same words at every place compared, one in seven (MEASURED). Sums for a whole picture grow from
about 0.7 to about 3.9 GB (DERIVED). That fits a large card and not a small one. So it belongs in the
workbench's region first.

**Its limits.** The noise gate and the clamp also keep a greatest and a least value. These cannot be
subtracted. The probe keeps the best two, with their plane's number. That allows **one** plane out at a
time; more need more kept, or that place folded again. And the relative rule depends on the best plane
of all, so its slots must be kept as exact sums as well. That was not tried.

**It changes the merged bytes once,** by at most 0.5 DN at one place of the dragonfly. That needs the
owner's yes.

### The idea that failed

Keep, at each place, only the strongest planes. Then change any rule afterwards in milliseconds. The
hope was to give the human a slider that follows his hand. First four levels, share of places wrong by
over 1 DN:

| Stack and new rule | What the rule itself moves | From 8 planes | From 16 | From 8, the rest in bins |
| --- | --- | --- | --- | --- |
| Beetle, contrast floor | 5.5 % | 2.4 % | 0.3 % | 2.1 % |
| Beetle, power 4 for 8 | 31.2 % | 10.2 % | 3.0 % | 5.8 % |
| Dragonfly, contrast floor | 6.7 % | **17.4 %** | **9.4 %** | 15.9 % |
| Weevil, contrast floor | 16.0 % | **31.0 %** | 3.9 % | 28.0 % |

**It is dead, even as a preview.** On the dragonfly its error is larger than the change it should show.
With no change of rule at all, 16 planes were wrong by over 1 DN at 9.8 % of places there. Many places
draw on many planes, and those are the ones thrown away.

It is not needed either. The device folds a region of 512 places a side again in 0.18 s (first
proposal), and that is exact. **The refold is the slider.** The strongest planes are kept only to
explain a place.

## 7. The engine as a graph with sockets

### Sockets (KNOWN), empty at no cost, shown by a hash (ADAPTED)

A socket is a named point in the engine where a patch may stand. In the probe it is one line in the
level kernel. The empty socket hands the value on. **The kernel with an empty socket and a kernel
written with no socket at all have the same hash** once steps that no output needs are dropped
(MEASURED). Moving one number of the floor by 0.001 changes the hash.

First sockets, in the order of the engine's work:

| Socket | A patch may | This month's case |
| --- | --- | --- |
| site | Correct or refuse a sensor site | Hot sites, specks |
| light | Give a plane a gain | The light step between planes |
| placement | Move a plane, in a region | A slipped plane, a swaying antenna |
| noise | Change what a plane's noise is taken to be | The dark line round flakes |
| **evidence** | Change what counts as sharp | Glint discs |
| **weight** | See all planes, then weigh | Relative evidence |
| gate, clamp | Say when to average, and what bounds hold | Speckle made by the clamp |
| after the fold | Restoration, glint layer, colour | Glint squares |

**"Off" is then a fact, not a campaign.** Name each kernel by a hash of its recording. If the graph with
a new feature switched off has yesterday's hash, it makes yesterday's bytes. No render is needed to show
it. Unison names code this way, and build systems do. The hash must cover the printer, the compiler and
the code around the kernels too. **So it replaces most "off" renders, not all:** the parts of
`merge_cmd.rs` that are not kernels still need one.

### When two patches meet (ADAPTED from patch theory)

- **Patches that commute are joined silently.** Two gains multiply. Two lists of refused planes are
  united. A socket states its joining rule, and the rule must not depend on order.
- **Patches that do not commute are a conflict.** Two different evidence rules at one place are shown to
  the human as two pictures. There is no hidden order.
- **A replacement names the hash it replaces.** If the engine's kernel has changed since, the patch does
  not apply and says so.

### Scope: how far a patch is applied

A scope is itself a kernel. It gives 0 to 1 for a place: a region, a mask, a plane list, a photograph, a
kind of subject, a rig. "Everyone" is the constant 1. As the first proposal measured, a soft edge must
join **two folded results**, not fade the rule. So a patch with a region costs a second fold of that
region. Everywhere else costs nothing.

### The shadow: a patch gathers its own evidence (ADAPTED, NEW here)

Evidence is gathered today on purpose, late, on a few subjects. A rule that looked finished on eight
pictures broke on the ninth. Web services run new code unseen beside the old ([shadow
testing](https://playbook.microsoft.com/code-with-engineering/automated-testing/shadow-testing/)). So:

- **A patch is applied in its scope, and only watched one scope wider.** A patch for this photograph is
  also computed on the owner's next stacks, on a few tiles, when the PC is idle. Nothing in the picture
  changes.
- It records where it would have changed something, and whether the sharp plane agrees. The lab topic
  owns those judges.
- **It looks for its own refutation.** Tiles are picked where the patch acts most and where the judge is
  firm. One clear counterexample stops the widening, is shown, and stays with the patch as a test.

**Can a patch then shrink itself? Tried, and no.** The hope was a small guard of one or two readable
numbers, fitted between the places where a rule helps and those where it harms. The contrast floor was
the test. It was judged on blocks of 16 by 16 places against the plane with the most detail there, on
seven regions of five stacks. Written before the run: on animals the fit never saw, keep 70 % of the
help and take away 70 % of the harm. **It failed.** Two fits were each tried on three such animals. Two
of the six passed, both on the same scarab. Fitted on the dragonfly and the beetle, the best guard was
"light over 2,012 DN". That is an exposure, not a kind of fault (MEASURED).

**What came out of the failure: a rule stands for election (NEW).** Do not carry the guard to the next
stack. Carry the **judge**. In each stack the places with a firm sharp plane vote on the rule, and their
neighbours follow. No block of 128 places votes for itself. Error against the sharp plane, summed over
blocks, more is better (MEASURED):

| Region | Floor everywhere | Floor where the four neighbours vote for it |
| --- | --- | --- |
| Dragonfly, three regions | +41,678, +29,412, +410 | +41,751, +24,655, +408 |
| Beetle | +5,324 | +5,480 |
| Close-up | +1,065 | +661 |
| Weevil | **-1,611** | **+15** |
| A scarab | **-4,625** | **-920** |

So the vote removes nearly all of the weevil's harm and most of the scarab's. It costs a sixth of the
gain on one dragonfly region. This was looked at **after** the first test failed, so it is a lead, not a
result. It needs stacks nobody has used, and a judge that is not the one that scores it. The sharp plane
is itself a selector, and it carries noise. But the shape is right: **the project forbids carrying a
fitted number to another scene, and a vote carries none.** All seven regions took a minute and a half.

Widening is then a request with a record behind it, and the agent brings it to its human (numbers
invented):

> This floor was accepted on one wing. Since then it was watched on six stacks. It would have helped on
> four and harmed two, both on scales. Here are the worst places. Keep it for this photograph, let each
> stack vote, or offer it to everyone?

**The gates price each step.** A place or a photograph: free, the owner's agent just does it. All the
owner's stacks: the shadow record and rule 57's finished picture. Everyone: an unseen subject, an
independent reviewer, rule 51's timings. The kernel's bits need no gate of their own.

## 8. Unrestricted native code

The owner does not want the agent held back. So **the agent may always leave the kernel language**:
Rust, C, a hand-written shader, a trained model. Three grades, by what is known and not by what is
allowed:

| Grade | What it is | What Strehl can say | How far it may go |
| --- | --- | --- | --- |
| **Kernel** | The text of section 3 | Class, reach, cost, equal bits | Everyone, through the gates |
| **Audited** | Native code that claims to be a faster form of a kernel | The kernel recomputes random tiles while it works; one wrong bit switches it off | Everyone, on tested machines |
| **Free** | Anything | Only what it wrote. Class "added" unless shown otherwise | The owner's own stacks. Others must trust the author |

- **The audit** is ADAPTED from translation validation; patents exist on comparing a fast kernel with a
  reference while it runs. It turns "is this fast code right?" into a check that never ends. With one
  tile in 256 the check costs about 0.4 % of the reference's time (DERIVED). An agent may then write the
  wildest assembly without a proof. It can miss a rare fault, so the first runs check every tile.
- **Free code runs in its own process** and hands back arrays. If it dies, Strehl lives. The first
  proposal measured that a wrong index ends the program that loaded it. That rule is right and stays.
- **Free code need not stay free.** An agent can rewrite it as a kernel, with the free form as the test.
  That is the way upstream: play first, then make it readable.

## 9. How fast can a try be

| Road | Wait before it runs | Speed after | Use |
| --- | --- | --- | --- |
| The recording, run in blocks | **none** | 1.0 to 1.5 times the engine at 16 threads | The first look |
| The device | **70 to 80 ms** | the engine's | The region, all planes: about 0.25 s in all at 512 places a side (DERIVED) |
| Rust, a small library | 0.2 s (first proposal) | the engine's | Kept tools |
| Into the engine | a build | the engine's | Promotion |

## 10. The two together

**What the agent does that the human cannot.** It writes a rule in minutes and reads what it is made of.
It breaks it 129 ways in a fifth of a second. It takes each of 150 planes out in turn. It watches a
patch over every stack without getting tired.

**What the human does that the agent cannot.** He says whether a disc behind a wing is a fault or the
light he wants. He knows that scales on a weevil are the subject. He decides whether two pictures that
conflict are a matter of truth or of taste. He gives the scope its meaning: "wings" is his word, not a
number.

**What passes between them, and where.** All of it in the desktop, beside the photograph:

- **The patch card.** A name, one sentence, a swatch of before and after, the class (chosen, mixed,
  added), the cost, the scope. One switch. Undo is the switch, since the patch leaves no trace when off.
- **The scope ruler.** A square, ruled control with the seven scopes. Dragging it one step wider shows
  what that step needs, and what the shadow has seen there. Dragging it narrower is always free.
- **The knobs.** A kernel names its numbers and their ranges. The human's hand on a slider and the
  agent's try are the same act. A number is not compiled in while it is moved, so only the fold is
  waited for: about 0.2 s for a region of 512 places (DERIVED). **That is five pictures a second. It is
  usable, not smooth.**
- **The conflict.** Two pictures side by side, one question.
- **The human as a witness.** He points at a place and says "worse". That place becomes a counterexample
  kept with the patch, and every later version of it is tested there. **His eye becomes a test that
  lasts.**

## 11. Prior art, and what was not found

Searches used general terms only. No restricted source was opened.

| Source | What it has | What it lacks here |
| --- | --- | --- |
| [Halide](https://people.csail.mit.edu/jrk/halide-pldi13.pdf) | What a kernel says apart from how it runs | No claim of equal bits was found |
| [CubeCL](https://github.com/tracel-ai/cubecl) (MIT/Apache-2.0) | One Rust source for many cards and the processor | Says nothing about equal bits, so the project should own its small printer |
| [hanzo-kernel](https://docs.rs/crate/hanzo-kernel/0.2.41/source/README.md) | Built on it; claims equality with a processor's form | Its own table allows errors up to one in a thousand |
| [Nuke BlinkScript](https://learn.foundry.com/nuke/9.0/content/comp_environment/blinkscript/cpu_gpu.html) | One kernel text for artists | Equal output on some cards only |
| [Exact sums on graphics cards](https://hal.archives-ouvertes.fr/hal-01102877v1), [NVIDIA](https://developer.nvidia.com/blog/controlling-floating-point-determinism-in-nvidia-cccl) | Sums that do not depend on order | Taking an item out again is not discussed |
| [Out-of-order windows](https://ar5iv.labs.arxiv.org/html/2009.13768) | Old items subtracted from a running sum | Nothing on exact float sums |
| [RLIBM-PROG](https://arxiv.org/abs/2111.12852) | Functions with one right answer | Nothing for shaders was found |
| [Unison](https://github.com/unisonweb/unison) | Code named by its hash | Not for picture pipelines |
| [Deferred blending](https://www.ifi.uzh.ch/vmml/publications/older-puclications/DeferredBlending.pdf), [PyTorch3D](https://pytorch3d.readthedocs.io/en/latest/_modules/pytorch3d/renderer/blending.html) | Blending after drawing, from the first few items a pixel | Not for focus stacks |

The searches found nothing on: a class of honesty worked out from a kernel's text; a stacker that takes
a plane out of a finished merge; a photographic kernel read as a range, a slope or a receipt. On the
vote, [methods that choose a fusion rule by
region](https://spiedigitallibrary.org/journals/journal-of-electronic-imaging/volume-23/issue-05/053011/Adaptive-multistrategy-image-fusion-method/10.1117/1.JEI.23.5.053011.full)
exist, and voting on which source is sharp exists. Voting on whether to admit a rule, by places with a
firm witness, was not found. **A search that finds nothing is weak evidence.** Patents were not searched
properly.

## 12. Disagreements

**With the seeds:**

- **"A small total array language."** No. A new language needs a parser, an editor, error messages and
  teachers. Agents already write Rust well. A Rust function over an unknown type gives the same, and
  "total" follows because the recording has no loops but those written out.
- **"Its types carry the halo, the levels and the cost."** Not types: readings. A type must be thought
  of before the kernel is written. A reading can be added years later, to all kernels at once.
- **"Equal bits by construction."** Only as far as the primitives and the printer are right. The honest
  words are "equal by certificate".
- **"Each gate is the price of one widening."** Half. Paid like that, evidence still comes last. The
  shadow collects it from the first day.
- **The counterfactual in milliseconds.** Not from a digest of the fold: section 6 shows it fails. It
  takes a fold of the region, some tenths of a second.

**With the first proposal:**

- **"No formulas run inside the merge."** This was the right caution and is now the wrong limit. A map
  weighs 0.2 GB for a region of 151 planes, is frozen to one stack, and must be made again after a
  retake. The same floor as a patch is a few lines, stores two numbers, and runs again by itself.
- **It is right** that a region joins only by folding twice, that a replay is an experiment, and that
  opening a stack runs nothing. A stranger's patch stays off until its author is trusted.

**With the project's rules:**

- **Rule 52** keys caches on the whole program. Once kernels are hashed, it should allow a key on the
  kernels a result used. Then an update of the desktop would not empty them.
- **Rule 50 and 51** ask for renders to show that "off" is unchanged. A hash is stronger evidence for
  the kernel part, and costs nothing.
- **The decision record** says swapped kernels make comparison impossible. With a hash in every
  picture's record they make it exact.

## 13. The hardest unknown

**Can the whole fold be printed without losing speed?** The probe printed the kernels that see one place
at a time. The fold also has kernels that read neighbours, that reduce and expand levels, and that take
their input from rotated frames in packed buffers. The slots showed what happens when the layout is
wrong: four times slower.

**The experiment that settles it.** Print the reduction from one level to the next, and the gather.
Compare bits on three stacks, and time them by the device's own clock on a quiet PC. **Written before
the run: over 5 % slower on the device, or 10 % on the processor, and only the kernels without
neighbours move over.** The rest stays by hand, with sockets. The design still stands then, but smaller.

**The second unknown** is whether the vote of section 7 holds on stacks nobody has used. It needs no new
engine, only fresh stacks and a second judge.

## 14. A first step in days

1. **Move the probe's language file into a small crate,** with the number, the sixteen numbers, the
   recording and the printer. No product path uses it yet.
2. **Put the evidence socket into the engine's level kernel,** on both folds, behind a switch that is
   off. The empty socket must leave the shader's words unchanged, and a test compares their hash.
3. **Give the workbench one command:** a patch file, a region, both folds, two crops, the class, the
   cost and the broken copies. The contrast floor is its first patch.

Some days for one agent, before review (ARGUED).

**What that already makes possible.** An agent finds a false disc, writes a rule for it, sees it in that
place in seconds on both folds, and knows what class it is and which tests it lacks. The human sees two
pictures and a switch. The lane on this month's glint discs spent about 90 minutes on remedies. And
nothing about the finished picture changes until he says so.

**After it:** exact sums for the region, the certificate, the shadow, the gather.

## 15. How the figures were made

- Program: `probe/`, rustc 1.98.0, `--release --locked`; the fast build adds `-C target-cpu=native`.
  Base commit d4c1b3ab4. Commands and the load of the PC: `tables/commands.txt`. Timings are single runs
  of the probe.
- Input: planes placed by earlier lanes of this month, read only. PC: Ryzen 9 9950X3D, 32 threads; RTX
  5090.
- **Not done:** no whole render, no picture judged by eye, no second graphics card, no reviewer. The
  author wrote the engine copy, the kernels and the comparison, so an independent check is owed.
