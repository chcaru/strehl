"""Lane step-thin: every arm of one stack, one copied arm on disk at a time.

  python run_stack.py <config.json>

config: {"prefix": "b", "capture": "D:/StrehlCaptures/...", "rois": "y,x,h,w;y,x,h,w", "cutoff_from": "bW0-r",
         "arms": [{"name": "W0", "inplace": true, "kinds": {"r": [...env], "nr": [...]}},
                  {"name": "K3a", "sel": [lo, hi, k, phase, "none"], "kinds": {"r": [], "nr": [...], "c": "cutoff"}},
                  {"name": "K4r", "sel": [...], "kinds": {...}, "fallback": {...another arm...}}]}
A kind's value is the list of KEY=VALUE switches for render.py; the string "cutoff" means
STREHL_OPTICAL_RESTORE_CUTOFF set to the cutoffs fitted by cutoff_from's render (read from its log).
In-place arms render the capture folder itself (read only; render.py checks its listing). Copied arms: make_arm's
dry run against the 105 GB floor (GB = 2^30 B) with 1.5 GB for one render's outputs first; if it would cross, the
arm's "fallback" is tried, else the arm is skipped and reported. Each copied arm's folder is deleted after its
renders (one explicit path).
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys

SCR = pathlib.Path('C:/strehl-scratch/impl/step-thin')
EXE = str(SCR / 'bin' / 'strehl-cli.exe')
HERE = pathlib.Path(__file__).resolve().parent


def cutoffs(tag):
    text = (SCR / 'out' / tag / 'log.txt').read_text(encoding='utf-8', errors='replace')
    m = re.findall(r'cutoffs R/G/B ([\d.]+)/([\d.]+)/([\d.]+)', text)
    assert m, 'no cutoffs in %s' % tag
    return ','.join(m[-1])


def whole(tag):
    """The whole stack's restoration strength: its target sigma, and its cutoffs when it fitted its own."""
    text = (SCR / 'out' / tag / 'log.txt').read_text(encoding='utf-8', errors='replace')
    sw = ['STREHL_OPTICAL_RESTORE_SIGMA=' + re.findall(r'target Gaussian sigma ([\d.]+) px', text)[-1]]
    m = re.findall(r'cutoffs R/G/B ([\d.]+)/([\d.]+)/([\d.]+): one aperture fitted', text)
    if m:
        sw.append('STREHL_OPTICAL_RESTORE_CUTOFF=' + ','.join(m[-1]))
    return sw


def done(tag):
    return (SCR / 'out' / tag / 'sha256.txt').exists()


def run_arm(cfg, a):
    pre, cap = cfg['prefix'], cfg['capture']
    todo = [kd for kd in a['kinds'] if not done('%s%s-%s' % (pre, a['name'], kd))]
    if not todo:
        print('arm', pre + a['name'], 'done already', flush=True)
        return True
    if a.get('inplace'):
        src = cap
        arm = None
    else:
        arm = SCR / 'arms' / (pre + a['name'])
        if arm.exists():
            shutil.rmtree(arm)
        lo, hi, k, phase, rungs = a['sel']
        d = subprocess.run([sys.executable, '-I', str(HERE / 'make_arm.py'), cap, '-', str(lo), str(hi), str(k),
                            str(phase), rungs, '105', __import__('os').environ.get('STEP_THIN_EXTRA', '1.5')])
        if d.returncode != 0:
            print('SKIP: the disk floor would be crossed for', arm.name, flush=True)
            return False
        mk = subprocess.run([sys.executable, '-I', str(HERE / 'make_arm.py'), cap, str(arm), str(lo), str(hi), str(k),
                             str(phase), rungs])
        assert mk.returncode == 0, mk.returncode
        shutil.copyfile(arm / 'selection.json', SCR / 'logs' / ('selection-%s%s.json' % (pre, a['name'])))
        src = str(arm)
    for kd in todo:
        tag = '%s%s-%s' % (pre, a['name'], kd)
        sw = a['kinds'][kd]
        if sw == 'cutoff':
            sw = ['STREHL_OPTICAL_RESTORE_CUTOFF=' + cutoffs(cfg['cutoff_from'])]
        elif sw == 'whole':
            sw = whole(cfg['cutoff_from'])
        r = subprocess.run([sys.executable, str(HERE / 'render.py'), tag, EXE, src, cfg['rois']] + list(sw))
        print('render', tag, 'rc', r.returncode, flush=True)
    if arm is not None:
        shutil.rmtree(arm)
        print('deleted', arm, flush=True)
    return True


def main(cfg_path):
    cfg = json.loads(pathlib.Path(cfg_path).read_text())
    for a in cfg['arms']:
        if not run_arm(cfg, a) and a.get('fallback'):
            run_arm(cfg, a['fallback'])


if __name__ == '__main__':
    main(sys.argv[1])
