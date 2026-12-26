# Build step P5: `compose`, flat

Lane `tb-build-p5`. The design is [section 8](../../../docs/proposals/2026-12-agent-toolbox-4.md) and
[compositions](../../../docs/proposals/agent-toolbox-4/compositions.md). Labels: MEASURED, VERIFIED
(read in the code), DERIVED, ARGUED, UNVERIFIED. What is measured here was run by its author.

![The green scarab as a plate](plate-scarab.jpg)

*The green scarab's chosen picture on a page of 366 x 330 mm, made by
[`plate-scarab.py`](plate-scarab.py). The names of the parts were read off the picture by an agent and
nobody has checked them, so each carries a small ring. Species, place and collector stand in no record
that the bench can read: that frame waits for a person. The stack holds no scale, so the bar counts
pixels and says so.*

## How a hand's change and the code's next run both stand

A page is one file, `page.json`. Each pane has two parts in it:

| Part | Who writes it | What it holds |
| --- | --- | --- |
| `code` | the agent's code | the whole of what the code said last |
| `hand` | a hand | only the fields that it changed, each with who did it and what the code said then |

What is drawn is `code` with `hand` laid over it. The code's run never writes `hand`, and a hand never
writes `code`. So nothing has to be merged, and the page can say of each change whether the code has
said something else since.

- **Letting go:** `c.hand('suture', text=None, by=...)`, and the code's own word holds again.
- **A mark that a pen drew** has a name or a number. With a name a hand's change stays with it. With a
  number it goes with the mark that still has the old shape, wherever that stands now. If none has,
  the change is set aside, kept in the file and said aloud. It is never laid on another line.
- **Somebody with a text editor** who types into `code` is taken for a hand at the next run, and a pane
  that was cut out of the file stays away.
- **A page can be opened to add one thing.** What a script does not name stays. Inside `with
  compose(...) as c:` the block is the whole page: what it does not name is switched off and listed.

## The scale

Strehl keeps one scale for each subject, `ScaleCalibration` in `catalog-subjects.rs`: micrometres a
pixel, *measured* on a slide or *entered* as a magnification and a pixel pitch (VERIFIED). `S.scale`
speaks that form and those two words. `scale` in `stacks.json` is a copy of the subject's; `S.scale =`
keeps one in the bench. If both are there and differ by more than 1 in 100, the page prints both. The
bench does not read the desktop's catalogue itself.

A bar is never typed: its length comes from the scale and from how large the picture lies on the page,
each time the page is drawn. A round length is chosen by the desktop's own rule.

## The checks

`python scripts/test-bench-compose.py`. Each has an input that fails it:

| What | How it could fail, shown in the test |
| --- | --- |
| moved, retyped, taken away; the code runs again; all three stand | the same file without its `hand` parts: none of the three stands |
| a place of the master is where the page draws it, on the figure and on a detail | an address read off the finished file misses by more than three dots |
| a bar over a drawn slide is right within 1 in 100, at three scales | a scale that is 3 in 100 wrong |
| three programs write one page at the same time, and nothing is lost | |
| a smaller picture keeps its light | an average of codes |
| lines and areas cover what they should | |

## Not here

`S.steps()` on a page and the view from the side (P6); time lines, films and pages that answer (P7);
the same by hand inside the desktop, which needs Rust.
