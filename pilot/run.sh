#!/bin/bash
set -eu
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH=$JAVA_HOME/bin:/opt/hadoop-3.5.0/bin:$PATH HADOOP_CONF_DIR=$HOME/hdfs-lab/0
cd "$(dirname "$0")"
out=$HOME/hdfs-lab/run-$(date +%s)
mkdir "$out"
echo "$out"
cp=$(hadoop classpath --glob)
javac -cp "$cp" -d "$out" Probe.java
for policy in rf ec; do
 java -Xmx768m -cp "$out:$cp" Probe "$policy" 20 20 >"$out/$policy-warm.csv"
done
hdfs fsck /pilot -files -blocks -locations >"$out/placement.log"
python3 monitor.py >"$out/metrics.jsonl" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for policy in rf ec; do
 python3 evict.py
 java -Xmx768m -cp "$out:$cp" Probe "$policy" "${1:-100}" "${2:-2000}" >"$out/$policy.csv"
done
sleep 2
python3 report.py "$out"
python3 join.py "$out"
