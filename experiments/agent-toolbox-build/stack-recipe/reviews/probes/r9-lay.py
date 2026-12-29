"""After round eight: somebody takes our made-up folder away in mid-laying, and something lies at the recipe's name. Then the old cases of round eight. TREE_OF names another tree."""
import importlib.util, sys; s = importlib.util.spec_from_file_location('r8', r'G:\strehl-work\tb-review-stackrecipe\r8-lay.py'); E = importlib.util.module_from_spec(s); s.loader.exec_module(E)
import os, shutil; from pathlib import Path; from unittest import mock
lay, look, R = E.lay, E.look, E.R
class P(E.P):
    def test_9_case_c(self):
        for older in (False, True):
            for when in ('after 4 files', 'before the text is named', 'before the last step'):
                for what in ('takes it away, his folder at the name', 'gives OUR folder the name himself'):
                    if older and 'text' in when: continue
                    s = self.twin(f'{older}{when[-9:-6]}{what[:3]}'.replace(' ', '')); older and self.go(s, 'older'); before = look.snapshot(s); did, new, real = [], lay._new, os.rename
                    def act():
                        if did: return
                        did.append(1); p = next((s / 'recipe').glob('.part-*'))
                        if 'OUR' in what: real(p, s / 'recipe/mix')
                        else: shutil.rmtree(p); (s / 'recipe/mix').mkdir(); (s / 'recipe/mix/his.txt').write_bytes(b'his')
                    def new_(to, src, wrote):
                        if when == 'after 4 files' and len(wrote) == 4: act()
                        return new(to, src, wrote)
                    def ren(a, b):
                        if Path(b).name == {'before the text is named': lay.MARK, 'before the last step': 'mix'}.get(when): act()
                        return real(a, b)
                    with mock.patch.object(lay, '_new', new_), mock.patch.object(os, 'rename', ren): got = self.go(s)
                    E.tell(f'9 {when}, somebody {what}{", beside an older recipe" if older else ""}', (E.stands(s), 'time old' if s.stat().st_mtime_ns == before['.'][0] else 'TIME NEW', R.make.changed(s / 'recipe/mix')[:2], got[:230]))
if __name__ == '__main__': R.unittest.main(argv=['x'] + [f'P.{n}' for n in dir(P) if n in ('test_9_case_c', 'test_3_what_it_says')])
