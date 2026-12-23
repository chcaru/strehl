"""Question 5: break the tool, one change at a time, and see which tests fail.   python -B mutate.py [name...]
Each change is one text replacement in the review worktree, undone afterwards (the file's bytes are put back)."""
import re
import subprocess
import sys

from rv import *  # noqa: F403

WT = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-plate')
E, U, C = 'crates/strehl-edit/src/', 'crates/strehl-ui/src/', 'crates/strehl-cli/src/'
M = {
    # name: (file, old, new)
    'control: nothing broken': None,
    'turn sign: quarter turns the other way in the export': (E + 'plate.rs', "            1 => [y, frame[1] - 1 - x],\n            2 => [frame[0] - 1 - x, frame[1] - 1 - y],\n            _ => [frame[0] - 1 - y, x],",
                                                             "            3 => [y, frame[1] - 1 - x],\n            2 => [frame[0] - 1 - x, frame[1] - 1 - y],\n            _ => [frame[0] - 1 - y, x],"),
    'turn sign: quarter turns the other way, everywhere but there': (E + 'plate.rs', "        1 => [d[1], -d[0]],\n        2 => [-d[0], -d[1]],\n        _ => [-d[1], d[0]],",
                                                                     "        3 => [d[1], -d[0]],\n        2 => [-d[0], -d[1]],\n        _ => [-d[1], d[0]],"),
    'turn sign: the small angle in the export': (E + 'export-pipeline.rs', "        centre[0] + cos * d[0] - sin * d[1],\n        centre[1] + sin * d[0] + cos * d[1],\n    ]\n}",
                                                 "        centre[0] + cos * d[0] + sin * d[1],\n        centre[1] - sin * d[0] + cos * d[1],\n    ]\n}"),
    'turn sign: a typed angle': (E + 'plate.rs', "self.angle_deg = tidy_angle(turns * 90.0 - deg);", "self.angle_deg = tidy_angle(deg - turns * 90.0);"),
    'turn sign: a frame saved as a crop': (E + 'plate.rs', "            max: narrow(self.max),\n            angle_deg: self.angle_deg,", "            max: narrow(self.max),\n            angle_deg: -self.angle_deg,"),
    'turn sign: the straighten slider': (U + 'develop-plate.rs', "style::inline_slider(ui, pal, -plate.angle_deg,", "style::inline_slider(ui, pal, plate.angle_deg,"),
    'order: regions and Adaptive placed in the frame, not the photograph (untilted)': (E + 'export-pipeline.rs', "                image.raw_uv(py as usize * image.width as usize + px as usize)\n            } else {",
                                                                                      "                let (raw, _) = image.raw_uv(py as usize * image.width as usize + px as usize);\n                (raw, [x as f32 / frame[0] as f32, y as f32 / frame[1] as f32])\n            } else {"),
    'order: regions and Adaptive placed in the frame, not the photograph (tilted)': (E + 'export-pipeline.rs', "            (raw, [(p[0] / size[0]) as f32, (p[1] / size[1]) as f32])\n        }\n    }\n}\n\n/// What a developed",
                                                                                    "            (raw, [x as f32 / size[0] as f32, y as f32 / size[1] as f32])\n        }\n    }\n}\n\n/// What a developed"),
    'fill: added black 0.001 (untilted)': (E + 'export-pipeline.rs', "                ([0.0; 3], uv([px as f64 + 0.5, py as f64 + 0.5]))", "                ([0.001; 3], uv([px as f64 + 0.5, py as f64 + 0.5]))"),
    'fill: added black 0.001 (tilted)': (E + 'export-pipeline.rs', "                return ([0.0; 3], uv(p));", "                return ([0.001; 3], uv(p));"),
    'fill: no ramp at a tilted edge': (E + 'export-pipeline.rs', "                raw = raw.map(|v| v * inside as f32);\n", ""),
    'centre: the export half a pixel off (tilted)': (E + 'plate.rs', "        PlateMap::Tilted {\n            centre,\n            cos,\n            sin,\n            half: self.swap", "        PlateMap::Tilted {\n            centre: [centre[0] + 0.5, centre[1]],\n            cos,\n            sin,\n            half: self.swap"),
    'centre: the export one pixel off (untilted)': (E + 'plate.rs', "                x0: corner(0),", "                x0: corner(0) + 1,"),
    'centre: the frame 20 px off the outline': (U + 'develop-plate.rs', "        limited(Plate::from_view(photo, centre, size, deg), photo)\n    }\n\n    /// The frame is where", "        limited(Plate::from_view(photo, [centre[0] + 20.0, centre[1]], size, deg), photo)\n    }\n\n    /// The frame is where"),
    'aspect: a dragged side ignores the lock': (U + 'develop-plate.rs', "        next = shaped(width.max(16.0), ratio);", "        let _ = (width, ratio);"),
    'aspect: a suggested frame ignores the shape': (U + 'develop-plate.rs', "plate_size(size, self.settings.fill, lock.ratio(photo, wide));", "plate_size(size, self.settings.fill, None);"),
    'loader: a newer format is accepted': (E + 'plate.rs', "            self.format == PLATE_FORMAT,\n            \"a plate", "            self.format >= PLATE_FORMAT,\n            \"a plate"),
    'loader: unknown fields are dropped': (E + 'plate.rs', "    #[serde(flatten)]\n    pub extra", "    #[serde(skip)]\n    pub extra"),
    'loader: an unreadable file is not held': (U + 'edit-plate.rs', "            warnings.push(UNREAD_PLATE_WARNING.into());\n            held(UNREAD_PLATE_STATUS)", "            warnings.push(UNREAD_PLATE_WARNING.into());\n            SpotsLoad::default()"),
    'loader: the command line takes any size': (C + 'develop_cmd.rs', "            plate.check(frame[0], frame[1])?;", "            let _ = (plate, frame);"),
    'limit: no largest area': (E + 'plate.rs', "            w * h <= PLATE_MAX_AREA * f64::from(width) * f64::from(height) + 1.0\n                && w.max(h) <= PLATE_MAX_SIDE,", "            w.max(h) <= PLATE_MAX_SIDE * 64.0,"),
    'edge: the resize reads the added black': (E + 'resample.rs', "    let area = photo.map_or([0, 0, sw, sh], |a| a.map(|v| v as usize));", "    let area = photo.map_or([0, 0, sw, sh], |_| [0, 0, sw, sh]);"),
    'edge: the sharpening reads the added black': (E + 'sharpen.rs', "    let area = photo.map_or([0, 0, w, h], |a| a.map(|v| v as usize));", "    let area = photo.map_or([0, 0, w, h], |_| [0, 0, w, h]);"),
    'precedence: a crop beside a plate wins in the export': (E + 'export-pipeline.rs', "        let Some(plate) = &recipe.plate else {", "        let Some(plate) = recipe.plate.as_ref().filter(|_| recipe.crop.is_none()) else {"),
    'reset: the crop beside a plate is lost': (U + 'edit-workspace.rs', "        if frame.is_none() && next.plate.is_some() && next.crop.is_some() {", "        if false {"),
    'save: the plate is not written': (U + 'edit-workspace.rs', "    plate.apply(plate_basis)?;\n", "    let _ = plate;\n"),
    'version: a saved version loses the plate': (U + 'photo-history.rs', "    crate::edit_workspace::plate::write_new_plate(&destination, recipe.plate)?;\n", ""),
    'archive: an archive loses the plate': (U + 'export-station.rs', "                    crate::edit_workspace::plate::write_new_plate(recipe, context.plate)?;\n", ""),
    'stack: a new stack loses the plate': (U + 'jobs.rs', "                recipe.plate,\n            )?;", "                None,\n            )?;"),
}


def cargo(log, *args):
    while QUIET.exists():
        time.sleep(10)
    r = subprocess.run(['pwsh', '-NoProfile', '-File', str(W / 'cargo.ps1'), str(log), *args], capture_output=True, text=True)
    return r.returncode


def tests(log):
    t = log.read_text(encoding='utf-8', errors='replace')
    failed = sorted(set(re.findall(r'^test (\S+)(?: - should panic)? \.\.\. FAILED', t, re.M)))
    ran = sum(int(x) for x in re.findall(r'test result: \w+\. (\d+) passed', t)) + len(failed)
    return failed, ran, len(re.findall(r'Compiling strehl-', t))


BIN = pathlib.Path('G:/strehl-work/qf-review-plate/mut')
LOGS = W / 'logs' / 'mut'
LOGS.mkdir(parents=True, exist_ok=True)
tag = lambda name: re.sub(r'[^a-z0-9]+', '-', name.lower())[:70]
FILTERS = {'strehl_ui': ['plate', 'develop_station', 'edit_workspace', 'photo_history', 'export_station', 'activity_queue', 'jobs', 'agent', 'hdr_display', 'photo_viewport'],
           'strehl_cli': ['develop_cmd']}


def build(names):
    for name in names:
        if (BIN / tag(name) / 'built.json').exists():
            continue
        change = M[name]
        if change:
            path = WT / change[0]
            old = path.read_bytes()
            text = old.decode('utf-8').replace('\r\n', '\n')
            if text.count(change[1]) != 1:
                say('NOT APPLIED', name, text.count(change[1]))
                continue
            path.write_bytes(text.replace(change[1], change[2]).encode('utf-8'))
        try:
            res = {'exes': {}}
            log = LOGS / (tag(name) + '-edit.log')
            rc = cargo(log, 'test', '--locked', '--jobs', '6', '-p', 'strehl-edit', '--no-fail-fast', '--', '--test-threads', '6')
            failed, ran, built = tests(log)
            res['edit'] = {'exit': rc, 'ran': ran, 'failed': failed, 'crates compiled': built}
            log = LOGS / (tag(name) + '-build.log')
            res['build exit'] = cargo(log, 'test', '--locked', '--jobs', '6', '-p', 'strehl-ui', '-p', 'strehl-cli', '--lib', '--bins', '--no-run')
            t = log.read_text(encoding='utf-8', errors='replace')
            if res['build exit'] == 0:
                (BIN / tag(name)).mkdir(parents=True, exist_ok=True)
                for exe in re.findall(r'Executable .*\((.*?\.exe)\)', t):
                    stem = pathlib.Path(exe).name.rsplit('-', 1)[0]
                    if stem in FILTERS:
                        shutil.copyfile(exe, BIN / tag(name) / (stem + '.exe'))
                        res['exes'][stem] = exe
                (BIN / tag(name) / 'built.json').write_text(json.dumps(res))
            else:
                say('BUILD FAILED', name, t[-600:])
            say('built', name, res['edit'], sorted(res['exes']))
        finally:
            if change:
                path.write_bytes(old)


def full(names):
    '''Every desktop test, for what the chosen tests let through.'''
    with held('mutation tests, all', 8.0):
        for name in names:
            log = LOGS / (tag(name) + '-ui-all.log')
            t = time.time()
            with open(log, 'w') as f:
                rc = subprocess.run([str(BIN / tag(name) / 'strehl_ui.exe'), '--test-threads', '8'], cwd=WT / 'crates/strehl-ui', env=ENV, stdout=f, stderr=subprocess.STDOUT, creationflags=BELOW, timeout=1500).returncode
            failed, ran, _ = tests(log)
            keep('mutation, every desktop test: ' + name, {'exit': rc, 'ran': ran, 'failed': failed, 's': round(time.time() - t)})


def run(names):
    ready = [n for n in names if (BIN / tag(n) / 'built.json').exists()]
    while ready:
        with held('mutation tests', 8.0):
            t = time.time()
            while ready and time.time() - t < 600:
                name = ready.pop(0)
                d = BIN / tag(name)
                res = json.loads((d / 'built.json').read_text())
                for stem, filters in FILTERS.items():
                    log = LOGS / ('%s-%s.log' % (tag(name), stem))
                    crate = WT / 'crates' / stem.replace('_', '-')
                    with open(log, 'w') as f:
                        rc = subprocess.run([str(d / (stem + '.exe')), '--test-threads', '6', *filters], cwd=crate, env=ENV, stdout=f, stderr=subprocess.STDOUT, creationflags=BELOW, timeout=1200).returncode
                    failed, ran, _ = tests(log)
                    res[stem] = {'exit': rc, 'ran': ran, 'failed': failed}
                res.pop('exes')
                res['caught'] = bool(res['edit']['failed'] or res['strehl_ui']['failed'] or res['strehl_cli']['failed'])
                keep('mutation ' + name, res)


if __name__ == '__main__':
    names = [n for n in M if not sys.argv[2:] or any(a in n for a in sys.argv[2:])]
    {'build': build, 'run': run, 'full': full}[sys.argv[1]](names)
    print('done')


