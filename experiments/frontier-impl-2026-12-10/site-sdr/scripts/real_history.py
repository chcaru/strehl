"""Lane site-sdr: the new build's history reader on the owner's real Strehl record, read only.

Imports the site branch's build_photos.py (no build runs) and asks it what Strehl recorded for the
macro album's three HDR sources, found by their content. Nothing is written.

  python real_history.py <site worktree>
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(sys.argv[1]) / 'tools' / 'photos'))
import build_photos as bp  # noqa: E402

h = bp.strehl_history()
print('history read:', h is not None, '| export records by content:', len(h['exports']),
      '| versions:', len(h['versions']))
for src in (r'D:\edited\macro\insects\result-edited.avif',
            r'C:\Users\chris\Pictures\Strehl\strehl-1794242079224-12992-0\result-edited.avif',
            r'C:\Users\chris\Pictures\Strehl\strehl-1794131223145-68328-2\result-edited.avif'):
    p = pathlib.Path(src)
    recs = h['exports'].get((p.stat().st_size, bp.sha256_file(p)), [])
    print(p.parent.name + '\\' + p.name, '->', [(r['version'][:8], r['settings'].get('hdr'), r['settings'].get('color_space'))
                                                 for r in recs], '| twin', bp.sdr_twin_path(p).name,
          'exists' if bp.sdr_twin_path(p).exists() else 'absent')
