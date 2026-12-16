"""Lane rig, day 7: replay every capture of this session (captures.json in STREHL_RIG_KEEP) that has no replay yet,
through the installed checker with the smear report on (the frame-blur lane's r5_replay.py), then print the summary
(n6look.py) and, with `groups`, the per-group look (d7look.py) for the tags given or all.

    python d7replay.py [groups] [TAG ...]
"""
import os
import pathlib
import subprocess
import sys

import nl

R5 = 'C:/strehl-scratch/impl/wt/frame-blur/experiments/frontier-impl-2026-12-10/frame-blur/scripts/r5_replay.py'
CLI = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Strehl', 'strehl-cli.exe')
OUT = nl.SCR / 'replay'
HERE = pathlib.Path(__file__).resolve().parent

args = sys.argv[1:]
groups = bool(args) and args[0] == 'groups'
tags = args[1:] if groups else args
rows = [r for r in nl.capture_rows() if r.get('moved') and str(r.get('tag', '')).startswith('D7-')]
for r in rows:
    if not (OUT / r['tag'] / 'journal.jsonl').exists():
        p = subprocess.run([sys.executable, R5, CLI, str(OUT), 'on', '%s=%s' % (r['tag'], r['folder'])],
                           capture_output=True, text=True)
        print((p.stdout.strip().splitlines() or ['(no output)'])[-1][:230], flush=True)
sel = [r for r in rows if not tags or r['tag'] in tags]
js = ['%s=%s' % (r['tag'], OUT / r['tag'] / 'journal.jsonl') for r in sel if (OUT / r['tag'] / 'journal.jsonl').exists()]
subprocess.run([sys.executable, str(HERE / 'n6look.py')] + js)
if groups:
    subprocess.run([sys.executable, str(HERE / 'd7look.py')] + js)
