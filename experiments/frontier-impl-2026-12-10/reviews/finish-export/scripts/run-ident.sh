#!/bin/sh
# run-ident.sh: off-is-identical runs. Each arm is one process per master.
# Writes hashes to ident/<arm>/<case>.sha and deletes the exported files
# after hashing (disk).
S=/c/strehl-scratch/impl/review-finish
P="C:/Users/chris/Pictures/Strehl"
WEEVIL="$P/strehl-1795462016034-76572-0/master.tiff"
WING="$P/strehl-1795715293316-42828-0/master.tiff"
R="C:/strehl-scratch/impl/review-finish/recipes"
J="C:/strehl-scratch/impl/review-finish/jobs"
one() { # arm bin value case master recipe jobs
  arm=$1; bin=$2; val=$3; case=$4; master=$5; recipe=$6; jobs=$7
  out="$S/ident/$arm/$case"
  rm -rf "$out"; mkdir -p "$S/ident/$arm"
  if [ "$val" = "UNSET" ]; then
    env -u STREHL_RESIZE_ORDER "$S/bin-$bin/d5-export.exe" "$master" "$recipe" "$J/$jobs.json" "$out" > "$out.log" 2>&1
  else
    STREHL_RESIZE_ORDER="$val" "$S/bin-$bin/d5-export.exe" "$master" "$recipe" "$J/$jobs.json" "$out" > "$out.log" 2>&1
  fi
  rc=$?
  echo "$arm $case rc=$rc" >> "$S/ident.rc"
  (cd "$out" && sha256sum $(ls | grep -v receipt.json | sort)) > "$S/ident/$arm/$case.sha"
  cp "$out/receipt.json" "$S/ident/$arm/$case.receipt.json" 2>/dev/null
  rm -rf "$out"
}
: > "$S/ident.rc"
for spec in "base base UNSET" "unset head UNSET" "off head off" "junk1 head linear_first" "junk2 head LINEAR-FIRST" "junk3 head yes" "on head on" "lf head linear-first"; do
  set -- $spec
  one $1 $2 $3 weevil "$WEEVIL" "$R/weevil.json" ident
  one $1 $2 $3 wing "$WING" "$R/wing.json" ident
  one $1 $2 $3 weevil-window "$WEEVIL" "$R/weevil-window.json" ident
  one $1 $2 $3 weevil-turned "$WEEVIL" "$R/weevil-turned.json" ident
done
for spec in "base base UNSET" "unset head UNSET" "lf head linear-first"; do
  set -- $spec
  one $1 $2 $3 wing-full "$WING" "$R/wing.json" full
done
