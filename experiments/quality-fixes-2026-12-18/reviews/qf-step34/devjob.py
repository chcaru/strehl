"""Review of qf-step34: the owner's GlitterWeevil develop WITH its Adaptive part, on the lane's masters, through
the product's export path (`step-pair-develop`, crates/strehl-edit/examples, built in the review's worktree).

    python -I devjob.py

One lock turn (queue ticket, gpu.lock, wow = 0, 27 GB available; rrender.py's helpers):
  1. `baseline` of step 17's master (its display placement, given to every arm);
  2. `fit`: the preset's spatial look (balance 0.3, local contrast 0.7, colour 0.9, shadow protection 1.0,
     highlight compression 0.25, presence 0.8) measured afresh on step 17's master, as the desktop applies a
     preset; global part contrast 20, highlights 30, vibrance 50, saturation 10; the ground key the lane's
     scratch desktop seeded (tables/export-recipe-s34.json). The fitted recipe is used unchanged for every arm.
  3. `export` of step 17, step 34 and step 68 (given cutoff): full-size SDR sRGB TIFF and the Web size (2546 px,
     Mitchell, sharpening 0.5 / 0.8 px), the product's export_image.
Deviation: SDR TIFF, not the HDR AVIF; the example has no HDR route.
"""
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import rrender as rr  # noqa: E402

TOOL = r'C:\strehl-scratch\impl\wt\qf-review-step34\target\release\examples\step-pair-develop.exe'
RUNS = pathlib.Path('C:/strehl-scratch/impl/qf-step34/runs')
OUT = pathlib.Path('C:/strehl-scratch/impl/qf-review-step34/dev')
HERE = pathlib.Path(__file__).parent
LANE = HERE.parent.parent / 'qf-step34' / 'tables' / 'export-recipe-s34.json'
BASE = HERE.parent / 'qf-aperture' / 'results' / 'dev-base-recipe.json'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    recipe = json.loads(BASE.read_text(encoding='utf-8'))
    lane = json.loads(LANE.read_text(encoding='utf-8'))
    for k in ('backdrop', 'ground_key_seeded'):
        recipe[k] = lane[k]
    (OUT / 'recipe-in.json').write_text(json.dumps(recipe, indent=1), encoding='utf-8')
    ticket = rr.acquire('develop-adaptive', 27.0)
    try:
        rr.note('develop-adaptive start')
        env = {k: v for k, v in rr.os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
        env['LOCALAPPDATA'] = str(rr.LOCAL)
        rr.LOCAL.mkdir(parents=True, exist_ok=True)
        m17 = RUNS / 's17-giv' / 'master.tiff'
        before = {a: rr.sha(RUNS / a / 'master.tiff') for a in ('s17-giv', 's34-giv', 's68-giv')}
        b = subprocess.run([TOOL, 'baseline', str(m17)], capture_output=True, text=True, env=env)
        rr.note('baseline exit %d %s' % (b.returncode, b.stdout.strip()[:300]))
        if b.returncode:
            return 1
        baseline = b.stdout.strip()
        rc, stopped, lowest, peak = rr.run_watched([TOOL, 'fit', OUT / 'recipe-in.json', m17, OUT / 'recipe-fitted.json'],
                                                   env, OUT / 'fit.log')
        rr.note('fit exit %d stopped %r lowest %s peak %.2f' % (rc, stopped, lowest, peak))
        if rc or stopped:
            return 1
        for arm in ('s17-giv', 's34-giv', 's68-giv'):
            rc, stopped, lowest, peak = rr.run_watched(
                [TOOL, 'export', OUT / 'recipe-fitted.json', OUT, arm, RUNS / arm / 'master.tiff', baseline],
                env, OUT / ('export-%s.log' % arm))
            rr.note('export %s exit %d stopped %r lowest %s peak %.2f' % (arm, rc, stopped, lowest, peak))
            if rc or stopped:
                return 1
        after = {a: rr.sha(RUNS / a / 'master.tiff') for a in before}
        rr.note('masters unchanged: %s' % (before == after))
    finally:
        rr.release(ticket)
    return 0


if __name__ == '__main__':
    sys.exit(main())
