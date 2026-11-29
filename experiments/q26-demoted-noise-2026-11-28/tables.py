"""Print the record's harness tables from results/harness-*.json (scripts/second-subject.py reports).

  python tables.py ARM [ARM ...]

Per arm and channel: median over tiles of switch/default for ground noise, subject noise and
subject signal (power), per band; then subject S/N default -> switch in the finest band.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent / 'results'
for arm in sys.argv[1:]:
    d = json.loads((HERE / f'harness-{arm}.json').read_text())
    c = d['folds']['gpu']['comparison']
    print(f'\n{arm} ({", ".join(d["switches"])}); flat-ground control passed:',
          all(c[ch]['control_passed'] for ch in c))
    print('| Band, cycles/px | Ground noise R/G/B | Subject noise R/G/B | Subject signal R/G/B |')
    print('| --- | --- | --- | --- |')
    for i, b in enumerate(c['green']['bands']):
        lo, hi = b['cycles_per_px']
        cell = lambda key: ' / '.join(f"{c[ch]['bands'][i][key]:.3f}" for ch in ('red', 'green', 'blue'))  # noqa: E731
        print(f"| {lo:.2f}-{hi:.2f} | {cell('ground_noise_switch_over_default')} | "
              f"{cell('subject_noise_switch_over_default')} | {cell('subject_signal_switch_over_default')} |")
    fin = {ch: c[ch]['bands'][-1] for ch in c}
    print('finest-band subject S/N default -> switch: ' + ', '.join(
        f"{ch} {fin[ch]['subject_SN_default']:.2f} -> {fin[ch]['subject_SN_switch']:.2f}" for ch in fin))
