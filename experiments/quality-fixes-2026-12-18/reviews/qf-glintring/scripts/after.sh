#!/usr/bin/env bash
# after.sh <subject>: once its reference is there, all of the review's comparisons on it
cd /c/strehl-scratch/impl/qf-review-glintring; n=$1; G=/g/strehl-work/qf-review-glintring
until [ -e $G/truth-$n.npz ]; do sleep 10; done; sleep 5; mkdir -p res
python paste.py $n > res/paste-$n.txt 2>&1; python glints.py $n > res/glints-$n.txt 2>&1; python veil.py $n > res/veil-$n.txt 2>&1; python f3own.py $n default ring rim both > res/f3own-$n.txt 2>&1
until [ $(ls /c/strehl-scratch/impl/locks/queue | grep -c qf-review-glintring) -lt 2 ]; do sleep 7; done
python -I run.py batch-$n.txt; python seen.py $n > res/seen-$n.txt 2>&1; python nearer.py $n > res/nearer-$n.txt 2>&1; rm -f $G/paste/$n-*.tiff; echo after $n done
