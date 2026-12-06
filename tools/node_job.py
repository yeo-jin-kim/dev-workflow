"""Bounded watchdog for one fixed argv; stop child group if its service disappears."""
import argparse
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import time
from development_loop import save


def supervise(argv,cwd,job,parent,duration=None,*,deadline=None,wall_deadline=None):
    stop=False
    def interrupted(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
    deadline=time.monotonic()+duration if deadline is None else deadline
    if time.monotonic()>=deadline or (wall_deadline is not None and time.time()>=wall_deadline):
        save(job,{"status":"finished","reason":"deadline_or_interrupt","pgid":None,"returncode":2});return 2
    if os.getppid()!=parent:
        save(job,{'status':'finished','reason':'service_disappeared_before_dispatch','pgid':None,'returncode':2});return 2
    process=subprocess.Popen(argv,cwd=cwd,start_new_session=True)
    state={'status':'running','pid':process.pid,'pgid':process.pid,'watchdog':os.getpid()};save(job,state)
    reason='completed'
    while process.poll() is None:
        if stop or os.getppid()!=parent or time.monotonic()>=deadline or (wall_deadline is not None and time.time()>=wall_deadline):
            reason='service_disappeared' if os.getppid()!=parent else 'deadline_or_interrupt'
            try:os.killpg(process.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:os.killpg(process.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                process.wait()
            break
        time.sleep(.05)
    if reason=='completed' and (time.monotonic()>=deadline or (wall_deadline is not None and time.time()>=wall_deadline)):reason='deadline_or_interrupt'
    # Descendants must not outlive the directly supervised worker either.
    try:os.killpg(process.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    state.update(status='finished',reason=reason,returncode=process.returncode, outcome=('worker_failed' if process.returncode else 'completed') if reason=='completed' else reason);save(job,state)
    return process.returncode if reason=='completed' else 2

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--command',type=Path,required=True);p.add_argument('--job',type=Path,required=True)
    p.add_argument('--parent',type=int,required=True);p.add_argument('--cwd',required=True)
    group=p.add_mutually_exclusive_group(required=True);group.add_argument('--duration',type=float);group.add_argument('--deadline-monotonic',type=float)
    p.add_argument('--deadline-wall',type=float)
    a=p.parse_args()
    if a.deadline_wall is not None and not math.isfinite(a.deadline_wall):raise ValueError('Invalid wall deadline')
    remaining=a.duration if a.duration is not None else a.deadline_monotonic-time.monotonic()
    if not math.isfinite(remaining) or remaining>3600 or (a.duration is not None and remaining<=0):raise ValueError('Invalid watchdog deadline')
    return supervise(json.loads(a.command.read_text()),a.cwd,a.job,a.parent,a.duration,deadline=a.deadline_monotonic,wall_deadline=a.deadline_wall)
if __name__=='__main__':raise SystemExit(main())
