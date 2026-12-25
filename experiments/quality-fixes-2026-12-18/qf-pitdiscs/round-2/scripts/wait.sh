for i in $(seq 34); do grep -q finished ../log/all-$1.txt && break; sleep 5; done; grep "v-\|Error" ../log/all-$1.txt | cut -c1-330
