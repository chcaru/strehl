#!/bin/bash
# End-to-end check: the README's step 4 commands, as written but for the album name, in the scratch
# monorepo worktree, with this PC's ffmpeg.
#   site.sh WORKTREE STATE STAGING ALBUM OUT.log
# STATE: the scratch LOCALAPPDATA whose Strehl\projects.json is the history to read (never the owner's).
# STAGING: scratch PHOTOS_STAGING_DIR. Variables naming R2, AWS, CLOUDFLARE or RCLONE are removed.
set -u
wt="$1"; state="$2"; staging="$3"; album="$4"; log="$5"
case "$wt$state$staging" in *strehl-scratch*) ;; *) echo "not scratch"; exit 2;; esac
for v in $(env | grep -o '^[A-Za-z0-9_]*' | grep -Ei 'R2|AWS|CLOUDFLARE|RCLONE'); do unset "$v"; done
export LOCALAPPDATA="$state" PHOTOS_STAGING_DIR="$staging"
cd "$wt" || exit 2
{
  echo "\$ python tools/photos/build_photos.py $album"
  python tools/photos/build_photos.py "$album" 2>&1
  code=$?
  echo "exit $code"
  if [ $code -eq 0 ]; then
    echo "\$ python tools/photos/build_travel_assets.py $album --hdr-only"
    python tools/photos/build_travel_assets.py "$album" --hdr-only 2>&1
    echo "exit $?"
  else
    echo "(build_travel_assets.py not run: the first step stopped)"
  fi
  echo "\$ git status --short"
  git status --short
  echo "\$ git diff --stat app/src/data/photos.json"
  git diff --stat app/src/data/photos.json
} > "$log" 2>&1
cat "$log"
