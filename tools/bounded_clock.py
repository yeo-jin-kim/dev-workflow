"""Persist observed clock high-water marks without rewriting original allocations."""
import time
from development_loop import lock
from review_intake import durable as save, strict_read as read


def remaining(created_wall, created_mono, wall_deadline, mono_deadline, watermark=None):
    now,mono=time.time(),time.monotonic()
    if now<created_wall or mono<created_mono or (now-mono)-(created_wall-created_mono)<-1:
        raise ValueError('Clock/system moved backwards; allowance not renewed')
    left=min(wall_deadline-now,mono_deadline-mono)
    if watermark is not None:
        watermark.parent.mkdir(parents=True,exist_ok=True)
        with lock(watermark.with_suffix('.lock')):
            prior=read(watermark) if watermark.exists() else {}
            if now+1<prior.get('wall',now) or mono+1<prior.get('mono',mono):
                raise ValueError('Observed clock moved backwards; allowance not renewed')
            left=min(left,prior.get('remaining',left))
            save(watermark,{'wall':max(now,prior.get('wall',now)),'mono':max(mono,prior.get('mono',mono)),'remaining':left})
    if left<=0:raise TimeoutError('Cumulative deadline exhausted')
    return left
