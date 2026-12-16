"""Round 2 review of site-sdr: scenario album on real candidate 13 records (batches 1 to 6).

History hist-r2: a copy of the scratch desktop's catalog whose export paths are moved from desk\\run to
scen2\\recorded (a "moved library"); scen2\\recorded holds hard links of every export EXCEPT batch 5's
`run-result-SDR (4).avif`, and with batch 1's `run-result-SDR.avif` REPLACED by batch 3's bytes (a
file changed at its recorded place). Scenario folders hold hard links under the names given.
Arm: the committed round-2 script (34038912) with ALBUMS replaced by one curated album. Writes only
under review-site.
"""
import json
import os
import shutil
from pathlib import Path

R = Path(r'C:\strehl-scratch\impl\review-site')
WT = Path(r'C:\strehl-scratch\impl\wt\review-site')
RUN = R / 'desk' / 'run'
SC = R / 'scen2'
REC = SC / 'recorded'

# scenario: [(file in desk\run, name in the folder)], the album's HDR file first
SCEN = {
    'b1-pair': [('run-result-HDR.avif', None), ('run-result-SDR.avif', None)],
    'b5-three': [('run-result-HDR (3).avif', None), ('run-result-SDR (4).avif', None),
                 ('run-result-SDR sharp.avif', None)],
    'b5-sharp-only': [('run-result-HDR (3).avif', None), ('run-result-SDR sharp.avif', None)],
    'b5-with-b1-sdr': [('run-result-HDR (3).avif', None), ('run-result-SDR.avif', 'run-result-SDR (4).avif')],
    'b6-sharp': [('run-result-HDR (4).avif', None), ('run-result-SDR sharp (2).avif', None)],
    'b1-hdr-alone': [('run-result-HDR.avif', None)],
    'b2-with-b3': [('run-result-HDR (2).avif', None), ('run-result-SDR (2).avif', None)],
    'b2-with-b5-sdr': [('run-result-HDR (2).avif', None), ('run-result-SDR (4).avif', 'run-result-SDR (2).avif')],
}


def main():
    REC.mkdir(parents=True)
    for p in RUN.glob('run-result-*.avif'):
        if p.name == 'run-result-SDR (4).avif':
            continue
        src = RUN / 'run-result-SDR (2).avif' if p.name == 'run-result-SDR.avif' else p
        os.link(src, REC / p.name)
    files = {}
    for name, items in SCEN.items():
        d = SC / name
        d.mkdir()
        for src, dst in items:
            os.link(RUN / src, d / (dst or src))
        files[name] = str(d / (items[0][1] or items[0][0]))
    hist = R / 'hist-r2' / 'Strehl'
    hist.mkdir(parents=True)
    cat = json.loads((R / 'desk' / 'state' / 'Strehl' / 'catalog.json').read_text(encoding='utf-8'))
    for e in cat['photo_exports']:
        e['path'] = str(REC / Path(e['path']).name)
    (hist / 'projects.json').write_text(json.dumps(cat), encoding='utf-8')
    arm = R / 'arm-r2'
    (arm / 'tools' / 'photos').mkdir(parents=True)
    (arm / 'app' / 'src' / 'data').mkdir(parents=True)
    text = (WT / 'tools' / 'photos' / 'build_photos.py').read_text(encoding='utf-8')
    start = text.index('ALBUMS: list[Album] = [')
    end = text.index('\n]\n', start) + 3
    albums = 'ALBUMS: list[Album] = [\n    Album("real", files={' + ', '.join(
        f'{k!r}: Path(r"{v}")' for k, v in files.items()) + '}),\n]\n'
    (arm / 'tools' / 'photos' / 'build_photos.py').write_text(text[:start] + albums + text[end:], encoding='utf-8')
    for n in ('excluded-photos.json',):
        shutil.copyfile(WT / 'tools' / 'photos' / n, arm / 'tools' / 'photos' / n)
    shutil.copyfile(WT / 'app' / 'src' / 'data' / 'photos.json', arm / 'app' / 'src' / 'data' / 'photos.json')
    print(json.dumps(files, indent=1))


if __name__ == '__main__':
    main()
