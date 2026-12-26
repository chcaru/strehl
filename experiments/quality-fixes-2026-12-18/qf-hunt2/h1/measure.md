# h1, the measure: false colour beside highlights and at thin bright things

Written before any picture was looked at. Only the sizes of the arrays, their medians and the records had been
read. Colour differences are OKLab a and b times 100; about 2 is one just noticeable difference.

## What is counted

**D, how odd a px looks.** On the picture as shown (as developed, or as chosen; the linear master through plain
sRGB where neither exists): the distance in a and b between the px and the median of the 9 x 9 px round it. The px
must have an OKLab lightness of 0.25 or more, else nobody sees its colour.

**F, how false it is.** Only in the kept windows. The px's colour in linear light against every single shot near
in focus. The shots are those with a quarter or more of the best fine structure of green within 16 px of the place,
and the best shot's four neighbours. In each shot the 3 x 3 px at the place, their mean, and the 5 x 5 mean are
candidates. A candidate with under a quarter of the px's light does not count, for its colour is noise. Each is
scaled to the lightness at which the px is shown. F is the smallest distance in a and b. So F asks: does any sharp
shot hold this colour here? **Fall** is the same over all planes of the window: does any shot at all hold it?

**A flagged px:** D of 8 or more, and F of 8 or more (four just noticeable differences, since a dot of 1 or 2 px
needs more than a patch). **A place:** flagged px that touch, 2 to 60 of them, no wider than 6 px at the narrow
side. Places nearer than 12 px to a stronger one count with it. **In my class:** within 6 px there is a px shown
at 0.4 of white or more in linear light, or at four times the median light of the 25 x 25 px round it.

**Rank:** the sum of the smaller of D and F over the px of the place.

Where there is no window, and for the chosen pictures, only D exists: it says odd, not false. There a place is held
against the same master without the glint layer where that exists, and a chosen picture against its own master
(D in the chosen picture 8 or more, and no more than half of that in the master within 2 px).

## What fools it, and which way

- Real iridescence makes D large. F takes it out, for the shots hold it.
- F is a minimum over many samples, so it leans to "not false". Colour borrowed from a neighbour within 2 px of it
  in the same shot is missed. A shot's noise makes F smaller too.
- A mix that no shot holds, such as a glint summed over focus, reads as false. That is meant.
- The table that turns a shot into the master's colours is fitted and only near. It adds to F everywhere. The
  middle F on plain px is printed as the check.
- If no candidate has a quarter of the light, F is not defined. Those px are counted apart, as light without an owner.
- The sharpening of the restoration can push a colour past every shot. It counts as false.

## The controls

1. **Planted.** 200 spots a window, drawn by lot within 6 px of a highlight: discs 1.5, 3 and 5 px wide whose colour
   is turned to red, violet or green at the same light, in the finished picture. Found: a place within 3 px.
2. **Clean, that must not be flagged.** A single sharp shot is put in the merge's place, and that shot is taken out
   of the shots it is held against. Its colours are true, so what is flagged is the measure's own error: the
   false alarms for each million px.
3. **That must fail.** The merge with its red moved by 1 px and by 2 px. The count must rise.

## Changed after the first look, and why

The text above stands as it was. These were added on 2026-12-25 and 26, after pictures had been seen.

1. **Lower limits** (`floor.py`, control `clean.py`): D of 5, F of 5, lightness of 0.15. The first
   limits found whole streaks but not the dim dots beside them, which can be seen in the dark bays of
   the dragonfly.
2. **The floor** (`floor.py`, `reddots.py`): at each false px the merge, before the finish, over the
   least value that any plane has there, for each colour. It asks for the cause, and does not choose the
   places.
3. **Points in one colour** (`onecolour.py`): needs no shot, so it runs over whole masters. The sharp
   shots are its control.
4. **Another hue than the master** (`chosen.py`): for the chosen pictures the first rule (D there, none
   in the master) was wrong. It listed what a brighter, stronger grade brings out. The new one lets
   light and saturation go free and asks only for the hue. Control: the beetle's master through a strong
   grade, 14 px of 209,906.
5. **Cut-outs** (`patches.py`): the step across the outline of each filled piece, against the same
   outline laid elsewhere.
6. **Sides** (`sides.py`): a colour that the shots hold too is not false by F. But if violet lies on one
   side of the glints only, it is no colour of the animal alone. Control: the picture mirrored, and left
   and right change places.

A slip in the first text: discs of 1.5 px can hardly be found, for a place needs 2 px. The control says
so.
