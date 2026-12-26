# Hunter 2: the black ground and the outline

2026-12-25. No render and no engine program: only arrays that existed. Places are master px. The measure
and its controls are in `measure.md`. Whether a flagged place is a fault was told by eye, on native
crops.

**Which master is which.** `today` is the merge as it ships (`af2f8af5` on the green scarab). The
pictures of qf-groundkey, used for "with Develop's key", come from masters with the relative rule and
its floor (`relative-contrast`) on the scarab and both beetles, and from today's merge on the dragonfly
only. So what is said about the key on those three is said of the newer merge.

## 1. The finds

**1. In the chosen picture of the second beetle the left rim of the wing case is torn like paper.** From
1950,5440 to 2165,6460, about 1,000 px long. 20 to 32 px of dark skin are cut away, with ragged steps,
and glints that lay on it hang loose in the black. The right rim is clean. It is seen at full size.
Picture: `crops/1-torn-rim-second.jpg`.

- MEASURED (`rim_second.py`): the matte takes away what is under 2 % of the brightest light near by, as
  glow. Beside the bright seam that is 7 to 16 DN, and the dark skin there has 7.5 to 14. The same rule
  without this allowance gives a smooth line (it jumps by 5 to 9 px at most where the saved one jumps by
  up to 53) that stands 20 to 32 px further out. That is the killing test, and it was run.
- How wide: about 22,000 px over 880 rows, 0.13 % of the animal (DERIVED).
- Nearest record: the green scarab's cut belly in `qf-scarabfaults.md`. New subject, and the cause is
  new.

**2. On the green scarab today's merge turns thin and dark things at the outline violet and nearly puts
them out.** Mostly along one flank, x 4980 to 5030, y 5300 to 5960. It takes a strip of dark skin, the
beads and glints on it, and hairs: two hairs are violet all along (4989,5615 and 4990,5857), a longer
one keeps its white core (4992,5437). The sharp shot shows the two hairs white and gold. As developed
they stand at codes 5 1 24 and 27 4 24 in the middle: dim, but seen at full size beside what the shot
holds. The chosen picture does not have the fault: it was made from a merge with the relative rule.
Picture: `crops/2-violet-outline-scarab.jpg`.

- MEASURED (`clamp.py`), camera DN, middle of the violet px of the hair at 4989,5615: the shot has red
  158, green 337, blue 129; today's merge 16, 31, 64. Green lies on the least of all planes in 97 % of
  those px, blue in none. On the beads at 4990,5790 it is 94 %, on the hair at 4990,5857 only 36 %. So
  at two of the three the last clamp writes the green. Why the third lost it was not found.
- MEASURED: with the relative rule and its floor the hair's px read 147, 323, 130. The hair is whole.
  This is the killing test. By eye the fault is the same without the glint layer, with the ring switch
  alone and with the rim switch alone.
- How wide (`pair.py`, whole frame, at the outline): 4,599 px violet today and not with the rule, in 41
  places of 20 px or more; the other way round 234 px in 3 places. Most of them are skin and glints, not
  hair. In the kept window (`violet.py`) 3.3 % of the lit px at the outline are violet where the shot is
  not, 0.15 % in all the rest; a shot two planes on gives 0.08 %.
- Other subjects, at the outline: the black jewel beetle 32 px, the second beetle in crossed light 34
  px. The second beetle has 158 px in the whole frame. The dragonfly: not known, no such master exists.
- Nearest record: `qf-pitfloor.md` has the clamp as the cause of flat fill in pits and dark skin, and
  `qf-hazerule.md` says "hairs on the edge show whole" in one line. So cause and cure are known. New:
  the violet colour, the count, that it gathers at the outline, and that it takes hairs.

**3. In the chosen picture of the green scarab whole fine hairs are gone, and their neighbours stay.**
3694,6550 (75 px long), 3602,6634 (45), 2402,8178 (a thread of beads, 70), 4790,6806 (60), 3870,6390 (in
part). Develop without a key shows them, faintly. Picture: `crops/3-hairs-gone-scarab.jpg`.

- MEASURED: the finishing agent's matte is 0 there. `hair_matte.py` works its arithmetic out again on a
  crop. The hair at 3694,6550 stands at 17 to 32 DN against 1 to 5 on the ground, over both of the
  matte's limits (11 DN) in every px. So no limit drops it. DERIVED: the last step does, which throws
  away thin pieces that do not touch the body; the hair's root is dark.
- The hair at 3602,6634 is another case: only 44 % of its px pass the limit. 4790,6806 is too faint for
  the script.
- How wide: five were seen in the places looked at. The animal's whole count is not known.
- Not run: the matte without its last step.
- Nearest record: `qf-scarabfaults.md`, "the cut outline eats the animal", which names the belly and no
  hair.

**4. In the chosen picture of the black jewel beetle a soft orange glow beside the body has become hard
lobes.** 6082,5065 (124 x 165 px), 564,5192 (103 x 133), 4507,2066 (83 x 107), 33,5891 (67 x 157), and a
small one at 54,8658. They look like flaps of skin. Picture: `crops/4-orange-lobes-beetle.jpg`.

- MEASURED (`cause.py lobe`), codes every 10 px outward: Develop 51, 45, 32, 19, 10, 7; chosen 94, 86,
  65, 47, 0. The tone lifts the glow about twice and the matte then cuts it.
- The glow itself is in the master. That it is an unsharp leg is ARGUED: no kept window covers one of
  the lobes.
- Nearest record: Q15 of the hunt log, the veil at the weevil's eye, which is an edge inside the animal.

**5. In the same picture things at the outline are half removed.** A crumb is cut through by a straight
line (2334,1630); a forked fibre has lost its outer half (1910,2306); a hair ends in a step (474,6454);
a pale curl is cut (446,8156); a long hair has lost its last 25 to 30 px (918,3970). Picture:
`crops/5-half-removed-beetle.jpg`.

- VERIFIED: the first four lie on hand strokes in the finishing agent's `hand.py`, marked as things to
  become ground. The strokes are too short. The fifth: the matte is 0 there (MEASURED); that it lets
  hairs in only within about 24 px of its mask is DERIVED from its code.
- Nearest record: none found.

**A known fault, wider than recorded.** The scarab's belly edge is bitten in scallops at 4513,6865 (98 x
40 px), 4366,6939, 4574,6862 and 1702,2570. `qf-scarabfaults.md` has it at three other places.

## 2. Good news

- **Develop's key eats no hair at the outline.** Outside the 12 px line that qf-groundkey had drawn,
  test A flags 1 place on the dragonfly and 1 on the scarab, both beaded or blurred threads that were
  already half lost, and none on the lanternfly and both beetles.
- **The ground of the chosen pictures is black.** Not exactly 0: 0.0065 % of the open ground on the
  jewel beetle (one piece, a soft leg at the frame's edge), 0.0023 % on the scarab (its own skin), none
  on the second beetle.
- With the key, 10.8 % of the dragonfly's open ground is not 0: a blue haze of about 7 codes at the
  left. Its share is known from qf-groundkey. It shows only in a dark room or lifted.

## 3. Counts

Places; px; share of the animal.

| Case | A, eaten | B, cut without an edge | C, light without structure |
| --- | --- | --- | --- |
| jewel beetle, chosen | 40; 8,608; 0.022 % | 236; 27,934; 0.071 % | 35; 60,221; 0.15 % |
| scarab, chosen | 54; 12,992; 0.071 % | 122; 8,088; 0.044 % | 50; 0.27 % |
| second beetle, chosen | 4; 656; 0.004 % | 19; 1,717; 0.010 % | 1 |
| dragonfly, key | 1 | 0 | 8 |
| lanternfly, key | 0 | 0 | 10 |
| scarab, key | 1 | 0 | 52 |
| jewel beetle, key | 0 | 4 | 70 |
| second beetle in crossed light, key | 0 | 44 | 57 |

**Of the twenty worst, by eye.** Jewel beetle 9 faults, 3 seen only when lifted, 4 the animal's own, 4
cannot tell. Scarab 4, 0, 14, 2. Second beetle (16 places exist) 10, 2, 3, 1. With the key no new fault
on any subject: known collar, haze, or the animal's own soft skin and limbs.

**Controls.** Planted, found of asked:

| Plant | jewel beetle | second beetle | scarab |
| --- | --- | --- | --- |
| A, the lightest thing of its place | 24 of 30 | 28 of 30 | 28 of 30 |
| A, any structure | 6 of 30 | no sites | 3 of 30 |
| A, on ground (must be none) | 0 of 30 | 0 of 30 | 0 of 30 |
| B, straight cut | 29 of 30 | 30 of 30 | 13 of 30 |
| C, soft patch | 28 of 30 | 17 of 30 | 29 of 30 |
| D, a step in the ground | 4 of 10 | 3 of 10 | 1 of 10 |
| Clean picture: A, B, C flagged | 0, 74, 19 | 0, 0, 1 | 0, 7, 18 |

- So A is quiet but sees only things that stand alone. B gives false alarms on the jewel beetle, so its
  share there is an upper bound. On the scarab B misses half.
- **D cannot be relied on.** That no banding was found is weak evidence.
- First round, before the change to A: 535, 487 and 325 places, mostly deliberate fade and the flanks of
  rims.

## 4. What could not be seen

Faint hairs within 14 px of a bright rim. A wrong cut with a soft edge. Whether the blurred things and
fibres that were removed on purpose are animal or dust (among them a gold hair of 55 px at 1950,4550 on
the second beetle). Any look on an HDR screen or in a dark room. The kept windows hold little outline,
so finds 1 and 3 to 5 have no sharp shot beside them. The window measure of find 2 was made after the
fault had been seen, on the same subject.

## 5. Scripts

`hunt.py` the tests and controls; `look.py` sheets; `hairs.py`, `violet.py`, `pair.py`, `clamp.py` find
2; `rim_second.py` find 1; `hair_matte.py` find 3; `cause.py` finds 3 to 5; `crops.py` the pictures;
`places.csv` the five worst of each.
