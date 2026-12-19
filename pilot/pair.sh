#!/bin/bash
set -eu
trap 'bash pilot/storage.sh 0' EXIT
for delay in 0 10; do
 bash pilot/storage.sh "$delay"
 runuser -u hdfslab -- bash pilot/run.sh 100 2000
done
