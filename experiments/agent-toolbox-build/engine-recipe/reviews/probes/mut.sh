. /g/strehl-work/tb-review-engine-recipe/env.sh; cd $S
until [ -e int.done ]; do sleep 5; done
python -B mutate.py || exit 1
bash q.sh build mutbuild.log cargo test --locked --jobs 4 -p strehl-cli --lib --test pits-whole --no-run
tail -4 mutbuild.log
