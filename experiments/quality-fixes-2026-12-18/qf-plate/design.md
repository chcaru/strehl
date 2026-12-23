# A plate in Develop: design

Lane `qf-plate`, 2026-12-23. Written before the code; base 33fcbfb4c. Four points changed while it was
built and are corrected below: the kernel at the photograph's edge, where the resize and the sharpening
end, where the tool's choices are kept, and what Move shows.

## The state

- `Plate { min, max, angle_deg, turns }` in `strehl-edit`: today's crop rectangle in photograph fractions,
  with two limits lifted. It may pass 0 to 1, and it carries whole quarter turns (0 to 3, clockwise) beside
  the small angle (-45 to 45 degrees). Any typed angle becomes turns plus a small angle.
- `DevelopmentRecipe.plate` is never written into the edits file. That file is read strictly: an older
  Strehl refuses unknown fields and a crop beyond 0 to 1, and would then open the photograph without any of
  its edits. The plate has its own file beside the edits, `<name>.strehl-plate.json`, built like Relief's:
  a format number, unknown fields kept, a file this build cannot read is held and never overwritten.
- A frame that today's crop can express (inside the photograph, no quarter turn) is still saved as today's
  crop, with the same bytes, and needs no plate file. So an older Strehl reads it as before.
- With a plate the edits file holds no crop. An older Strehl opens the photograph with every other edit and
  shows the whole photograph, unturned. It never touches the plate file. If it adds a crop of its own, the
  newer build shows the plate and says that a crop is there too; "Reset" on the plate brings that crop back.
- The margin number (the outline's share of the frame, 84 % at first), the aspect lock, and whether the
  suggestions are shown are kept with the display preferences in `studio.json`. They follow the owner from
  photograph to photograph. They never change a photograph by themselves.

## Order of operations

heals, ground key, dust dots, glints, Relief (all on the unturned photograph) -> **frame** -> placement,
tone, regions, Adaptive (each reads the photograph's own coordinates) -> resize -> sharpening -> scale bar
-> encoding. This is where the crop sits today; nothing moves.

- The added area is the sample 0, 0, 0 entering development at the point where the ground key's black
  enters it. Every later step sees the same number, so the two blacks stay equal at any Exposure, Whites,
  Relief or Adaptive setting (DERIVED; a test with raised exposure will hold it).
- No small angle: samples are copied, never resampled. With an angle: the present Catmull-Rom kernel, once.
  At the photograph's edge the kernel repeats the edge pixels, as the present crop does, and a tilted edge
  goes to black over one pixel.
- The added black never changes the photograph: the resize and the sharpening end at the photograph's edge,
  as they do for a frame that ends there. (A tilted edge has no such frame to compare with; there the resize
  and the sharpening see the black.)
- Ground key off, or a light ground: the frame still extends, the added area is black, and the tool says
  "the ground is not keyed: the added edge will show". Nothing is blocked.
- Unused, the present code path runs unchanged, so exports keep their bytes.

## Sizes and presets

The frame's own pixels are the full size. A preset's long edge applies to the frame, so an upright plate at
2,560 is 2,560 tall. Nothing is enlarged. A frame is limited to four times the photograph's area, so that
no typed number can exhaust the memory. A transparent coverage mask counts the added area as opaque black.

## The suggestion

- No new detector. The outline is what the photograph's own ground key keeps (measured or dark key), at a
  quarter size: parts over 0.13 % of the frame, as in the trial. Without a key, the capture's saved subject
  outline. Without either, the tool says so and the rest works.
- The long axis: the body with the legs opened away, its main direction, refined by mirror symmetry. The
  box: the whole outline with legs and antennae, in the turned frame. It runs once, on a worker, when the
  tool is opened, and changes nothing by itself.
- The axis is drawn over the photograph with a mark at each end. One click on the head's end turns it up,
  centres the box and applies the margin and the aspect. "Half turn" corrects a wrong end.

## The controls: today's tool, extended (key C)

- **On the photograph**: the frame now stays upright and the photograph turns beneath it, because a frame
  lying on its side cannot be judged. Today the frame turns instead; this is the one visible change to the
  old tool. Drag the edges, the corners or the inside, as now; the lock holds while dragging. The view
  holds still during a drag and fits again on release. The wheel zooms.
- **Strip**: left, right and half turn; the straighten slider and a typed angle; the aspect
  (2:3, 4:5, 1:1, photo, free); upright or wide; Reset.
- **Inspector**, group "Crop and straighten", opened with the tool: width and height in pixels, centre,
  fill, "Head up" from either end, centre on the outline, suggestions on or off, the notes in words.
- **Export** shows a plate as the finished frame. Move and the tools that work on the photograph itself
  (heal, region, brush, picker) keep showing it whole and unturned.
- Smoothness: a drag changes geometry only. The recipe changes once, on release (today every step of the
  straighten slider is an undo step and a new development).
- The command line: `develop --side-files` reads the plate's file; without a choice it stops and names the
  file, as for the dots and Relief.

## Later, not built: the turn inside the render

The trial measured that turning a finished picture costs about 20 % of the contrast at 2 to 2.8 px, 7 % at
2.8 to 4 px and nothing from 4 px up. The engine already resamples every frame once, at the consumer, onto
the anchor's grid. If the plate's transform were composed with each frame's placement, the output grid would
be the plate's own and the second resample would go.

- It would take: the plate as an input of the render and in its record; the fold's output grid of another
  size and orientation than the sensor (the GPU and CPU folds, the pyramid, tiles, the coverage and defect
  bookkeeping assume the anchor's grid); the colour pattern defined on the turned grid; the optical
  restoration and lens corrections evaluated through the turn; every saved coordinate (heals, dots, regions,
  Adaptive fields, depth repairs) carried over; and a new render for each change of angle.
- It would be worth: the finest octave of a full-size picture that is turned by an angle. A quarter turn
  alone costs nothing today, and neither does a picture sent out at 4,000 px or less, where that octave is
  gone (ARGUED). Only the full-size HDR and print files of a turned plate gain.
- A cheaper step to weigh first: a sharper kernel for the turn (Lanczos 3 loses 6 to 8 % there and
  overshoots edges by 12 % against 7 %), or a small correction of the kernel's known loss. My view: the
  render route is not worth its size until the owner sees the loss in a finished plate.
