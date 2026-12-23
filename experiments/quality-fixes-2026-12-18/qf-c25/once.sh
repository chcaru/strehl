cd /c/strehl-scratch/impl/qf-c25; B=/g/strehl-work/qf-c25/once/release
for v in cold new old; do for k in 1 2 3; do d=C:/strehl-scratch/impl/qf-c25/once/dir-$v-$k
for n in first second; do echo "$v dir $k $n: $($B/once-$v.exe $d | tr '\n' ';')"; done; done; done
ls -la once/dir-new-1 once/dir-old-1
