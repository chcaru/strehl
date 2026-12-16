"""Where the new build looks for the SDR twin, for names Strehl's export writes (review of site-sdr).

The Strehl side: DEFAULT_TEMPLATE "{subject}-{view}-{preset}", view = the photograph's file stem
("result"), counters " (2)", " (3)" per name (available_path), preset names distinct ignoring case.
"""
import sys
from pathlib import Path

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\review-site\tools\photos')
import build_photos as bp  # noqa: E402

D = Path(r'D:\edited\macro\insects')
cases = [
    # (HDR file the album names, SDR file one batch with presets HDR + SDR would write)
    ('glitter-weevil-result-HDR.avif', 'glitter-weevil-result-SDR.avif', 'first export of both'),
    ('glitter-weevil-result-HDR (4).avif', 'glitter-weevil-result-SDR.avif', 'HDR numbered, SDR first'),
    ('glitter-weevil-result-HDR (4).avif', 'glitter-weevil-result-SDR (4).avif', 'both numbered alike'),
    ('green-scarab-result-HDR-2.avif', 'green-scarab-result-SDR-2.avif', 'own name template -2'),
    ('HDR-test-result-HDR.avif', 'HDR-test-result-SDR.avif', 'subject contains HDR'),
    ('weevil-HDR-result-Full.avif', 'weevil-HDR-result-SDR.avif', 'HDR preset named Full'),
    ('weevil-result-Web.avif', 'weevil-result-SDR.avif', 'owner Web preset (HDR) as source'),
    ('weevil-result-hdr.avif', 'weevil-result-sdr.avif', 'presets named hdr / sdr'),
    ('weevil-result-Hdr.avif', 'weevil-result-SDR.avif', 'preset Hdr, SDR'),
    ('result-edited.avif', 'result-edited-SDR.avif', 'library file, as the album names today'),
    ('weevil-result-HDR.AVIF', 'weevil-result-SDR.avif', 'upper-case extension'),
    ('weevil-result-HDR full.avif', 'weevil-result-SDR full.avif', 'presets "HDR full" / "SDR full"'),
]
for hdr, sdr, what in cases:
    got = bp.sdr_twin_path(D / hdr).name
    print(f"{'match' if got == sdr else 'MISS '}  {what:40s} {hdr:38s} looks for {got!r}; batch wrote {sdr!r}")
