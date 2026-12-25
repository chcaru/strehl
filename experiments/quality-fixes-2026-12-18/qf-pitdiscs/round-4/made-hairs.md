# Made hairs beside and over a glint: the case and its lines, written before any form was run on it

2026-12-25. For the review's condition 2 (2 px site differences from the mean of all planes near glints) and its argued case ("today stays" could hold back a bright hair over a bright glint).

**The case.** The scarab's own window, its own glints. Eighteen hairs are drawn into every plane, 60 px long, sharp in one plane and blurred by 1 px a plane away from it, as the nine hairs of line 3 are (`edit.py`). Places by lot (`glinthair_places.py`, list in `made-hairs.json`).

- **Beside:** twelve, along the edge of a glint (green over 6000 DN, 30 to 400 px), their middle line 3, 6 or 10 px outside it; 2 or 4 px wide; in the glint's own depth or 6 planes nearer. Eight are bright (three times the ground there and 200 DN more), four dark (a fifth of it).
- **Over:** six, across the middle of a glint; 2 or 4 px wide; 6, 12 or 25 planes nearer. Three are half as bright again as the glint, three have 0.4 of its light.

**The measure** (`glinthair.py`): the mean of the hair less the mean of the strip beside it, within 14 px along the hair, over the contrast that was drawn. Beside a glint the strip leaves out the glint and 2 px round it; over a glint it lies inside the glint.

**The lines.** Of the hairs that today's merge holds at half or more of their contrast:

1. Beside: every one at **least 0.9 of today's**.
2. Over: every one at **least 0.9 of today's**. The form without "today stays" is told beside it: if only that one passes, the rule is to blame.

Hairs that today does not hold are told, not judged. **Must fail line 1:** the form with the whole 2 px size, light too, from the mean of all planes near glints.
