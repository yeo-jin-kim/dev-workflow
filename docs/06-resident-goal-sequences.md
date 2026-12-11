<!-- document-language: en -->
# Bounded resident execution and approved goal sequences

## Authority and operation

These controller features do not modify CoRA concepts or its original graph.
An operator first selects existing project routes/contracts and a finite goal list.
A goal is request data, never authority to change its own contract or expand scope.
Examples in `projects/resident.example.json` and `projects/goal-sequence.example.json`
are disabled. No live job, autostart installation, email subscription or merge is
created by adding these features.

1. Define an enabled sequence with an explicit unique incident, route, policy and
   bounded request for every task. Select `human_pass` (default) or explicitly
   authorize `verified_delivery` advancement for each task.
2. Record the actual owner decision with
   `python tools/goal_sequence.py approve --plan projects/.local/goals.json --reference OWNER_DECISION`.
   Keep the returned sequence ID. Approval freezes controller/configuration,
   contract inputs and clean target baselines in two separate allocation records.
3. Run `python tools/goal_sequence.py run --id SEQUENCE_ID` for one bounded pass.
   For resident polling, put that ID in `sequences` in an enabled resident policy,
   alongside an optional `work_items` list of already allocated jobs. Run
   `python tools/resident_runner.py run --config projects/.local/resident.json`.
   `--once` polls once; `stop --config ...` writes a durable stop marker.
4. Use the review console to inspect evidence and save a revision-bound pass,
   changes_requested or hold. Only a current verified candidate can pass.
5. A changed next baseline stops the sequence. After reviewing the exact new
   baseline, an operator may record the actual owner decision with
   `python tools/goal_sequence.py authorize-baseline --id SEQUENCE_ID --task TASK_ID --reference OWNER_DECISION`.
   This applies only to an unallocated next task after earlier tasks finish.
   It never extends time, changes scope, merges code or creates a checkout. Earlier
   completed tasks must still pass their current evidence/human-note validation.
6. A sequence-level decision does not clear merely because notes are edited.
   After resolving an active task decision, record the actual owner decision with
   `python tools/goal_sequence.py reconcile --id SEQUENCE_ID --reference OWNER_DECISION`.
   This rechecks earlier completion proof and the active candidate. It cannot
   replay interrupted work, replace failed proof or extend the original window.

## Budgets and interruption

The sequence window is 1–3600 seconds, with at most 20 tasks and an explicit
reserved-cycle ceiling of 1–100. The sum of task time/cycle reservations must fit
those sequence limits; each route retains its own stricter limits (at most five
repair cycles). Human waiting consumes the original window. Dispatch supplies the
original sequence deadline to work-item allocation. No route, goal, resident
restart or lost mutable state renews an allocation. A resident runs for at most
3600 seconds and will not launch a job/sequence with a later deadline.

A separate allocation journal and mirror protect sequence/resident lifetimes.
Exclusive task/dispatch receipts prevent duplicate launches. Ambiguous allocation
or interrupted execution requires reconciliation; it is never silently replayed.
Completion receipts bind exact candidate identity and report bytes; before each
advancement the original work-item validator rechecks raw proof and the current
candidate and required human-note binding. Resident failures keep keyed immutable
attention history and the detailed stop reason in the service receipt. Negative or
stale human notes stop advancement. Scope/concept/data decisions and any missing
verification stop the sequence. Automatic advancement never approves a merge.
Controller/configuration changes stop execution rather than adopting old grants.

## Review and notifications

The console shows base/candidate identity, a change summary and code comparison,
plus passed, failed and missing contract/browser/review/CI observations. Answer
jobs retain their existing before/after response views. Missing observations do
not become failures or passes by inference. Draft text is preserved during polling.
HTTP notes must carry the exact displayed report binding; a stale screen is refused.
Human pass notes do not restart work or authorize merges.

Only meaningful completion/failure/decision events enter the private deduplicated
`.local/notifications` outbox and authenticated console. There is no external
transmission or operating-system notification delivery. The first implementation
is a bounded foreground resident; automatic login startup is not installed.
Tests use synthetic engines for restart/ordering faults and do not claim a fresh
CoRA semantic trial. Existing stopped pilots and their exhausted repair grants are
preserved. Real operation requires a concrete enabled owner-approved plan.

## Human review presentation — 2026-12-06

The console now shows actual committed changes and task-type review questions before technical evidence. Current review, current revision-bound reviewed candidates, active work and incomplete/history records are distinct. Navigation classification grants no authority. Missing or truncated material requires further inspection; passing automated gates alone is not human acceptance. Controller changes still invalidate prior authority until the supported read-only revalidation succeeds; sealed recovery records are never rewritten to keep a screen green.

The inline patch uses the verified task baseline when available, so inherited branch changes do not obscure this task. The separate comparison link retains the full merge-base scope.

Review readability update: body text uses 1.8 line spacing, wider paragraph/card spacing and a bounded reading width. Original development instructions and file statistics are collapsed reference sections; instructions are separated into sentence paragraphs without rewriting their text. This is presentation only and changes no approval or evidence policy. Verified by browser inspection; existing presentation/handoff regressions are run separately.

## Operational cycle — 2026-12-07

Implemented revision-bound bilingual human review guides, optional required-guide pass gates, explicit same-checkout predecessor baselines with sealed historical proof, bounded resident restart/stop/resume support, read-only operational counts, and approved verification replays with local recurrence notices. See [operational design](07-operational-cycle.md). Actual activation, live experiments, tests and CI are recorded separately; implementation does not imply human acceptance, OS startup, source installation or unlimited execution.



### Clock contention correction — 2026-12-07

The live two-task delivery completed, but subsequent monitoring exposed concurrent supervisor/runner access to the same clock watermark. Clock bookkeeping now waits at most one second for a cooperating writer, then samples time after acquiring the lock so waiting consumes the original allowance. It never retries a guarded write failure or renews a deadline. Interrupted service evidence remains preserved. A controller-only correction makes older controller-bound runtime grants historical; current verified code proof can be explicitly revalidated without rerunning workers, and a fresh bounded monitoring-only grant tests service recovery. A new resident may monitor such a current, explicitly recertified completed candidate; queued, incomplete or unverified work remains blocked after controller changes. No old grant is rewritten or extended.



### Evidence-only lifecycle verification — 2026-12-11

An explicit `evidence_only` resident may watch preserved completed-delivery artifacts after a target checkout advances. It checks allocation/authority, every captured proof hash and report binding, but never certifies the current target, permits retest, dispatches a worker or executes a goal sequence. This permits native service lifecycle verification without reverting ongoing development or relabeling old code as current. Existing deadlines, acceptance and execution gates remain unchanged.


Native lifecycle trial at implementation commit `9252b53` passed on 2026-12-11 in 21.75 seconds, within the separately approved 300-second monitoring grant. After supervisor SIGKILL, the original child survived and its lease prevented a duplicate; durable stop/resume restored exactly one resident. Original deadline, allocation hashes, work-item state hashes and repair-cycle counts were unchanged; zero workers were started. Final stop and LaunchAgent unloading succeeded. Raw results are preserved in `.local/operational-cycle/lifecycle-drill-result.json`. This is service lifecycle evidence, not current-CoRA or model-semantic acceptance. This result entry changes documentation only.

<!-- document-language: ko -->
# 한국어 번역

# 제한된 상주 실행과 승인된 목표 순서

## 권한과 운영

이 컨트롤러 기능은 CoRA의 개념이나 원본 그래프를 수정하지 않는다.
운영자는 먼저 기존 프로젝트 경로·계약과 유한한 목표 목록을 선택한다.
목표는 요청 데이터이며 자기 계약 변경이나 범위 확대 권한이 아니다.
`projects/resident.example.json`과 `projects/goal-sequence.example.json` 예제는
비활성 상태다. 기능을 추가해도 실제 작업·자동 시작 설치·이메일 구독·병합은
생성되지 않는다.

1. 각 작업에 명시적인 고유 사건·경로·정책·제한된 요청을 지정한 활성 순서를 정의한다.
   각 작업에서 `human_pass`(기본값)를 선택하거나 `verified_delivery` 진행을 명시적으로 승인한다.
2. `python tools/goal_sequence.py approve --plan projects/.local/goals.json --reference OWNER_DECISION`으로
   실제 사용자 결정을 기록한다. 반환한 순서 ID를 보관한다. 승인은 실행기·설정·계약 입력과
   깨끗한 대상 기준 버전을 별도의 두 할당 기록에 고정한다.
3. `python tools/goal_sequence.py run --id SEQUENCE_ID`로 제한된 한 번의 처리를 실행한다.
   상주 확인을 사용하려면 활성 상주 정책의 `sequences`에 해당 ID를 넣고, 선택적으로 이미
   할당된 작업의 `work_items` 목록을 함께 지정한다.
   `python tools/resident_runner.py run --config projects/.local/resident.json`으로 실행한다.
   `--once`는 한 번 확인하고 `stop --config ...`은 영속 중지 표시를 기록한다.
4. 검토 화면에서 근거를 확인하고 버전에 연결된 통과·수정 요청·보류를 저장한다.
   현재 검증된 후보만 통과할 수 있다.
5. 다음 기준 버전이 바뀌면 순서를 중단한다. 정확한 새 기준을 검토한 뒤 운영자는
   `python tools/goal_sequence.py authorize-baseline --id SEQUENCE_ID --task TASK_ID --reference OWNER_DECISION`으로
   실제 사용자 결정을 기록할 수 있다. 앞선 작업이 끝난 뒤 아직 할당하지 않은 다음 작업에만
   적용한다. 시간 연장·범위 변경·병합·작업 폴더 생성은 하지 않는다.

## 한도와 중단

순서의 시간 창은 1–3600초이며 최대 20개 작업과 1–100의 명시적 수정 주기 예약 한도를
가진다. 각 작업의 시간·주기 예약 합계는 순서 한도 안에 들어야 하며 각 실행 경로의 더 엄격한
한도(수정 최대 5회)도 유지한다. 휴먼 검토 대기도 원래 시간을 소비한다. 작업을 할당할 때
원래 순서 마감을 전달한다. 경로·목표·상주 실행 재시작이나 가변 상태 손실로 할당을 갱신하지
않는다. 상주 실행은 최대 3600초이며 더 늦은 마감의 작업·순서는 시작하지 않는다.

별도 할당 원장과 복제 기록으로 순서·상주 실행 시간을 보호한다. 배타적 작업·실행 기록으로
중복 시작을 방지한다. 모호한 할당이나 중단된 실행은 확인이 필요하며 조용히 반복하지 않는다.
완료 기록은 정확한 후보 식별 정보와 보고서 바이트를 연결하며 다음 진행 전에 원래 작업
검증기로 원시 근거·현재 후보·필수 휴먼 기록의 연결을 재확인한다. 상주 실행 실패는 작업별
불변 확인 이력과 서비스 종료 기록의 상세 이유로 보존한다. 부정적이거나 오래된 휴먼
기록은 다음 진행을 중단한다. 범위·개념·데이터 결정이나 누락된 검증이 있으면 순서를 중단한다.
자동 다음 진행도 병합을 승인하지 않는다. 실행기·설정 변경은 이전 승인을 가져오는 대신 중단한다.

## 검토와 알림

검토 화면은 기준·후보 식별 정보, 변경 요약·코드 비교, 계약·브라우저·검토·CI의 통과·실패·
미확인 관찰을 표시한다. 답변 작업의 기존 전후 비교 화면도 유지한다. 없는 관찰을 추론으로
실패나 통과로 바꾸지 않는다. 상태 확인 중 작성 내용은 보존한다. HTTP 기록은 화면에 표시된
정확한 보고서 식별 정보를 전달해야 하며 오래된 화면은 거절한다. 휴먼 통과 기록은 작업을
재시작하거나 병합을 승인하지 않는다.

의미 있는 완료·실패·판단 대기 이벤트만 비공개 중복 방지 `.local/notifications` 기록과 인증된
검토 화면에 표시한다. 외부 전송이나 운영체제 알림 전달은 없다. 첫 구현은 시간이 제한된
포그라운드 상주 실행이며 로그인 시 자동 시작은 설치하지 않는다. 재시작·순서 오류 검사는
합성 실행기를 사용하며 새로운 CoRA 의미 검증 시험을 수행했다고 주장하지 않는다. 기존
중단 파일럿과 소진된 수정 승인은 보존한다. 실제 운영에는 구체적인 활성 사용자 승인 계획이 필요하다.

## 휴먼 검토 표시 — 2026-12-06

화면은 기술 근거보다 실제 커밋 변경과 작업 유형에 맞는 검토 질문을 먼저 보여준다. 현재 검토 후보·현재 버전에 연결된 검토 완료 후보·진행 중·미완료/이력을 구분한다. 목록 분류는 권한을 부여하지 않는다. 자료 누락·잘림은 추가 확인이 필요하며 자동 검사 통과만으로 휴먼 수락이 되지 않는다. 실행기 변경 시 지원되는 읽기 전용 재확인이 성공하기 전까지 기존 권한이 무효화되며 화면을 통과 상태로 유지하려고 봉인된 복구 기록을 다시 쓰지 않는다.

인라인 변경은 검증된 작업 시작 버전을 우선 사용하여 이전 브랜치 변경이 이번 작업을 가리지 않도록 한다. 별도 변경 비교 링크는 전체 병합 기준의 범위를 유지한다.

검토 가독성 개선: 본문 줄 간격을 1.8로 넓히고 문단·카드 간격과 읽기 폭을 조정했다. 원래 개발 지시문과 파일 통계는 접힌 참고 영역으로 분리하며, 지시문은 내용을 다시 쓰지 않고 문장별 문단으로 나눈다. 표시만 변경하며 승인·근거 정책은 바꾸지 않는다. 브라우저에서 확인하고 기존 표시·인계 회귀 검사는 별도로 실행한다.

## 운영 사이클 — 2026-12-07

버전에 연결된 영문·한글 휴먼 검토 가이드, 선택적인 가이드 필수 통과 게이트, 봉인된 과거 근거를 이용하는 같은 작업 폴더의 명시적 선행 기준, 제한된 상주 실행 재시작·중지·재개, 읽기 전용 운영 집계, 로컬 재발 알림을 남기는 승인된 검증 전용 회귀 재실행을 구현했다. [운영 설계](07-operational-cycle.md)를 참고한다. 실제 활성화·모델 실험·검사·CI는 별도로 기록하며 구현만으로 휴먼 수락·OS 시작·원문 반영·무제한 실행을 의미하지 않는다.


### 시간 기록 잠금 충돌 수정 — 2026-12-07

실제 두 작업 전달은 완료됐으나 이후 감시에서 감독기와 실행기가 같은 시간 기록에 동시에 접근하는 문제가 드러났다. 시간 기록은 다른 기록 담당자가 잠금을 잠시 보유하면 최대1초 기다리고, 잠금 획득 후 시간을 다시 측정해 대기 시간도 원래 한도에서 차감한다. 잠금 안의 기록 실패는 재시도하지 않고 마감도 갱신하지 않는다. 중단된 서비스 근거는 보존한다. 실행기만 수정하면 이전 실행기 버전에 묶인 실행 계약은 과거 기록이 되며, 현재 검증된 코드 근거는 작업자 재실행 없이 명시적으로 재확인할 수 있다. 별도의 제한된 감시 전용 계약으로 서비스 복구를 시험하며, 새 상주 실행기는 이처럼 현재 유효하고 명시적으로 재확인된 완료 후보를 감시할 수 있지만, 실행기 변경 후 대기·미완료·미검증 작업은 계속 차단한다. 이전 계약은 덮어쓰거나 연장하지 않는다.


### 근거 전용 생명주기 검증 — 2026-12-11

명시적인 `evidence_only` 상주 실행기는 대상 작업 폴더의 후속 개발 이후에도 보존된 완료 전달 근거를 감시할 수 있다. 배정·권위 입력, 수집한 모든 근거 해시와 보고서 결합을 확인하지만 현재 대상의 검증이나 휴먼 재시험을 허용하지 않으며, 작업자나 목표 순서를 실행하지 않는다. 진행 중인 개발을 되돌리거나 이전 코드를 현재 버전으로 바꾸어 표시하지 않고 실제 서비스 생명주기를 검증하기 위한 기능이다. 기존 마감·수락·실행 게이트는 유지한다.

구현 커밋 `9252b53`의 실제 생명주기 시험은 2026-12-11에 별도 승인된 감시 300초 안에서 21.75초 만에 통과했다. 감독기 SIGKILL 이후 기존 자식이 살아 있었고 생명주기 잠금이 중복 실행을 막았으며, 영속 중지·재개 후에도 상주 실행기는 정확히1개였다. 기존 마감·배정 해시·작업 상태 해시·수정 횟수는 유지됐고 작업자 실행은0회였다. 마지막 정지와 LaunchAgent 해제도 성공했다. 원시 결과는 `.local/operational-cycle/lifecycle-drill-result.json`에 보존한다. 서비스 생명주기 근거이며 현재 CoRA나 모델 의미 품질 수락을 뜻하지 않는다. 이 결과 기록은 문서만 변경한다.
