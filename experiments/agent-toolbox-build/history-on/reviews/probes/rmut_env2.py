"""python rmut_env.py on : each Rust cure can be taken out by MUTANT=<name>, one build for all. off : as it was."""
import pathlib, re, sys
W = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-history-on')
K = pathlib.Path(r'G:\strehl-work\tb-history-on\local\kept'); K.mkdir(exist_ok=True)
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
 (E+'history.rs', 'let old_way = !self.as_before\n', f'let old_way = !{m("old-way-words")} && (!self.as_before || {m("old-way-off")})\n'),
 (E+'history.rs', '.filter(|c| c.at != RELIEF_BARE) {', f'.filter(|c| {m("still")} || c.at != RELIEF_BARE) {{'),
 (E+'history.rs', '            file.set_len(0)?;\n', f'            if !{m("take-back")} {{ file.set_len(0)?; }}\n'),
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
 (U+'edit-history.rs', 'false => Opened::Without(why, history.can_shut_out()),', f'false => Opened::Without(why, history.can_shut_out() && !{u("way-at-opening")}),'),
 (U+'edit-history.rs', 'false if history.can_shut_out() => Way::ShutOut,', f'false if history.can_shut_out() && !{u("way-open-window")} => Way::ShutOut,'),
 (U+'edit-history.rs', 'if word == Word::ShutOut {', f'if word == Word::ShutOut && !{u("word")} {{'),
 (U+'edit-history.rs', 'self.note = start.note.clone().or(self.note.take());', f'if !{u("note")} {{\n            self.note = start.note.clone().or(self.note.take());\n        }}'),
 (U+'app-agent.rs', 'recipe.relief_bare = self.editor.recipe.relief_bare;', f'recipe.relief_bare = self.editor.recipe.relief_bare && !{u("agent-keeps-bare")};'),
 (U+'app-develop-history.rs', 'false if damaged => &[SHUT_OUT],', f'false if damaged && !{u("button")} => &[SHUT_OUT],'),
 (E+'history-mend.rs', 'for _ in 0..8 {', f'for _ in 0..if {m("my-once")} {{ 1 }} else {{ 8 }} {{'),
 (E+'history-mend.rs', '        damage.dedup_by_key(|d| d.range.start);', f'        if !{m("my-dedup")} {{ damage.dedup_by_key(|d| d.range.start); }}'),
 (E+'history-mend.rs', '            sane(&stub)?;\n            out', f'            if {m("my-chain")} {{ stub.stood = String::new(); }}\n            sane(&stub)?;\n            out'),
 (E+'history-mend.rs', '            layers.retain(|l| !here', f'            layers.retain(|l| {m("my-twice")} || !here'),
 (E+'history-mend.rs', 'if !more.is_empty() && bytes.last()', f'if !{m("my-line-end")} && ({m("half-line-end")} || !more.is_empty()) && bytes.last()'),
 (E+'history-mend.rs', '            newer: as_written(text) ||', f'            newer: (as_written(text) && !{m("my-newer-whole")}) ||'),
 (E+'relief.rs', '    bare.key_areas.clear();', f'    if !{m("my-keep-areas")} {{ bare.key_areas.clear(); }}'),
 (E+'relief.rs', '    bare.ground_spots.clear();', f'    if !{m("my-keep-dust")} {{ bare.ground_spots.clear(); }}'),
 (E+'relief.rs', '    bare.spatial.retain(', f'    if !{m("my-keep-spatial")} {{ bare.spatial.retain('),
 (E+'relief.rs', '|s| s.target_region.is_none());', '|s| s.target_region.is_none()); }'),
 (E+'history-settings.rs', 'recipe.relief_bare &= recipe.relief != 0.0;', f'recipe.relief_bare &= recipe.relief != 0.0 || {m("my-tidy")};'),
 (U+'edit-recovery.rs', 'load_relief(&entry.path())?.give(&mut record.recipe);', f'load_relief(&entry.path())?.give(&mut record.recipe);\n                if {u("my-recovery")} {{ record.recipe.relief_bare = false; }}'),
 (U+'photo-history.rs', '?.give(&mut recipe);', f'?.give(&mut recipe);\n    if {u("my-version")} {{ recipe.relief_bare = false; }}'),
 (U+'edit-history.rs', '                self.history.can_shut_out = way == Way::ShutOut;', f'                self.history.can_shut_out = way == Way::ShutOut || {u("my-any-way")};'),
 (U+'edit-workspace.rs', '            (file.relief, file.bare) = (relief.relief, relief.bare);', f'            (file.relief, file.bare) = (relief.relief, relief.bare && !{u("my-carry")});'),
 # round two's own
 (E+'history-spare.rs', 'Spare::HasMore(whole, gone) => {', f'Spare::HasMore(whole, gone) if !{m("spare-read")} => {{'),
 (E+'history-spare.rs', 'Spare::HasMore(whole, gone) => (', f'Spare::HasMore(whole, gone) if !{m("spare-back")} => ('),
 (E+'history-spare.rs', 'Spare::Apart(Some(gone)) if !self.as_before =>', f'Spare::Apart(Some(gone)) if !{m("spare-aside")} && (!self.as_before || {m("spare-aside-off")}) =>'),
 (E+'history-spare.rs', 'if history.closed.is_none() {', f'if history.closed.is_none() && !{m("spare-apart-said")} {{'),
 (E+'history-spare.rs', '.closed.is_some() {', f'.closed.is_some() && !{m("spare-damage-first")} {{'),
 (E+'history-spare.rs', 'Spare::None if self.as_before => return', f'Spare::None if self.as_before && !{m("spare-off")} => return'),
 (E+'history-spare.rs', 'first.len() - zeros]', f'first.len() - if {m("spare-zeros")} {{ 0 }} else {{ zeros }}]'),
 (E+'history-spare.rs', 'has.extend(cut.map(|l| l.stood));', f'if !{m("spare-stood")} {{ has.extend(cut.map(|l| l.stood)); }}'),
 (E+'history-spare.rs', '(before.is_none_or(', f'({m("spare-neighbours")} || before.is_none_or('),
 (E+'history-spare.rs', '.filter(|l| l.by == word)', f'.filter(|l| l.by == word && !{m("spare-word")})'),
 (E+'history-spare.rs', 'since.take_while(|l| l.by', f'since.take_while(|l| {m("spare-until")} || l.by'),
 (E+'history-spare.rs', 'first[from..len] == end', f'({m("spare-end")} || first[from..len] == end)'),
 (E+'history-spare.rs', 'self.copy_to_the_spare(now);\n        Ok(aside)', f'if !{m("spare-mended")} {{ self.copy_to_the_spare(now); }}\n        Ok(aside)'),
 (E+'history.rs', 'self.copy_to_the_spare(&now);', f'if !{m("spare-each-line")} {{ self.copy_to_the_spare(&now); }}'),
 (E+'history.rs', 'line.why = why.into();\n', f'if !{m("along-said")} {{ line.why = why.into(); }}\n'),
 (E+'history.rs', '            let _ = std::fs::remove_file(history_spare_path(edits));', f'            if !{m("take-back-spare")} {{ let _ = std::fs::remove_file(history_spare_path(edits)); }}'),
 (E+'history.rs', 'if let Spare::HasMore(whole, _) = Spare::of(&self.edits, &bytes) {', f'if let (false, Spare::HasMore(whole, _)) = ({m("copy-short")}, Spare::of(&self.edits, &bytes)) {{'),
 (E+'history.rs', '        // Under the lock: a writer', f'        if {m("reader-lock")} {{ if let Some(f) = &file {{ let _ = f.unlock(); }} }}\n        // Under the lock: a writer'),
 (E+'history-mend.rs', 'number.and_then(|n| Some((n, self.whole', f'number.filter(|_| !{m("put-back")}).and_then(|n| Some((n, self.whole'),
 (E+'history-mend.rs', 'if done.lines.is_empty() && !done.put_back.is_empty() {', f'if !{m("piece-said")} && done.lines.is_empty() && !done.put_back.is_empty() {{'),
 (E+'history-mend.rs', '                && number.is_none()\n', f'                && number.is_none() && !{m("piece-whole")}\n'),
 (E+'history-layer.rs', 'if self.as_before || found.layers.is_empty() {', f'if (self.as_before && !{m("unlaid-off")}) || {m("unlaid")} || found.layers.is_empty() {{'),
 (E+'history-layer.rs', '.filter(|l| !known.contains(', f'.filter(|l| {m("unlaid-known")} || !known.contains('),
 (E+'history-layer.rs', 'let last = last.max(self.new_render_from().unwrap_or_default());', f'let last = last.max(self.new_render_from().filter(|_| !{m("render-layers-earlier")}).unwrap_or_default());'),
 (E+'history-layer.rs', '|| w.starts_with(render::NOT_ALONG)', f'|| (!{m("not-along-said")} && w.starts_with(render::NOT_ALONG))'),
 (E+'history-render.rs', 'let lines = match layers.is_empty() {', f'let lines = match layers.is_empty() || {m("render-layers-off")} {{'),
 (E+'history-render.rs', 'copy.step(&by, &asked.numbered(), &say)?;', f'if !{m("render-settings")} {{ copy.step(&by, &asked.numbered(), &say)?; }}'),
 (E+'history-render.rs', '        copy.saved()\n', f'        if {m("render-saved")} {{ return Ok(()); }}\n        copy.saved()\n'),
 (E+'history-render.rs', 'let _ = std::fs::remove_file(half);', f'if !{m("render-half")} {{ let _ = std::fs::remove_file(half); }}'),
 (E+'history-render.rs', '!why.is::<HasOne>(),', f'{m("render-own")} || !why.is::<HasOne>(),'),
 (U+'edit-history.rs', 'match shut.lines.is_empty() && !shut', f'match !{u("whole-again")} && shut.lines.is_empty() && !shut'),
 (U+'edit-history.rs', '|| h.lost_its_end()', f'|| (h.lost_its_end() && !{u("lost-end-told")})'),
 (U+'edit-history.rs', 'file.is_some() || self.history.is_some(),', f'file.is_some() || (self.history.is_some() && !{u("gone-file")}),'),
 (U+'edit-history.rs', 'self.look_again = true;', f'self.look_again = !{u("look-as-it-was")}; if !self.look_again {{ self.file = None; }}'),
    (E+'history-mend.rs', '        self.as_before = as_before;', f'        self.as_before = as_before && !{m("off-mend")};'),
   (U+'jobs.rs', 'let Some(photo) = &request.history_of else', f'let Some(photo) = request.history_of.as_ref().filter(|_| !{u("render-history")}) else'),
 (U+'app.rs', 'photo.filter(|_| self.editor.history.on)', f'photo.filter(|_| (self.editor.history.on || {u("start-off")}) && !{u("start-history")})'),
 (U+'app-activities.rs', 'photo.clone().filter(|_| self.editor.history.on)', f'photo.clone().filter(|_| self.editor.history.on && !{u("queue-history")})'),
 (U+'app-develop.rs', 'photo.filter(|_| self.editor.history.on)', f'photo.filter(|_| self.editor.history.on && !{u("repair-history")})'),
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
