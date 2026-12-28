"""python rmut_env.py on : each Rust cure can be taken out by MUTANT=<name>, one build for all. off : as it was."""
import pathlib, re, sys
W = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-history-on')
K = pathlib.Path(r'G:\strehl-work\tb-review-history-on\probes\kept'); K.mkdir(exist_ok=True)
E, U = 'crates/strehl-edit/src/', 'crates/strehl-ui/src/'
m = lambda n: f'crate::mutant("{n}")'
u = lambda n: f'strehl_edit::mutant("{n}")'
M = [
 (E+'lib.rs', None, '\npub fn mutant(name: &str) -> bool {\n    std::env::var("MUTANT").is_ok_and(|m| m == name)\n}\n'),
 (E+'relief.rs', '    if !recipe.relief_bare {\n        return Cow::Borrowed', f'    if !recipe.relief_bare || {m("measured")} {{\n        return Cow::Borrowed'),
 (E+'relief.rs', '        Self(match recipe.relief_bare {', f'        Self(match recipe.relief_bare && !{m("healed")} {{'),
 (E+'relief.rs', '    let before = |l: &&crate::Layer| l.curve', f'    let before = |l: &&crate::Layer| {m("field-key")} || l.curve'),
 (E+'relief.rs', 'file.bare = recipe.relief_bare && recipe.relief > 0.0;', f'file.bare = recipe.relief_bare && recipe.relief > 0.0 && !{m("file-of")};'),
 (E+'relief.rs', 'recipe.relief_bare = self.bare && self.relief > 0.0;', f'recipe.relief_bare = self.bare && self.relief > 0.0 && !{m("file-give")};'),
 (E+'history-settings.rs', 'let sets = !as_before && after', f'let sets = !{m("sets")} && (!as_before || {m("as-before")}) && after'),
 (E+'history-settings.rs', 'after.relief > 0.0 && (sets || was.relief_bare);', f'after.relief > 0.0 && (sets || (was.relief_bare && !{m("keeps-bare")}));'),
 (E+'history-settings.rs', 'if sets && !changes.iter()', f'if sets && !{m("says-each-time")} && !changes.iter()'),
 (E+'history.rs', 'line.needs = Some(match settings.relief_bare {', f'line.needs = Some(match settings.relief_bare && !{m("begin-needs")} {{'),
 (E+'history.rs', 'let old_way = old.relief', f'let old_way = !{m("old-way-words")} && old.relief'),
 (E+'history.rs', '.filter(|c| c.at != RELIEF_BARE) {', f'.filter(|c| {m("still")} || c.at != RELIEF_BARE) {{'),
 (E+'history.rs', '            file.set_len(0)?;\n        }\n        Ok(())', f'            if !{m("take-back")} {{\n                file.set_len(0)?;\n            }}\n        }}\n        Ok(())'),
 (E+'history.rs', 'matches!(&now.lines[..], [first] if first.is("begin"))', f'({m("take-back-all")} || matches!(&now.lines[..], [first] if first.is("begin")))'),
 (E+'history-place.rs', 'if before.relief > 0.0 && !before.relief_bare {', f'if before.relief > 0.0 && (!before.relief_bare || {m("reach")}) {{'),
 (E+'history-report.rs', '"cut" if !self.why.is_empty() =>', f'"cut" if !self.why.is_empty() && !{m("cut-words")} =>'),
 (E+'history-report.rs', '.filter(|c| alone ||', f'.filter(|c| {m("hidden-word")} || alone ||'),
 (E+'history-report.rs', 'let of = match recipe.relief_bare {', f'let of = match recipe.relief_bare && !{m("report-words")} {{'),
 (E+'export.rs', 'let of = match recipe.relief_bare {', f'let of = match recipe.relief_bare && !{m("tiff-words")} {{'),
 (E+'history-read.rs', '                if !as_written(text)\n', f'                if !{m("spoilt-do")} && !as_written(text)\n'),
 (E+'history-read.rs', '                    let wrong = if second', f'                    let wrong = if second && !{m("second-of-two")}'),
 (E+'history-mend.rs', '            by.kind == Hand::Person,', f'            by.kind == Hand::Person || {m("person-only")},'),
 (E+'history-mend.rs', 'if self.damage.iter().any(|d| d.newer) {', f'if !{m("newer")} && self.damage.iter().any(|d| d.newer) {{'),
 (E+'history-mend.rs', '        if self.base.is_none() {', f'        if !{m("line-0")} && self.base.is_none() {{'),
 (E+'history-mend.rs', '        if !off.is_empty() {', f'        if !off.is_empty() && !{m("layer-off")} {{'),
 (E+'history-mend.rs', '        if changes.is_empty()\n', f'        if {m("stood-step")} || changes.is_empty()\n'),
 (E+'history-mend.rs', '|| then.changes_but_layers(settings, n)?.is_empty()', f'|| (!{m("unsaved")} && then.changes_but_layers(settings, n)?.is_empty())'),
 (E+'history-mend.rs', '|| self.saved_after(settings)?.is_some()', f'|| (!{m("saved-after")} && self.saved_after(settings)?.is_some())'),
 (E+'history-mend.rs', '        if layers.is_empty() {\n            return;', f'        if layers.is_empty() || {m("lay-again")} {{\n            return;'),
 (E+'history-mend.rs', '        done.kept_as = self.keep_as_it_was(&was)?;', f'        if !{m("kept")} {{\n            done.kept_as = self.keep_as_it_was(&was)?;\n        }}'),
 (E+'history-mend.rs', '                Some("hold" | "limit") => format!', f'                Some("hold" | "limit") if !{m("hold-words")} => format!'),
 (U+'edit-workspace.rs', '!self.undo.is_empty() && !self.history.is_open();', f'!self.undo.is_empty() && (!self.history.is_open() || {u("can-undo")});'),
 (U+'edit-workspace.rs', '(!self.redo.is_empty() && !self.history.is_open())', f'(!self.redo.is_empty() && (!self.history.is_open() || {u("can-redo")}))'),
 (U+'edit-workspace.rs', '&& (file.relief, file.bare) == (relief.relief, relief.bare)', f'&& (file.relief, file.bare || {u("plan-relief")}) == (relief.relief, relief.bare || {u("plan-relief")})'),
 (U+'edit-history.rs', 'self.history.layers_allowed == Some(allow),', f'{u("r7")} || self.history.layers_allowed == Some(allow),'),
 (U+'edit-history.rs', 'true if !self.history.is_open() => format!(', f'true if !self.history.is_open() && !{u("r8")} => format!('),
 (U+'edit-history.rs', 'recipe.relief_bare |= now.relief_bare', f'recipe.relief_bare |= !{u("save-keeps-bare")} && now.relief_bare'),
 (U+'edit-history.rs', 'false => Opened::Without(why, history.can_shut_out()),', f'false => Opened::Without(why, history.can_shut_out() && !{u("way-at-opening")}),'),
 (U+'edit-history.rs', 'false if history.can_shut_out() => Way::ShutOut,', f'false if history.can_shut_out() && !{u("way-open-window")} => Way::ShutOut,'),
 (U+'edit-history.rs', 'if word == Word::ShutOut {', f'if word == Word::ShutOut && !{u("word")} {{'),
 (U+'edit-history.rs', 'self.note = start.note.clone().or(self.note.take());', f'if !{u("note")} {{\n            self.note = start.note.clone().or(self.note.take());\n        }}'),
 (U+'app-agent.rs', 'recipe.relief_bare = self.editor.recipe.relief_bare;', f'recipe.relief_bare = self.editor.recipe.relief_bare && !{u("agent-keeps-bare")};'),
 (U+'app-develop-history.rs', 'false if damaged => &[SHUT_OUT],', f'false if damaged && !{u("button")} => &[SHUT_OUT],'),
]
text = lambda f: (W / f).read_bytes().decode().replace('\r\n', '\n')
if sys.argv[1] == 'off':
    for f in list(K.iterdir()):
        (W / f.name.replace('#', '/')).write_bytes(f.read_bytes()); f.unlink(); print('back', f.name)
elif sys.argv[1] == 'names':
    print(*dict.fromkeys(x for f, o, n in M if o and f.startswith(E if sys.argv[2] == 'edit' else U) for x in re.findall(r'mutant\("([\w-]+)"\)', n)))
else:
    assert not list(K.iterdir()), 'already on'
    wrong = [(f, o, text(f).count(o)) for f, o, n in M if o and text(f).count(o) != 1]
    for x in wrong: print('CANNOT', x)
    if wrong or sys.argv[1] == 'dry': sys.exit(bool(wrong))
    for file, old, new in M:
        p = W / file; k = K / file.replace('/', '#')
        k.exists() or k.write_bytes(p.read_bytes())
        t = text(file)
        p.write_bytes((t + new if old is None else t.replace(old, new)).encode())
    print('on', len(M))
