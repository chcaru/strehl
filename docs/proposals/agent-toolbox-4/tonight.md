# Agent toolbox 4: what to type tonight

Of the calls of [the final design](../2026-12-agent-toolbox-4.md) only `window` and its `fold` are on main on
2026-12-24, in a first form. This page has a way for each with what is there. Two agents worked from it alone,
and what misled them is mended. `D` is `experiments/agent-develop-2026-12-24`, `K` is
`experiments/agent-toolbox-3/eye-and-hand/agents/no-kit`. "You" is the agent.

## Four traps first

1. **Files lie on their side.** The master, the depth file and what `strehl develop` writes are 6,336 rows by
   9,504 columns. Stand each up with `np.rot90(a)` before you use an address `x, y`.
2. **A place outside a file is moved inside without a word.** `see.py` and `look.py` show a picture all the
   same, or a black corner. The finished pictures of the records are 2,400 px, so the master's addresses do not
   fit them. Stand finished files up too, or one address means two places. `see.py` itself wants addresses as
   the file lies.
3. **A black ground in a plain Develop has to be asked for** (`--seed-ground-key`). On clear wings it eats the
   panes, so render once with it and once without.
4. **No `strehl` is on the PATH, and the installed one is not yours to use.** Build one, or ask which program is
   yours.

**You hold only a master?** Begin at the row `develop`; the shots, `lost` and `window` are shut to you.

## The calls

| For | Tonight |
| --- | --- |
| `stack(name)` | Ask where the masters, the shots, the depth file, the person's own picture and settings, and the PC's lock lie. Beside a good master stands a note of what it was made with; if not, the first lines of its log name the switches |
| `renders` | List the masters in the stack's folders, read the notes, cut the same bright place from each |
| `field(S, 'master')` | `tifffile.memmap('master.tiff', mode='r')`: rows, columns, 3 colours; 32-bit float, light in proportion. Values over 1 and under 0 are real: -8.3 to 58.6 on one master of each animal |
| `field(S, 'depth')` | `<photo>.depth.tif`, if the stack ran with `STREHL_DEPTH_MAP=on`. One cell for 16 x 16 px, on its side. The first page is the plane's number, the second how sure it is. Rubbish off the animal and along the rims of the legs |
| `lost` | Shots may be compressed, `.ARW.straw`: `cargo run --locked --release -p strehl-raw-codec --bin strehl-raw-archive -- restore <file> --output-dir <yours>`. Decode the sharpest shot and its two neighbours, cut the place from it and from the master, put both under one light and one scale. Two minutes. Do it before you look for a cause |
| `develop(S, layers=False)` | `strehl develop master.tiff --recipe settings.json --seed-ground-key --out plain.tiff`. The option says recipe; the file is what the design calls *settings*. Make three: with this person's own for this photograph, with none, and with those of a finished picture (`D/*/bar-recipe.json`). The best is what you have to beat. 1.9 GB and 5 s for one, no graphics card (MEASURED), and it needs no lock. It never writes over an older file |
| `look` at finished files | `python D/cyphogastra/code/see.py out.png crop 400 1 3168,6575 a.tiff b.tiff c.tiff`: any number of files, a row a place, in pixels of the files given. `whole 1200` for whole pictures. 8 or 16 bit, not the float master |
| `look` at a master | Copy `K/look.py` to a new folder, save the master there as `master.npy`, **stood up**; `python look.py out.png x y w h stops` |
| `fold(S, ...)` | `strehl stack <folder> --srgb --out photo.tiff --linear-master master.tiff`, with switches in the environment ([their names](words.md#the-engines-names-for-the-switches-used-in-the-text)), a placement map of your own (`STREHL_WARPMAP`) and [the settings the desktop adds](evidence.md#the-desktops-own-settings). Best through `scripts/bench/render.py fold` on the branch `impl/tb3-recipe`: it waits for the PC's lock and for free memory, and never writes into a capture folder |
| `fold(S, engine=...)` | A copy of the source of your own, your change, then `cargo build --locked --release -p strehl-cli --bin strehl`, and the row above with that program and a cache folder of its own (`STREHL_CACHE_DIR`). Keep the change as a patch |
| `window`, `fold(w, ...)` | On main, in a first form: `scripts/bench/`, [its page](../../../scripts/bench/README.md). It needs a program built from main, some 4 to 7 GB for each place, and one whole render |
| `inside=` | Two masters and a mask, mixed with plain arrays. Or the depth brush in Develop, if the master was made without the haze switch |
| several captures of one subject | Two masters laid on each other and mixed with plain arrays and a mask: `D/cyphogastra` on its lane's branch did it, to 0.08 and 0.16 px. Then take detail under 12 px from whichever shows more (`mend.py` there), and look for hairs that only one of them shows |
| a part, `joints=` | `lay.py`, functions `bones` and `bend_map`, on the branch `impl/tb4-synth`. Read the joints off a crop with a grid. It needs an exactly black ground, or an outline |
| `compose` | Scripts for a plate, ten other drawings and a separation on the branch `impl/tb4-compose`, `experiments/agent-toolbox-4/compose/`. Give each word its source, and look at the finished page |
| `S.scale` | Ask. No file of these stacks holds one. Without it a bar counts pixels |
| a mask | `D/scarab/programs/outline.py`, `D/sternocera/code/mask.py`, `D/cyphogastra/code/mask.py`: three outlines, three ways, each with one beetle's numbers in it. For hair a soft floor in place of an outline. For a part, a polygon of your own with a soft edge |
| `ground` | Take the ground's own light off everywhere, as a smooth field read beside the subject; then times the outline, in linear light. On the scarab's master the ground is dark blue, not black |
| `layer`, after the curve | Multiply the developed 16-bit file in linear light and write a new one. Begin here: it kept what two rewrites lost |
| `layer`, before the curve | Write your light as a new float TIFF whose description line is copied from the master, lying on its side like it. Strehl opens it, and every slider works. Use strips of a few rows; large ones were refused once |
| `keep`, `undo`, `offer` | Save under new names. Keep a text file of what you did and tried. Put the plain picture and your versions into **one frame**: a different crop among three misled the person once |
| `ask` | A sentence with a picture: what it buys, what it costs, and what the shots show at that place |
| `shelf`, `use`, `put` | Read the last agents' folders for the idea; each program is tied to its beetle: `D/*/code`, `D/scarab/programs`, and `D/sternocera/look-b-deep.md`, a look written down for the next animal |

**Tried by reviewers on copies** (MEASURED): the master, the depth file, `see.py`, `look.py`, and `strehl
develop` and the float TIFF on a crop of 1,024 px. **Not run for this page:** `strehl stack`, the build,
`window`, and the recipe's prototype.
