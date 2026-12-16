"""Measure CPU time (one logical core) and memory of the complete systemd unit."""
import argparse
import json
from pathlib import Path
import subprocess
import time

def processes():
    group=subprocess.check_output(['systemctl','--user','show','yukino-pet.service','-p','ControlGroup','--value'],text=True).strip()
    if not group.endswith('/yukino-pet.service'):
        raise SystemExit('No active Yukino service')
    return sorted(map(int,(Path('/sys/fs/cgroup'+group)/'cgroup.procs').read_text().split()))

def sample(pids):
    result=[]
    for pid in pids:
        info=Path('/proc')/str(pid)
        maps={}
        for line in (info/'smaps_rollup').read_text().splitlines()[1:]:
            key,value=line.split(':',1)
            maps[key]=int(value.strip().split()[0])
        # Per-process CPU time including renderer threads, in ticks.
        times=(info/'stat').read_text().split(') ',1)[1].split()
        result.append((int(times[11])+int(times[12]),maps['Rss'],maps['Pss'],
                       maps['Private_Clean']+maps['Private_Dirty']))
    return [sum(fields) for fields in zip(*result)]

if __name__=='__main__':
    import os
    parser=argparse.ArgumentParser()
    parser.add_argument('seconds',type=float,nargs='?',default=30)
    args=parser.parse_args()
    pids=processes()
    start=sample(pids)
    t=time.monotonic()
    time.sleep(args.seconds)
    end=sample(pids)
    elapsed=time.monotonic()-t
    if processes()!=pids:
        raise SystemExit('Processes changed, rerun on a stable session')
    cpu=(end[0]-start[0])/os.sysconf('SC_CLK_TCK')/elapsed*100
    print(json.dumps(dict(seconds=round(elapsed,2),pids=pids,cpu_one_core_pct=round(cpu,3),
        ticks=end[0]-start[0],rss_MiB=round(end[1]/1024,2),pss_MiB=round(end[2]/1024,2),
        private_MiB=round(end[3]/1024,2))))
