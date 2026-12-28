"""Put every cure behind RV_MUT=<name>, so that one build can take each out in turn. Undone by git checkout."""
import pathlib, sys
R = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-engine-recipe/crates/strehl-cli/src')
def sub(f, a, b, n=1):
    p = R / f; t = p.read_bytes().decode('utf-8'); crlf = '\r\n' in t; t = t.replace('\r\n', '\n')
    assert t.count(a) == n, (f, a, t.count(a)); t = t.replace(a, b)
    p.write_bytes((t.replace('\n', '\r\n') if crlf else t).encode('utf-8'))
F = 'merge_cmd/restore-from.rs'; W = 'merge_cmd/window-finish.rs'; O = 'merge_cmd/optical-restore.rs'; Q = 'recipe-run.rs'
sub(F, 'fn named() -> Option<PathBuf> {', 'pub(crate) fn rv(n: &str) -> bool { std::env::var("RV_MUT").is_ok_and(|v| v == n) }\n\nfn named() -> Option<PathBuf> {')
rv = 'crate::merge_cmd::restore_from::rv'
sub(Q, 'if recipe.format != FORMAT {', f'if recipe.format != FORMAT && !{rv}("format") {{')
sub(Q, 'switches::known(key).context("in [merge.why]")?;', f'if !{rv}("why") {{ switches::known(key).context("in [merge.why]")?; }}')
sub(Q, 'let mut left: Vec<String> = self', f'if {rv}("steps") {{ return None; }}\n        let mut left: Vec<String> = self')
sub(F, '    match theirs {', '    if rv("stack") { return Ok(()); }\n    match theirs {')
sub(F, 'if stem.ends_with(".partial") {', 'if stem.ends_with(".partial") && !rv("partial") {')
sub(F, 'fn refuse_idle() -> Result<()> {', 'fn refuse_idle() -> Result<()> {\n    if rv("idle") { return Ok(()); }')
sub(F, '    if named().is_none() {', '    if named().is_none() || rv("acts") {')
sub(F, 'pub(crate) fn preflight(stack: &Path) -> Result<()> {', 'pub(crate) fn preflight(stack: &Path) -> Result<()> {\n    if rv("preflight") { return Ok(()); }')
sub(O, 'given: taken.map(|t| Outcome::Kernels(t.kernels)),', 'given: taken.filter(|_| !restore_from::rv("given")).map(|t| Outcome::Kernels(t.kernels)),')
sub(W, 'if let Some(file) = beside.as_deref().filter(|f| !restored && f.is_file()) {', 'if let Some(file) = beside.as_deref().filter(|f| !restored && f.is_file() && !restore_from::rv("old")) {')
sub(W, '    if let Some(file) = beside {\n', '    if let Some(file) = beside.filter(|_| !restore_from::rv("write")) {\n')
sub(W, 'record.restoration = Outcome::Kernels(taken.kernels);', 'if !restore_from::rv("window") { record.restoration = Outcome::Kernels(taken.kernels); }')
sub('merge_cmd/window.rs', 'recipe.remove(restore_from::ENV);', 'if !restore_from::rv("filled") { recipe.remove(restore_from::ENV); }')
