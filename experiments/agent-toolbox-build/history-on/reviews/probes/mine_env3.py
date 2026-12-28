"""Round three. mine_env3.py on|dry|names edit|ui: the seven checks that got a test, and this round's own words, in one build (MUTANT=<name>)."""
import pathlib, re, sys
W = pathlib.Path(r'G:\strehl-work\tb-review-history-on\mut-src'); E, U = 'crates/strehl-edit/src/', 'crates/strehl-ui/src/'
m = lambda n: f'crate::mutant("{n}")'
u = lambda n: f'strehl_edit::mutant("{n}")'
S, H, D = E+'history-spare.rs', E+'history.rs', E+'history-mend.rs'
M = [
 (E+'lib.rs', None, '\npub fn mutant(name: &str) -> bool {\n    std::env::var("MUTANT").is_ok_and(|m| m == name)\n}\n'),
 # the seven
 (S, 'before.is_none_or(|b| b == line.prev)', f'({m("7-before")} || before.is_none_or(|b| b == line.prev))'),
 (S, 'after.is_none_or(|l| l.prev == line.check)', f'({m("7-after")} || after.is_none_or(|l| l.prev == line.check))'),
 (S, 'Self::HasMore(second[..end].to_vec(), told(&more))', f'Self::HasMore(second[..if {m("7-half-line")} {{ second.len() }} else {{ end }}].to_vec(), told(&more))'),
 (S, 'if bytes.last().is_some_and(|b| *b != b\'\\n\') {', f'if !{m("7-no-line-end")} && bytes.last().is_some_and(|b| *b != b\'\\n\') {{'),
 (S, '.and_then(|()| file.set_len(bytes.len() as u64))', f'.and_then(|()| if {m("7-zeros")} {{ Ok(()) }} else {{ file.set_len(bytes.len() as u64) }})'),
 (H, 'if file.is_none() && history.short && history.path.exists() {', f'if !{m("7-begun-between")} && file.is_none() && history.short && history.path.exists() {{'),
 (U+'jobs.rs', '&& let Ok(mut log) = OpenOptions', f'&& !{u("7-render-log")}\n        && let Ok(mut log) = OpenOptions'),
 # this round's own
 (D, 'piece.len() < l.len() && l.starts_with(piece)', f'(piece.len() < l.len() || {m("p-shorter")}) && (l.starts_with(piece) || {m("p-begins")})'),
 (D, 'own_check(l).as_deref() == Some(check) && as_written(l)', f'({m("p-counts")} || own_check(l).as_deref() == Some(check)) && as_written(l)'),
 (D, 'true => format!("a second {called} was shut out"),', f'true if !{m("p-second-word")} => format!("a second {{called}} was shut out"),\n                true => format!("{{called}} was damaged and is shut out"),'),
 (S, 'Some(0) if there(&history_spare_path(edits)).is_none() => return None,', f'Some(0) if !{m("g-refused-first")} && there(&history_spare_path(edits)).is_none() => return None,'),
 (S, 'Some(1..) => return None,', f'Some(1..) if !{m("g-has-one")} => return None,'),
 (S, 'is_ok_and(|mut f| f.next().is_some())', f'is_ok_and(|mut f| f.next().is_some() && !{m("g-pixels")})'),
 (S, '.filter(|n| begins.iter().any(|b| n.starts_with(b)))', f'.filter(|n| begins.iter().any(|b| n.starts_with(b) && !(b.contains("damaged") && {m("g-damaged")}) && !(b.contains("spare") && {m("g-spare")})))'),
 (E+'history-layer.rs', 'begins.iter().any(|b| w.starts_with(b))', f'begins.iter().any(|b| w.starts_with(b) && !(*b == spare::GONE && {m("g-for-good")}))'),
 (H, 'history_is_gone(edits).filter(|_| !as_before)', f'history_is_gone(edits).filter(|_| (!as_before || {m("g-begin-off")}) && !{m("g-begin")})'),
 (E+'history-door.rs', 'history_is_gone(edits).filter(|_| !as_before)', f'history_is_gone(edits).filter(|_| (!as_before || {m("g-door-off")}) && !{m("g-door")})'),
 (E+'history-door.rs', 'no_history(&ask.edits, !switched_on)', f'no_history(&ask.edits, !switched_on && !{m("g-ask-off")})'),
 (U+'edit-history.rs', 'start.note = strehl_edit::history::history_is_gone(edits);', f'start.note = strehl_edit::history::history_is_gone(edits).filter(|_| !{u("g-window")});'),
 (U+'edit-history.rs', 'picture.shut_out.or(start.note)', f'picture.shut_out.or(start.note.take().filter(|_| !{u("g-window-kept")}))'),
]
def names(p): return list(dict.fromkeys(x for f, o, n in M if o and f.startswith(E if p == 'edit' else U) for x in re.findall(r'mutant\("([\w-]+)"\)', n)))
if sys.argv[1] == 'names': print(*names(sys.argv[2])); sys.exit()
T, wrong = {}, 0
for f, o, n in M:
    t = T.setdefault(f, (W / f).read_bytes().decode().replace('\r\n', '\n'))
    if o and t.count(o) != 1: print('CANNOT', f, o, t.count(o)); wrong += 1; continue
    T[f] = t + n if o is None else t.replace(o, n)
if wrong or sys.argv[1] == 'dry': sys.exit(bool(wrong))
for f, t in T.items(): (W / f).write_bytes(t.encode())
print('on', len(M))
