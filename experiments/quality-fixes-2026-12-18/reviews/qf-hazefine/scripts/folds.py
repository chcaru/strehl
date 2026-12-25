"""The engine's folds of windows.    under lane.py:    python -B folds.py <program: lane|head|main> <card|processor|both> <window folder> <tag> <arm> ...
Arms: off, relative, old (relative-contrast), old2 (the same, 2 written out), new (from size 1), plain1 (relative from size 1). One line each: exit, card against processor, SHA-256."""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
G = pathlib.Path('G:/strehl-work/qf-review-hazefine')
P = dict(lane='C:/strehl-scratch/impl/qf-hazefine/bin/strehl.exe', head=str(G / 'bin/head.exe'), main=str(G / 'bin/main.exe'))
R, F = 'STREHL_PYRAMID_COARSE_EVIDENCE=', 'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST='
ARMS = dict(off=(), relative=(R + 'relative',), old=(R + 'relative-contrast',), old2=(R + 'relative-contrast', F + '2'), new=(R + 'relative-contrast', F + '1'), plain1=(R + 'relative', F + '1'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None      # noqa: E731
who, on, kept, tag, *arms = sys.argv[1:]
build = json.load(open(kept + '/window.json'))['build']
print(who, sha(pathlib.Path(P[who])), 'window filled by', build[:16], flush=True)
bad = 0
for arm in arms:
    d = G / 'folds' / ('%s-%s-%s' % (who, tag, arm))
    d.mkdir(parents=True, exist_ok=True)
    x = subprocess.run([P[who], 'window', kept, '--on', on, '--out', str(d), '--filled-by', build, *[q for s in ARMS[arm] for q in ('--set', s)]],
                       env=dict(os.environ), capture_output=True, text=True, encoding='utf-8', errors='replace')
    a = json.load(open(d / 'fold.json')) if x.returncode == 0 else {}
    bad |= x.returncode
    print(tag, arm, 'exit', x.returncode, 'differ', a.get('differ'), 'card', sha(d / 'light-card.f32'), 'processor', sha(d / 'light-processor.f32'), '' if a else (x.stdout + x.stderr)[-900:], flush=True)
sys.exit(bad)
