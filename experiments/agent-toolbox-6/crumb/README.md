# Any crumb of it

**What one sees.** A nearly black sheet of glass with dust on it, glinting a little. A finger is laid
on it, and a coin of light falls on the dust. Over the glass stands the whole beetle, soft and grained
like frost. The finger moves to a far corner: the same whole beetle. The finger rests: the grain
settles to silk, the coin opens, legs get hairs, the wing cases get pits, and in the end the glass is
gone and the photograph is there on black. A tap breaks the plate. It parts into eleven pieces, and
over each of them, large or small, hangs a whole beetle. A piece that is held comes forward and the
others go dark: the smaller the piece, the softer its beetle. A piece that is tapped breaks again. Left
alone, the glass mends. Untouched, the page does all this by itself.

**How it is made.** `python make.py --master finished.tiff --out folder` writes one page. The picture is
given a random phase at every pixel and transformed (Fourier); that is the plate, and its brightness is
the dust one sees. Light through a window in the plate, and the transform back, is the picture seen
through that window: a coin, or a broken piece with its own straight sides. The page does these
transforms itself, on the graphics card, for every frame. `python film.py --page crumb.html --out
folder` plays a finger on the page and films it.

**Two pictures are drawn from the plate.** *The look* is what this very window of this very plate gives,
with its hard grain. A hand trembles, and the page averages the looks. *The settled picture* is the
mean over all possible dusts, by its own formula. While the light rests, the look gives way to it, all
but a tenth or so. The grain changes brightness only, so the animal keeps its own colours. From about
half the plate upward the photograph itself fades in, since a whole plate gives it back exactly.

**Captured and computed.** The animal's colours and form are the photograph's. The hologram is
computed; nobody made a plate. Set by taste: the light on the dust, the brightness of the image (a
real crumb gives a dimmer one), a slightly deeper tone over the pieces, the fall and the mending of
the glass. The dust has the animal's mean colour, which is true of the sum, not drawn on.

**The check, and its control** (author-run, in `made.json`; first number the rainbow beetle, second
the green scarab; one plate of 1,024 x 1,024, the smallest coin, six places away from the middle).
- Inside the body, the crumb's picture against the photograph, both blurred: likeness of 0.75 and 0.84
  at the worst place. Control, a plate without the dust: 0.50 and 0.23 at its best place, and only 6
  hundredths of the light gets through there, against 98 with dust.
- 256 looks against the formula: 7 hundredths of grain left, both. Control, the formula for a coin 1.6
  times as wide: 14 and 12.
- The page's own sum on the graphics card against numpy: 2 hundredths apart (green scarab only).
  Control, the same picture one grid step to the side: 6.
- The whole plate gives the photograph back to 5 parts in a hundred million.
- The dust shows nothing: likeness to the picture 0.02, chance being 0.03. Control, without the random
  phase nearly all the light lies in one spot: 17 times the mean from block to block, against 0.07.

**On the next beetle.** No number is set by hand. Bold shapes and bold colours win, since the soft form
is what one meets first; hairy ones are lovely, since the hair comes last. A dark animal gives a weak
ghost and has not been tried. An animal cut by the picture's edge will look cut in every crumb.

**What the capture must record.** Only the finished picture, the whole animal on true black. An outline
helps where the ground is not black.

**What is weak.** A real hologram shows the animal from another side at each place; this one is made of
a flat picture and does not. Pits smaller than a piece can carry mix to one paler colour. A finger
hides most of the smallest coin. On a slow phone the page draws fewer looks, then fewer pixels.
At the size of a telephone it holds 111 MB of graphics memory at rest and 161 at its most, when a finger
is held for six seconds (165 for the scarab). Where that fails it says that it needs about 150. An
animal that the frame cuts is not refused: the program says that it will end in a straight edge.

**What would make it better.** The depth map put into the plate, so that each crumb sees the animal
from its own place. The same dust printed on clear film, for a laser pointer and a wall.
