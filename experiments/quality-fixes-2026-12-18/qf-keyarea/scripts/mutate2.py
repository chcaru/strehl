"""The follow-up's breaks, one at a time, in a scratch copy of the tree (never in the worktree).   python mutate2.py [name...]"""
import os, pathlib, re, shutil, subprocess, sys
WT, C = pathlib.Path('C:/strehl-scratch/impl/wt/qf-keyarea'), pathlib.Path('G:/strehl-work/qf-keyarea/breaks')
E, U, X = ('strehl-edit', '--lib'), ('strehl-ui', '--bin', 'strehl-ui'), ('strehl-cli', '--lib')
K, S = 'strehl-edit/src/key-areas.rs', 'strehl-ui/src/'
KEEP = 'let lost = key_areas::load_key_areas(&entry.path(), &mut record.recipe)?;'
M = [  # name, file, old, new, tests of, filter
 ('recovery drops the areas', S + 'edit-recovery.rs', KEEP, KEEP + ' record.recipe.key_areas.clear();', U, 'key_areas'),
 ('Duplicate drops the choice', S + 'app-editing.rs', 'recipe.set_key_choice(&id, key_choice);', 'let _ = key_choice;', U, 'duplicate'),
 ('a queued Start drops the areas', S + 'edit-workspace.rs', '    Some(recipe)\n}\n\n/// Which pixels', '    recipe.key_areas.clear();\n    Some(recipe)\n}\n\n/// Which pixels', U, 'queued_start'),
 ('a repaired stack loses the areas', S + 'app-develop.rs', '&strehl_edit::KeyAreasFile::of(&recipe),\n                    )?;', '&strehl_edit::KeyAreasFile::new(Vec::new()),\n                    )?;', U, 'repair'),
 ("an ellipse's radii exchanged", K, '(q[0] / radius[0]).hypot(q[1] / radius[1])', '(q[0] / radius[1]).hypot(q[1] / radius[0])', E, 'key_area'),
 ('no guard', K, 'Some(outline) if outline != outline_text(&region.shape) =>', 'Some(outline) if outline.is_empty() =>', E, 'key_area'),
 ('no guard, seen from the desktop', K, 'Some(outline) if outline != outline_text(&region.shape) =>', 'Some(outline) if outline.is_empty() =>', U, 'key_area'),
 ('no guard, seen from the command line', K, 'Some(outline) if outline != outline_text(&region.shape) =>', 'Some(outline) if outline.is_empty() =>', X, 'side_files'),
 ('the outline forgets its radii', K, 'points.iter().chain(last).flatten()', 'points.iter().flatten()', E, 'key_area'),
 ('the file has no outline', K, 'outline: Some(outline_text(&region.shape)),', 'outline: None,', U, 'key_area'),
 ('opening says nothing', S + 'edit-key-areas.rs', 'warnings.extend(give(file, recipe));', 'let _ = (give(file, recipe), warnings);', U, 'key_area'),
 ('a queued Start says nothing', S + 'app-activities.rs', 'if !lost.is_empty() {', 'if false {', U, 'queued_start'),
 ('a restored record says nothing', S + 'edit-recovery.rs', '.insert(record.photograph.clone(), lost);', '.insert(record.photograph.clone(), Vec::from_iter(lost.into_iter().take(0)));', U, 'key_areas'),
 ('the regions do not wrap', S + 'develop-station.rs', 'style::seg_rows(ui, pal, &names, selected)', 'style::seg(ui, pal, &names, selected)', U, 'regions_wrap'),
 ('a long name is not cut', S + 'develop-style.rs', '.map(|g| (g.size().x + 20.0).min(available))', '.map(|g| g.size().x + 20.0)', U, 'regions_wrap'),
]
files = subprocess.run(['git', '-C', str(WT), 'ls-files', '-z', 'Cargo.toml', 'Cargo.lock', '.cargo', 'rust-toolchain.toml', 'crates', 'third-party', 'plugins',
                        'experiments/*.rs', 'experiments/m193c-output-grid/*.md', 'experiments/*.toml', '*.wgsl', 'docs/*.md', 'README.md', 'LICENSE*'], capture_output=True).stdout.decode().split('\0')
for p in [WT / f for f in files if f.endswith('.rs')]:      # what the sources take in with include_str! and include_bytes!
    for q in re.findall(r'include_(?:str|bytes)!\(\s*"([^"]+)"', p.read_text(encoding='utf-8', errors='replace')):
        q = pathlib.Path(os.path.normpath(p.parent / q))
        if q.is_relative_to(WT): files.append(q.relative_to(WT).as_posix())
for f in filter(None, files):
    a, b = WT / f, C / f
    if a.is_file() and not (b.exists() and b.read_bytes() == a.read_bytes()): b.parent.mkdir(parents=True, exist_ok=True); shutil.copy(a, b)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update(CARGO_TARGET_DIR='G:/strehl-work/qf-keyarea/target-breaks', CARGO_BUILD_JOBS='6', CARGO_INCREMENTAL='0', NASM='<home>/AppData/Local/bin/NASM/nasm.exe', LOCALAPPDATA='C:/strehl-scratch/impl/qf-keyarea/local')
# Never the lane's own target folder: cargo takes one tree's build for the other's when their sources are older than it.
bad = 0
for name, f, old, new, (crate, *target), flt in M:
    if sys.argv[1:] and name not in sys.argv[1:]: continue
    p = C / 'crates' / f; raw = p.read_bytes(); s = raw.decode().replace('\r\n', '\n'); assert s.count(old) == 1, (name, s.count(old))
    try:
        p.write_text(s.replace(old, new), encoding='utf8', newline='\n')
        r = subprocess.run(['cargo', 'test', '--locked', '-p', crate, *target, '--', '--test-threads', '6', flt], cwd=C, env=env, capture_output=True, text=True, encoding='utf8', errors='replace')
        o = r.stdout + r.stderr; failed = sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED', o, re.M))); caught = bool(failed) and 'Compiling ' + crate in o; bad += not caught
        print('caught' if caught else 'NOT CAUGHT', '|', name, '|', [x.split('::')[-1] for x in failed], re.findall(r'^test result: .*?;.*?;', o, re.M), '' if caught else o[-900:], flush=True)
    finally:
        p.write_bytes(raw); os.utime(p)
sys.exit(bad)
