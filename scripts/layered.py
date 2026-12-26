"""Refuses a picture whose layers a script would lose without a word.

A layer is light of somebody's own that lies in the photograph's settings: `layer` in `scripts/bench/history.py`. The
older scripts here read a file's pixels and write others. From a master they would show the photograph without its
layers; from an exported picture they would write one that does not say any more that its light was drawn or added.
"""
import json
import re
from pathlib import Path

ENDS = '.strehl-edits.json'
INSTEAD = ("Make it with develop(S, out=...) of scripts/bench, or export it from Develop: those lay the layers and say "
           "their marks in the file and beside it")


def refuse(picture):
    """Ends the script, in words, if this picture has layers in its settings or in its own light."""
    picture = Path(picture)
    record = picture.with_name(picture.name + '.made.toml')
    beside = [picture.with_name(picture.stem + ENDS)]
    if picture.stem == 'master':                    # the linear master of whichever photograph lies beside it: Develop opens this one for it
        beside = sorted(picture.parent.glob('*' + ENDS))
    for settings in beside:
        if not settings.is_file():
            continue
        layers = json.loads(settings.read_text('utf-8')).get('layers')
        if layers:
            names = ', '.join(str(q.get('name') or f'the layer of step {q.get("id")}') for q in layers)
            raise SystemExit(f'{picture}: its settings, {settings.name}, have layers ({names}), and this script reads the pixels under them, '
                             f'so what it writes would be without them. {INSTEAD}.')
    said = re.search(r'^layers = (\[.*\])', record.read_text('utf-8'), re.M) if record.is_file() else None
    if said and json.loads(said[1]):
        raise SystemExit(f'{picture}: {record.name} says that layers changed its light ({", ".join(json.loads(said[1]))}), '
                         f'and what this script writes would not say so. {INSTEAD}.')
