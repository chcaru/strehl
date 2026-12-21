"""qf-review-lampsteps, the placebo arm: one gain on every frame, every site and every tier of a capture.

    python -I uniform-gains.py <lane gains.json> <gain> <out gains.json>

Takes the frame list from the lane's gains file (so the same 512 frames are rewritten by the same route) and writes
every frame's four site gains as <gain>. Light relations between planes, members, sites and tiers are untouched;
only the level relative to the injected noise model changes, as it did for the lane's evenly lit arm.
"""
import json
import sys

src, g, dst = sys.argv[1], float(sys.argv[2]), sys.argv[3]
d = json.load(open(src))
out = {'source': src, 'uniform': g, 'frames': {k: {'gain': [g] * 4, 'plane': v['plane'], 'tier': v['tier']}
                                               for k, v in d['frames'].items()}}
json.dump(out, open(dst, 'w'), indent=1)
print('%d frames, gain %.4f' % (len(out['frames']), g))
