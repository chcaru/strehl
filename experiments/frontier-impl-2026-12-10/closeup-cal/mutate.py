"""Mutation-style check of lane closeup-cal's tests: each obvious wrong fix,
applied alone, must make at least one of the lane's tests fail.

Usage: python mutate.py <worktree> <cargo.ps1> <log folder> > mutate.txt
Each mutation replaces one exact snippet (which must occur once), runs
`cargo test --locked -p strehl-ui closeup_`, records the exit code
and the failing tests, and writes the file back as it was (also on error).
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
CARGO = sys.argv[2]
LOGS = Path(sys.argv[3])
SRC = ROOT / "crates" / "strehl-ui" / "src"

MUTATIONS = [
    ("M1 a lens end is treated as open", "capture-sweep.rs",
     "let at_high_end = ends.1.filter(|f| high && b >= f64::from(*f));",
     "let at_high_end: Option<u16> = None;"),
    ("M2 the latest sweep read alone (no union)", "capture-workspace.rs",
     "std::borrow::Cow::Owned(sweep::union(&self.pass.swept, &sweep.frames))",
     "std::borrow::Cow::Owned(sweep.frames.clone())"),
    ("M3 no window may be added", "capture-sweep.rs",
     "pub(crate) const MAX_EXTENSIONS: usize = 3;",
     "pub(crate) const MAX_EXTENSIONS: usize = 0;"),
    ("M4 any off-end accepted as found", "capture-sweep.rs",
     "if !open_low && !open_high {",
     "if true {"),
    ("M5 highlight groups' RAWs not counted", "capture-plan.rs",
     ".map(|t| (t, taking * usize::from(h.shots)))",
     ".map(|t| (t, 0 * taking * usize::from(h.shots)))"),
    ("M6 every RAW at the run's mean (no kinds)", "capture-plan.rs",
     "(true, Some(base_s)) => {",
     "(false, Some(base_s)) => {"),
    ("M7 sizes extrapolated past the darkest", "capture-plan.rs",
     "    if below >= last.0 {\n        return Some(last.1);\n    }\n",
     ""),
    ("M8 receipts paired without the size check", "capture-client.rs",
     "            .any(|(r, (_, bytes))| r.1 != *bytes)",
     "            .any(|(r, (_, bytes))| r.1 != *bytes && false)"),
    # After the review (rulings F1 to F3, N1, N2).
    ("M9 F1: a lens end named without the kept range reaching it", "capture-sweep.rs",
     ".filter(|f| range.is_some_and(|(_, hi)| f64::from(*f) - hi <= end_reach()))",
     ".filter(|_| true)"),
    ("M10 F2: a recorded end said as certain (wording)", "capture-measure.rs",
     "if ends.iter().flatten().all(|e| e.met) {",
     "if true {"),
    ("M11 F2: a recorded end taken as met", "capture-sweep.rs",
     "met: met.1 == Some(f),",
     "met: true,"),
    ("M12 F3: the survey starts at the near end", "capture-measure.rs",
     "(travel.0.saturating_add(approach).min(travel.1), travel.1)",
     "(travel.0, travel.1)"),
    ("M13 F3: Use offers a Start at the near end", "capture-plan.rs",
     "let lo = t.near.map_or(lo, |n| lo.max(n.saturating_add(approach)));",
     "let lo = t.near.map_or(lo, |_| lo);"),
    ("M14 N1: no cap on added windows", "capture-sweep.rs",
     "if extended >= MAX_EXTENSIONS {",
     "if extended >= usize::MAX {"),
    # After rig day 10 (the sample's rule, R1 to R6). M15 of the round before (rungs from older runs) is gone
    # with the rule it tested.
    ("M16 R1: a test shot or proof plane taken as a sample", "capture-client.rs",
     "if manifest[\"capture_kind\"] != \"plan\" {",
     "if manifest[\"capture_kind\"] == \"never\" {"),
    ("M17 R1: a sample of another ISO", "capture-plan.rs",
     ".find(|p| p.model == model && p.iso == Some(iso))?;",
     ".find(|p| p.model == model && (p.iso == Some(iso) || iso > 0))?;"),
    ("M18 R3: no margin for an exposure never stored", "capture-plan.rs",
     "pub(crate) const UNSTORED_MARGIN: f64 = 1.05;",
     "pub(crate) const UNSTORED_MARGIN: f64 = 1.0;"),
    ("M19 R5: not held under the host's bound", "capture-plan.rs",
     "Some(host_bound(s, all).map_or(total, |b| total.min(b)))",
     "Some(total)"),
    ("M20 R6: the camera's worst case back as the expected figure", "capture-plan.rs",
     "        let base = s.host.exposure.as_ref().and_then(|e| e.shutter);\n        expected_stack_bytes(s, planes, base)\n",
     "        let base = s.host.exposure.as_ref().and_then(|e| e.shutter);\n        expected_stack_bytes(s, planes, base).or_else(|| worst_bytes(s, stack_raw_count(s, planes)))\n"),
    ("M21 R1: fewer than eight RAWs taken as a sample", "capture-client.rs",
     "if each.len() < SAMPLE_MIN_RAWS {",
     "if each.len() < 1 {"),
]


def main():
    rows = []
    for i, (name, file, old, new) in enumerate(MUTATIONS, 1):
        path = SRC / file
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        if "\r\n" in text:
            old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
        n = text.count(old)
        if n != 1:
            rows.append((name, "snippet found %d times: not run" % n, -1, []))
            continue
        log = LOGS / ("mutate-%d.log" % i)
        try:
            path.write_bytes(text.replace(old, new).encode("utf-8"))
            r = subprocess.run(
                ["pwsh", "-NoProfile", "-File", CARGO, "-Log", str(log),
                 "-Cmd", "test --locked -p strehl-ui closeup_"],
                capture_output=True, text=True)
            code = r.returncode
        finally:
            path.write_bytes(raw)
        assert path.read_bytes() == raw, "restore failed: " + file
        body = log.read_text(encoding="utf-8", errors="replace")
        failed = re.findall(r"^test (\S+) \.\.\. FAILED", body, re.M)
        compiled = "Compiling strehl-ui" in body
        rows.append((name, "compiled" if compiled else "NOT COMPILED", code, failed))
    for name, how, code, failed in rows:
        print("%s | %s | exit %s | failed: %s" % (name, how, code,
              ", ".join(f.split("::")[-1] for f in failed) or "none"))


if __name__ == "__main__":
    main()
