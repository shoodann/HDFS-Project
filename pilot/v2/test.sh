#!/bin/bash
set -euo pipefail
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH=$JAVA_HOME/bin:/opt/hadoop-3.5.0/bin:$PATH HADOOP_CONF_DIR=/home/hdfslab/hdfs-lab/0
d=$(mktemp -d /tmp/pair.XXXX)
echo "$d"
chown hdfslab "$d"
cp=$(hadoop classpath --glob)
javac -cp "$cp" -d "$d" pilot/Probe.java pilot/v2/Trial.java
hdfs fsck /pilot -files -blocks -locations >"$d/before"
for i in {0..11}; do
 for p in rf ec; do
  if ((i%2)); then p=$([[ $p == rf ]] && echo ec || echo rf); fi
  for x in 0 10; do
   if ((i/2%2)); then x=$((10-x)); fi
   echo "${i}_${p}_$x"
  done
 done
done >"$d/order"
python3 pilot/monitor.py >"$d/metrics.jsonl" &
mon=$!
trap 'bash pilot/storage.sh 0; kill "$mon" || true' EXIT
runuser -u hdfslab -- java -Xmx512m -cp "$d:$cp" Trial "$d" &
client=$!
dev=$(basename "$(readlink -f /dev/mapper/hdfs_pilot_dn5)")
while read -r trial; do
 until [[ -e $d/ready$trial ]]; do kill -0 "$client"; sleep .05; done
 bash pilot/storage.sh "${trial##*_}" >>"$d/map"
 runuser -u hdfslab -- python3 pilot/evict.py
 cat "/sys/block/$dev/stat" >>"$d/stats"
 touch "$d/go$trial"
 until [[ -e $d/done$trial ]]; do kill -0 "$client" || [[ -e $d/done$trial ]]; sleep .02; done
 cat "/sys/block/$dev/stat" >>"$d/stats"
done <"$d/order"
wait "$client"
hdfs fsck /pilot -files -blocks -locations >"$d/after"
mkdir -p pilot/v2/results
cp "$d"/{before,after,order,map,reads.csv,stats,metrics.jsonl} pilot/v2/results/
