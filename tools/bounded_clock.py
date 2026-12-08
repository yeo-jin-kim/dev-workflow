"""Persist observed clock high-water marks without rewriting original allocations."""
import time
from contextlib import contextmanager, ExitStack
from development_loop import lock
from review_intake import durable as save, strict_read as read


@contextmanager
def watermark_lock(path):
    """Wait briefly for a cooperating clock writer; never retry the guarded body."""
    until=time.monotonic()+1
    with ExitStack() as stack:
        while True:
            if time.monotonic()>=until:raise BlockingIOError('Clock bookkeeping acquisition window exhausted')
            try:
                stack.enter_context(lock(path))
            except BlockingIOError:
                left=until-time.monotonic()
                if left<=0:raise
                time.sleep(min(.005,left));continue
            if time.monotonic()>=until:raise BlockingIOError('Clock bookkeeping acquisition window exhausted')
            break
        yield


def sample(created_wall,created_mono,wall_deadline,mono_deadline):
    now,mono=time.time(),time.monotonic()
    if now<created_wall or mono<created_mono or (now-mono)-(created_wall-created_mono)<-1:
        raise ValueError('Clock/system moved backwards; allowance not renewed')
    return now,mono,min(wall_deadline-now,mono_deadline-mono)


def remaining(created_wall, created_mono, wall_deadline, mono_deadline, watermark=None):
    if watermark is None:
        _,_,left=sample(created_wall,created_mono,wall_deadline,mono_deadline)
    else:
        watermark.parent.mkdir(parents=True,exist_ok=True)
        with watermark_lock(watermark.with_suffix('.lock')):
            # Waiting consumes the same original wall/monotonic allowance.
            now,mono,left=sample(created_wall,created_mono,wall_deadline,mono_deadline)
            prior=read(watermark) if watermark.exists() else {}
            if now+1<prior.get('wall',now) or mono+1<prior.get('mono',mono):
                raise ValueError('Observed clock moved backwards; allowance not renewed')
            left=min(left,prior.get('remaining',left))
            save(watermark,{'wall':max(now,prior.get('wall',now)),'mono':max(mono,prior.get('mono',mono)),'remaining':left})
    if left<=0:raise TimeoutError('Cumulative deadline exhausted')
    return left
