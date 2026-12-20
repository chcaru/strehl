#!/bin/sh
# Lane qf-huekeep round 3: the review's measures (my adapted copy) on the decoded exports, capped hue-light.
cd C:/strehl-scratch/impl/qf-huekeep
E=exports
run() { python scripts/rev/rev.py "$@" > tables/r3-rev-$1.txt 2>&1; echo "$1 $?"; }
( run dragonfly dump/r3-dragonfly $E/base/dragonfly-hdr.avif $E/hue-light/dragonfly-hdr.avif $E/hue/dragonfly-hdr.avif
  run green-scarab dump/r3-green-scarab $E/base/green-scarab-hdr.avif $E/hue-light/green-scarab-hdr.avif $E/hue/green-scarab-hdr.avif
  run green-gold-pub dump/r3-green-gold-pub $E/unset-h4/green-gold-pub-hdr.avif $E/hue-light/green-gold-pub-hdr.avif ) &
( run glitter-weevil dump/r3-glitter-weevil $E/base/glitter-weevil-hdr.avif $E/hue-light/glitter-weevil-hdr.avif $E/hue/glitter-weevil-hdr.avif
  run butterfly dump/r3-butterfly $E/base/butterfly-hdr.avif $E/hue-light/butterfly-hdr.avif $E/hue/butterfly-hdr.avif
  run green-gold-scarab dump/r3-green-gold-scarab $E/unset-h3/green-gold-scarab-hdr.avif $E/hue-light/green-gold-scarab-hdr.avif C:/strehl-scratch/impl/qf-review-huekeep/exports/hue/green-gold-scarab-hdr.avif ) &
wait
