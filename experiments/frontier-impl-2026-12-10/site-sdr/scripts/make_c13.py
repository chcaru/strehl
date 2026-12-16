"""Lane site-sdr round 2: the review's real candidate 13 batches as scenarios for the new build.

Copies (read only from the review's scratch) the five AVIF files the packaged candidate 13 wrote in four
export batches, and its history (catalog.json, read as LOCALAPPDATA\\Strehl\\projects.json) with each
recorded path moved to the copies. Batches (the review's section 4): 1 HDR + SDR; 2 HDR; 3 SDR; 4 SDR
from other edits (exposure +0.3).

Scenario folders hold hard links to the copies under the names given; arms repo-old-c and repo-new-c
are the old and the new script with ALBUMS replaced, identically, by one curated album "real".

  python make_c13.py <new build_photos.py>
"""
import json
import os
import shutil
import sys
from pathlib import Path

REV = Path(r'C:\strehl-scratch\impl\review-site\desk')
S = Path(r'C:\strehl-scratch\impl\site-sdr\round2')
RUN = S / 'c13' / 'run'
SC = S / 'c13' / 'scen'
B1H, B1S = 'run-result-HDR.avif', 'run-result-SDR.avif'
B2H, B3S, B4S = 'run-result-HDR (2).avif', 'run-result-SDR (2).avif', 'run-result-SDR (3).avif'

# scenario: (HDR file, its name, SDR file or None, its name)
SCEN = {
    'pair': (B1H, B1H, B1S, B1S),
    'next-batch-numbered': (B1H, 'glitter-weevil-result-HDR (4).avif', B1S, 'glitter-weevil-result-SDR.avif'),
    'lower-case-presets': (B1H, 'weevil-result-hdr.avif', B1S, 'weevil-result-sdr.avif'),
    'own-names': (B1H, 'weevil.avif', B1S, 'weevil small.avif'),
    'copied': (B1H, 'copy-HDR.avif', B1S, 'copy-SDR.avif'),
    'separate': (B2H, B2H, B3S, B3S),
    'hdr-again': (B2H, B2H, B1S, 'run-result-SDR (2).avif'),
    'sdr-again': (B1H, B1H, B3S, B1S),
    'edited': (B1H, B1H, B4S, B1S),
    'numbered-other-batch': (B2H, 'run-result-HDR (4).avif', B1S, B1S),
    'hdr-alone': (B2H, B2H, None, None),
}


def main():
    new_script = Path(sys.argv[1])
    RUN.mkdir(parents=True, exist_ok=True)
    for name in (B1H, B1S, B2H, B3S, B4S):
        if not (RUN / name).exists():
            shutil.copy2(REV / 'run' / name, RUN / name)
    cat = json.loads((REV / 'state' / 'Strehl' / 'catalog.json').read_text(encoding='utf-8'))
    for e in cat['photo_exports']:
        e['path'] = str(RUN / Path(e['path']).name)
    app = S / 'appdata-c13' / 'Strehl'
    app.mkdir(parents=True, exist_ok=True)
    (app / 'projects.json').write_text(json.dumps(cat), encoding='utf-8')
    files = {}
    for scen, (h, hn, s, sn) in SCEN.items():
        d = SC / scen
        d.mkdir(parents=True, exist_ok=True)
        for src, dst in ((h, hn), (s, sn)):
            if src and not (d / dst).exists():
                if scen == 'copied':
                    shutil.copyfile(RUN / src, d / dst)
                else:
                    os.link(RUN / src, d / dst)
        files[scen] = d / hn
    block = 'ALBUMS: list[Album] = [\n    Album("real", files={' + ', '.join(
        f'{k!r}: Path(r"{v}")' for k, v in files.items()) + '}),\n]\n'
    old_script = Path(r'C:\strehl-scratch\impl\site-sdr\round2\build_photos-7b211ee2.py')
    for arm, script in (('repo-old-c', old_script), ('repo-new-c', new_script)):
        a = S / arm
        if a.exists():
            shutil.rmtree(a)
        (a / 'tools' / 'photos').mkdir(parents=True)
        (a / 'app' / 'src' / 'data').mkdir(parents=True)
        text = script.read_text(encoding='utf-8')
        start = text.index('ALBUMS: list[Album] = [')
        end = text.index('\n]\n', start) + 3
        (a / 'tools' / 'photos' / 'build_photos.py').write_text(text[:start] + block + text[end:], encoding='utf-8')
        shutil.copyfile(new_script.with_name('excluded-photos.json'), a / 'tools' / 'photos' / 'excluded-photos.json')
        shutil.copyfile(S / 'photos-7b211ee2.json', a / 'app' / 'src' / 'data' / 'photos.json')
    print(json.dumps({k: str(v) for k, v in files.items()}, indent=1))


if __name__ == '__main__':
    main()
