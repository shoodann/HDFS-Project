# V5 VM Deployment Plan

Status: proposed; hardware inventory and experiments pending. V5_MAIN_PROTOCOL.md remains the scientific protocol.

## Platform

Six Ubuntu Server 24.04 guests: one NameNode/client and five DataNodes. Proposed per DataNode: 2 vCPU, 2 GiB RAM, 12 GiB OS disk, 24 GiB dedicated virtual data disk, ext4, Hadoop 3.5.0, JDK 17, identical dm-delay mapping. Final allocation depends on measured host capacity. Use a virtual Ethernet network.

## Validation sequence

1. Inventory host CPU, memory, free disk space and virtualization support.
2. Establish symmetric guest storage, verify HDFS placement and calibrate dm-delay on every DataNode.
3. Measure guest network latency, guest scheduling, page cache, block I/O and host resource contention.
4. Repeat tracing-overhead calibration with monitoring off, minimal and full.
5. Review readiness results before starting the main protocol.

## Experimental stages

- V5a: single-host virtual cluster, controlled matched-address cache experiments, natural RF3/hedged RF3/EC policy comparison, request-load experiments and real Parquet query validation.
- V5b: repeat scientifically important conditions on five physical computers (three Windows and two Macs), each hosting a Linux VM. Match software and record hardware differences; compare each DataNode with its own healthy baseline.

Independent guest kernels and page caches improve isolation. Physical CPU, memory bandwidth, disk and hypervisor resources remain shared in V5a. Measure host CPU, disk latency/queue depth, memory pressure and VM contention. V5b tests generalization across physical failure domains. No V5a/V5b measurements have been collected yet.
