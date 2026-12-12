"""Reviewer of restore-bright: decode the first shot of every plane of a stack to quarter-resolution green.

  python -I decode_planes.py <stack> <tag>

Writes C:/strehl-scratch/impl/step-gap/planes/<tag>/<k>.npy (float16, the two green lattices averaged, black
removed, active area) and targets.json (focus position per plane, file name). The archived RAW is restored into
scratch by the strehl-raw-archive built from the review worktree and deleted at once after decoding
(tf.decode_green: rawpy, raw_image_visible copied inside the context).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/step-gap/scripts')
from tf import decode_green, groups  # noqa: E402

stack, tag = sys.argv[1], sys.argv[2]
out = pathlib.Path('C:/strehl-scratch/impl/step-gap/planes') / tag
out.mkdir(parents=True, exist_ok=True)
rows = []
for k, g in enumerate(groups(stack)):
    green = decode_green(stack, g['files'][0])
    np.save(out / ('%03d.npy' % k), green.astype(np.float16))
    rows.append(dict(k=k, target=g['target'], file=g['files'][0], shape=list(green.shape)))
    print(tag, k, g['target'], g['files'][0], green.shape, float(green.mean()), flush=True)
(out / 'targets.json').write_text(json.dumps(rows, indent=1) + '\n')
