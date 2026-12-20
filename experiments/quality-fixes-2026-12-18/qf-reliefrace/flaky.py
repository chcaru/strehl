"""Run one test binary many times; count failing runs and the failing tests.

usage: python flaky.py <exe> <runs> <log> [test args...]
Stops early (and says so) if the quiet flag appears.
"""
import collections
import hashlib
import os
import re
import subprocess
import sys
import time

exe, runs, log = sys.argv[1], int(sys.argv[2]), sys.argv[3]
args = sys.argv[4:]
quiet = r"C:\strehl-scratch\impl\locks\quiet.flag"
sha = hashlib.sha256(open(exe, "rb").read()).hexdigest()
work = os.path.dirname(os.path.abspath(log))
fails = 0
done = 0
names = collections.Counter()
t0 = time.time()
with open(log, "w", encoding="utf-8") as out:
    out.write(f"exe {exe}\nsha256 {sha}\nargs {args}\nruns {runs}\n")
    for i in range(1, runs + 1):
        if os.path.exists(quiet):
            out.write(f"quiet flag seen before run {i}: stopped\n")
            break
        p = subprocess.run([exe, *args], cwd=work, capture_output=True)
        done += 1
        text = (p.stdout + p.stderr).decode("utf-8", "replace")
        m = re.search(r"test result: \w+\. (\d+) passed; (\d+) failed", text)
        summary = m.group(0) if m else "no summary"
        if p.returncode != 0:
            fails += 1
            failed = re.findall(r"^test (\S+) \.\.\. FAILED", text, re.M)
            names.update(failed)
            out.write(f"run {i} exit {p.returncode} {summary} failed={failed}\n")
            for line in text.splitlines():
                if "panicked" in line:
                    out.write("   " + line + "\n")
        out.flush()
    line = (
        f"{fails} of {done} runs failed (planned {runs}); args {args}; "
        f"failing tests {dict(names)}; {time.time() - t0:.0f} s"
    )
    out.write(line + "\n")
print(line)
