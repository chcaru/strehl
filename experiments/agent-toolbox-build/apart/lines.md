# Step P6: the pass lines, with the input that must fail each, set before anything was run

The step is P6 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15. Its
done-line has three sentences, and a view that turns stands beside them as missing:

> Pressed flat it equals the export in every pixel, and one pane left out fails that. A step switched
> off there gives the picture that P2 gives without it, and the photograph has not changed. A second
> program opens the layered file and shows the same.

Lines A to C are those three. D to K are the lane's own and the root's.

## Words

- **A sheet** is one pane, or all panes with one `group=`. Sheets are what is pulled apart.
- **A layer** is one pane in the layered file. A group is a folder there.
- **Codes** are the numbers of a picture in sRGB, 0 to 65535. One code of 255 is 257 of them.
- **Main** is `scripts/bench` of 2e07d6ec9, taken out of Git into a folder of its own and run beside.
- **The six pages** are those of `experiments/agent-toolbox-build/apart/pages.py`: a plate (a picture,
  three pointers, a title, an open frame, a bar, the list of sources); a drawing with the pen alone; a
  picture under a mask, a map of values and a light under the pane; two pictures that lie over each
  other at strength .6; a detail beside its figure; a page of a light colour whose words run over its
  edge.
- **The strange reader** is a reader of layered files in the test, written from the published layout
  alone. It imports nothing of the bench.

## The lines

| Line | Pass | The input that must fail it | Its twin: nothing made worse |
| --- | --- | --- | --- |
| **A. Flat is the export** | On `compose(S, name, S.steps())` of a made photograph with three steps of three kinds (a slider, a layer before the curve, a layer after it), `c.picture()` equals `develop(S).whole()` in every pixel, 0 codes off. The same after it was pulled apart, turned and pressed flat again | the same page with one step's pane left out by hand from the pile, not switched off: more than 1 pixel in 1,000 differs. And with two panes changed over | with the pane of a step that did nothing (a slider set to what it was) nothing differs and the call says that this step did nothing |
| **B. A step switched off** | For each of the three steps: `c.pane(step, None)`, and the page equals, pixel for pixel, what `develop(S)` gives after a real `undo(S, step=...)` | the saved pile without that pane: it must differ from what `undo` gives, for at least the step that lies under another | the photograph's settings, its history and the list of what lies in its folder are the same bytes before and after A and B |
| **C. A second program** | The file of 8 bits of each of the six pages: Pillow, which is not ours, finds every layer by its name at its place, and its dots laid over each other by Pillow give the page to 2 of 255 in every dot. The flat picture inside, read by Pillow, is the page of 8 bits exactly. The file of 16 bits: the strange reader finds every layer, and the layers laid over each other give the page to 1 code for each layer that hides a dot in part, and exactly where all layers are whole or nothing; ffmpeg, where it is there, reads the flat picture and gives the page exactly | a file with one layer left out; a file with a layer moved by one dot | for the page of steps of line A both files give 0 off |
| **D. Flat is today's page** | On the six pages `picture()`, the bytes of the .png, of the .svg and of the .pdf equal main's | each page with one word moved by .1 mm | `test-bench-compose.py`, not changed, has main's count of passes and skips, without a program and with one |
| **E. Read back** | `panes(file)` of the six pages, 16 and 8 bits, .psd and .psb: the names in their order, the groups, the places in mm to half a dot, the sources, and the dots, all the same as the page's own layers. `against(c)` says that nothing differs | the four files of line F | a file that another program wrote, without our table, is read by its names and says that it has no table |
| **F. What was changed in it** | Of a file in which one layer was taken out, renamed, moved by 3 dots, hidden, painted on, or two changed places: `against(c)` names that layer and that change, and no other | a file that nobody changed: it must name nothing. A layer both renamed and moved: it is told as taken out and added, or as both, and never as the same | a file that is cut short, or whose lengths are wrong, is refused in words and never read half |
| **G. Pulled apart, straight** | Each sheet of the plate, cut out of the drawing at the place that the call states, has the same dots as that sheet alone on a page laid flat. The bar's length in mm and its line (`measured on ...`, or what it counts) are the same | a sheet that was made smaller by 1 in 100; a shift that is no whole number of dots | the page as kept (`page.json` but for the three numbers of the view), and `by_hand`, are what they were |
| **H. Turned** | With `turn` and `tilt`, places of the page lie where the stated formula puts them, to one dot, read off the drawn picture by the three coloured dots of the made picture, on three views. The bar and a length of the picture along it are shortened alike, to 1 in 200 | the formula with the turn 2 degrees off | Pdfium and Edge draw the turned .pdf and .svg as the .png is, by the measure and the bounds of `test-bench-compose.py` |
| **I. What belongs together** | Every pointer's thread runs from its end to its place on its picture's sheet, to one dot; every sheet carries its names; a detail's thread ends at its corners on the figure | the page with a pointer that hangs on another picture | a page of which one pane is off draws no thread to it, and says so as `compose` does today |
| **J. Nothing is written over** | A name that is there is refused, for .psd and .psb as for .png, also when it came while the page was drawn; a writer that is ended leaves only a file `....part`. No capture, no folder with a master, none of the desktop's places is taken | the same call with a new name, which must write | the file holds no path, no name of a photograph and no name of a file: the raw bytes are searched for each of them. A pane that is off is not in the file, and the call says so |
| **K. A reader with only the file** | One who gets the file and the page `python scripts/bench panes`, and nothing else, writes down every layer's name, what it is and where its words come from: all right on the plate. This is the root's to arrange; until then the line is OWED, and Pillow's list of line C is no answer to it | the same file with two names changed over | |

## Memory and time

A page takes at most the 40 bytes a dot that `compose` promises, a layered file too, measured as
`test-bench-compose.py` measures it. Pulled apart it is counted by the dots of the drawing. No timing
is asked: the PC is not quiet.

## What is fixed beforehand

- The three steps of line A are fixed in `pages.py` before the first run: exposure -0.3; a layer before
  the curve at x 280 to 360, y 600 to 680, light times .6; a layer after it, x 420 to 480, y 300 to 360,
  the picture times .5 with a soft mask.
- The three views of line H: turn 52 and tilt 8; turn -30 and tilt 20; turn 0 and tilt 35.
- A line that fails stays here as failed, with its number, whatever is built after it.
- Not asked, for no program here can answer it: how an editor with layers opens the file. No such
  program is on this PC and none is fetched. What such a program may do with the file is ARGUED in the
  record.
