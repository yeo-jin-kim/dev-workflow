"""Opt-in local OS notices; fixed status text, no request/source content or retries."""
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from development_loop import lock
from review_intake import strict_read as read, durable as save
import workflow_jobs as jobs

MESSAGES={'awaiting_human_retest':'A candidate is ready for review / 수정 후보 검토가 필요합니다','awaiting_owner_review':'A proposal needs review / 제안 검토가 필요합니다','completed':'Approved goals finished / 승인한 작업이 완료되었습니다','decision_required':'Your decision is needed / 사용자 결정이 필요합니다','budget_exhausted':'Execution allowance exhausted / 실행 한도를 소진했습니다','interrupted':'Execution interrupted / 실행이 중단되었습니다','needs_context':'More context is needed / 추가 맥락이 필요합니다','no_repair_needed':'No fault reproduced / 오류가 재현되지 않았습니다'}


def flush(identities,since):
    if sys.platform!='darwin':return {'status':'unsupported','attempted':0}
    folder=jobs.private(jobs.ROOT/'.local/desktop-notifications');folder.mkdir(parents=True,exist_ok=True)
    attempted=0
    with lock(folder/'delivery.lock'):
        for path in (jobs.ROOT/'.local/notifications').glob('*.json'):
            try:event=read(path)
            except (ValueError,OSError):continue
            if not isinstance(event,dict):continue
            key=event.get('id','')
            if not re.fullmatch('[a-f0-9]{64}',key) or event.get('identity') not in identities or event.get('status') not in MESSAGES or not isinstance(event.get('at'),(float,int)) or event['at']<since:continue
            claim=folder/(key+'.attempt.json')
            if claim.exists():continue  # Ambiguous OS delivery is never duplicated after restart.
            save(claim,{'event':key,'at':time.time(),'meaning':'Attempt claimed, not proof of user receipt'},exclusive=True)
            text=MESSAGES[event['status']]
            command=['/usr/bin/osascript','-e','display notification '+json.dumps(text,ensure_ascii=False)+' with title "Development workflow / 개발 워크플로"']
            result={'event':key,'at':time.time(),'status':'delivery_unverified'}
            try:
                completed=subprocess.run(command,capture_output=True,timeout=10)
                result['status']='submitted_to_os' if completed.returncode==0 else 'os_rejected'
                result['exit_code']=completed.returncode
            except (OSError,subprocess.TimeoutExpired):pass
            save(folder/(key+'.result.json'),result,exclusive=True);attempted+=1
    return {'status':'attempted','attempted':attempted,'meaning':'OS submission does not prove display or user receipt'}
