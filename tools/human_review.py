"""Revision-bound human test instructions; never execution or merge authority."""
import argparse
import hashlib
from pathlib import Path
import json
import workflow_jobs as jobs
from review_presentation import binding
from review_intake import control_file, strict_read as read, durable as save


def validate(guide):
    if not isinstance(guide,dict) or guide.get('schema_version')!=1:
        raise ValueError('Versioned human review guide required')
    for field in ['purpose','before','expected']:
        bilingual(guide.get(field))
    steps=guide.get('steps')
    if not isinstance(steps,list) or not 1<=len(steps)<=12:raise ValueError('One to twelve human steps required')
    for step in steps:bilingual(step)
    return guide


def bilingual(value):
    if not isinstance(value,dict) or set(value)!={'en','ko'} or any(not isinstance(v,str) or not 1<=len(v.strip())<=4000 for v in value.values()):
        raise ValueError('Complete English and Korean review text required')


def attach(key,path,reference):
    if not isinstance(reference,str) or not reference.strip():raise ValueError('Operator guide reference required')
    state=jobs.status(key)
    if not state.get('canRetest'):raise ValueError('Current verified candidate required')
    path=control_file(str(path),'projects');guide=validate(read(path));report=read(jobs.private(state['report']))
    content={'work_item':key,'binding':binding(report),'guide':guide,'reference':reference.strip()}
    content['digest']=jobs.sha(content)
    folder=jobs.private(jobs.ROOT/'.local/review-guides'/key);folder.mkdir(parents=True,exist_ok=True)
    record=folder/(content['digest']+'.json')
    if not record.exists():save(record,content,exclusive=True)
    save(folder/'current.json',{'digest':content['digest']})
    return content


def resolve(key,report):
    folder=jobs.private(jobs.ROOT/'.local/review-guides'/key);pointer=folder/'current.json'
    if not pointer.exists():return {'status':'missing'}
    try:
        digest=read(pointer)['digest']
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):raise ValueError('Invalid guide identity')
        value=read(folder/(digest+'.json'))
        if jobs.sha({k:v for k,v in value.items() if k!='digest'})!=digest or value['digest']!=digest or value['work_item']!=key:raise ValueError('Guide changed')
        validate(value['guide'])
        if value['binding']!=binding(report):return {'status':'stale'}
        return dict(value,status='current')
    except (ValueError,OSError,KeyError,TypeError):return {'status':'invalid'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--id',required=True);p.add_argument('--guide',required=True);p.add_argument('--reference',required=True);a=p.parse_args()
    print(json.dumps(attach(a.id,a.guide,a.reference),ensure_ascii=False,indent=2))
