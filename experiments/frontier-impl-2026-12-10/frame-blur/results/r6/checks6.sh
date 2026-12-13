#!/bin/sh
S=/c/strehl-scratch/impl/frame-blur/cargo.sh
sh $S build6 build --release --locked -p strehl-cli --bin strehl
cp /c/strehl-scratch/impl/wt/frame-blur/target/release/strehl.exe /c/strehl-scratch/impl/frame-blur/bin/strehl-after.exe
sh $S unit6b test --locked -p strehl-cli --lib -- follow_smear
sh $S test-ui6 test --locked -p strehl-ui
sh $S clippy-cli6 clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings
sh $S clippy-ui6 clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings
sh $S test-capture6 test --locked -p strehl-capture
sh $S test-capture-nodef6 test --locked -p strehl-capture --no-default-features
echo done > /c/strehl-scratch/impl/frame-blur/logs/checks6.done
