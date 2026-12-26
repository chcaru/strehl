# The coast that is made of itself

**What one sees.** The animal on black, whole. Its edge is not quite smooth. The camera goes in, and
the fringe is a row of the same animal, standing side by side along its own edge. One of them fills
the frame. On its edge they stand again. After four of these the last one straightens itself, and it
is the photograph that the film began with.

**How it is made.**

1. The outline becomes an electric conductor. Its charge is solved exactly for 3,000 straight pieces,
   and 500 points are set on it at equal shares of the charge.
2. The formula is `P(z) = b + c (z - w1)(z - w2) ... (z - w500)`. Fed with its own answers it keeps
   the points inside the outline and throws the points outside away. Inside, every point goes to one
   place, the foot of the animal. Just outside, the whole animal is passed 500 times on one walk round
   the edge.
3. A point on the animal shows the photograph. Any other point goes through the formula, and one looks
   again. Nothing is pasted. The bend of every copy is the formula's own.
4. A pixel reads the photograph at the size that it covers there, so the fringe does not boil.
5. Light: skin that is enlarged past its own detail goes dark. So the giant leaves the picture and the
   row stays. The foot of each copy goes dark too, and so do the few very wide copies that only fill
   bays.
6. The dive has four fixed stops. The program picks the places itself, where the coast runs most
   evenly.
7. The last beetle is unbent: the exponential in the formula is drawn out into a straight line, step
   by step. This is a choice of the film, not a property of the formula. It is what closes the loop.

**Captured and computed.** Every piece of skin is the photograph at one size or another. The places,
the bends, the light and the motion are computed.

**The check.** Points are sent through the formula twelve times. With 500 points on the outline 99.8 %
of the animal stays (rainbow beetle) and 86 % of the ground leaves; what stays of the ground are the
bays between the legs. With 2,000 points it is 99.9 % and 90 %. The control has the same 500 points
spread evenly by length: 92.8 % and 58 %. So it is the charge that makes the outline, and the fit in
the bays is slow. On the green scarab the points give 99.9 % and 91 %, and with the control nothing
stays at all. The last frame of the film is the first: mean difference under 0.01 of 255.

**On the next beetle.** Any animal that is whole in the frame, on black. Legs that reach out give a
coast with hands. A stout one with drawn-in legs should give a row of domes. Leave long hairs out of
the outline. When the frame cuts the animal the program runs on, and says so when it starts and in
`made.json`: the frame cuts the animal: a false row will grow along the cut. A black one works, but
its row is quiet.

**What the capture must record.** The finished picture on true black, with room round it. An outline
helps; without one the ground's own black is used.

**What is weak.** In deep bays between legs few copies stand, and wide ones there are faded out.
Copies are squeezed at the head and stretched at the foot. The dive into each stop is the same length
whatever is there. Without numba the film takes hours; both paths gave the same nine test frames, to 1
of 255. The film is packed with its whole pictures where the dive is fastest: at a rest one would show
as a jump of fine detail. By the mean Laplacian, against the frames around it, the largest jumps left
are 6.7 % at 19.6 s (rainbow beetle) and 7.4 % at 11.6 s (scarab), measured by a second agent.

**What would make it better.** More points in the formula and a longer dive. A page on which a finger
chooses the way in. A light that fades where the outline is unsure, instead of a hard one.
