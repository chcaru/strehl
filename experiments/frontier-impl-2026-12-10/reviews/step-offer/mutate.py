"""Review of lane step-offer: three one-line mutations of the lane's code, to
name what makes its tests fail. `apply` edits the worktree's sources (each
mutation's text must occur exactly once); `restore` is `git checkout` of the
two files. Never committed.

    python -I mutate.py apply|restore WORKTREE

A: Use no longer holds the step (capture-station.rs).
B: the survey measures the width with the option off (capture-workspace.rs).
C: the line's words for groups on every plane change (capture-step-offer.rs).
"""
import subprocess, sys, os

MUTATIONS = [
    ('crates/strehl-ui/src/capture-station.rs',
     "                    offer.answer = Some(super::step_offer::Answer::Used);\n"
     "                    // The owner's choice (rule 2): a later calibration does\n"
     "                    // not replace it, and offers again.\n"
     "                    self.held.step = true;\n",
     "                    offer.answer = Some(super::step_offer::Answer::Used);\n"
     "                    // MUTATION A: the step is not held.\n"),
    ('crates/strehl-ui/src/capture-workspace.rs',
     "        self.plan_settings.coherent_step() || self.step_offer_setting.offer\n",
     "        true // MUTATION B\n"),
    ('crates/strehl-ui/src/capture-step-offer.rs',
     'Some(1) => parts.push("highlight groups on every plane".into()),',
     'Some(1) => parts.push("highlight groups on each plane".into()), // MUTATION C'),
]


def main():
    action, root = sys.argv[1], sys.argv[2]
    if action == 'restore':
        files = sorted({m[0] for m in MUTATIONS})
        subprocess.run(['git', '-C', root, 'checkout', '--', *files], check=True)
        print('restored', files)
        return
    for path, old, new in MUTATIONS:
        full = os.path.join(root, path)
        with open(full, encoding='utf-8', newline='') as f:
            text = f.read()
        if '\r\n' in text:
            old, new = old.replace('\n', '\r\n'), new.replace('\n', '\r\n')
        n = text.count(old)
        if n != 1:
            raise SystemExit(f'{path}: found {n} times')
        with open(full, 'w', encoding='utf-8', newline='') as f:
            f.write(text.replace(old, new))
        print('mutated', path)


if __name__ == '__main__':
    main()
