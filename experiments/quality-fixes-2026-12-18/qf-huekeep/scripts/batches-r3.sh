#!/bin/sh
# Lane qf-huekeep round 3: three batches in turn, each one ticket and one hold of at most 8 minutes.
cd C:/strehl-scratch/impl/qf-huekeep
export QFK_HEAD_TAG=head4 QFK_OUT_SUFFIX=-h4
W1=5952,2496,384,384; W2=9024,1536,384,384; W3=5760,3072,384,384; W4=0,1344,384,384; W5=4800,4224,384,384
python scripts/batch.py pair:dragonfly:hdr:$W1 pair:dragonfly:hdr:$W2 pair:green-scarab:hdr:$W3 pair:butterfly:hdr:$W4 \
  pair:green-gold-pub:hdr:$W5 \
  unset:dragonfly:hdr:$W1 unset:dragonfly:hdr:$W2 unset:green-scarab:hdr:$W3 unset:butterfly:hdr:$W4 unset:green-gold-pub:hdr:$W5 \
  hue-light:dragonfly:hdr:$W1 hue-light:dragonfly:hdr:$W2 hue-light:green-scarab:hdr:$W3 hue-light:butterfly:hdr:$W4 hue-light:green-gold-pub:hdr:$W5 \
  hue:dragonfly:hdr:$W1 hue:dragonfly:hdr:$W2 hue:green-scarab:hdr:$W3 hue:butterfly:hdr:$W4 hue:green-gold-pub:hdr:$W5 \
  > logs/batch-r3-2.log 2>&1
python scripts/batch.py hue-light:dragonfly:hdr hue-light:green-scarab:hdr hue-light:glitter-weevil:hdr \
  hue-light:butterfly:hdr hue-light:green-gold-scarab:hdr > logs/batch-r3-1.log 2>&1
python scripts/batch.py hue-light:green-gold-pub:hdr unset:green-gold-pub:hdr unset:dragonfly:hdr unset:dragonfly:web \
  hue-light:dragonfly:web > logs/batch-r3-3.log 2>&1
python scripts/batch.py hue-light:dragonfly:sdr-full hue-light:green-scarab:sdr-full hue-light:butterfly:sdr-full \
  hue-light:dragonfly:p3-full hue-light:green-scarab:p3-full hue-light:butterfly:p3-full \
  hue-light:dragonfly:sdr-web hue-light:green-scarab:sdr-web hue-light:butterfly:sdr-web > logs/batch-r3-4.log 2>&1
echo done
