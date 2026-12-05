"""One render of the next-work round (copy of ../perf/run.py with a configurable root).

usage: run.py <tag> <stack> <scenario> <cli> [KEY=VALUE ...]
  stack:    scarab | wing | weevil (see STACKS)
  scenario: closing (journals, no warp map)
          | later   (journals and the warp maps kept in cache-keep/<stack>)
          | keep    (like closing; the warp maps written are kept in cache-keep/<stack>)
Environment: NEXT_ROOT (default C:/strehl-scratch/next); NEXT_KEEP_OUTPUT=1 keeps result/master.
Writes runs/<tag>/log.txt (+ placement json if any) and appends a JSON line to runs.jsonl.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next")
OWNER = os.environ["LOCALAPPDATA"].replace("\\", "/") + "/strehl/warpmaps"
STACKS = {"scarab": "stack-1796268703331-23913", "wing": "stack-1795860804269-14989",
          "s29": "stack-1795947971615-23060"}

tag, stack, scenario, cli = sys.argv[1:5]
name = STACKS[stack]
run = f"D:/StrehlCaptures/{name}"
cache = f"{ROOT}/cache-run"
shutil.rmtree(cache, ignore_errors=True)
for sub in ["edges", "groups", "verified", "gpu"]:
    os.makedirs(f"{cache}/{sub}", exist_ok=True)
    for f in glob.glob(f"{OWNER}/{sub}/{name}-*") + (glob.glob(f"{OWNER}/gpu/*") if sub == "gpu" else []):
        shutil.copy2(f, f"{cache}/{sub}/")
keep = f"{ROOT}/cache-keep/{stack}"
if scenario == "later":
    for f in glob.glob(f"{keep}/*.warpmap.txt"):
        shutil.copy2(f, cache)
env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
env.update({"STREHL_PIXEL_SHIFT": "remosaic", "STREHL_CACHE_DIR": cache.replace("/", "\\"),
            "STREHL_FOLD_TRACE": "1"})
switches = []
for kv in sys.argv[5:]:
    k, v = kv.split("=", 1)
    env[k] = v
    switches.append(kv)
out = f"{ROOT}/runs/{tag}"
shutil.rmtree(out, ignore_errors=True)
os.makedirs(out)


def load():
    ps = ("$c=(Get-Counter '\\Processor(_Total)\\% Processor Time' -SampleInterval 1 -MaxSamples 2)"
          ".CounterSamples.CookedValue | Measure-Object -Average; [math]::Round($c.Average,1)")
    cpu = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.strip()
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout.strip()
    return {"cpu_pct": cpu, "gpu_pct": gpu}


before = load()
cmd = [cli, "stack", run.replace("/", "\\"), "--merge", "pyramid", "--srgb",
       "--out", f"{out}/result.tiff".replace("/", "\\"), "--linear-master", f"{out}/master.tiff".replace("/", "\\")]
t0 = time.time()
with open(f"{out}/log.txt", "w", encoding="utf-8", errors="replace") as log:
    import psutil
    p = psutil.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
    peak = 0
    while p.poll() is None:
        try:
            peak = max(peak, p.memory_info().peak_wset)
        except psutil.Error:
            pass
        time.sleep(0.25)
wall = time.time() - t0
after = load()
text = open(f"{out}/log.txt", encoding="utf-8", errors="replace").read()
totals = [l.split(":", 1)[1].strip() for l in text.splitlines() if l.startswith("total ")]
for f in glob.glob(f"{cache}/*.warpmap.txt"):
    shutil.copy2(f, out)
if scenario == "keep":
    os.makedirs(keep, exist_ok=True)
    for f in glob.glob(f"{cache}/*.warpmap.txt"):
        shutil.copy2(f, keep)
rec = {"tag": tag, "stack": stack, "scenario": scenario, "cli": cli, "switches": switches, "exit": p.returncode,
       "wall_s": round(wall, 2), "totals": totals, "peak_gb": round(peak / 2**30, 2),
       "load_before": before, "load_after": after, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
with open(f"{ROOT}/runs.jsonl", "a") as f:
    f.write(json.dumps(rec) + "\n")
print(json.dumps(rec))
