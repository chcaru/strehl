"""The three patches of this review, made by hand in the engine's own source.

in-source.py <worktree> <slack|tame|burt|sharp-both|none>

Written apart from the patch files and not through the prototype's joiner: the
new helper goes where a person would put it, the edits are single lines. `none`
gives the shader and the processor's fold back as Git has them. `sharp-both`
changes the PROCESSOR's fold too: the check of the quick build needs a change
there. Nothing this writes is ever committed.
"""
import subprocess, sys
from pathlib import Path

root, what = Path(sys.argv[1]), sys.argv[2]
WGSL = "crates/strehl-gpu/src/fold.wgsl"
RUST = "crates/strehl-core/src/pyramid.rs"

EDITS = {
    "slack": [(WGSL, """    if (v < lo) { v = lo; }
    if (v > hi) { v = hi; }
    work[p.a.x + i] = v;""", """    let room = 0.03125 * (hi - lo);
    if (v < lo - room) { v = lo - room; }
    if (v > hi + room) { v = hi + room; }
    work[p.a.x + i] = v;""")],
    "tame": [
        (WGSL, "// accumulate_level, soft-power: a = (weight, den, n,",
         """fn bent(l: f32) -> f32 {
    return div(l, 1.0 + abs(l) / 1500.0);
}

// accumulate_level, soft-power: a = (weight, den, n,"""),
        (WGSL, "acc_ld(p.c[c] + i) + w * div(l, 65536.0));", "acc_ld(p.c[c] + i) + w * div(bent(l), 65536.0));"),
        (WGSL, """    if (pw == 1.0) { return r; }
    if (pw == 2.0) { return r * r; }
    let ls = ln_screen(r);""", "    let ls = ln_screen(r);"),
        (WGSL, "let z = clamp80(pw * l);", "let z = clamp80((1.25 * pw) * l);"),
    ],
    "burt": [
        (WGSL, "const K0: f32 = 0.0625;", "const K0: f32 = 0.05;"),
        (WGSL, "const K2: f32 = 0.375;", "const K2: f32 = 0.4;"),
    ],
    "sharp-both": [
        (RUST, """for the lower bound.
        weight_exp((p * weight_ln(r))""", """for the lower bound.
        weight_exp((1.25 * p * weight_ln(r))"""),
        (RUST, "*num += *w * (*lv / SOFT_NUMERATOR_SCALE);",
         "*num += *w * (*lv / (1.0 + lv.abs() / 1500.0) / SOFT_NUMERATOR_SCALE);"),
    ],
    "none": [],
}

subprocess.run(["git", "-C", str(root), "checkout", "--", WGSL, RUST], check=True)
for name, old, new in EDITS[what]:
    path = root / name
    text = path.read_bytes().decode()
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    if text.count(old) != 1:
        sys.exit(f"{what}: {name} holds {text.count(old)} times: {old[:60]!r}")
    text = text.replace(old, new)
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode())
for name in (WGSL, RUST):
    (root / name).touch()
print(subprocess.run(["git", "-C", str(root), "diff", "--stat", "--", "crates"],
                     capture_output=True, text=True, check=True).stdout or "as Git has it")
