import pathlib, sys
p = pathlib.Path(sys.argv[1]); assert p.name == 'review-env.md' and p.parent.name == 'tb-review-env', p
t = p.read_text(encoding='utf-8'); assert 'The look at the mend' not in t
t += '''
## The look at the mend

Commit 4e3044d33, the round `git diff 28c93e25c 4e3044d33`. **MAY MERGE.**

- **R1 is cured as I meant it. MEASURED**, on the real command line, with a Python that calls itself 3.11
  and one that calls itself 3.15: one sentence, exit 1. It gives the span, one version to get, the line
  to type once, and how to start the bench from then on (`py -3.12 scripts/bench`, which gives the 45
  lines here). A Python that calls itself 3.14 passes the check. It then fails inside scipy, because it
  is really 3.12 and lacks a module of 3.14: that is my stand-in and says nothing of the bench.
- **My four removals are all seen now. MEASURED** (`takeout2.py`, `takeout2.log`; 18 tests pass with all
  put back).
- **Of three new removals one is seen, two are not. MEASURED.** Seen: `< newest` for `<= newest`. Not
  seen: the list saying that the sets ran on 3.13.1 (the page and the sentence would repeat it, and
  nothing holds it to the Python that runs the sets); and the two headings of the page changed about, so
  that the six stand under "does not start without". Both are small, and neither holds up the merge.
- **The page says plainly why a start asks for all seven.** Its two names are the two that I measured.
- **No new sentence is untrue against the code (VERIFIED)**, nor against my own measures of wheels. One
  is short: in an environment of one's own, `py -3.12` starts the PC's Python and not that one (ARGUED,
  not tried). The page says elsewhere to use the python that lies in it.
- 45 lines. `AGENTS.md`, `crates` and `third-party` do not differ from main. help, pages only: 27 pass.

Not repeated by me: the author's 54 removals and its other sets. Still UNVERIFIED: the sets on 3.13 and
3.14, a real older or newer Python, other systems. Nothing was installed anywhere in this look.
'''
p.write_bytes(t.encode('utf-8'))
