"""Round two. mine_env2.py on|dry|names edit|ui|mine: the author's removals (his table) and new ones of my own, in one build."""
import pathlib, re, sys, random
src = open(r'G:\strehl-work\tb-review-history-on\probes\rmut_env2.py', encoding='utf-8').read().split("text = lambda f:")[0]
src = src.replace(r"C:\strehl-scratch\impl\wt\tb-history-on", r"G:\strehl-work\tb-review-history-on\mut-src").replace(r"K = pathlib.Path(r'G:\strehl-work\tb-history-on\local\kept'); K.mkdir(exist_ok=True)", '')
exec(src)
S, H, Q = E+'history-spare.rs', E+'history.rs', E+'history-render.rs'
MINE = [
 (H, '.create(self.short) //', f'.create(self.short && !{m("n-create")}) //'),
 (S, 'after.is_none_or(|l| l.prev == line.check)', f'({m("n-after")} || after.is_none_or(|l| l.prev == line.check))'),
 (S, 'before.is_none_or(|b| b == line.prev)', f'({m("n-before")} || before.is_none_or(|b| b == line.prev))'),
 (S, 'let holds = lines.iter()', f'let holds = !{m("n-hold-word")} && lines.iter()'),
 (Q, 'shown: Some(copy.steps_on(0)),', f'shown: Some(copy.steps_on(0)).filter(|_| !{m("n-shown")}),'),
 (S, '.and_then(|()| file.set_len(bytes.len() as u64))', f'.and_then(|()| if {m("n-setlen")} {{ Ok(()) }} else {{ file.set_len(bytes.len() as u64) }})'),
 (S, 'Self::HasMore(second[..end].to_vec(), told(&more))', f'Self::HasMore(second[..if {m("n-half-spare")} {{ second.len() }} else {{ end }}].to_vec(), told(&more))'),
 (S, 'Spare::Apart(Some(_)) => Some(self.put_aside()?),', f'Spare::Apart(Some(_)) if !{m("n-mend-aside")} => Some(self.put_aside()?),'),
 (E+'history-door.rs', 'history.as_before = !switched_on;', f'history.as_before = !switched_on && !{m("n-door-off")};'),
 (E+'history-door.rs', 'History::begin_as(&ask.edits, &begin, !switched_on, "")', f'History::begin_as(&ask.edits, &begin, !switched_on && !{m("n-begin-off")}, "")'),
 (S, 'let Some(line) = whole_line(text.trim_ascii()) else {', f'let Some(line) = whole_line(text.trim_ascii()).filter(|l| !{m("n-line-chain")} || l.n > 0) else {{'),
 (S, 'if bytes.last().is_some_and(|b| *b != b\'\\n\') {', f'if !{m("n-glue")} && bytes.last().is_some_and(|b| *b != b\'\\n\') {{'),
 (H, 'if file.is_none() && history.short && path.exists() {', f'if !{m("n-reopen")} && file.is_none() && history.short && path.exists() {{'),
 (S, 'Spare::HasMore(..) | Spare::Apart(Some(_)) => return,', f'Spare::HasMore(..) | Spare::Apart(Some(_)) if !{m("n-overwrite")} => return,\n            Spare::HasMore(..) | Spare::Apart(Some(_)) => 0,'),
 (U+'jobs.rs', '&& let Ok(mut log) = OpenOptions', f'&& !{u("n-log")}\n        && let Ok(mut log) = OpenOptions'),
 (U+'app-develop.rs', 'full = RenderRequest {\n            history_of: self.keeps_a_history(),', f'full = RenderRequest {{\n            history_of: self.keeps_a_history().filter(|_| !{u("n-depth-full")}),'),
 (U+'app-develop.rs', '            RenderRequest {\n                history_of: self.keeps_a_history(),', f'            RenderRequest {{\n                history_of: self.keeps_a_history().filter(|_| !{u("n-depth-region")}),'),
 (U+'edit-history.rs', 'if (file == self.file && !again) ||', f'if (file == self.file && !(again && !{u("n-look-again")})) ||'),
]
REPEATED = 'gone-file my-version look-as-it-was spare-aside-off spare-damage-first spare-stood reader-lock copy-short piece-whole render-saved render-half off-mend'.split()
def names(T, p): return list(dict.fromkeys(x for f, o, n in T if o and (f.startswith(E) if p == 'edit' else f.startswith(U)) for x in re.findall(r'mutant\("([\w-]+)"\)', n)))
text = lambda f: (W / f).read_bytes().decode().replace('\r\n', '\n')
if sys.argv[1] == 'names':
    if sys.argv[2] == 'mine': print('edit', *names(MINE, 'edit')); print('ui', *names(MINE, 'ui'))
    else:
        old = [(k, n) for k in ('edit', 'ui') for n in names(M, k) if n not in REPEATED]; print(len(old), 'not repeated by the author')
        pick = sorted(random.Random(886).sample(old, 20)); print('edit', *(n for k, n in pick if k == 'edit')); print('ui', *(n for k, n in pick if k == 'ui'))
else:
    assert 'pub fn mutant' not in text(E+'lib.rs'); T = {}; wrong = 0
    for f, o, n in M + MINE:
        t = T.setdefault(f, text(f))
        if o and t.count(o) != 1: print('CANNOT', f, o, t.count(o)); wrong += 1; continue
        T[f] = t + n if o is None else t.replace(o, n)
    if wrong or sys.argv[1] == 'dry': sys.exit(bool(wrong))
    for f, t in T.items(): (W / f).write_bytes(t.encode())
    print('on', len(M), len(MINE))
