# Sockets: how far can the engine be changed with no build?

> **Status, 2026-12-24: a prototype on branch `impl/tb5-sockets`, measured on two kept windows.**
> Nothing is on main and nothing was reviewed. No whole stack was rendered. All seconds are coarse: read
> on a busy PC, pairs run back to back, three times, with the middle one and the spread given. They are
> not timings under rule 51. Code, patches and every number: [`sockets/`](sockets/).

The owner's question: can functions of the engine be replaced while it runs, with no build? His bar has
four lines, fixed before anything was measured.

## 1. The verdict against the bar

**Yes, for the part that decides the picture: the merge on the card.** Any function of its shader can be
replaced by name, by a text file.

| The bar | | Answer |
| --- | --- | --- |
| **1. Nothing replaced costs nothing** | **met in the bytes; in time no cost seen** | The same bytes on card and processor, two windows, three times each. On a busy PC a small cost in time could hide; by reading, nothing is paid inside a loop (section 4). The program grows by 11 MB, most of it the module's runtime (ARGUED), which I would not ship yet |
| **2. Faster than build and run** | **met on all four routes** | Shader text 5 s from saved text to picture, against 319 s with the project's release build. Against the quickest build I could set up, 25 s |
| **3. A small file** | **met** | 0.3 to 5.5 KB of text. As a module 16 KB, as a library 12 to 116 KB |
| **4. Say what does not fit** | **done** | Reading, alignment, the four-shot check, memory layout, the order of the passes and the restoration (section 2) |

**Two things I did not expect.**

- **Most of the wait goes without any socket.** A build that skips the last joint optimisation and keeps
  its earlier work takes 10 to 40 s for a change of one file, in place of 268 to 368 s, and folds to the
  same bytes (MEASURED, section 3). It needs the source, the compiler and 3 GB of disk, but it reaches
  **every** function.
- **The rule and the haze switch no longer exclude each other.** The design calls that the first thing
  to mend. With the whole function swapped the two run together, on one window, with the same bytes on
  card and processor (MEASURED).

## 2. The map

Shares are of the card's 0.66 s for 24 planes of a whole picture, from an old trace
(`a7cr-stacking-performance-2026-11-19/evidence/engine-traces.txt`). The card itself is under a tenth of
a render: a render of 131 planes took 60.5 s, 48.4 s of it the fold, mostly reading and decoding
(`agent-toolbox-3/engine-ports/stage-map.md`). Routes: **A** shader text, **B** a WebAssembly module,
**C** a library, **D** a script, **E** none, so a build. Where a route is not named in section 3 as
tried, it is ARGUED.

| Stage and its functions | Share | Route | Why |
| --- | --- | --- | --- |
| Read and decode (`strehl_raw`, `DecodeAhead`) | most of the fold's wait | **E** | The linked decoder, threads and buffers. A repair of samples could be a B later |
| Alignment, four-shot check, light ladder's plan | first render: tens of s | **E**, or a file | Types reach everywhere. The placement is a text file already, so a program may write its own |
| Which planes are read, in what range | decides 0.37 s a plane | **D** | Tried. A plain list does the same |
| Place: `gather`, `assemble`, `mhc`; light ladder: `hl_*` | 45 %; not in the trace | **A** | Before a kept window: needs a new fill or a whole render |
| Luma, noise: `luma`, `variance`, `noise`, `demean` | 9 % | **A** | |
| Split into sizes: `reduce_*`, `expand_*`, `site_haar` | 14 % | **A** | A change here must be undone by `expand_add_v` |
| **Evidence and vote: `smooth_*`, `level`** | 5 % | **A, B, C** | Tried. The design's `vote` and `share` |
| Sum: `accum`; haze: `rel_add`, `rel_join`, `rel_resolve` | 15 % | **A** | What is summed can change; what is kept cannot, its place is laid out in Rust |
| **Last clamp: `hull`, `clamp_hull`** | 9 % | **A** | Tried. The design's `bounds` |
| Finish: `resolve`, `expand_add_v`, `combine` | once a render | **A** | |
| Buffers, order of passes, a new pass, halves | none | **E** | Rust owns the device and the layout. Two additions open much of it (section 6) |
| Region repair, restoration, colour smoothing, glints laid in | about 10 s | **E today, B later** | On the processor, whole pictures in and out: a good shape for a module |
| Develop, all steps | seconds | **E**, has a door | `master` and Python stand before it already |

**All 48 kernels and every helper function can be named** (VERIFIED: a test swaps each for itself and
gets the same text). With all 48 swapped for themselves at once the fold has the engine's bytes, with
the haze switch too (MEASURED).

**Why not simply swap any Rust function?** Because after the build it is often not there: it was laid
into its caller. And Rust promises no fixed form for its own types and calls between two builds, so each
function handed in needs an interface in C's form, as `vote` got here (ARGUED).

## 3. One real function on each route

**The rule: "near".** At the two finest sizes of detail a plane more than 4 planes from the leading one
has no vote. The leading plane stands in the patch as a small table, 32 x 31 numbers, read off the merge
itself. The pit floor lane had tried it in a replay. A script cannot reach a place, so route D has
another change: planes 30 to 100 are read, and of the others every third.

**From saved text to picture**, on the beetle's window (131 planes, 993 x 984 merge px). "Build" is the
same change made in the source. Each of the three rounds has another number in the text.

| Route | The file | Patch: made + run | Release build + run | Quickest build + run |
| --- | --- | --- | --- | --- |
| **A** shader text (card) | `near.wgsl`, 5.5 KB, one kernel | 5.1 (3.7 to 6.2) | 319 (278 to 381) | 25 (23 to 29) |
| **B** module (processor) | `near.rs`, 4.6 KB, or its module, 16 KB | 7.8 (6.3 to 9.1) | 353 (346 to 374) | 22 (20 to 25) |
| **C** library (processor) | the same `near.rs`, or its library, 116 KB | 7.0 (6.4 to 8.4) | 353 (345 to 369) | 22 (20 to 26) |
| **D** script (card) | `planes.lua`, 85 to 307 bytes | 8.8 (3.2 to 25.2) | 332 (286 to 344) | 47 (43 to 108) |

Six runs for a patch, three for each build. **All 24 pairs have equal bytes, patch against source**
(MEASURED). Load of the processor 50 to 100 % during the folds and 36 to 84 % during the builds. The
release build is the project's own (thin LTO, one piece a crate, 6 jobs, not incremental). Each build
had one file changed, and builds the crates above it again. The quickest build is release without LTO,
incremental, in 256 pieces; its first build took 299 s. B and C need the compiler too; whoever gets the
finished module or library needs nothing.

**Speed of the function itself.** The engine's own vote was written out and handed in, three runs back
to back. For all votes of the fold: built into the engine 0.23 s (0.22 to 0.23), as a library 0.23 (0.23
to 0.24), **as a module 0.76 (0.72 to 0.76)**, in a fold that takes 4 to 7 s besides reading. On a whole
picture of 131 planes the module would need some 12 s in place of 3.5, in a processor's fold of over 400
s (DERIVED). On the card a new text is part of the shader, and no difference stands out on a window. An
earlier probe read 1.05 ms for 1.04 (`docs/proposals/agent-toolbox-2/kernels.md`).

**What the first run of a new text costs.** All 48 kernels are compiled together, and that took 4.7 to
6.5 s before the fold began. The driver's own cache did not help: with Strehl's cache file taken away
the same text cost 5.2 to 5.4 s again. So the prototype now compiles only the kernels that a patch
reaches: **0.9 to 1.1 s, first time and second** (MEASURED, three new texts each,
`numbers/compile*.jsonl`).

**Did each function do what it says, and only that?** (`check.py`, all MEASURED,
[`check.txt`](sockets/numbers/check.txt))

- *The null.* The engine's vote written out, as module, library and built in: the engine's bytes.
- *Near.* Card, module, library and the engine built from changed source: **the same bytes**, and not
  today's. The share of places led by a plane over 4 planes off falls from 14.0 and 27.3 % to 0 at the
  two sizes where the rule acts. At the next two it stays at 30.6 and 25.7 %.
- *Near for the clamp* (`hull`), the pit floor's rule: nowhere darker than today, as the arithmetic
  demands, and lighter at 44 % of the places. With the table 24 planes off, 89 %.
- *The script*: just the 91 planes it asks for. It works together with a shader patch.

## 4. The cost of nothing

| Middle of three, seconds (spread) | Base | With sockets, empty | Bytes |
| --- | --- | --- | --- |
| Beetle, card | 4.70 (4.48 to 6.48) | 3.77 (3.68 to 6.29) | the same, `b67bca70` |
| Beetle, processor | 10.2 (6.8 to 13.0) | 7.9 (7.7 to 30.3) | the same, `b67bca70` |
| Scarab, card | 4.89 (4.45 to 14.30) | 4.44 (4.16 to 4.88) | the same, `4cf6c546` |
| Scarab, processor | 8.4 (7.9 to 13.0) | 9.0 (8.1 to 10.2) | the same, `4cf6c546` |

The spread of one arm is far wider than the difference of the two, so no cost was seen, and a small one
could hide. The load was 19 to 99 %. What the code pays, VERIFIED by reading:

- *On the card nothing.* Without a patch the device gets the engine's own words, and the kernels kept on
  disk fit. Each call carries three more numbers (plane, size, width) in words that were sent as zeros.
  No kernel of the engine reads them.
- *On the processor* one question a size of detail and plane, about 1,000 in a window's fold
  (`strehl_core::sockets::vote`). It stands outside the loop over places.
- *In the program* 35.4 to 46.3 MB, 61 more or newer packages in the lock file, and no start-up time
  that shows. Route A alone needs none of them.

## 5. Safety and marks

| Route | What a stranger's function could do | What was tried |
| --- | --- | --- |
| **A** | Spoil this picture. Freeze the card for seconds, and the driver then takes it away from every program (ARGUED, not tried). It has no way to a file, the network or another program's memory; a read outside its buffers is caught by the driver, where it offers that (VERIFIED in the library's source) | A text that is no WGSL, or replaces nothing, is refused before the card is touched |
| **B** | Spoil this picture | Asked for a file: refused. Wrote outside its memory: stopped. Never ended: stopped after a second. In all three the fold fails and no picture is written |
| **C** | **Anything you can do**, from the moment it is loaded | Nothing holds it |
| **D** | Choose bad planes | Asked for a file: there is no such word. Never ended: stopped by a count of steps, also when it tries to catch the stop |

Three traps, met or found in the code:

- **A patched render must never fall back to the processor.** Under `auto`, a whole render first tests
  the card against the processor. A patched shader fails that by design, and the picture is then folded
  on the processor **without the patch**, with one line in the log (VERIFIED). The same after a lost
  card. It must stop instead. The prototype folds windows only.
- *A patched run must not push the engine's kernels off the disk*, as a changed shader does today. The
  prototype leaves that file alone.
- *A patch depends on the engine's text.* It reads the buffers at places that a later version may move.

**So the recipe names four things:** the patch's own hash, the functions it replaces, the hash of the
text each one replaced, and the route. If the engine's own text of a function has changed, Strehl shows
both texts and does not run the patch.

**Marks** (design, section 11). The step reads *not timed; not cleared; by* whom. For the light a patch
gives something that a changed engine cannot: **if it replaces the vote only, every value still lies
between the least and the most that the placed planes have there** (DERIVED from the last clamp; before
restoration and glints). Strehl can see that from the names, and write *chosen* and not *not declared*.
"Near" for the vote passes, "near" for the clamp does not. It holds for an honest author: a hostile
kernel can write into the clamp's own array. **Guard 5** ("trust the author") is needed for C and for a
changed engine. A and B do not need it for the PC's sake, once A has a guard against a frozen card: a
new text runs on a small window first (guard 7).

## 6. Route by route, and what I propose

**What a week looks like.** I sorted every change that five lanes made or tried
([`counted.txt`](sockets/counted.txt), sorting ARGUED). Of 46, **11 are switches already, 13 fit route A
as it stands, 6 more fit once a patch can be handed an array and keep one, and 16 need a build**. At 5
minutes a build the 13 are an hour of waiting against one minute (DERIVED). The lanes also broke the
engine on purpose 46 times to test their tests, each time with a build; 17 of those were a few words of
shader text. The split is uneven: all eight builds of the glint and hot-spot lanes lie outside the
merge, where no route helps today.

**The greater gain is not in minutes.** The pit floor lane built almost nothing: to try its forms it
wrote the merge again in Python, 452 lines. In one window that replay was more than 5 % off at 18.6 % of
the places, and its review had to count again. With route A seven of its kinds of try would have run in
the engine itself.

| Route | Verdict |
| --- | --- |
| **A. Shader text** | **Build it first.** Small (about 200 lines), no new package, quick, reaches the whole merge |
| **B. Module** | **Not yet.** The vote runs on the card. Its place is the glint mixing, colour smoothing and Develop, where A does not reach and a stranger's code must be held. It costs 11 MB and some 50 packages |
| **C. Library** | **No.** It runs three times as fast as a module, on a part that takes a quarter of a second, and nothing holds it. A changed engine does more under the same trust |
| **D. Script** | **No socket.** Which planes to read is known before the fold, so `planes=` in Python does it. No decision inside a run was found that needs one |
| **E. Build** | **Keep it, and make it quick.** The build without LTO for trying, the release build for a picture that stays |

**What changes in the build order**

- **S3 begins with route A.** `fold(w, patch='near.wgsl')` replaces whole functions by name. Then the
  four small words (`give`, `vote`, `share`, `bounds`) become short functions that the engine's kernels
  call, and are replaced in the same way. That their empty forms cost nothing has to be shown.
- **S3 needs two more things for a patch: an array handed in, and an array of its own that lasts from
  plane to plane.** My table had to stand in the text.
- **S3's "rule beside the haze switch"** works for the vote and the clamp by swapping whole functions,
  on one window. At the coarse sizes a vote must also take the plane's evidence away, since the haze
  rule reads evidence and not votes (VERIFIED, not tried).
- **S5 gets a second build profile**, `strehl-try`, and its "about 5 minutes a build" becomes about half
  a minute for a look. A kept picture is built with the release profile, and must have the same bytes.

## 7. Limits

- Two beetles, two windows, one card (NVIDIA, Vulkan), one PC, and no whole render with a patch. Another
  build had filled the windows; the tool marks that "for a look only".
- An endless shader loop was not tried: it would have taken the card from other lanes. Whether "near"
  makes a better picture was not asked, nor whether an agent writes such a text without fault.
- The window code is lane `tb3-window`'s prototype. The patch's own three tests pass; the engine's
  suites were not run.

## 8. Commands and what was read

`strehl window <kept> --out <dir> --patch near.wgsl` (or `.wasm`, `.wat`, `.dll` with `--on processor`,
`.lua`); `strehl window <kept> --out <dir> --text-of level` prints the engine's own text of a function,
to begin from. In [`sockets/`](sockets/): `make-near.py`, `make.sh` (the patches), `measure.py` (folds
under the lock), `check.py`, `compile.py`, `pairs.py release|fast`. Socket code: `patch.rs` in
strehl-gpu, `sockets.rs` in strehl-core and strehl-cli. Documentation read: wasmtime `Config` and its
page on deterministic execution; wgpu `PipelineCache`; mlua 0.11 (`Lua`); libloading `Library::new`.
Licences of what the prototype adds: mlua and Lua MIT; wasmtime Apache-2.0 with the LLVM exception, a
permission on top; libloading ISC, already linked.
