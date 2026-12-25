# qf-pitfit, step 2: one whole picture with the form, on the processor

Step 1 is [qf-pitfit.md](qf-pitfit.md). The switch stays off, not cleared, not timed; the card stays refused.

## Plan, committed before the code

1. **The owner's recipes.** Both chosen pictures (beetle, green scarab) name three switches: `STREHL_GLINT_LAYER_RING=layer`,
   `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`, `STREHL_SITE_HITS=reject`. The form needs the second and has nothing against
   the others: one acts after the merge, one on the decoded shots, which both reads decode the same way. A fourth line, `haze_from = "1"`,
   stands only in the beetle's recipe of qf-hazefine, a picture that is not chosen. The form refuses it: its weights and its page stand on
   the rule from size 2 on. It would take about twenty lines, and the pit lane's replay on that rule first.
2. **Where the second read goes.** After the first fold: the halves share their evidence and are finished for the restoration, as today;
   they become one merge; its averaging gate is judged; `PitRead` is made of it. Then the merge is let go, and all shots are read again:
   same source, same order, same `prepare_frame_into`, decoders ahead and slots side by side as in the first fold.
   What the first fold feeds beside its merge (depth measurement, glint layer, reference crops, kept window, live view) is not fed twice.
3. **The two reads must see the same planes.** The first read keeps a 64-bit sum over every prepared plane, its noise and its floors. The
   second read compares it. A plane that differs, or is missing, stops the render with a sentence. Unset, no sum is made.
4. **Memory (DERIVED, 15.05 M sites, 12 channels).** Now: two halves 8.5 GB, and the slots of the planes in work. Second read: 4.6 GB, the
   finished halves 1.4 GB, the same slots. Between them, without slots: one half 4.3 + 4.6 + 1.4 GB. So the peak stays the first read's.
5. **Short exposures.** Fused in the preparation of each plane, so the second read has them the same way. The shift and the ratio that the
   first read measured are kept until the render ends; the pass over the companions is opened a second time.
6. **Glint layer** (the glint patches): its sums come from the first read alone; its mask and its blend are made on the new light.
7. **Restoration.** The picture it filters, its hot tiles and its chroma are the new light; the reference shots are as ever. Its noise is still
   measured on the halves of the first read: the form makes no halves. The log says so.
8. **Region repair, depth fusion, temporal energy** are refused by the haze rule already. **New refusals:** the card (a render must say
   `STREHL_GPU_FOLD=off`), a sensor master (its record would not name the form), anything `PitRead::refusal` names. The preview for lateral
   colour folds as today, without the form.
9. **A kept window** may be filled beside the form: it keeps the planes of the first read, and as the whole render's light the new one.
   So `strehl window --as-filled --on processor` can be held against it: that is the check below.
10. **The mask on the engine's own noise**: a hidden `--pits-check engine-noise` of `strehl window`, never the default.

**The check that the whole path is the window's path.** A made stack of files that `strehl stack` reads: four shots a plane, dark pits beside
glints, no short exposures. Lines, fixed now. (a) A window as large as the picture: all 12 channels equal the whole render's merged light to
the bit. (b) A window inside it: at most 1 DN off at the place asked for, the line of the suite for today's merge; today's own figure beside
it. (c) It can fail: the same window folded without the form is off by more than (b) somewhere, and the form acts on 0.1 % of the sites or more.

**Checked without a whole render of a real stack:** that; unset bytes on the suite, on the made stack and on the three windows; refusals.
**Not checked so:** real shots with short exposures through the second read, the peak and the time, unset bytes of a whole real render, the
restoration's gain on the new light, the look. Those need the root's renders.
