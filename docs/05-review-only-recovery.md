<!-- document-language: en -->
# Review-only recovery

## Scope and state

An operator can allocate a separate, explicitly authorized review-only allowance
for a published generic `delivery` work item whose independent review was
interrupted. This is not an automatic renewal. Original work-item state,
allocation, deadlines, repair counts, failed output and raw verification remain
unchanged. The new recovery has its own permanent allocation journal and one
supervised dispatch. It never calls implementation, tests, browser execution,
commit, push, merge or graph application. It reuses verified captured checks and
browser receipts, obtains an independent review, rechecks exact-head remote CI
and source/base revisions, validates the final report, then exposes human retest.

Projects with configured dependency probes require fresh validation and are
conservatively refused by this path.

Only an unfinished `reviewing` delivery with no final review receipt, recorded
verdict or pending owner decision is eligible. The original supervisor must have
finished and its process group must be absent. Candidate HEAD, branch, clean tree,
content, task policy, protected inputs, check commands/results, browser bindings,
verification environment and prior CI must match. A known negative verdict cannot
be rerun into approval. Missing evidence or drift requires investigation or a
separate development decision, not this recovery path.

The historical process-group environment variable is reconstructed solely as
launch bookkeeping when comparing environment receipts. Other inherited values,
Python identity and dependency bindings are not discarded. Original browser
harness verification remains strict: generated validator reports must already
be outside that immutable harness. Recovery does not repair malformed evidence.

## Operator interface

Use `projects/review-resume.example.json` as a disabled template. An actual
operator-owned grant must include its stable `grant_id`, exact work-item ID,
candidate SHA and content digest, an owner authorization reference, a bounded
120–3600 second allowance, `kind: review_only`, and `repair_cycles: 0`.
Do not enable the example as authorization inferred from review notes.

```sh
python tools/workflow_jobs.py prepare-review --grant projects/.local/review-grant.json
python tools/workflow_jobs.py resume-review --recovery-id RECOVERY_ID
python tools/workflow_jobs.py status --id ORIGINAL_WORK_ITEM_ID
```

Grant preparation allocates time immediately; waiting also consumes it. Repeated
preparation with the same parent/grant ID returns the same deadline. Changing
the grant, deleting recovery state or losing part of the allocation does not
allocate another allowance. A new owner grant is needed after expiry/interruption;
no automatic replay occurs. Every internal worker must match the live supervisor identity and claim the
dispatch exactly once; successful handoff also requires matching clean supervisor
termination, sealed separately by the dispatching parent after the supervisor
returns successfully. A missing or changed parent confirmation cannot authorize
retest; editing a failed watchdog receipt cannot upgrade it. Check receipt filenames must exactly match all contract check indices.
Dispatch tombstones prevent replay after editing mutable status. Terminal outcomes
and complete/partial proof hashes are sealed in exclusive journal receipts; mutable
status/report changes cannot create retest authority. Missing process-group IDs
are not accepted as termination evidence.

Existing active recoveries and genuine decisions
block parallel replacements. The web console can display recovery and record
revision-bound human retest notes, but cannot create grants or start recovery.

The supervisor bounds recovery by both wall and monotonic deadlines. Phase
failure, timeout, process loss, changed evidence, negative review, pending human
choice, failed CI or moved revisions never produces a successful handoff. No
repair loop is entered. The original repair count stays unchanged even when all
repair cycles were already consumed.

## Evidence and remaining work

Recovery evidence is under `.local/review-resumes/`; permanent allocation is
under `.local/review-resume-journal/`. A small pointer on the original work item
allows the existing console to project the recovery, while preserving the
original status as `original_status`. Passing retest is not merge authority.
Controller/content/proof changes after recovery disable retest.

Fault tests use synthetic model/browser/GitHub responses with actual local Git.
They verify unchanged parent history/cycles, no worker/publication, duplicate and
lost-state refusal, candidate/proof drift, real negative verdicts, expiry and
handoff integrity. They do not establish live CoRA semantic acceptance. A live
review-only trial still requires an explicit candidate-bound owner time grant.
Answer, node and quality-delivery recovery, automatic scheduling, dependency
restoration and recovery across arbitrary evidence/controller changes remain
out of scope. This is process lifecycle control, not OS-level containment.

<!-- document-language: ko -->
# 한국어 번역

# 검토만 재개하는 복구

## 범위와 상태

운영자는 게시된 일반 `delivery` 작업의 독립 검토가 중단된 경우, 별도의 명시적 승인을
받은 검토 전용 시간을 할당할 수 있다. 자동 연장이 아니다. 원래 작업 상태·할당·마감·
수정 횟수·실패 출력·원본 검증 기록은 변경하지 않는다. 복구에는 영구 할당 원장과
감시하의 단 한 번 실행이 있다. 구현·검사·브라우저 실행·commit·push·병합·그래프
적용을 호출하지 않는다. 검증된 기존 검사와 브라우저 기록을 재사용하고 독립 검토,
현재 커밋의 원격 CI와 소스/기준 버전 재확인, 최종 보고서 검증 후 휴먼 재검토로 인계한다.

의존성 사전 검사를 설정한 프로젝트는 새 검증이 필요하므로 이 경로에서 보수적으로 거절한다.

최종 검토 기록·판정·보류 중인 사용자 결정이 없는 미완료 `reviewing` 전달만 가능하다.
원래 감독 프로세스가 종료됐고 해당 프로세스 그룹도 없어야 한다. 후보 HEAD·브랜치·
깨끗한 작업 트리·내용·작업 정책·보호 입력·검사 명령/결과·브라우저 연결·검증 환경·
이전 CI가 일치해야 한다. 알려진 부정 판정을 재검토해 승인으로 바꾸지 않는다. 근거
누락이나 변경은 이 복구 경로가 아니라 조사 또는 별도의 개발 판단이 필요하다.

환경 기록 비교 시 과거 프로세스 그룹 변수만 실행 부가 정보로 재구성한다. 다른 상속
환경 값·Python 식별·의존성 연결은 버리지 않는다. 원래 브라우저 시험 파일 검증은
엄격하게 유지한다. 검증기가 만든 보고서는 이미 해당 불변 시험 폴더 밖에 있어야 한다.
복구는 잘못된 근거를 수선하지 않는다.

## 운영자 인터페이스

비활성 템플릿 `projects/review-resume.example.json`을 사용한다. 실제 운영자 소유
승인에는 안정적인 `grant_id`, 정확한 작업 ID·후보 SHA·내용 다이제스트, 사용자 승인
참조, 120–3600초의 제한, `kind: review_only`, `repair_cycles: 0`이 필요하다.
검토 메모로부터 승인을 추론해 예제를 활성화하면 안 된다.

```sh
python tools/workflow_jobs.py prepare-review --grant projects/.local/review-grant.json
python tools/workflow_jobs.py resume-review --recovery-id RECOVERY_ID
python tools/workflow_jobs.py status --id ORIGINAL_WORK_ITEM_ID
```

승인 준비 시 시간이 즉시 할당되며 대기도 시간을 소비한다. 같은 부모/승인 ID의
반복 준비는 동일한 마감을 반환한다. 승인 수정·복구 상태 삭제·할당 일부 손실로 새
시간을 얻지 않는다. 만료·중단 후에는 새 사용자 승인이 필요하고 자동 재실행은 없다.
내부 작업자도 실행 중 감독 프로세스 식별과 일치하고 실행 권한을 단 한 번 점유해야 한다.
성공한 인계에는 같은 감독 실행의 정상 종료 확인도 필요하다. 감독기가 성공으로 반환한 뒤
이를 실행한 상위 프로세스가 별도로 봉인한다. 상위 확인서가 없거나 변경되면 재검토를
허용하지 않으며, 실패한 감독 기록을 수정해 성공으로 올릴 수 없다. 검사 기록 파일명은 계약의
전체 검사 번호와 정확히 일치해야 한다.
실행 표식은 가변 상태를 고친 뒤의 재실행을 막는다. 최종 상태와 완전/부분 근거 해시는
원장의 단 한 번 기록으로 봉인한다. 상태/보고서를 고쳐 재검토 권한을 만들 수 없다.
프로세스 그룹 ID가 없으면 종료 근거로 수락하지 않는다.

진행 중 복구나 실제 결정 사항은 병렬 대체를 차단한다. 웹 콘솔은 복구 상태 표시와
특정 버전의 휴먼 재검토 메모를 기록하지만, 승인 생성이나 복구 시작은 하지 않는다.

감독기는 실제 시각과 단조 시계 마감 모두로 복구를 제한한다. 단계 실패·시간 초과·
프로세스 손실·근거 변경·부정 판정·사람의 결정 대기·CI 실패·버전 이동은 성공한
인계를 만들지 않는다. 수정 루프에 들어가지 않는다. 수정 횟수가 이미 소진됐더라도
원래 사용 횟수는 그대로 유지한다.

## 근거와 남은 작업

복구 근거는 `.local/review-resumes/`, 영구 할당은 `.local/review-resume-journal/`에
둔다. 원래 작업에 작은 포인터를 추가해 기존 콘솔에서 복구 상태를 표시하고, 원래
상태는 `original_status`로 보존한다. 휴먼 통과는 병합 권한이 아니다. 복구 후 실행기·
내용·근거가 변경되면 재검토 기록 권한을 막는다.

결함 시험은 합성 모델·브라우저·GitHub 응답과 실제 로컬 Git을 사용한다. 부모 이력/
횟수 불변, 작업자/게시 미호출, 중복/상태 손실 거절, 후보/근거 변경, 실제 부정 판정,
만료와 인계 무결성을 확인한다. 실제 CoRA 의미 수락을 입증하지 않는다. 실제 검토
전용 시험에는 후보에 연결된 명시적인 사용자 시간 승인이 여전히 필요하다.
답변·노드·품질 전달 복구, 자동 스케줄, 의존성 복원, 임의의 근거/실행기 변경을
가로지르는 복구는 범위 밖이다. 프로세스 생명주기 제어이며 운영체제 격리가 아니다.
