# Pass lines of the review `tb5-review-sockets`

Fixed on 2026-12-24 before the study's note, patches, scripts and numbers were opened. Read before
this was written: the brief (which quotes the claims), the prototype's code in the crates and
`fold.wgsl`. Not changed afterwards; what was judged differently is said in the review itself.

| What | Holds when | Fails when |
| --- | --- | --- |
| A. My three patches against the same change built from source | every bit of `light-card.f32` and of every `chosen-card-*.f32` is equal, for three patches on two windows, six pairs | one value of one pair differs |
| A. Each patch is a test at all | it changes at least 1 % of the values of the unpatched fold on one window or more | below that it is left out and another is written |
| B. Nothing replaced, bytes | the program before the sockets and the one with them give the same bits on card and processor, two windows | one value differs |
| B. Nothing replaced, time | the reading finds nothing per pixel or per tile, and names all that is left per plane | anything per pixel or tile. Time itself stays "not shown" whatever the reading says |
| C. No silent failure | on every path where a patch is named, it acts, or the run ends with an exit code other than 0, or the picture's own record says it did not act | exit 0, a record that says "replaced", and a picture the patch did not touch |
| D. Rule 52 | one cache folder, the order none, P, none, Q, P, none: each picture has the bits a new, empty cache folder gives for the same request | one picture differs |
| D. Rule 52, the record | from the result alone a reader can tell P's text from Q's, and a patched picture from an unpatched one | he cannot |
| E. A bad patch | each bad patch of mine ends with an exit code other than 0, a message that names the fault, and no picture written | one is folded |
| F. Reach | by the code, an index past a buffer's end is bounded or refused, a binding the engine does not have is refused, and a loop has an end | one of these is open: then a stranger's patch is more than a wrong picture until shown otherwise |
| F. The module's three refusals | a file request, an outside write and an endless loop each end with an exit code other than 0 and a named fault | one passes, or hangs |
| G. The quick build | the same bits as the release build on card and processor, two windows, for the engine as it is and for one change of the processor's own arithmetic | one value differs. What was not folded is not covered |
| H. Licences | every package new in `Cargo.lock` is offered under MIT, Apache-2.0 or BSD; others are named one by one | a copyleft one, or one without a licence |
| I. The author's sorting | my own sorting of ten, drawn by lot, gives the same route for eight or more | seven or fewer |

The ways each check of mine can be fooled:

- A: a patch and a build can agree because neither acts. That is why the 1 % line is there.
- A: both can carry the same fault of `fold.wgsl`; equality is not a picture's quality.
- D: a cache that is never read cannot mix anything up. The files read must be named.
- G: two windows are two windows; bits equal there prove nothing about a path not folded.
