"""Round five. mine_env5.py on|dry|names: this round's own checks, each taken out by MUTANT=<name>, and the reader's probes, in one build of r5-hp."""
import pathlib, re, sys
Q = pathlib.Path(r'G:\strehl-work\tb-review-history-on'); W = Q / 'r5-hp'; E = 'crates/strehl-edit/src/'
m = lambda n: f'crate::mutant("{n}")'; T_ = lambda n: '\n' + (Q / 'probes' / n).read_text('utf-8')
S, H, D, Rd, N, L = E+'history-spare.rs', E+'history.rs', E+'history-mend.rs', E+'history-read.rs', E+'neighbourhood.rs', E+'layers.rs'
M = [
 (E+'lib.rs', None, '\npub fn mutant(name: &str) -> bool {\n    std::env::var("MUTANT").is_ok_and(|m| m == name)\n}\n'),
 (E+'layers-tests.rs', None, T_('r5-layers.rs')), (E+'history-tests.rs', None, T_('r5-lock.rs')),
 (N, 'let bare = stage.backdrop.is_some();', f'let bare = stage.backdrop.is_some() && !{m("n-no-cure")};'),
 (N, 'if !self.layers.covers(x, y) {\n                            *o', f'if !self.layers.covers(x, y) || {m("n-all-bare")} {{\n                            *o'),
 (N, 'let halo = self.key_halo() as i64;', f'let halo = self.key_halo() as i64 - i64::from({m("n-short-halo")});'),
 (N, 'if !self.layers.covers(x as u32, y as u32) {\n                    *k', f'if !{m("n-kept")} && !self.layers.covers(x as u32, y as u32) {{\n                    *k'),
 (L, 'Some(small) => small.pixels[(y * small.size[0] + x) as usize][3] > 0.0,', f'Some(small) => {m("l-small")} || small.pixels[(y * small.size[0] + x) as usize][3] > 0.0,'),
 (Rd, 'if parts_of(text).len() == 1\n', f'if ({m("r-parts")} || parts_of(text).len() == 1)\n'),
 (S, 'if !rest.is_empty() {', f'if !rest.is_empty() && !{m("s-rest")} {{'),
 (D, 'let (mut bytes, gone) = self.with_its_end(&was);', f'let (mut bytes, gone) = if {m("m-end")} {{ (was.clone(), None) }} else {{ self.with_its_end(&was) }};'),
 (H, 'now != was,', f'now != was && !{m("h-slow")},'),
 (H, 'locked(file, path)?;\n    file.lock_shared()', f'if !{m("h-readers")} {{ locked(file, path)?; }}\n    file.lock_shared()'),
 (H, '    match unsafe { UnlockFile(', f'    if {m("h-look")} {{ return Ok(()); }}\n    match unsafe {{ UnlockFile('),
]
if sys.argv[1] == 'names': print(*dict.fromkeys(x for f, o, n in M if o for x in re.findall(r'mutant\("([\w-]+)"\)', n))); sys.exit()
T, wrong = {}, 0
for f, o, n in M:
    t = T.setdefault(f, (W / f).read_bytes().decode().replace('\r\n', '\n'))
    if o and t.count(o) != 1: print('CANNOT', f, o, t.count(o)); wrong += 1; continue
    T[f] = t + n if o is None else t.replace(o, n)
if wrong or sys.argv[1] == 'dry': sys.exit(bool(wrong))
for f, t in T.items(): (W / f).write_bytes(t.encode())
print('on', len(M))
