"""Round four. mine_env4.py on|dry|names: this round's own checks, each taken out by MUTANT=<name>, in one build of mut-src."""
import pathlib, re, sys
W = pathlib.Path(r'G:\strehl-work\tb-review-history-on\mut-src'); E = 'crates/strehl-edit/src/'
m = lambda n: f'crate::mutant("{n}")'
S, H, D, N, Y = E+'history-spare.rs', E+'history.rs', E+'history-mend.rs', E+'history-render.rs', E+'history-layer.rs'
M = [
 (E+'lib.rs', None, '\npub fn mutant(name: &str) -> bool {\n    std::env::var("MUTANT").is_ok_and(|m| m == name)\n}\n'),
 (E+'history-spare-tests.rs', None, '\n' + open(r'G:\strehl-work\tb-review-history-on\probes\r4-probe.rs', encoding='utf-8').read()),
 (D, 'if at == text.len() || begins(at) || own_check(&text[..at]).is_some() {', f'if at == text.len() || (begins(at) && !{m("d-begins")}) || (own_check(&text[..at]).is_some() && !{m("d-ends")}) {{'),
 (D, 'if line.n != n || line.prev != follows || (last && after != Some(&link(line, text))) {', f'if line.n != n || (line.prev != follows && !{m("d-follows")}) || (last && !{m("d-last")} && after != Some(&link(line, text))) {{'),
 (D, 'if line.n != n || leads.as_ref() != Some(&link(line, text)) || first {', f'if line.n != n || (leads.as_ref() != Some(&link(line, text)) && !{m("d-leads")}) || (first && !{m("d-first")}) {{'),
 (D, '!goes_on(l, t) && goes_on(&line, text)', f'!{m("d-goes-on")} && !goes_on(l, t) && goes_on(&line, text)'),
 (D, 'l.starts_with(text) && !(second && l.len() == text.len())', f'l.starts_with(text) && ({m("d-same-length")} || !(second && l.len() == text.len()))'),
 (D, 'if !second && from < n {', f'if !{m("d-gone-words")} && !second && from < n {{'),
 (D, '&& act_of(p).is_none_or(|act| line.is(act))', f'&& ({m("d-another-act")} || act_of(p).is_none_or(|act| line.is(act)))'),
 (D, 'None => halves.iter().any(|h| line.windows(half).any(|w| w == *h)),', f'None => !{m("d-halves")} && halves.iter().any(|h| line.windows(half).any(|w| w == *h)),'),
 (D, '.any(|p| as_written(p) && whole_line(p).is_none()),', f'.any(|p| !{m("d-newer")} && as_written(p) && whole_line(p).is_none()),'),
 (D, 'if self.base.is_none() && !self.has_its_beginning(&bytes()) {', f'if self.base.is_none() && ({m("d-line-0")} || !self.has_its_beginning(&bytes())) {{'),
 (H, 'word.iter().any(|w| l.why.starts_with(w))', f'word.iter().any(|w| l.why.starts_with(w) && !(*w == spare::GONE && {m("h-gone-stays")}) && !(*w == render::NOT_ALONG && {m("h-not-along-stays")}))'),
 (H, 'if line.why.starts_with(spare::GONE) {', f'if line.why.starts_with(spare::GONE) && !{m("h-broken-off")} {{'),
 (H, 'false => format!("{why}. {NOT_ALL}{}", told.join("; ")),', f'false if {m("h-not-all")} => why.to_owned(),\n            false => format!("{{why}}. {{NOT_ALL}}{{}}", told.join("; ")),'),
 (N, 'let _ = std::fs::remove_file(folder.join(file));', f'if !{m("n-files")} {{ let _ = std::fs::remove_file(folder.join(file)); }}'),
 (N, 'settings.layers.clear();', f'if !{m("n-layers")} {{ settings.layers.clear(); }}'),
 (Y, 'if let Some((_, what)) = place.and_then(|l| l.why.split_once(NOT_ALL)) {', f'if let Some((_, what)) = place.filter(|_| !{m("y-for-good")}).and_then(|l| l.why.split_once(NOT_ALL)) {{'),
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
