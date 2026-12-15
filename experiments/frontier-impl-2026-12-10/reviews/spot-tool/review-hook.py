"""Review of lane spot-tool, round 6: a review-only hook so the control helper can press Start while a
stack renders (the agent's `start_stack` refuses then; the owner's Start shortcut does not). Applied to a
scratch build only, never committed to the crates; restore with `git checkout -- crates/strehl-ui/src/app-agent.rs`.

With STREHL_REVIEW_QUEUE_START set, `start_stack` during a render calls the app's own `start_render`,
which is exactly what the Start shortcut does (`queue_while_running`), and replies with the status line.

usage: python -I review-hook.py WORKTREE
"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "crates" / "strehl-ui" / "src" / "app-agent.rs"
text = path.read_text(encoding="utf-8")
old = """            StartStack {} => {
                anyhow::ensure!("""
new = """            StartStack {} => {
                if self.job.is_some() && std::env::var_os("STREHL_REVIEW_QUEUE_START").is_some() {
                    self.start_render();
                    return Ok(json!({"state":"start_while_running","status":self.status}));
                }
                anyhow::ensure!("""
assert text.count(old) == 1
path.write_text(text.replace(old, new), encoding="utf-8", newline="")
print("patched", path)
