# Lane p4a: P4 steps 1, 2 and 6 (the group report, offsets from the group itself, the rebuilt red)

Read `AGENTS.md` and the engineering rules it points to for pipeline and alignment work, then
`docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`, item "### P4." in full, and
`experiments/frontier-2026-12-10/exposure.md` section 5 and `fusion.md` section 3.9. The engine is in
`crates/strehl-core` and `crates/strehl-cli`, the GPU fold in `crates/strehl-gpu`.

You build P4's specification steps 1, 2 and 6. Steps 3 to 5 (the exact assembly) belong to a later lane,
`p4b`; step 8 is being worked by `p4-proto` in Python.

**Step 1, the report (no change to pixels).** A line in the banner and in the desktop's stack report
saying where the shots of each group landed and what was done with each group (assembled, compensated
to first order, rebuilt, folded as one shot). Also persist a per-group record with the stack's outputs:
group index, plane, capture time, each member's measured offset and spread, the verdict and its reason.
Document the schema in your record: a later lane draws a stillness trace from it.

**Step 2, offsets from the group's own structure**, behind
`STREHL_PIXEL_SHIFT_OFFSETS = witness | windows`, default `witness` (off identical). When the engine's
witness measurement fails ("unmeasurable" and the like), measure the members' offsets from the group's
own frames as `experiments/frontier-2026-12-10/rig/memberstack.py` does: binned planes, about ten
windows the group chooses for itself by fine-detail variance over mean with a level floor, registration
per window, the median as the position and the spread over windows as its uncertainty. The failing
input is known and must be in your tests: windows chosen by variance over the squared mean land on the
dark ground, where the sensor's fixed pattern registers at zero shift.

**Step 6, the red of a rebuilt plane.** In today's `refused` rebuild a rebuilt plane's red lands 0.3 to
0.5 px from an assembled plane's (0.47 px rms against 0.09). Find the cause. If the fix changes default
pixels, put it behind a default-off switch and ask in your final message whether it becomes the default.

Prove on kept stacks, read only, in `C:\strehl-scratch\frontier\caps` (`captures.json` there):

- the 1 s dense stack (`dense-f8`, 121 planes): today the gate refuses 107 of 121, 65 as unmeasurable,
  and folds 56 as one shot. With `windows`, no group is unmeasurable, and the positions agree with
  `rig/results-memberstack-dense-f8.json` within 0.05 photosite. State what the gate then does with each
  group.
- the 2 s product stack (`stack-1796903300319-8919`): the gate's verdicts are right today (22 of 52
  refused); `windows` must not change them.
- a planted control: a group built from one frame at known offsets is measured back to within 0.02
  photosite.
- with the switches off: master SHA-256 identical to the base commit, GPU fold and CPU fold.

The fusion lane's plane-difference measurement (`experiments/frontier-2026-12-10/fusion/member.py`,
`memberraw.py`, with placebos) is the instrument for the red fix.

Rule 51 context: nothing per site listed, sorted or uploaded per frame on the fold's critical path; the
offset measurement runs on the decoder threads, once per group that needs it. No timings (the `accept`
lane runs them). Take the GPU lock for every render.

If the item cannot be finished, the order of value is step 2, step 1, step 6. Stop at a state that
builds and passes tests and say exactly what is left.
