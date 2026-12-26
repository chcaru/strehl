"""Probe: does the merge rule's text say that the blur of a bright area can be laid into a dark gap? Fails at 312cc1f03.   python -B probe-texts3.py <root of the checkout>"""
import sys, tomllib, pathlib
t=tomllib.loads((pathlib.Path(sys.argv[1])/'shelf/switches.toml').read_text('utf-8'))['STREHL_PYRAMID_ONE_EXPOSURE']['what'].lower()
ok=any(w in t for w in ('veil','blur','out of focus')); print('sound' if ok else 'ONE_EXPOSURE: nothing on blurred light laid into dark gaps'); sys.exit(not ok)
