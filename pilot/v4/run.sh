#!/bin/bash
set -euo pipefail
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH=$JAVA_HOME/bin:/opt/hadoop-3.5.0/bin:$PATH HADOOP_CONF_DIR=/home/hdfslab/hdfs-lab/0
d=$(mktemp -d /tmp/v4.XXXX)
echo "$d"
chown hdfslab "$d"
export CLASSPATH="$d:$(hadoop classpath --glob)"
javac -cp "$CLASSPATH" -d "$d" pilot/Probe.java pilot/v4/Read4.java
hdfs fsck /pilot -files -blocks -locations >"$d/before"
python3 pilot/monitor.py >"$d/metrics.jsonl" &
mon=$!
trap 'bash pilot/storage.sh 0; kill "$mon" || true' EXIT
python3 pilot/v4/collect.py "$d" "$1"
hdfs fsck /pilot -files -blocks -locations >"$d/after"
cp -r "$d" "pilot/v4/$(basename "$d")"
