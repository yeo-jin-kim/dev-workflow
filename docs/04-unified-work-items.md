<!-- document-language: en -->
# Unified development work items

## Current design

`workflow_jobs.py` records one stable incident identity above existing engines.
An enabled operator-owned policy selects an explicit route: `delivery` (W1),
`quality_delivery` (quality protocol then W1), `answer` (existing real-review
replay/repair/handoff), or `node` (candidate-only domain investigation).
Untrusted notes cannot select commands, generate contracts, approve changes or
increase budgets. Unknown routes stop for scope review. The disabled example is
not execution authorization. Controller and target remain separate repositories.

Submit pins the original request, policy/contract/protected input hashes, controller
manifest, target HEAD/branch/content and original wall/monotonic deadline. The key
uses policy path plus stable incident ID; editing the note, route or policy does
not create a new allowance for that incident. Repeated submit/run returns the
same item. Missing/partial state, changed authority, queued baseline drift,
clock changes and ambiguous interrupted dispatch stop instead of replaying.

The fixed internal stage runs under the existing parent-aware process-group
watchdog. Development/quality/answer subprocesses inherit the supervised group;
a phase timeout stops the whole job rather than retrying beside orphan children.
The node route keeps its existing separately parent-supervised watchdog. This is
trusted-process lifecycle control, not containment of deliberately escaping code.
No resident scheduler, restart daemon or notification service is installed.

## Automatic transitions and boundaries

- Delivery: request → approved W1 contract → implementation/check/browser/review/
  publication/exact-head CI/report → human retest.
- Quality delivery: allocate clean W1 baseline → quality reproduce/diagnose/repair/
  reevaluate/review → verify immutable quality candidate → W1 check/browser/
  publication/review/CI/report → human retest. Both engines share one original
  deadline and repair ceiling. Consumed quality cycles carry into W1; quality
  history remains proof. A final delivery-gate failure stops for a decision instead
  of starting an unevaluated W1 repair. Failures/deferred evidence are not successful delivery.
- Answer: preserve existing review/replay/W2/W1/handoff gates. Optional
  `work_item_policy` and `work_item_route` in the trusted quality-intake policy
  connect the existing Recall submission path to this manager. It must select
  the same approved answer policy; its original intake deadline is retained.
  Existing policies without this option retain their behavior.
- Node: one saved receipt goes to the existing fixed candidate worker. This
  produces `awaiting_owner_review` or a decision, not code publication or graph apply.

A generic delivery's final report is checked against raw W1 state, checks,
independent review, browser receipts, configured criteria and exact-head CI before
it becomes `awaiting_human_retest`. Original quality proof is retained as well.
The existing handoff console lists these jobs and records revision-bound test
notes. A passing note is not merge authority. Answer jobs retain their existing
specific before/after comparison and separately authorized merge helper.
Generic jobs expose their verified report; a common generic merge helper and
structured domain-specific comparison are deferred. No route automatically merges,
applies graph candidates, selects the next goal or renews an exhausted experiment.

## Allocation durability and controller updates

Allocations are written exclusively under `.local/work-item-journal/` before the
mutable `.local/work-items/` folder. Loss of the whole job folder or the run-store
subtree cannot grant another allowance while that separate journal remains. Missing
journals/partial legacy state require operator reconciliation; they are never
silently adopted. This does not claim recovery after loss of all private evidence.
The first pre-journal trial has an explicitly dated maintainer migration attestation.

Read-only status may expose an unchanged completed candidate after a controller
update, with retest disabled. Operator-only `revalidate --id ... --reference ...`
requires unchanged policy/contracts/protected inputs, target content/commit and
all recorded raw proof. It uses the current report/browser/CI validators, retains
original authority and appends a separate certificate. It does not rerun live
model/data evaluation, grant semantic acceptance, restart execution, replenish
limits or authorize merge. Changed evidence or incomplete work cannot be certified.
The web API cannot request revalidation. Source/controller changes after the
certificate again disable retest. Operator references are local attestations,
not authenticated human identities. Genuine budget extensions need actual owner
approval and a separately bound grant; deleting records is not recovery.

## Operator use

Single-experiment routes should pin `allowed_incident_ids`; changing an incident
name then cannot allocate another grant. Reusable routes may omit it only under an
owner policy authorizing distinct cases; per-job caps are not a global daily meter.

Configure `projects/work-items.example.json` with existing clean candidate checkouts
and real approved contracts. Reuse checkouts; no repository/worktree is created by
this manager. Use a new incident only for a genuinely new authorized task, never to
retry a consumed allowance. Payload is an object: answer notes for `answer`,
`{"requestId":"64-hex-saved-receipt"}` for `node`, and informational data only for
development/quality routes (the contract determines their work).

```sh
python3 tools/workflow_jobs.py submit --policy projects/.local/work-items.json --request PRIVATE_REQUEST.json
python3 tools/workflow_jobs.py run --id WORK_ITEM_SHA256
python3 tools/workflow_jobs.py status --id WORK_ITEM_SHA256
python3 tools/workflow_jobs.py revalidate --id WORK_ITEM_SHA256 --reference 'Actual operator proof verification'
python3 tools/workflow_jobs.py retest --id WORK_ITEM_SHA256 --decision pass --reason 'What was actually checked'
python3 tools/handoff_server.py --port 8788
```

The private request contains `incidentId`, `route`, `summary`, `payload`. Outputs,
logs, references and append-only test notes live under `.local/work-items/`.
A source change invalidates new retest acceptance. Preserved results are not
silently relabeled current. Worker/browser/model/CI capability failures remain
incomplete. Integration fixtures prove plumbing, not general semantic quality;
real pilot outcomes are recorded separately in the implementation record.


Publication path identity follow-up: the real pilot returned safe=true with absolute file paths. The controller incorrectly compared these with relative paths and stopped. Matching now accepts only the same exact repository-relative file identities, rejects outside/traversal/duplicate paths, and preserves raw review receipts. Focused validation is recorded externally; the live pilot remains unaccepted.


## Review-only recovery

Interrupted generic delivery reviews now have an operator-only review recovery path, separate from completed-proof `revalidate`. A fresh explicit owner grant permits review/CI/report validation only, with zero repair cycles and unchanged parent history. The original incident remains the UI entry. See [review-only recovery](05-review-only-recovery.md); other engines and automatic recovery remain deferred.

<!-- document-language: ko -->
# 한국어 번역

# 통합 개발 작업

## 현재 설계

`workflow_jobs.py`는 기존 실행기 위에서 하나의 고정된 문제 ID를 기록한다.
활성화된 운영자 정책은 명시적 경로를 선택한다. `delivery`는 W1,
`quality_delivery`는 품질 프로토콜 후 W1, `answer`는 기존 실제 검토의
재현·수정·인계, `node`는 후보만 만드는 도메인 조사다.
검토 메모는 명령 선택·계약 생성·승인·한도 증가 권한이 없다. 알 수 없는 경로는
범위 검토를 위해 중단한다. 비활성 예제는 실행 승인이 아니다. 컨트롤러와 대상은
분리된 저장소를 유지한다.

접수 시 원본 요청, 정책·계약·보호 입력 해시, 컨트롤러 소스 목록, 대상 HEAD·브랜치·
내용과 원래의 벽시계·단조시계 마감을 고정한다. 정책 경로와 고정 문제 ID로 키를
만들므로 메모·경로·정책을 바꿔도 같은 문제의 새 한도가 생기지 않는다. 반복 접수·
실행은 같은 작업을 반환한다. 상태 누락·일부 손실, 권한 변경, 대기 중 기준 변경,
시간 이상과 불명확한 실행 중단은 재실행 대신 멈춘다.

고정 내부 단계는 기존 부모 감지·프로세스 그룹 감시 아래 실행한다. 개발·품질·답변
하위 명령은 감시 그룹을 상속한다. 단계 시간이 초과되면 고아 프로세스 옆에서 다시
수정하지 않고 작업 전체를 중단한다. 노드 경로는 기존의 별도 부모 감지 감시기를
유지한다. 신뢰된 프로세스의 수명 제어이며 고의로 탈출하는 코드를 격리하지는 않는다.
상주 스케줄러·재시작 데몬·알림 서비스는 설치하지 않는다.

## 자동 전환과 경계

- 개발: 요청 → 승인된 W1 계약 → 구현·검사·브라우저·검토·게시·해당 커밋 CI·
  보고서 → 휴먼 테스트로 이어진다.
- 품질 개선 후 전달: 깨끗한 W1 기준 할당 → 품질 재현·진단·수정·재평가·검토 →
  변경 불가 품질 후보 확인 → W1 검사·브라우저·게시·검토·CI·보고서 → 휴먼 테스트다.
  두 실행기는 원래 마감과 수정 상한 하나를 공유한다. 품질 수정 횟수를 W1에 이월하고
  품질 이력도 증거로 유지한다. 최종 전달 게이트가 실패하면 품질 평가를 받지 않은
  W1 수정을 시작하지 않고 결정 대기로 멈춘다. 실패·판단 보류는 성공한 결과 전달이 아니다.
- 답변: 기존 검토·재현·W2·W1·인계 게이트를 보존한다. 신뢰된 품질 접수 정책의
  선택 항목 `work_item_policy`와 `work_item_route`로 기존 Recall 제출 경로를
  연결한다. 동일한 승인 답변 정책을 선택해야 하며 최초 접수 마감을 유지한다.
  이 설정이 없는 기존 정책의 동작은 유지한다.
- 노드: 저장한 접수 ID 하나를 기존 고정 후보 작업자로 보낸다. 결과는
  `awaiting_owner_review` 또는 결정 필요이며 코드 게시나 그래프 적용이 아니다.

일반 개발 결과는 W1 원시 상태·검사·독립 검토·브라우저 근거·설정 기준·해당 커밋
CI를 대조한 후 `awaiting_human_retest`가 된다. 원래 품질 증거도 유지한다.
기존 인계 화면에서 이 작업을 나열하고 버전에 연결된 테스트 메모를 기록한다.
통과 메모는 병합 권한이 아니다. 답변 작업은 기존의 전후 비교와 별도 승인 병합 도구를
유지한다. 일반 작업은 검증 보고서를 제공하며 공통 일반 병합 도구와 도메인별 구조화된
전후 비교는 후속 과제다. 어떤 경로도 자동 병합·그래프 후보 적용·다음 목표 선택·
소진된 실험의 한도 갱신을 수행하지 않는다.

## 운영자 사용

`projects/work-items.example.json`에 기존의 깨끗한 후보 작업 폴더와 실제 승인 계약을
설정한다. 폴더를 재사용하며 이 관리자는 저장소·작업 폴더를 생성하지 않는다.
새 문제는 실제로 새 승인된 작업에만 사용하고 소진된 한도 재시도에 사용하지 않는다.
Payload는 객체다. `answer`는 답변 검토 메모, `node`는
`{"requestId":"64-hex-saved-receipt"}`, 개발·품질 경로는 참고 자료만 넣으며
실제 작업은 계약이 결정한다.

```sh
python3 tools/workflow_jobs.py submit --policy projects/.local/work-items.json --request PRIVATE_REQUEST.json
python3 tools/workflow_jobs.py run --id WORK_ITEM_SHA256
python3 tools/workflow_jobs.py status --id WORK_ITEM_SHA256
python3 tools/workflow_jobs.py revalidate --id WORK_ITEM_SHA256 --reference 'Actual operator proof verification'
python3 tools/workflow_jobs.py retest --id WORK_ITEM_SHA256 --decision pass --reason 'What was actually checked'
python3 tools/handoff_server.py --port 8788
```

비공개 요청은 `incidentId`, `route`, `summary`, `payload`를 포함한다. 출력·로그·
연결 정보·추가만 가능한 테스트 메모는 `.local/work-items/`에 저장한다.
소스가 변경되면 새 휴먼 테스트 수락을 무효화한다. 보존한 과거 결과를 조용히 현재
결과로 바꾸지 않는다. 작업자·브라우저·모델·CI 실행 조건 실패는 미완료다.
통합 고정 사례는 연결을 검증하며 일반적인 의미 품질을 입증하지 않는다. 실제 파일럿
결과는 구현 기록에 별도로 남긴다.

## 할당 영속성과 실행기 갱신

변경 가능한 `.local/work-items/` 폴더보다 먼저 `.local/work-item-journal/`에
할당을 배타적으로 기록한다. 별도 원장이 남아 있다면 작업 폴더 전체나 실행 저장소
하위 트리의 손실이 새 한도를 만들지 못한다. 원장이 없거나 과거 상태가 일부만 있으면
운영자 확인이 필요하며 자동으로 받아들이지 않는다. 비공개 근거 전체가 유실된 경우의
복구를 보장하지 않는다. 최초의 원장 도입 전 시험은 날짜가 있는 명시적 이전 확인 기록을 남겼다.

실행기 갱신 후에도 읽기 전용 상태에서 변경 없는 완료 후보를 보여주되 휴먼 테스트는
비활성화한다. 운영자 전용 `revalidate --id ... --reference ...`는 정책·계약·보호 입력,
대상 내용·커밋, 원시 근거 전체가 같아야 한다. 현재의 보고서·브라우저·CI 검증기를 사용하고
원래 권한 기록을 유지하며 별도 확인서를 추가한다. 실제 모델·데이터 평가 재실행,
의미적 수락, 작업 재시작, 한도 보충, 병합 승인은 하지 않는다. 근거가 바뀌거나 미완료인
작업은 인증하지 못한다. 웹 API는 재확인을 요청할 수 없다. 확인서 이후 소스·실행기가
다시 바뀌면 휴먼 테스트를 다시 비활성화한다. 운영자 참조는 로컬 확인 기록이며 인증된
사람의 신원이 아니다. 실제 한도 연장은 사용자 승인과 별도 연결된 허가가 필요하며 기록
삭제는 복구가 아니다.

단일 실험 경로는 `allowed_incident_ids`를 고정해 문제 이름을 바꿔 새 한도를 만들지 못하게 한다. 서로 다른 사례를 승인하는 사용자 정책 아래에서만 재사용 경로가 이 항목을 생략할 수 있다. 작업별 한도는 전역 일일 사용량 계측이 아니다.

게시 경로 식별 보완: 실제 파일럿 검토는 safe=true와 절대 파일 경로를 반환했다. 컨트롤러가 상대경로와 잘못 비교해 중단했다. 이제 동일한 저장소 상대 파일 식별만 허용하고 외부·상위 이동·중복 경로를 거절하며 원본 검토 기록을 보존한다. 집중 검증은 외부에 기록하며 실제 파일럿은 아직 수락되지 않았다.

## 검토 전용 복구

중단된 일반 전달 검토에는 완료 근거의 `revalidate`와 별개인 운영자 전용 검토 복구 경로가 있다. 새 명시적 사용자 승인은 검토/CI/보고서 검증만 허용하고 수정 주기는 0이며 부모 이력을 유지한다. 원래 문제 항목이 화면 진입점이다. [검토 전용 복구](05-review-only-recovery.md)를 따르며 다른 엔진과 자동 복구는 보류다.
