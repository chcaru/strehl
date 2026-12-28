# one of my card jobs at a time: bash mine.sh <command...>
until mkdir /g/strehl-work/tb-review-engine-recipe/mycard 2>/dev/null; do sleep 3; done; trap 'rmdir /g/strehl-work/tb-review-engine-recipe/mycard' EXIT; "$@"
