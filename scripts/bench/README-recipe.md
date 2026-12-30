# The bench: a subject's recipe, and one shared way to render

**Provisional.** The format of a recipe is not decided (`format = 0`). Nothing here is in the desktop.

A recipe is one text file that names everything a photograph's master was made from, with a reason and a
place for each choice. It belongs to one photograph. Three examples:
[`experiments/agent-toolbox-3/recipe/`](../../experiments/agent-toolbox-3/recipe/).

## Render a stack

```
set BENCH_HOME=G:\my-lane                     a folder of your own, about 1 GB free for each master
python scripts/bench/render.py fold beetle --recipe beetle.recipe.toml --program strehl.exe
python scripts/bench/render.py fold beetle --program strehl.exe --set STREHL_GLINT_LAYER_RING=layer
python scripts/bench/render.py run my-tests 14 -- some-heavy-program --its-options
```

`BENCH_HOME\stacks.json` says where stacks lie. Never commit it: a placement map holds its stack's name.

```json
{"stacks": {"beetle": {"path": "C:/.../capture-folder", "map": "G:/my-lane/maps/beetle.txt"}},
 "closed": ["D:/"]}
```

What the driver does, so that you need not:

- **Its turn.** Where `BENCH_LOCKS` names this PC's lock folder it takes a ticket, waits for a lock, and
  gives both back on every way out, also when it is ended by force. A ticket of the bench carries a line
  `born <process> <when it began>`; one whose program is gone is removed by the next that waits, and any
  other ticket is named, with its age and its first line, and left alone. A hold belongs to its thread;
  another thread waits its turn. Start no program inside a hold that takes one too, and wait there for
  no thread of your own that does. Where no other lock is free, or too little memory, it waits for you,
  and if you wait for it, neither ever goes on. `run` asks for the memory that you name. If that does
  not come while it is its turn and nobody else has a lock, it goes to the back. Without `BENCH_LOCKS`
  `run` takes no lock, says so, and waits for nothing, memory neither.
- **A render has the PC to itself.** It reads the whole stack: 24 to 40 GB of memory. It says what
  it expects, waits until no other job runs and the memory is there, and the wait has no end of its
  own. Once the memory is in reach no small job starts until it is done. While it is not, they go
  on. Short of room it works at a sparing pace, and says so; no pixel changes. It leaves 15 GB over that the PC can promise to others; or 3, where it has looked on for half
  an hour, and as much again as other programs took and gave back in that time. What the same stack
  took before by the same program is its forecast, with the same arguments, and never under 24 GB.
  `BENCH_ROOM_GB` and `BENCH_FREE_GB` name what must be promised and what must be free;
  `BENCH_NEED_GB` still names both. A figure under the forecast is refused, but as `'20 anyway'`. At
  the end one line says what it took. Without `BENCH_LOCKS` it waits only for another job of its
  kind, and refuses where the memory is not there. A job of your own that reads a whole stack does
  the same under `with render.whole(what, folder):`. Give it `switches=`, or the recipe, for with a
  second read of every shot it takes more. `run` with `strehl stack` in its command does it by
  itself. With `BENCH_LOCKS` set, `render.fold` and a new window refuse inside `render.held`, which
  is a small job's turn, and wherever the program that started yours holds a lock. `python
  scripts/bench queue` has the rest.
- **What a render may run beside.** Programs that rest, however large they are. Never a compiler or a
  prover at work, or another large build: they take memory by leaps. No rule that looks back keeps
  room for one that leaps higher than it did in the half hour before, or that had not leapt at all.
  Then a program of somebody else fails, and not the render alone. So start it when the build is
  done, or let it wait for that: `attend(lambda: render.fold(...), beside=('cc1plus', 'link'))`.
- **It stops** its own render under 10 GB of free memory, after 15 minutes, or when the PC can promise less than 3 GB more. A stop ends the program and all that
  the program started, before the lock is given back. So does the program's own end: nothing works on without a turn.
  The runs of `look`, `develop`, `window` and `fold` end in the same way, also when your own program is ended by force;
  but nothing stops those of `fold` for memory or time. Those of `window` end as a render does.
- **It never writes** into a capture folder, the owner's library or the installed program's folders.
  `BENCH_HOME`, `BENCH_STORE`, `BENCH_LOCKS` and `BENCH_MEASURED` are refused where they name such a
  folder, one below it, or one that holds it. They are looked at in every call, and again when a render's turn has
  come. A label in `stacks.json` names a folder, so it must be a plain name. `run` refuses a word of `strehl
  stack`, or a setting in `env=`, that would write among shots; what any other program does with its words it cannot tell. The
  render gets its own copy of the placement map and a fresh cache.
- **It deletes** only folders that it made itself, by a path that it works out itself. One that is a link, or in which
  shots lie at any depth, stays, and a line says so.
- **It never overwrites.** A result lies in `renders\<stack>\<recipe>-<program>-<map>-<settings>\`, named by
  hashes; the last is of the driver's own settings. It holds the master, the log, `run.json` (command,
  switches, exit code, host load, peak memory, the master's hash) and what ran. The same call again returns
  the render it has. A failed render is kept beside it. Program, map and any file that a switch or the
  recipe names count by what they hold, not by their path: another build in the same place renders again.
  A shot counts by name, size and time. Where one was changed since, the call refuses, and so it does
  where any of these changes while it waits its turn. A shot that was changed and has its old time again
  goes unseen, and the old render comes back.
- **It deletes no render that ended well.** Where its master cannot be read at that moment, or its record
  not be written, for want of memory or room or because another program holds it, the call says so. The
  folder stays beside where it would have come, `.part-` and a number behind its name, with the master
  and `ended.json`. Type the same call again: it takes that one up and starts no engine. What was kept
  and cannot be read now is a refusal in words too, and never a new render.
- **It marks a render by hand.** `--set` takes only switches of the register and their values. The marks and
  debts stand in `master.tiff.made.toml`, as they do for a recipe. A switch that has the engine write a file must
  name a new one, outside every capture; `STREHL_WARPMAP` and `STREHL_CACHE_DIR` are refused, for the driver sets them.
- **It keeps no render whose capture changed** while it was read. A recipe that cannot be read is a refusal,
  and so is one whose `arguments` name a place to write, or an option that this checkout's `strehl stack` does
  not know. What takes a path is read in the engine's source, `crates/strehl-cli/src/lib.rs`. In a checkout
  without that file every recipe with an option is refused before anything starts: "this checkout lacks it: so
  nobody can tell. Bring it in, git sparse-checkout add crates, and call again".
- **It strips your shell.** No `STREHL_*` or `RAYON_*` setting of yours reaches a render.

The seconds in `run.json` are no timing: other programs were at work.

## Write a recipe

| Section | What it holds | Who acts on it today |
| --- | --- | --- |
| `[stack]` | `files`: the stack's identity. `placement`: the hash of the map that its places are true for | the engine: another stack is refused, another map is a warning |
| `[engine]` | `program`: the hash of the program it was written for. `arguments`: the command's options | the engine warns when they differ; the driver passes the options |
| `[engine.settings]` | switches that act before or after the merge | the engine |
| `[merge]` | switches that act at the merge | the engine |
| `[merge.why]` | for each: a reason and `at`, one place or several, in upright pixels of the full-size picture | carried into the file beside the master |
| `[fold]`, `[develop]`, `[[hand]]` | a program, its numbers; each hand with `hangs_on = "animal"` or `"master"` | nobody yet: the form is checked, the text is kept, and the log says "not done here" |
| `[made]`, `[owed]` | what came out; what is still to be checked | nobody yet: any key may stand in `[owed]`, and none is judged |

A switch may stand under its full name or its short word (`glint_ring`, `haze`, `strikes`; else its name in
small letters without `STREHL_`). They are all in
[`switches.toml`](../../crates/strehl-cli/src/switches.toml): what each does, where it acts, what it takes, how
far it is proven and what is owed.

```
strehl stack <folder> --recipe FILE --recipe-check         says what would run, and stops
python scripts/bench/recipe.py start-from OLD <folder> NEW     a recipe for the next animal
```

`start-from` copies the switches and the reasons. It leaves behind all that belongs to the other animal: its
identity, its places, its hands.

**With a recipe, the switches in your shell are ignored** and listed. Settings of the machine (threads,
memory, device, caches, instruments) are kept; a recipe cannot name them.

**A section or key that the format does not have stops the recipe by name**, and so does a missing `format`
line, or a format other than 0: before a shot is read, with nothing written. A reason in `[merge.why]` for
something that is no switch stops it too. A note of your own goes behind a `#`.

**Beside the master**, and beside the picture of `--out`, the engine writes `<picture>.recipe.toml`, the
recipe as it was, and `<picture>.made.toml`: the hashes of recipe, program, placement and picture, every
switch and option with its mark, and the debts. No folder is written into it. `strehl develop` carries marks
and debts on to a file beside the finished picture; a master without such a file changes nothing there.
The desktop cannot write marks yet and refuses to export a marked master.

**Without a recipe** a bare `strehl stack` writes `<picture>.made.toml` too, but only when a switch of the shell or an
option of the command carries a debt: the same marks and debts, and no recipe beside it. An ordinary render leaves no
file, and neither does one that the desktop starts with what its own controls send. Both take away the old record of
a picture that they write over.

The marks: *default*, *timed and cleared*, *NOT CLEARED* (some check is open), *NOT TIMED* (nobody timed it),
*REFUSED AS A DEFAULT*, *EXPERIMENT*. Whatever is not what an ordinary render uses is not cleared, options that
change the merge included. A picture with *NOT CLEARED* in its file is for looking at, not for the library.
