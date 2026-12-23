"""The six breaks of the review (its own text, mutate.py) and three of the new words, against the new tests.
breaks.py edit | ui.  Every file is put back byte for byte."""
import pathlib, subprocess, sys, re, shutil
WT = pathlib.Path('C:/strehl-scratch/impl/wt/qf-plate'); S = pathlib.Path('C:/strehl-scratch/impl/qf-plate')
E, U = 'crates/strehl-edit/src/', 'crates/strehl-ui/src/'
EDIT = {
 'crop angle reversed': (E+'plate.rs', "            max: narrow(self.max),\n            angle_deg: self.angle_deg,", "            max: narrow(self.max),\n            angle_deg: -self.angle_deg,"),
 'no ramp at a tilted edge': (E+'export-pipeline.rs', "                raw = raw.map(|v| v * inside as f32);\n", ""),
}
UI = {
 'slider the wrong way': (U+'develop-plate.rs', "style::inline_slider(ui, pal, -plate.angle_deg,", "style::inline_slider(ui, pal, plate.angle_deg,"),
 'version loses the plate': (U+'photo-history.rs', "    crate::edit_workspace::plate::write_new_plate(&destination, recipe.plate)?;\n", ""),
 'archive loses the plate': (U+'export-station.rs', "                    crate::edit_workspace::plate::write_new_plate(recipe, context.plate)?;\n", ""),
 'new stack loses the plate': (U+'jobs.rs', "        recipe.plate,\n    )?;", "        None,\n    )?;"),
 'no doubt at the edge': (U+'develop-plate.rs', "if outline.reaches_edge() {", "if outline.reaches_edge() && outline.share > 2.0 {"),
 'no doubt when tiny': (U+'develop-plate.rs', "const LEAST_SHARE: f64 = 0.02;", "const LEAST_SHARE: f64 = 0.0;"),
 'no word for the crop': (U+'edit-workspace.rs', "            self.dropped_crop = beside;\n", ""),
}
def apply(changes):
    old = {}
    for n,(f,a,b) in changes.items():
        p = WT/f; raw = p.read_bytes(); old.setdefault(p, raw)
        t = raw.decode('utf-8').replace('\r\n','\n'); assert t.count(a)==1,(n,t.count(a)); p.write_bytes(t.replace(a,b).encode('utf-8'))
    return old
def back(old):
    for p,raw in old.items(): p.write_bytes(raw)
def cargo(*a):
    return subprocess.run(['C:/Program Files/Git/bin/bash.exe', str(S/'chk.sh'), *a], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
if sys.argv[1]=='edit':
    for n,c in EDIT.items():
        old = apply({n:c})
        try: cargo('test','--locked','-p','strehl-edit','--lib','--test','plate','--no-fail-fast','--','--test-threads','6')
        finally: back(old)
        t=(S/'logs/check-ui.log').read_text(encoding='utf-8',errors='replace')
        print(n,'| compiled', len(re.findall('Compiling strehl-edit',t)),'| failed:',sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED',t,re.M))),re.findall(r'(\d+) passed',t))
else:
    old = apply(UI)
    try: cargo('test','--no-run','--locked','-p','strehl-ui','--bins')
    finally: back(old)
    t=(S/'logs/check-ui.log').read_text(encoding='utf-8',errors='replace')
    exe=re.search(r'\((G:.*strehl_ui.*\.exe)\)',t); print('compiled',len(re.findall('Compiling strehl-ui',t)),exe and exe[1], t[-200:])
    shutil.copyfile(exe[1], S/'bin/3/ui-tests-broken.exe')
