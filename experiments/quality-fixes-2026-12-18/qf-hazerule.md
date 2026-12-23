# Relative evidence across planes, built into the fold

> **Status, 2026-12-22: design decided, nothing built, nothing run on a picture.** The pass lines and
> the scripts of the first test are committed. No switch exists. The default picture does not change.

Lane `impl/qf-hazerule`, from main `f3b9660e6`, row `quality-fixes-qf-hazerule-2026-12-22`.

## The defect

On the jewel beetle, dark skin beside bright flakes and rims loses its texture and turns into flat
patches. `qf-haze.md` shows the cause. There the fine levels of the pyramid choose the right plane, but the
coarse levels choose planes far out of focus, up to 75 planes away. The sharp
plane's fine detail then sits on a coarse light that is not its own.

## The rule

At a coarse level a plane loses weight where another plane at the same place shows fine detail that it
lacks. For a plane, e is its evidence at the finest level in units of the noise, brought to the coarse grid.
M is the greatest e of all planes there. The weight is multiplied by min(1, (e / M) / 0.5) to the power
16. The rule comes in only where M rises from 0.7 to 1.4 times the noise floor.

In a replay on three crops it returned 0.92 and 0.99 of the lost texture (MEASURED by the lane `qf-haze`).
An independent review found it fit to be built behind a switch that is off by default. In 406 blocks that the
lane had not judged, the error against the captured sharp plane fell from 0.20 to 0.10 and the light from
14.5 % off to 4.7 % (MEASURED by the review, stage A). The review asks for judgement by error and light, not
by texture kept: evidence from wrong planes brings that number back too.

## The difficulty and the decision

A fold sees one plane after the other. M is known only after the last. Three ways were costed in
[`qf-hazerule/design-note.md`](qf-hazerule/design-note.md) (all figures there DERIVED unless marked):

| | Way | Decision |
| --- | --- | --- |
| A | a reference pass over every 2nd plane before the fold, its map kept on disk | the fallback: up to a third more time on a render that has no kept map |
| B | M from work the program does already | out: no pass before the fold sees every plane, placed |
| C | keep the coarse sums apart by evidence and weigh them at the end | **taken**, as "sliding slots" |

Sliding slots: each place at the coarse levels keeps the greatest evidence so far, six sums at fixed nodes of
evidence (two an octave) and one sum for everything far below. A plane's weight is shared between the two
nodes round its evidence. The rule acts at the finish, when M is known. DERIVED: about 0.9 GB more on the
device (+10 %), about 0.2 s a render, no extra file read.

Also decided: one M for both half-stacks and the full stack; the rule stays off in the lateral-colour
preview; region repair, session fusion and the hull per level are refused at first with the switch on. The
levels (2 to 4, or 2 to the base) are chosen by the replay.

## Stage 0b: is the approximation good enough? Not run yet

C keeps M exact but applies the power only at the nodes. The first test holds that form against the exact
rule in the review's replay, before any Rust.

- `qf-hazerule/expected-before-stage-0b.txt`: the pass lines, the order of the runs and what kills the form.
  Committed before any run on the crops.
- `qf-hazerule/scripts/slots.py`: the node form as the fold would compute it, planes in order, single
  precision, two half-stacks that are joined.
- `run0b.py` runs the arms and prints the lines; `diff.py` makes the difference pictures.
- `rule.py`, `prep.py`, `locked.py` and `guard.py` are copies from the review of `qf-haze` (`408b8cc7f`). The
  first lines of `rule.py` say what was changed.

MEASURED on made arrays only (`qf-hazerule/selfcheck.txt`): at power 16 and r0 0.5 the node form acts like
the exact rule with r0 between 0.40 and 0.53, or 0.46 and 0.52 with four nodes an octave. The review passed
0.35, 0.5 and 0.8. The order of the planes and the split into halves change the result by at most 0.0004 DN
on bands of 400 DN. Under the ramp the result is today's, to the bit.

## Not done

Everything after that: the runs on the crops, the switch in the CPU fold and the device fold, unset renders
with unchanged bytes, the whole jewel beetle. Before any default: other subjects, an independent review and
timings.
