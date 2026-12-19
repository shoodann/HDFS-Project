#!/bin/bash
set -eu
export DEBIAN_FRONTEND=noninteractive
test -x /usr/lib/jvm/java-17-openjdk-amd64/bin/javac
id hdfslab >/dev/null 2>&1 || useradd -m -s /bin/bash hdfslab
modprobe dm-delay
dmsetup targets
echo '04ab94496cc00c8b7a28d03f6308eff8d2a4e7f37a9da5e8e086e4d6fc990e7a94d661908f6a6136039536efb362614b8aecdef185b5fb8ed588f0b152c7aa16  work/h.tgz' | sha512sum -c -
if [[ ! -x /opt/hadoop-3.5.0/bin/hdfs ]]; then tar xzf work/h.tgz -C /opt; fi
if ! mountpoint -q /home/hdfslab/hdfs-lab/5/data; then
 if [[ -e /var/tmp/hdfs-pilot-dn5.img ]]; then bash pilot/storage.sh mount; else bash pilot/storage.sh init; fi
fi
chown hdfslab:hdfslab /home/hdfslab/hdfs-lab{,/5}
runuser -u hdfslab -- bash pilot/lab.sh start
