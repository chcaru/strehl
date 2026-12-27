#!/bin/bash
# The engine alone: bash engine.sh. An empty environment but for what Windows needs, my scratch, and no path to any Python or compiler.
# Whoever calls it holds a turn on the card. $LIMIT, if set, is one edge of pure colour for all.
G=/g/strehl-work/tb-review-kept-recipe/probe; W='G:\strehl-work\tb-review-kept-recipe\probe'; OUT=$G/${1:-own}; mkdir -p "$OUT"
S=/g/strehl-work/help-run/bin/strehl-main-6fb285dc6.exe
alone() {   # name, master, settings, more words
  local name=$1 master=$2 settings=$3; shift 3
  rm -f "$OUT/$name.tif" "$OUT/$name.tif.made.toml"
  env -i SYSTEMROOT="$SYSTEMROOT" PATH=/c/Windows/System32 LOCALAPPDATA="$W\\local" APPDATA="$W\\local" TEMP="$W\\tmp" TMP="$W\\tmp" \
    STREHL_COLOUR_LIMIT="${LIMIT:-say}" "$S" develop "$W\\$master" --recipe "$W\\$settings" "$@" --out "$W\\$(basename "$OUT")\\$name.tif" \
    > "$OUT/$name.log" 2>&1
  echo "$name: exit $?, picture $([ -f "$OUT/$name.tif" ] && echo written || echo none). $(grep -h 'colour limit\|Error' "$OUT/$name.log" | cut -c1-260 | tr '\n' ' ')"
}
if [ -n "$WHY" ]; then for k in coded-both coded-light coded-mask; do alone $k $k.tiff plain.json; done; exit; fi      # why.py
alone python trial.tiff plain.json
for k in kept kept-moved kept-brighter kept-one-byte kept-missing kept-other-size; do alone $k cure.tiff "$k\\settings.json" --layers "$W\\$k\\data"; done
alone no-layer cure.tiff plain.json
