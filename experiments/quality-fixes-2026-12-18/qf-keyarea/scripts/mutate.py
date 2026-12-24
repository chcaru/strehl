"""Break the code one way at a time; the named tests must fail. Every file is put back byte for byte.   python mutate.py [name...]"""
import subprocess, sys, re, os, time
R='C:/strehl-scratch/impl/wt/qf-keyarea/crates/'
E,U,C=('strehl-edit','--lib'),('strehl-ui','--bin','strehl-ui'),('strehl-cli','--lib')
K='strehl-edit/src/key-areas.rs'
M=[
('keep-ignored',K,'*m *= 1.0 - *w;','*m *= 1.0 - 0.0 * *w;',E,'key_area'),
('mask-shifted-1px',K,'[x as f32 + i + 0.5,','[x as f32 + i + 1.5,',E,'key_area'),
('edge-not-scaled',K,'let edge = ((long * KEY_AREA_EDGE_FRACTION) as f32)','let edge = 64.0f32',E,'key_area'),
('keep-wins',K,'a.choice == KeyChoice::Black);\n        (!areas','a.choice == KeyChoice::Keep);\n        (!areas',E,'key_area'),
('border-fades',K,'if border {\n            continue;','if false && border {\n            continue;',E,'key_area'),
('dark-key-left-out','strehl-edit/src/neighbourhood.rs','let mut m = member.to_vec();\n                    areas.row(','let mut m = member.to_vec();\n                    if false { areas.row(',E,'key_area'),
('relief-reads-areas','strehl-edit/src/relief.rs','if recipe.key_areas.is_empty() {','if recipe.version > 0 {',E,'key_area'),
('second-field-dropped','strehl-edit/src/relief.rs','        None => None,\n        Some(areas) => held(','        None => None,\n        Some(_) if image.width > 0 => None,\n        Some(areas) => held(',E,'relief'),
('second-field-names-areas','strehl-edit/src/relief.rs','    mix(&mut h, &recipe.relief.to_bits().to_le_bytes());\n','    mix(&mut h, &recipe.relief.to_bits().to_le_bytes());\n    mix(&mut h, &serde_json::to_vec(&recipe.regions).unwrap_or_default());\n',E,'relief'),
('blend-leaks-outside','strehl-edit/src/relief.rs','*share = if *share >= 1.0 {\n                g\n','*share = if *share >= 1.0 {\n                g * 1.0001\n',E,'relief'),
('blend-reversed','strehl-edit/src/relief.rs','.powf(1.0 - *share)','.powf(*share)',E,'relief'),
('second-hold-dropped','strehl-edit/src/relief.rs','exposure: own / exposure,','exposure: own / own,',E,'relief'),
('second-field-without-keep','strehl-edit/src/relief.rs','if recipe.keeps_from_key() {','if recipe.relief > 0.0 {',E,'relief'),
('second-field-for-black','strehl-edit/src/key-areas.rs','kept.areas.retain(|a| a.choice == KeyChoice::Keep);','kept.areas.retain(|_| true);',E,'relief'),
('second-field-not-wanted','strehl-edit/src/relief.rs','!k.contains(&key)','k[0] != key',E,'relief'),
('view-uses-keyed-field','strehl-edit/src/display-region.rs','relief.row(region.min[0], sy, staged_width, buffer)','{ buffer.push(0.0f32); let at = (sy * self.width + region.min[0]) as usize; &relief.field.gain[at..at + staged_width] }',E,'relief'),
('view-one-row-for-all','strehl-edit/src/display-region.rs','relief.row(region.min[0], sy, staged_width, buffer)','relief.row(region.min[0], if sy > 0 { y0 } else { sy }, staged_width, buffer)',E,'relief'),
('later-field-refused',K,'        validate_areas(&self.areas)\n','        ensure!(self.extra.is_empty() && self.areas.iter().all(|a| a.extra.is_empty()), "unknown field");\n        validate_areas(&self.areas)\n',E,'key_area'),
('measure-reads-areas','strehl-edit/src/ground-key.rs',None,None,E,'key_area'),
('ui-not-pruned','strehl-ui/src/edit-workspace.rs','        recipe.prune_key_areas();\n','        let _ = &mut recipe;\n',U,'key_area'),
('ui-marks-outside-too','strehl-ui/src/edit-workspace.rs','share < 0.5 && p.iter()','share < 9.0 && p.iter()',U,'key_area'),
('ui-later-field-dropped','strehl-ui/src/edit-key-areas.rs','read.filter(|file| !file.extra.is_empty())','read.filter(|_| false)',U,'key_area'),
('ui-row-in-the-strip','strehl-ui/src/develop-station.rs',None,None,U,'key_choice'),
('ui-shown-for-light-key','strehl-ui/src/develop-station.rs','if !view.recipe.takes_key_areas() {\n        return;','if false {\n        return;',U,'key_choice'),
('cli-areas-not-read','strehl-cli/src/develop_cmd.rs','    if areas.exists() {\n        let file','    if false && areas.exists() {\n        let file',C,'side_files_apply_the_key'),
]
env=dict(os.environ)
for name,f,old,new,(crate,*target),flt in M:
    if len(sys.argv)>1 and name not in sys.argv[1:]: continue
    p=R+f; raw=open(p,'rb').read(); s=raw.decode().replace('\r\n','\n')
    if name=='measure-reads-areas':
        i=s.index('pub fn seed_ground_key('); j=s.index('{\n',s.index('->',i))+2
        t=s[:j]+'''    let broken = {
        let mut i = image.clone();
        let mut r = recipe.clone();
        r.backdrop = Some(crate::Backdrop { threshold: 0.5, softness: 1.0, key: crate::BackdropKey::Dark, enabled: true, pedestal: 0.0 });
        if let Some(s) = crate::key_area_shares(&r, [i.width, i.height]) {
            for (p, s) in i.pixels.chunks_mut(3).zip(s) { if s < 0.5 { p.fill(0.3); } }
        }
        i
    };
    let image = &broken;
'''+s[j:]
    elif name=='ui-row-in-the-strip':
        t=s.replace('    key_area_controls(ui, view, intents);\n    histogram','    histogram'); a='            if view.recipe.backdrop.is_some() && style::link(ui, pal, "Remove"'; assert t!=s and t.count(a)==1; t=t.replace(a,'            key_area_controls(ui, view, &mut intents);\n'+a)
    else:
        assert s.count(old)==1,(name,s.count(old)); t=s.replace(old,new)
        if name=='dark-key-left-out':
            k=t.index('if false { areas.row('); e=t.index(';\n',k); t=t[:e]+'; }\n'+t[e+2:]
    try:
        open(p,'w',encoding='utf8',newline='\r\n').write(t)
        r=subprocess.run(['C:/Program Files/Git/bin/bash.exe','/c/strehl-scratch/impl/qf-keyarea/cargo.sh','test','--locked','-p',crate,*target,'--',*flt.split()],capture_output=True,text=True,encoding='utf8',errors='replace')
        o=r.stdout+r.stderr
        failed=sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED',o,re.M))); res=re.findall(r'^test result: .*?;.*?;',o,re.M)
        print(name,'| exit',r.returncode,'|',[x.split('::')[-1] for x in failed],res,'' if failed else o[-600:],flush=True)
    finally:
        open(p,'wb').write(raw); os.utime(p)
