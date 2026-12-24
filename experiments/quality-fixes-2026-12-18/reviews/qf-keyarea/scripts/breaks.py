"""The review's own breaks, one at a time, in places the author's list does not name.   python breaks.py [name...]"""
import subprocess,sys,re,os
R='C:/strehl-scratch/impl/wt/qf-review-keyarea/crates/'
E,U=('strehl-edit','--lib'),('strehl-ui','--bin','strehl-ui')
K='strehl-edit/src/key-areas.rs'
M=[
('edge-skipped-in-runs',K,'if inside && distance > half + self.edge + 0.1 {','if inside && distance > half + 0.1 {',E,'key_area relief'),
('keep-idle-too-early',K,'KeyChoice::Keep => run.iter().all(|m| *m <= 0.0),','KeyChoice::Keep => run.iter().any(|m| *m <= 0.0),',E,'key_area relief'),
('hidden-region-acts',K,'.find(|r| r.id == area.region && r.enabled)?;','.find(|r| r.id == area.region)?;',E,'key_area relief'),
('last-rows-lost',K,'bounds[3].ceil() as i64 + 1,','bounds[3].ceil() as i64 - 8,',E,'key_area relief'),
('ellipse-axes-swapped',K,'let slope = (q[0] / radius[0]).hypot(q[1] / radius[1])','let slope = (q[0] / radius[1]).hypot(q[1] / radius[0])',E,'key_area relief'),
('stroke-edge-by-the-wrong-radius',K,'* radius,\n        };','* size[0],\n        };',E,'key_area relief'),
('second-field-view-offset','strehl-edit/src/relief.rs','kept.areas.row(i64::from(x0), i64::from(y), buffer);','kept.areas.row(0, i64::from(y), buffer);',E,'key_area relief'),
('second-field-keeps-old-key','strehl-edit/src/relief.rs','        backdrop: None,\n        key_areas: Vec::new(),\n        ..recipe.clone()','        backdrop: recipe.backdrop,\n        key_areas: Vec::new(),\n        ..recipe.clone()',E,'key_area relief'),
('hidden-region-previewed-acts','strehl-edit/src/recipe.rs','recipe.key_areas.retain(|a| a.region != region.id);','let _ = &region.id;',E,''),
('removed-regions-choice-stays','strehl-edit/src/recipe.rs','        self.set_key_choice(id, None);\n','',E,''),
('ui-recovery-drops-areas','strehl-ui/src/edit-recovery.rs','record.recipe.key_areas = key_areas::load_key_areas(&entry.path())?;','let _ = key_areas::load_key_areas(&entry.path())?;',U,'edit_workspace edit_recovery key_area recover'),
('ui-version-drops-areas','strehl-ui/src/photo-history.rs','    recipe.key_areas =\n        crate::edit_workspace::key_areas::load_key_areas(&payload_path(root, &record.id)?)?;\n','',U,'photographs history version key_area'),
('ui-duplicate-drops-choice','strehl-ui/src/app-editing.rs','    recipe.set_key_choice(&id, key_choice);\n','    let _ = key_choice;\n',U,''),
('ui-agent-develop-drops-areas','strehl-ui/src/app-agent.rs','                recipe.key_areas.clone_from(&self.editor.recipe.key_areas);\n','',U,''),
('ui-queue-start-drops-areas','strehl-ui/src/edit-workspace.rs','    key_areas::open_key_areas(&edits, true, &mut recipe, &mut warnings);\n    Some(recipe)','    Some(recipe)',U,''),
('ui-repair-carry-drops-areas','strehl-ui/src/app-develop.rs','                    crate::edit_workspace::key_areas::write_new_key_areas(\n                        &sidecar,\n                        &recipe.key_areas,\n                    )?;\n','',U,''),
]
for name,f,old,new,(crate,*target),flt in M:
    if len(sys.argv)>1 and name not in sys.argv[1:]: continue
    p=R+f; raw=open(p,'rb').read(); s=raw.decode().replace('\r\n','\n'); crlf=b'\r\n' in raw
    assert s.count(old)==1,(name,s.count(old)); t=s.replace(old,new)
    try:
        open(p,'w',encoding='utf8',newline='\r\n' if crlf else '\n').write(t)
        def cargo(*x): return subprocess.run(['C:/Program Files/Git/bin/bash.exe','/c/strehl-scratch/impl/qf-review-keyarea/cargo.sh','test','--locked','-p',crate,*target,*x],capture_output=True,text=True,encoding='utf8',errors='replace')
        t0=['--','--test-threads','6',*flt.split()]
        if crate=='strehl-ui':
            from lock import held
            r0=cargo('--no-run')
            if r0.returncode: print(name,'does not compile',(r0.stdout+r0.stderr)[-600:],flush=True); continue
            with held('tests '+name): r=cargo(*t0)
            r.stderr=r0.stderr+r.stderr
        else: r=cargo(*t0)
        o=r.stdout+r.stderr
        failed=sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED',o,re.M))); res=re.findall(r'^test result: .*?;.*?;',o,re.M)
        print(name,'| exit',r.returncode,'| compiled','Compiling '+crate in o,'|',[x.split('::')[-1] for x in failed],res,'' if failed or r.returncode==0 else o[-800:],flush=True)
    finally:
        open(p,'wb').write(raw); os.utime(p)
