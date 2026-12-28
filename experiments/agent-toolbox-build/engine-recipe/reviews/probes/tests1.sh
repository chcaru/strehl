. /g/strehl-work/tb-review-engine-recipe/env.sh
bash $S/q.sh build testbuild.log cargo test --locked --jobs 4 -p strehl-cli --lib --bins --tests --no-run
