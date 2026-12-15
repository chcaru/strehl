"""Make a scratch arm of the site's build for the real-pair guard test (review of site-sdr).

Copies the committed new script (worktree review-site at 4488f3ca) with ALBUMS replaced by one curated
album "real" whose photographs are the scenarios below, its excluded list and the committed manifest.
Builds the scenario folders from the files the packaged candidate 13 wrote in desk/run (hard links keep
content and time; "copied" uses a byte copy with a new time). Writes only under review-site.

  python make_arm.py
"""
import json
import os
import re
import shutil
from pathlib import Path

R = Path(r'C:\strehl-scratch\impl\review-site')
WT = Path(r'C:\strehl-scratch\impl\wt\review-site')
RUN = R / 'desk' / 'run'
SC = R / 'scen'

# (scenario, HDR file from the batches, SDR file from the batches, names to give them, how)
SCEN = [
    ('pair', 'run-result-HDR.avif', 'run-result-SDR.avif', None, 'link'),
    ('separate', 'run-result-HDR (2).avif', 'run-result-SDR (2).avif', None, 'link'),
    ('hdr-again', 'run-result-HDR (2).avif', 'run-result-SDR.avif', ('run-result-HDR (2).avif', 'run-result-SDR (2).avif'), 'link'),
    ('sdr-again', 'run-result-HDR.avif', 'run-result-SDR (2).avif', ('run-result-HDR.avif', 'run-result-SDR.avif'), 'link'),
    ('edited', 'run-result-HDR.avif', 'run-result-SDR (3).avif', ('run-result-HDR.avif', 'run-result-SDR.avif'), 'link'),
    ('renamed', 'run-result-HDR.avif', 'run-result-SDR.avif', ('white-scarab-web-HDR.avif', 'white-scarab-web-SDR.avif'), 'link'),
    ('copied', 'run-result-HDR.avif', 'run-result-SDR.avif', ('copy-HDR.avif', 'copy-SDR.avif'), 'copy'),
    ('numbered', 'run-result-HDR (2).avif', 'run-result-SDR (2).avif', ('run-result-HDR (4).avif', 'run-result-SDR.avif'), 'link'),
]


def main():
    SC.mkdir()
    files = {}
    for name, hdr, sdr, rename, how in SCEN:
        d = SC / name
        d.mkdir()
        hn, sn = rename or (hdr, sdr)
        for src, dst in ((hdr, hn), (sdr, sn)):
            if how == 'link':
                os.link(RUN / src, d / dst)
            else:
                shutil.copyfile(RUN / src, d / dst)
        files[name] = str(d / hn)
    arm = R / 'arm'
    (arm / 'tools' / 'photos').mkdir(parents=True)
    (arm / 'app' / 'src' / 'data').mkdir(parents=True)
    text = (WT / 'tools' / 'photos' / 'build_photos.py').read_text(encoding='utf-8')
    start = text.index('ALBUMS: list[Album] = [')
    end = text.index('\n]\n', start) + 3
    albums = 'ALBUMS: list[Album] = [\n    Album("real", files={' + ', '.join(
        f'{k!r}: Path(r"{v}")' for k, v in files.items()) + '}),\n]\n'
    (arm / 'tools' / 'photos' / 'build_photos.py').write_text(text[:start] + albums + text[end:], encoding='utf-8')
    shutil.copyfile(WT / 'tools' / 'photos' / 'excluded-photos.json', arm / 'tools' / 'photos' / 'excluded-photos.json')
    shutil.copyfile(WT / 'app' / 'src' / 'data' / 'photos.json', arm / 'app' / 'src' / 'data' / 'photos.json')
    # Strehl's history as the build reads it: LOCALAPPDATA\Strehl\projects.json and photo-history\.
    hist = R / 'hist' / 'Strehl'
    hist.mkdir(parents=True)
    shutil.copyfile(R / 'desk' / 'state' / 'Strehl' / 'catalog.json', hist / 'projects.json')
    shutil.copytree(R / 'desk' / 'state' / 'Strehl' / 'photo-history', hist / 'photo-history')
    print(json.dumps(files, indent=1))


if __name__ == '__main__':
    main()
