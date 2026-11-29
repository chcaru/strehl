"""Markdown tables from scored arms (score.py's score.json and the harness's report.json).

  python tables.py ARM_DIR [ARM_DIR ...]

Per arm, green unless stated: ground noise, subject noise and subject signal per band as
switch / default medians (the harness), finest-band subject S/N R, G, B default -> switch,
whether the flat-ground control passed, the full-master ground reads (score.py) and the
log's counts.
"""
import json
import pathlib
import sys


def row(arm):
    d = pathlib.Path(arm)
    r = json.loads((d / 'report.json').read_text())['folds']['gpu']['comparison']
    s = json.loads((d / 'score.json').read_text())
    g = r['green']
    f3 = lambda xs: ' '.join(f'{x:.3f}' if x is not None else 'n/a' for x in xs)  # noqa: E731
    ground = f3([b['ground_noise_switch_over_default'] for b in g['bands']])
    noise = f3([b['subject_noise_switch_over_default'] for b in g['bands']])
    signal = f3([b['subject_signal_switch_over_default'] for b in g['bands']])
    sn = ', '.join(f"{r[c]['bands'][-1]['subject_SN_default']:.2f} -> {r[c]['bands'][-1]['subject_SN_switch']:.2f}"
                   for c in ('red', 'green', 'blue'))
    control = all(r[c]['control_passed'] for c in ('red', 'green', 'blue'))
    rb = ' / '.join(f3([b['ground_noise_switch_over_default'] for b in r[c]['bands']][-1:])
                    for c in ('red', 'blue'))
    gr = s['ground']
    return (f"| {s['switch']} | {'passed' if control else 'FAILED'} | {ground} | {rb} | {noise} | {signal} | {sn} | "
            f"{gr['highpass_sd_switch_over_default']:.3f} / {gr['half_difference_sd_switch_over_default']:.3f} |")


def counts(arm):
    s = json.loads((pathlib.Path(arm) / 'score.json').read_text())
    return f"| {s['switch']} | " + ' | '.join(f'{k} {v}' for k, v in s['log'].items()) + ' |'


print('| Arm | Control | Ground noise G, 5 bands | Ground noise R / B, finest | Subject noise G | Subject signal G | '
      'Finest S/N R, G, B | Ground high-pass / half-difference SD |')
print('| --- | --- | --- | --- | --- | --- | --- | --- |')
for a in sys.argv[1:]:
    print(row(a))
print()
for a in sys.argv[1:]:
    print(counts(a))
