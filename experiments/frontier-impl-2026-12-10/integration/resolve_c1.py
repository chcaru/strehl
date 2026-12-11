"""Resolve the c1 merge (diff3 markers) by keeping both lanes."""
import re
import sys

root = sys.argv[1]
pat = re.compile(r'<<<<<<< ours\r?\n(.*?)\|\|\|\|\|\|\| base\r?\n(.*?)=======\r?\n(.*?)>>>>>>> theirs\r?\n', re.S)


def resolve(rel, joins):
    path = root + '/' + rel
    text = open(path, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in text else '\n'
    hunks = iter(joins)
    n = len(pat.findall(text))
    assert n == len(joins), (rel, n)
    text = pat.sub(lambda m: next(hunks)(m.group(1), m.group(3), nl), text)
    assert '<<<<<<<' not in text and '>>>>>>>' not in text and '|||||||' not in text, rel
    open(path, 'w', encoding='utf-8', newline='').write(text)
    print(rel, n, 'hunks')


def ours_then_theirs(a, b, nl):
    return a + b


def theirs_then_ours(a, b, nl):
    return b + a


def errors(a, b, nl):
    # ours:   .or(offsets_error)\n .or(lamp_error);
    # theirs: .or(offsets_error)\n .or(plan_settings_error);\n let calibration_cost = ...
    assert a.rstrip().endswith('.or(lamp_error);'), a
    assert '.or(plan_settings_error);' in b, b
    return b.replace('.or(plan_settings_error);', '.or(lamp_error)' + nl + '            .or(plan_settings_error);', 1)


def args(a, b, nl):
    assert 'let mut args = tools::measure_args(survey, &run);' in a, a
    assert 'self.plan_settings.coherent_step(),' in b, b
    return a.replace('let mut args = tools::measure_args(survey, &run);',
                     '// C2: the coherent width only behind its switch' + nl +
                     '                            // (off: the survey does the work it did before).' + nl +
                     '                            let mut args = tools::measure_args(' + nl +
                     '                                survey,' + nl +
                     '                                &run,' + nl +
                     '                                self.plan_settings.coherent_step(),' + nl +
                     '                            );', 1)


resolve('crates/strehl-cli/src/survey-cmd.rs', [theirs_then_ours])
resolve('crates/strehl-ui/src/capture-workspace.rs',
        [ours_then_theirs, ours_then_theirs, errors, ours_then_theirs, ours_then_theirs, args])
