"""Stack the small arm of tierarm.py with the package's command line under the lock and keep what it says of highlights.
First the "before" picture of the dot clearing: the final recipe as saved before the dots were cleared, developed with the
command line (recipe-final.json), for the crops and for the check that the export is what the recipe gives."""
import pathlib, subprocess, sys, shutil
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk


def before():
    run = sorted((desk.W / 'library').glob('*/master.tiff'))[-1].parent
    c = subprocess.run([str(desk.CLI), 'develop', str(run / 'master.tiff'), '--recipe', str(desk.W / 'work' / 'recipe-final.json'),
                        '--hdr', '--color-space', 'rec2020', '--quality', '100', '--speed', '8', '--out', str(desk.W / 'runs' / 'before.avif')],
                       env=desk.env(), capture_output=True, text=True)
    desk.note('before exit %d' % c.returncode)


def run():
    before()
    w = desk.W / 'work' / 'tier'; shutil.rmtree(w, ignore_errors=True); (w / 'cache').mkdir(parents=True)
    e = desk.env(); e.update(STREHL_CACHE_DIR=str(w / 'cache'), STREHL_UI_PROGRESS='1', STREHL_ALIGN_TILES='infocus', STREHL_HIGHLIGHT_SHIFT='fallback', STREHL_GPU_FOLD='auto')
    for tag, extra in (('plain', {}), ('remosaic', {'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused'})):
        r = subprocess.run([str(desk.CLI), 'stack', str(desk.W / 'capture-tier'), '--merge', 'pyramid', '--srgb', '--out', str(w / (tag + '.tiff'))],
                           env={**e, **extra}, capture_output=True, text=True, encoding='utf-8', errors='replace')
        t = r.stdout + r.stderr
        (w / (tag + '.log')).write_text(t, encoding='utf-8')
        desk.note('tier %s exit %d' % (tag, r.returncode))


if __name__ == '__main__':
    with desk.Lock('tier'):
        run()
