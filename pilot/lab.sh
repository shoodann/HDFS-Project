#!/bin/bash
set -eu
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export HADOOP_HOME=/opt/hadoop-3.5.0
export PATH=$JAVA_HOME/bin:$HADOOP_HOME/bin:$PATH
if [[ $1 == start ]]; then mountpoint -q "$HOME/hdfs-lab/5/data" || exit 1; fi
export HADOOP_HEAPSIZE_MAX=384
base=$HOME/hdfs-lab
mkdir -p "$base"
for i in 0 1 2 3 4 5; do
 d=$base/$i
 mkdir -p "$d"
 export HADOOP_CONF_DIR=$d HADOOP_PID_DIR=$d HADOOP_LOG_DIR=$d HADOOP_IDENT_STRING=pilot$i
 role=datanode
 if ((i==0)); then role=namenode; fi
 if [[ $1 == stop ]]; then hdfs --daemon stop $role; continue; fi
 python3 - "$i" "$d" <<'PY'
import sys,pathlib
i=int(sys.argv[1]); d=pathlib.Path(sys.argv[2])
def xml(name,props):
 (d/(name+'-site.xml')).write_text('<configuration>'+''.join(f'<property><name>{k}</name><value>{v}</value></property>' for k,v in props.items())+'</configuration>')
xml('core',{'fs.defaultFS':'hdfs://127.0.0.1:19000','hadoop.tmp.dir':str(d/'tmp')})
xml('hdfs',{'dfs.namenode.name.dir':str(d/'name'),'dfs.datanode.data.dir':str(d/'data'),'dfs.namenode.http-address':'127.0.0.1:19001','dfs.namenode.datanode.registration.ip-hostname-check':'false','dfs.datanode.address':f'127.0.0.1:{19100+i}','dfs.datanode.http.address':f'127.0.0.1:{19200+i}','dfs.datanode.ipc.address':f'127.0.0.1:{19300+i}','dfs.replication':'3'})
PY
 if [[ $i == 0 && ! -e $d/name/current/VERSION ]]; then hdfs namenode -format -nonInteractive >"$d/format.log" 2>&1; fi
 hdfs --daemon start $role
done
if [[ $1 == start ]]; then
 export HADOOP_CONF_DIR=$base/0
 sleep 6
 hdfs dfsadmin -safemode wait
 hdfs dfsadmin -report | grep 'Live datanodes (5)'
 hdfs dfs -mkdir -p /pilot/ec /pilot/rf
 hdfs ec -enablePolicy -policy RS-3-2-1024k
 hdfs ec -setPolicy -path /pilot/ec -policy RS-3-2-1024k
fi
