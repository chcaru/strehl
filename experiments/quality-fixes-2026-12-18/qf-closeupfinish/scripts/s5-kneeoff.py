"""The master with the highlight roll-off off, developed as the finished picture was: the desktop's saved edits and cleared
dots beside it, the owner's Web and HDR presets, by the package's command line. The finished picture's own master goes
through the same command first as the control: it must give the desktop's exports again."""
import pathlib, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk
W = desk.W; run = sorted((W / 'library').glob('*/master.tiff'))[-1].parent
with desk.Lock('kneeoff', 12.0):
    for tag, d in (('sent', run), ('off', W / 'kneeoff')):
        for preset in ('Web', 'HDR'):
            out = W / 'runs' / ('knee-%s-%s.avif' % (tag, preset)); out.unlink(missing_ok=True)
            c = subprocess.run([str(desk.CLI), 'develop', str(d / 'master.tiff'), '--recipe', str(d / 'result.strehl-edits.json'), '--side-files',
                                '--export-presets', str(W / 'state' / 'export-presets.json'), '--preset', preset, '--out', str(out)],
                               env=desk.env(), capture_output=True, text=True, encoding='utf-8', errors='replace')
            desk.note('knee %s %s exit %d %s' % (tag, preset, c.returncode, (c.stdout + c.stderr)[-500:].strip().replace('\n', ' | ')))
