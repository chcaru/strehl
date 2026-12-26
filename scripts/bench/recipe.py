"""Recipe files: read one, and start one for another stack. The engine's own check is `strehl stack --recipe-check`.

    python scripts/bench/recipe.py identity <stack folder>             the line for [stack] files
    python scripts/bench/recipe.py start-from <old recipe> <stack folder> <new recipe>
"""
import json
import pathlib
import sys
import tomllib

if __package__:
    from . import closed
    from .render import Refused, identity, refuse_place
else:
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import closed
    from render import Refused, identity, refuse_place

FORMAT = 0      # provisional; crates/strehl-cli/src/recipe.rs is the judge of the format


def read(path):
    return tomllib.loads(pathlib.Path(path).read_text('utf-8-sig'))


def arguments(path):
    return read(path).get('engine', {}).get('arguments', [])


def _text(value):
    return json.dumps(value, ensure_ascii=False)


def start_from(old, stack, new):
    """A new recipe for `stack`: [engine], and the [merge] lines with their reasons. Nothing that hangs on the old animal."""
    new = pathlib.Path(new)
    refuse_place(new)
    if new.exists():
        raise Refused('%s is there already. Nothing is overwritten.' % new)
    recipe = read(old)
    engine, merge = recipe.get('engine', {}), dict(recipe.get('merge', {}))
    why, label = merge.pop('why', {}), recipe.get('stack', {}).get('label', 'another stack')
    lines = ['# Started from the recipe of %s. Every reason below was found there: look for it here,' % label,
             '# give its place on this animal, and take out a line that this animal does not need.',
             'format = %d' % FORMAT, '', '[stack]', 'label = "NAME THIS STACK"', 'files = "%s"' % identity(stack),
             '', '[engine]']
    lines += ['%s = %s' % (k, _text(engine[k])) for k in ('program', 'build', 'arguments') if k in engine]
    lines += ['', '[engine.settings]'] + ['%s = %s' % (k, _text(v)) for k, v in engine.get('settings', {}).items()]
    lines += ['', '[merge]'] + ['%s = %s' % (k, _text(v)) for k, v in merge.items()] + ['', '[merge.why]']
    for key, reason in why.items():
        reason = reason if isinstance(reason, str) else reason['reason']
        lines.append('%s = %s' % (key, _text('from %s: %s' % (label, reason))))
    try:
        with closed.new(new) as part:                       # a file that came meanwhile is somebody's own
            part.write_text('\n'.join(lines) + '\n', 'utf-8', newline='\n')
    except FileExistsError as why:
        raise Refused(str(why)) from None
    kept = ('format', 'engine', 'merge')
    return ['[%s]' % k for k in recipe if k not in kept] + (['places'] if any('at' in w for w in why.values()
                                                                              if isinstance(w, dict)) else [])


def main(words):
    if words[:1] == ['identity'] and len(words) == 2:
        print('files = "%s"' % identity(words[1]))
    elif words[:1] == ['start-from'] and len(words) == 4:
        left = start_from(*words[1:])
        print('wrote %s\nleft behind: %s' % (words[3], ', '.join(left) or 'nothing'))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (Refused, OSError, tomllib.TOMLDecodeError) as refusal:
        sys.exit('REFUSED: %s' % refusal)
