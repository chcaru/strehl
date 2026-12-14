# Lane step-thin: would the owner's pictures look the same with a third of the planes

Allocated by the root on 2026-12-14. Read the contract in [the README](../README.md) ("The contract for
every lane") first; it binds this lane. This lane builds nothing in the engine and needs no rig.

## Why

The owner shoots steps of 6 to 8 focus units at f/8 (measured from their library on 2026-12-14,
[reviews/expose-long.md](../reviews/expose-long.md), the last pass). Plan item C2, "the measured step",
is built and off (`plan.step`); its own record ([c3c2.md](../c3c2.md), [step-gap.md](../step-gap.md))
says a step of about 20 holds thin structures within 3.4 %, and that was never independently reviewed.
Rig night 5 then showed, reviewed, that on the beetle at f/8 a step of 20 lost no visible detail against
a step of 9, at equal capture time.

If that holds on the owner's own pictures at equal shutter, the same stack needs about a third of the
planes: a third of the capture time, of the files, and of the time the house heating is held. That is
worth more to the owner than any engine item left in the plan. If it does not hold, the owner should
know what the fine step buys.

## The question

For the owner's own stacks, shot at steps 6 to 8: does the finished picture change, at native scale and
at the owner's Web size, when it is made from every second, third or fourth plane only? Where it
changes, what changes: detail between planes, gaps or bands in depth, noise, the restoration's strength,
glints, the ground.

## Method

1. Read the C2 records and the night 5 review first; do not repeat what they settle, test what they
   leave open: equal shutter (night 5 was equal time), the owner's subjects, the fine steps the owner
   really uses.
2. Leave planes out of real stacks. Take at least four of the owner's stacks shot since 2026-12-02
   (`D:\StrehlCaptures`, read-only; the library's list is in the review above), of different subjects:
   one with fine hairs or setae at depth, one with wing scales, one glossy, one matte. Render each whole
   and from every second, third and fourth plane, everything else the same. The corpora are read-only:
   never write into them, and never make links into them. Find how the command line selects planes of a
   stack; if it cannot, copy only the frames an arm needs to scratch, one stack at a time, and delete
   them before the next.
3. Highlight rungs sit on every second plane in these stacks. Say how each arm keeps a valid rung
   pattern, and run one arm with the rungs left out to show how much they matter to the comparison.
4. The null first: two arms at the same thinning with a different starting plane (planes 0, 3, 6 and
   1, 4, 7). Their difference is the spread every other difference is read against.
5. The failing input: thin until a gap shows (every sixth or eighth plane) and show that the measure,
   and an eye at native scale, see it.
6. Read each difference three ways, because a coarser step makes the restoration fit a stronger setting
   (found on night 5): as installed, with the restoration off, and with the thinned arm rendered at the
   whole stack's fitted cutoff.
7. Noise at equal shutter: fewer planes means less averaging. Measure it on flat regions first, then say
   whether it shows at native scale in deep shadow and mid tones.
8. For each stack, what `plan.step` would have planned (the C2 rule, from the stack's own records) and
   the capture time it would have saved.

Use the installed build's command line, a scratch copy of
`C:\strehl-scratch\impl\integration\c10\package\strehl-cli.exe`.

## Rules that bite here

- Never render against the product's default cache; use a fresh scratch copy of the owner's store for
  each render. Isolate alignment per arm. Outputs and caches in your scratch only.
- `locks\gpu.lock` and 35 GB of available memory before a GPU render of a full stack; no CPU-fold render
  of a full product stack. If `locks\quiet.flag` exists, start nothing until it is gone. No timings.
- The owner uses this PC during the day. Renders may run; if the owner is playing a game (the contract
  says how to tell), wait.
- Scratch at most 20 GB under `C:\strehl-scratch\impl\step-thin\`; C: must keep 100 GB free. Keep the
  masters a review would re-measure until the root says the review is done; delete the rest as you go.
- Crops at most 400 px, native, one display transform, origins recorded; `git add -f` for pictures.

## Wanted

`experiments/frontier-impl-2026-12-10/step-thin.md`: per stack, the coarsest thinning with no visible
change and the first that shows one, with the crops; the noise cost; the null and the failing input; what
`plan.step` would plan and save; and a recommendation: offer `plan.step` to the owner as it is, offer it
with a different margin, or leave the fine step. Three A/B crops chosen for the owner's eye (whole stack
against the thinning you would recommend), in the places most likely to show a loss. Commit with
`git add -- <paths>` and `git commit -F <file> -- <paths>`; do not push.

Reply to the root in at most 250 words, leading with the recommendation and the capture time it saves.
