"""python mine_env.py on|names edit|ui : the author's removals (his table, my tree) and my own, in one build. MUTANT=<name> takes one out."""
import pathlib, re, sys
src = open(r'G:\strehl-work\tb-review-history-on\probes\rmut_env.py', encoding='utf-8').read().split("text = lambda f:")[0]
src = src.replace(r"W = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-history-on')", r"W = pathlib.Path(r'G:\strehl-work\tb-review-history-on\mut-src')")
exec(src)
M = [x for x in M if 'save-keeps-bare' not in x[2]]
MINE = [
 (E+'history-mend.rs', 'for _ in 0..8 {', f'for _ in 0..if {m("my-once")} {{ 1 }} else {{ 8 }} {{'),
 (E+'history-mend.rs', '        damage.dedup_by_key(|d| d.range.start);', f'        if !{m("my-dedup")} {{ damage.dedup_by_key(|d| d.range.start); }}'),
 (E+'history-mend.rs', '            sane(&stub)?;\n            out', f'            if {m("my-chain")} {{ stub.stood = String::new(); }}\n            sane(&stub)?;\n            out'),
 (E+'history-mend.rs', '            layers.retain(|l| !here', f'            layers.retain(|l| {m("my-twice")} || !here'),
 (E+'history-mend.rs', '            if bytes.last().is_some_and(|b| *b != b\'\\n\') {', f'            if !{m("my-line-end")} && bytes.last().is_some_and(|b| *b != b\'\\n\') {{'),
 (E+'history-mend.rs', '            newer: as_written(text) ||', f'            newer: (as_written(text) && !{m("my-newer-whole")}) ||'),
 (E+'relief.rs', '    bare.key_areas.clear();', f'    if !{m("my-keep-areas")} {{ bare.key_areas.clear(); }}'),
 (E+'relief.rs', '    bare.ground_spots.clear();', f'    if !{m("my-keep-dust")} {{ bare.ground_spots.clear(); }}'),
 (E+'relief.rs', '    bare.spatial.retain(', f'    if !{m("my-keep-spatial")} {{ bare.spatial.retain('),
 (E+'relief.rs', '|s| s.target_region.is_none());', '|s| s.target_region.is_none()); }'),
 (E+'history-settings.rs', 'recipe.relief_bare &= recipe.relief != 0.0;', f'recipe.relief_bare &= recipe.relief != 0.0 || {m("my-tidy")};'),
 (E+'history-settings.rs', '(RELIEF_BARE, 5)];', '(RELIEF_BARE, 5)];'),
 (U+'edit-recovery.rs', 'load_relief(&entry.path())?.give(&mut record.recipe);', f'load_relief(&entry.path())?.give(&mut record.recipe);\n                if {u("my-recovery")} {{ record.recipe.relief_bare = false; }}'),
 (U+'photo-history.rs', '?.give(&mut recipe);', f'?.give(&mut recipe);\n    if {u("my-version")} {{ recipe.relief_bare = false; }}'),
 (U+'edit-history.rs', '                self.history.can_shut_out = way == Way::ShutOut;', f'                self.history.can_shut_out = way == Way::ShutOut || {u("my-any-way")};'),
 (U+'edit-workspace.rs', '            (file.relief, file.bare) = (relief.relief, relief.bare);', f'            (file.relief, file.bare) = (relief.relief, relief.bare && !{u("my-carry")});'),
]
M += MINE
text = lambda f: (W / f).read_bytes().decode().replace('\r\n', '\n')
if sys.argv[1] == 'names':
    print(*dict.fromkeys(x for f, o, n in M if o and f.startswith(E if sys.argv[2] == 'edit' else U) for x in re.findall(r'mutant\("([\w-]+)"\)', n)))
else:
    assert 'pub fn mutant' not in text(E+'lib.rs')
    wrong = [(f, o, text(f).count(o)) for f, o, n in M if o and text(f).count(o) != 1]
    for x in wrong: print('CANNOT', x)
    if wrong or sys.argv[1] == 'dry': sys.exit(bool(wrong))
    for file, old, new in M:
        t = text(file); (W / file).write_bytes((t + new if old is None else t.replace(old, new)).encode())
    print('on', len(M))
