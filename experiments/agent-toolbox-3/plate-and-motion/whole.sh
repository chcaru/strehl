#!/bin/bash
# One piece from three films that start in the same frame: it comes into being, turns once, and is entered.
D=$1
ffmpeg -y -v error -i $D/rise.mp4 -i $D/turn.mp4 -i $D/dive.mp4 -filter_complex "[0][1]xfade=transition=fade:duration=0.5:offset=6.0[a];[a][2]xfade=transition=fade:duration=0.4:offset=11.6,split[b][c];[c]scale=720:900:flags=lanczos,setparams=color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709[d];[b]setparams=color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709[e]" -map "[e]" -c:v libx264 -preset slow -crf 22 -refs 4 -threads 6 -movflags +faststart $D/weevil.mp4 -map "[d]" -c:v libx264 -preset veryslow -crf 27 -refs 4 -threads 6 -movflags +faststart $D/weevil-phone.mp4
