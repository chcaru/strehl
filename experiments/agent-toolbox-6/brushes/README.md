# One stroke, nine hundred brushes

**What one sees.** A close piece of a beetle, sharp, on black. A finger draws a curl, and every glint
on the skin draws the same curl at once: hundreds of ribbons of light, each swelling and pinching at
its own place. Let go, and all of them run back along the way they came, into their points, and it is
a beetle again. The page opens on the sharp skin. After about a second it draws one free stroke by
itself, a long comma, and takes it back. Left alone it goes on, with four strokes in turn as a hand
would make them, none closed and none even. At the start of a stroke the skin is still there under the
ribbons. A finger that only rests makes the skin go out and the glints burn like stars. Two fingers,
or the wheel, come closer to the finished picture.

**How it is made.** `python make.py --planes planes.npy --master finished.tiff --out folder` writes
one page. It is the photograph that a camera would take if the hand moved it through the stroke while
the focus ran once through the animal. The page holds 64 layers from the planes that were kept. For
each moment of the stroke one layer is moved to where the pen was, and all moments are added. They are
added as a fourth power, so that thin bright light wins over haze, and each plane's own broad haze is
taken off first. A glint is a wide disc far from its focus and a point at its focus, so the ribbon is
as wide as the glint is out of focus, and it pinches where the focus passed the glint. While the
ribbons run home the layers are laid down onto the skin, so that all glints come to a point together;
this last part is not what a camera would do. At rest the finished picture stands there. The program
finds the window in that picture by itself and takes from it the colours (one matrix, fitted) and how
much each region was lifted.

**Captured and computed.** All light in the ribbons comes from the kept planes. The stroke, the power
and the soft dark rim are computed. No camera was moved.

**The check, and its control** (author-run, in `made.json`). The 100 most lonely glints each draw one
straight stroke, neighbours cut away. Where the ribbon is finest gives a plane. The captured shots,
each by itself, give the plane where that glint is brightest. Half of the glints agree within the
first number.

| planes apart, median | black jewel beetle | dragonfly |
| --- | --- | --- |
| pinch against the captured shots | 1.0 | 2.9 |
| pinch against the skin's depth from another program | 2.2 | 3.6 |
| control: glints swapped among each other | 9.0 | 14.1 |
| control: planes in reversed order | 17.5 | 31.2 |

So where a ribbon pinches is how high that glint stands. An earlier form of the check looked for the
brightest place, then the narrowest, and failed where glints share a stroke. It was changed twice.

**On the next beetle.** No number is set by hand; the dragonfly's wings ran with the same ones. Best:
a dark skin with bright lone glints of several colours, and a window with much height in it. Crowded
glints (a fine net of pits) run together: draw small strokes there. A pale, matt or furry animal has
no brushes, and it will only smear.

**What the capture must record.** All planes of one window as the camera saw them, aligned, linear,
and some twenty planes before and behind the skin. The finished picture that holds the window.

**What is weak.** The thinnest ribbons can still show faint dots while a stroke moves, most on a slow
machine or under a quick finger; when it rests they fade to a fine grain, seen only close up. While it
moves, each picture keeps half of the last one, which hides most of them and leaves a short trail. The
ribbons have the resolution of the layers, about 640 px across; the picture at rest has all of it. One
very large glint can fill the middle of a stroke. On a tall phone the window's sides are cut. The page
needs about 120 MB of graphics memory, half the size is taken where that fails, and it lowers samples
and then pixels when frames come late. Speed on a real phone is not measured.

**What would make it better.** A whole animal instead of one window. A stroke that listens to the
speed of the hand, as a real exposure would: slow is bright.
