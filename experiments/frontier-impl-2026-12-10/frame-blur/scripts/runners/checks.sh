#!/bin/sh
S=/c/strehl-scratch/impl/frame-blur/cargo.sh
sh $S test-cli test --locked -p strehl-cli --lib
sh $S test-capture test --locked -p strehl-capture
sh $S test-capture-nodef test --locked -p strehl-capture --no-default-features
sh $S clippy-cli clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings
sh $S clippy-ui clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings
echo checks done > /c/strehl-scratch/impl/frame-blur/logs/checks.done
