import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib
M = pathlib.Path('G:/strehl-work/tb-review-wholejobs4/mended/scripts/bench')
def r(f, *pairs):
    s = (M / f).read_text('utf-8')
    for a, b in pairs: assert s.count(a) == 1, a; s = s.replace(a, b)
    (M / f).write_text(s, 'utf-8', newline='\n')
r('render.py', ("    rest, known, switches = iter(words[2:] if words[1:2] == ['stack'] else ()),", "    rest, known, switches = words[2:] if words[1:2] == ['stack'] else [],"),
  ("    for word in rest:\n        if word[:2] == '--':", "    rest.reverse()\n    take = lambda: rest.pop() if rest and rest[-1].partition('=')[0] not in known else ''      # a value may be left out: then an option stands here\n    while rest:\n        word = rest.pop()\n        if word[:2] == '--':"),
  ("                next(rest, None)\n", "                take()\n"), ("value if given_ else next(rest, '')", "value if given_ else take()"),
  ("                                                       re.search(r'[\\\\/]', value)):", "                                                       re.search(r'[\\\\/]', value) or not name.upper().startswith('STREHL_') and (at / value).is_dir()):"))
r('closed.py', ("    except OSError:\n        return False\n\n\ndef _shot", "    except (FileNotFoundError, NotADirectoryError):\n        return False\n    except OSError as why:\n        raise Closed(f'{folder} cannot be listed now, so nobody can say whether shots lie in it: {why}') from None\n\n\ndef _shot"))
