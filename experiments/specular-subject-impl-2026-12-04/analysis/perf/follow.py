"""Run the follower on a finished capture into its own cache; keep the in-focus surveys it made.

usage: follow.py <scarab|wing> <cli>
Writes journal/<stack>/ (the cache, of which infocus/ is kept), journal/<stack>-follow.txt.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = "C:/strehl-scratch/perf"
STACKS = {"scarab": "stack-1796268703331-23913", "wing": "stack-1795860804269-14989"}
stack, cli = sys.argv[1:3]
run = f"D:/StrehlCaptures/{STACKS[stack]}"
cache = f"{ROOT}/journal/{stack}"
shutil.rmtree(cache, ignore_errors=True)
os.makedirs(cache)
env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
env.update({"STREHL_PIXEL_SHIFT": "remosaic", "STREHL_CACHE_DIR": cache.replace("/", "\\")})
t0 = time.time()
with open(f"{ROOT}/journal/{stack}-follow.txt", "w", encoding="utf-8", errors="replace") as log:
    p = subprocess.run([cli, "follow", run.replace("/", "\\"), "--idle-timeout-s", "30"], env=env,
                       stdout=log, stderr=subprocess.STDOUT)
wall = time.time() - t0
secs = []
for j in glob.glob(f"{cache}/**/*.jsonl", recursive=True):
    for line in open(j, encoding="utf-8", errors="replace"):
        try:
            v = json.loads(line)
        except ValueError:
            continue
        if isinstance(v, dict) and "survey_seconds" in v:
            secs.append(v["survey_seconds"])
surveys = glob.glob(f"{cache}/infocus/*/*.survey")
secs.sort()
print(json.dumps({"stack": stack, "exit": p.returncode, "wall_s": round(wall, 1), "surveys": len(surveys),
                  "survey_s_median": secs[len(secs) // 2] if secs else None,
                  "survey_s_max": secs[-1] if secs else None, "survey_s_sum": round(sum(secs), 1)}))
