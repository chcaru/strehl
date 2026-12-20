"""Review prototype: STREHL_REVIEW_AUTO_MIN overrides AUTO_MIN_CLIPPED in auto_choice (unset: 256, the head).

  python -I patch-threshold.py apply|revert
"""
import pathlib
import sys

F = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-review-pinned-auto\crates\strehl-cli\src\highlight-fusion.rs')
OLD = """pub(crate) fn auto_choice(clipped: usize) -> PinnedHue {
    if clipped >= AUTO_MIN_CLIPPED {"""
NEW = """pub(crate) fn auto_choice(clipped: usize) -> PinnedHue {
    // Review prototype (qf-review-pinned-auto): the threshold from the environment.
    let min = std::env::var("STREHL_REVIEW_AUTO_MIN")
        .ok()
        .and_then(|v| v.trim().parse::<usize>().ok())
        .unwrap_or(AUTO_MIN_CLIPPED);
    if clipped >= min {"""
t = F.read_text(encoding='utf-8')
if sys.argv[1] == 'apply':
    assert t.count(OLD) == 1, 'anchor not found once'
    F.write_text(t.replace(OLD, NEW), encoding='utf-8')
else:
    assert t.count(NEW) == 1, 'patch not found once'
    F.write_text(t.replace(NEW, OLD), encoding='utf-8')
print(sys.argv[1], 'done')
