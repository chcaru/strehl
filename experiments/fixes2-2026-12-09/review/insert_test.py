import pathlib
import sys

src = pathlib.Path('C:/strehl-wt/review/crates/strehl-cli/src/tone-subject.rs')
text = src.read_text(encoding='utf-8')
if sys.argv[1:] == ['remove']:
    start = text.index('\n    /// Review lane (fix2-review-2026-12-09), planted input')
    end = text.index('REVIEW sheen')
    end = text.index('\n    }\n', text.index('\n        }\n', end) + 1) + len('\n    }\n')
    text = text[:start] + text[end - 1:]
    src.write_text(text, encoding='utf-8')
    print('removed')
else:
    test = pathlib.Path('C:/strehl-scratch/sw/fix2-review/planted_sheen_test.rs').read_text(encoding='utf-8')
    assert text.endswith('}\n')
    src.write_text(text[:-2] + test + '}\n', encoding='utf-8')
    print('inserted')
