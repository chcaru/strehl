# qf-resampler: a four-shot stack with another resampler ended in a crash

> **Status, 2026-12-26: cause found, crash mended, for review.** Branch `impl/qf-resampler`. A four-shot
> stack still cannot be made with another resampler. It now says so instead of crashing.

**What a person met.** `strehl stack` with `--resampler=lanczos3` (or any but the default) on a stack of
four shots a plane ended with exit 101 and "range end index 3763584 out of range for slice of length 0".
The desktop offers six resamplers, and starts such a stack the same way.

**Real stacks too.** The size of the picture has no part in it. MEASURED with main's program:

| Made stack, `--resampler=lanczos3` | Main | This branch |
| --- | --- | --- |
| 16 planes of four shots, 1250 x 1000, card and processor | crash | plain error |
| 16 planes of four shots, 4752 x 3168, the A7CR's half | crash | plain error |
| the same small one, restoration off | "implemented on the default banded Catmull-Rom gather only" | plain error |
| 2 planes of the A7CR's whole size | the same error, for under 7 planes nothing is restored | not run again: 15 GB |
| the first shot of each group alone (`member1`) | renders | the same bytes |

So every real four-shot stack of 7 planes or more would crash (DERIVED). A stack of single shots never
enters this road, for the desktop asks for it only where the capture has a group of four (READ).

**Cause.** The restoration first looks at the first shot of every group, and gives the resampling a work
space of its own that starts empty. The road for the default resampler makes its own room there. The
road for all others took the room for granted, wrote into nothing, and then read a whole plane of it.

**Mend.** That road makes its room too (`WarpScratch::whole_planes` in `align_cmd.rs`). A work space
that has the room is left as it is, so no picture that renders today can change. Four shots put together
with another resampler were never built. That refusal stood behind the crash all the time. Its words now
say what to do: "four-shot groups are put together with the default resampler only: leave --resampler at
catmull-rom".

**Test.** `a_scratch_without_buffers_gathers_with_every_resampler`: an empty work space gives what a
full one gives, for all six names and both roads. Before the mend it ended with the words of the crash.

**Not mended, to do next.**

- **Refuse before the alignment.** Now the refusal comes when the first plane is folded, after minutes
  of work on a real stack (DERIVED). With four shots to be put together, colour carried and another
  resampler no picture can come, so the engine can say it at the start. The first form of this record
  said that a picture comes where all groups fall back to one shot. **That was wrong** (MEASURED by the
  review): 8 slipped groups with "Rebuild refused groups" off are refused too, with words about
  `STREHL_CARRY_RGB`. Only `member1` gives a picture, and the desktop never sends it.
- **Grey the choice out in the desktop** for a four-shot stack. The function that draws the list, in
  `controls.rs`, knows `four_shot`.
- **One name for one thing.** The desktop's failure sheet shows the engine's line, which names
  `--resampler`. The desktop calls the control "Sampling".
- **One road still writes into an empty work space:** `direct-cfa-gather.rs`, which only a research
  build has (READ by the review).
- Four shots with another resampler: the banded road would need each kernel, on the card too. No gain is
  known.

## What was run

Author-run, MEASURED. `strehl-cli`, library: 849 passed, and the known 13 failed. Ten made stacks with
the default resampler, card and processor: the linear master has main's bytes and the picture main's
pixels in 20 of 20. The build also held the next piece, [qf-darkborder](qf-darkborder.md).
