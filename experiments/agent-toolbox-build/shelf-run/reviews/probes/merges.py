"""Which merges that the two finishes name hold a recipe-line card's line, by name and value? Reads text only."""
import pathlib, tomllib
R = pathlib.Path(__file__).resolve().parents[5]
cards = {f.stem: tomllib.loads(f.read_text('utf-8')) for f in R.glob('shelf/*/*.toml') if f.name != 'card.toml'}
print('cards that have their lines on main:', cards)
for f in sorted(R.glob('finishes/*/finish.toml')):
    for m in tomllib.loads(f.read_text('utf-8'))['merge']:
        s = m['switches']
        print(f.parent.name, m['sha256'][:8], 'haze' if cards['haze'].items() <= s.items() else 'no haze',
              '| ring', s.get('STREHL_GLINT_LAYER_RING'), '| pits', s.get('STREHL_PYRAMID_PITS'))
