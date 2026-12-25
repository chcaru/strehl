# What was expected, typed before the second part was tried

`tb-review-m2a`, 2026-12-24. The root asked three things after a fresh agent's run. `loosen.py` and `shelf.py` had been read by
then; no file of the fresh agent had been opened.

**(a) What `put` rewrites.**

1. A tool with a local variable `small` beside its test `small()`: the test counts as part of the tool, its numbers are taken for
   places, and the tool refuses. No value given by hand can cure it, since the name asked for is no argument of the function.
2. `y = 903.3 * v` in a tool: 903.3 is taken for a place, because the variable is called `y`.
3. A place in a helper's own constant, which the tool itself does not name: asked for, and never accepted.
4. **A silent change:** a constant beside the function that is typed and then changed (`K = .5`, `K = K * 2`): the handle gets .5.
   From a file `put` compares nothing and says nothing. From a function the made patch shows it, loudly.
5. The fresh agent's two tools give the same numbers as its scripts, where they run.

Line: if one ordinary program computes something else after `put`, with no word, it blocks the merge.

**(b) Why it wrote anew.** `shelf('words')` ends with a line that names `use(..., mine=True)`; `use(name)` itself does not, nor
does a card. `put` of a file or a function never writes `from.tool`, however near its text is to another tool's.

**(c) Cards that cannot run.** The index says `(not loose: file)` in its last cell. `use` answers with the line and CANNOT RUN HERE,
and a call refuses. Where the checkout is sparse, `.text` is empty and nothing says so, though every sentence says "read .text".
