#!/bin/bash
set -euo pipefail
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH=$JAVA_HOME/bin:/opt/hadoop-3.5.0/bin:$PATH HADOOP_CONF_DIR=/home/hdfslab/hdfs-lab/0
d=$(mktemp -d /tmp/pair.XXXX)
echo "$d"
chown hdfslab "$d"
cp=$(hadoop classpath --glob)
javac -cp "$cp" -d "$d" pilot/Probe.java pilot/v3/Replay.java
hdfs fsck /pilot -files -blocks -locations >"$d/before"
cp pilot/v3/input/* "$d/"
sed -i 's/\r$//' "$d/order"
python3 pilot/monitor.py >"$d/metrics.jsonl" &
mon=$!
trap 'bash pilot/storage.sh 0; kill "$mon" || true' EXIT
runuser -u hdfslab -- java -Xmx512m -cp "$d:$cp" Replay "$d" &
client=$!
dev=$(basename "$(readlink -f /dev/mapper/hdfs_pilot_dn5)")
while read -r trial; do
 until [[ -e $d/ready$trial ]]; do kill -0 "$client"; sleep .05; done
 bash pilot/storage.sh "${trial##*_}" >>"$d/map"
 runuser -u hdfslab -- python3 pilot/evict.py
 cat "/sys/block/$dev/stat" >>"$d/stats"
 date +%s%N >>"$d/time"
 touch "$d/go$trial"
 until [[ -e $d/done$trial ]]; do kill -0 "$client" || [[ -e $d/done$trial ]]; sleep .02; done
 cat "/sys/block/$dev/stat" >>"$d/stats"
 date +%s%N >>"$d/time"
done <"$d/order"
wait "$client"
hdfs fsck /pilot -files -blocks -locations >"$d/after"
mkdir -p pilot/v3/results
cp "$d"/{before,after,time,order,map,reads.csv,stats,metrics.jsonl} pilot/v3/results/
