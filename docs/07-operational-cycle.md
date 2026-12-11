<!-- document-language: en -->
# Operational development cycle

## Approved scope and stage status

The owner requested stages 1–5 and subsequent implementation on 2026-12-07.
This delivery bounds the subsequent work to stages 6–7 below. It does not create
an unlimited goal, renew an exhausted grant, change CoRA cognition, or authorize
production graph/source installation. Runtime evidence and CI are recorded in
private operator receipts; implemented capability is distinct from live activation.

1. **Integration.** Integrate previously verified candidates after checking exact
   revisions and resolving document conflicts without losing either language.
   Owner-authorized merge is recorded separately from a performed human test.
   Earlier test receipts remain historical, never relabeled as integration tests.
2. **Chained delivery.** Optional `baseline_from` names the immediately preceding
   approved task on the same checkout. Its verified commit/digest/branch becomes
   the next baseline. Default advancement still waits for human pass; explicitly
   approved `verified_delivery` stages can advance without fabricating acceptance.
   No task can add goals, increase reservations, merge, or choose arbitrary baselines.
3. **Human review guide.** `human_review.py` attaches a complete English/Korean
   purpose, before observation, steps and expected outcome to an exact report
   binding. The console displays this before code details and shows actual recorded
   validation separately. Guides are instructions, not evidence that a human tried
   them. Stale/tampered guides are unavailable. A route can require a current guide
   before saving pass. Project templates are frozen authority inputs and are
   automatically attached after verified code delivery, not generated acceptance.
4. **Restart and notification.** `resident_service.py` activates an existing bounded
   grant and supervises its resident process. Stop is durable; explicit resume
   archives the stop record and keeps the original deadline. A lifetime lock is inherited by the resident child, so a restarted supervisor cannot duplicate a surviving process. Restart does not
   recreate jobs or clear ambiguous dispatch claims. An optional generated macOS
   user LaunchAgent can start the supervisor after login, still within the same
   grant. The generated agent preserves the operator executable search path so login startup can find configured tools. Generation is not installation or proof of autostart. Optional desktop notices submit fixed status text to macOS with durable deduplication; OS submission does not prove user receipt. Original failure
   and decision notifications remain in a deduplicated local outbox; no external
   message service is implied.
5. **Quality observations.** `workflow_health.py record` preserves an exact-candidate
   workflow observation with incident identity, report hash and actual owner-note
   status. Repeated registration is idempotent. Current verified, accepted and
   historical/unavailable outcomes are separate; rates are not semantic accuracy.
6. **Operational view.** The loopback console exposes a read-only operations view:
   recorded statuses, current verified/accepted counts, owner-note coverage,
   service deadline states and repeated incident groups. Old candidates invalidated
   by integration are not counted as fresh successes. A recorded running service
   without process observation is labeled unverified, not asserted live.
7. **Regression replay and recurrence.** `regression_replay.py` runs an approved
   project browser prepare/comparator within a fresh 30–900-second replay allowance,
   pins controller/target/config/protected inputs, seals browser evidence, and
   records its real outcome. The controller has no repair-worker, publication or merge stage here. Trusted project commands execute on the host; this is mutation detection after execution, not write/network prevention or OS isolation. Preparation failures are also recorded as failed observations when storage is writable. A final integrity guard runs on success and caught failure paths; abrupt process death still requires later operator inspection.
   Failure preserves a local decision notice. New repair work still needs an
   approved route and its own incident scope/limits; recurrence alone grants none.

## Historical proof during a same-checkout chain

A completed predecessor's current worktree check naturally becomes stale after a
successor commits. Only explicitly linked, allocated successors can explain this
movement. Completion seals preserve the predecessor state hash, raw proof file
hashes, report hash and commit tree. The latest successor must itself have current
verified proof, be a descendant, and have no negative/stale owner note. Modified
old proof or unexpected worktree changes stop progress. This historical check is
only sequence continuity: it cannot make the predecessor a current retest target
or grant merge authority. Legacy sequences retain strict current-candidate checks.

## Operating commands and limits

Use project-owned JSON under `projects/` and private runtime state under `.local/`.

- `python tools/human_review.py --id ID --guide projects/GUIDE.json --reference REFERENCE`
- `python tools/resident_service.py activate --config projects/RESIDENT.json --reference REFERENCE`
- `python tools/resident_service.py supervise --config projects/RESIDENT.json`
- `python tools/resident_service.py stop --config projects/RESIDENT.json`
- `python tools/resident_service.py resume --config projects/RESIDENT.json --reference REFERENCE`
- `python tools/workflow_health.py status`
- `python tools/workflow_health.py record --id ID --incident INCIDENT --reference REFERENCE`
- `python tools/regression_replay.py --config projects/REPLAY.json`

The restart wrapper handles process lifecycle, not OS isolation. Operator-trusted
checks can access the host, so private data preservation still requires protected
fingerprints and review. No email, remote notification transport, model-quality
claim, unconditional retry, automatic production rollback, or unlimited scheduler
is implemented. OS loading and actual two-goal model runs must be reported only
when their own receipts exist; synthetic tests are not live model experiments.



### Clock contention correction — 2026-12-07

The live two-task delivery completed, but subsequent monitoring exposed concurrent supervisor/runner access to the same clock watermark. Clock bookkeeping now waits at most one second for a cooperating writer, then samples time after acquiring the lock so waiting consumes the original allowance. It never retries a guarded write failure or renews a deadline. Interrupted service evidence remains preserved. A controller-only correction makes older controller-bound runtime grants historical; current verified code proof can be explicitly revalidated without rerunning workers, and a fresh bounded monitoring-only grant tests service recovery. A new resident may monitor such a current, explicitly recertified completed candidate; queued, incomplete or unverified work remains blocked after controller changes. No old grant is rewritten or extended.



### Evidence-only lifecycle verification — 2026-12-11

An explicit `evidence_only` resident may watch preserved completed-delivery artifacts after a target checkout advances. It checks allocation/authority, every captured proof hash and report binding, but never certifies the current target, permits retest, dispatches a worker or executes a goal sequence. This permits native service lifecycle verification without reverting ongoing development or relabeling old code as current. Existing deadlines, acceptance and execution gates remain unchanged.


Native lifecycle trial at implementation commit `9252b53` passed on 2026-12-11 in 21.75 seconds, within the separately approved 300-second monitoring grant. After supervisor SIGKILL, the original child survived and its lease prevented a duplicate; durable stop/resume restored exactly one resident. Original deadline, allocation hashes, work-item state hashes and repair-cycle counts were unchanged; zero workers were started. Final stop and LaunchAgent unloading succeeded. Raw results are preserved in `.local/operational-cycle/lifecycle-drill-result.json`. This is service lifecycle evidence, not current-CoRA or model-semantic acceptance. This result entry changes documentation only.

<!-- document-language: ko -->
# 한국어 번역

# 운영 개발 사이클

## 승인 범위와 단계 상태

사용자는 2026-12-07에 1–5단계와 후속 구현을 요청했다. 이번 전달의 후속 범위는
아래 6–7단계로 한정한다. 무제한 목표 생성, 소진된 한도의 갱신, CoRA 인지 개념
변경, 운영 그래프·원문 설치를 허용하지 않는다. 실제 실행 근거와 CI는 비공개
운영 기록에 남기며 기능 구현과 실제 활성화를 구분한다.

1. **통합.** 정확한 버전을 확인한 기존 검증 후보를 통합하고 양쪽 언어를 보존해
   문서 충돌을 해결한다. 사용자가 승인한 병합과 실제 수행한 휴먼 테스트는
   별도로 기록한다. 이전 검사를 통합 검사라고 바꾸어 표시하지 않는다.
2. **연속 전달.** 선택 사항인 `baseline_from`은 같은 작업 폴더의 바로 앞 승인
   작업을 가리킨다. 검증된 커밋·digest·브랜치를 다음 기준으로 사용한다. 기본
   진행 조건은 여전히 휴먼 통과이며, 명시적으로 승인한 `verified_delivery`는
   수락을 만들어 내지 않고 진행할 수 있다. 목표 추가·예약 한도 확대·병합·임의
   기준 버전 선택 권한을 작업자에게 주지 않는다.
3. **휴먼 검토 가이드.** `human_review.py`가 영어·한국어 목적, 이전 관찰, 절차,
   기대 결과를 정확한 보고서 버전에 연결한다. 화면은 코드보다 먼저 이를 보여
   주고 실제 기록된 검증 결과를 별도로 표시한다. 가이드는 절차이며 사람이
   실행했다는 근거가 아니다. 오래되거나 변조된 가이드는 사용할 수 없다. 경로
   정책으로 통과 저장 전에 현재 가이드를 요구할 수 있다. 프로젝트 템플릿은
   고정된 권위 입력이며 코드 전달 검증 뒤 자동으로 연결하되 수락을 생성하지 않는다.
4. **재시작·알림.** `resident_service.py`가 기존 제한 계약을 활성화하고 실행
   프로세스를 감독한다. 중지는 영속적이며 명시적 재개는 중지 기록을 보관하고
   원래 마감을 유지한다. 실행 자식이 생명주기 잠금을 상속하므로 감독기 재시작이 살아 있는 프로세스를 중복 생성할 수 없다. 재시작은 작업을 새로 만들거나 불명확한 실행 청구를
   지우지 않는다. 선택적인 macOS 사용자 LaunchAgent로 로그인 후 감독기를
   시작할 수 있으나 같은 계약 범위만 사용한다. 생성한 에이전트는 운영자의 실행 파일 검색 경로를 보존해 로그인 시작 환경에서도 설정한 도구를 찾게 한다. 파일 생성과 설치·자동 시작의
   입증은 다르다. 선택적 데스크톱 알림은 고정 상태 문구만 macOS에 전달하고 중복을 방지하며, OS 제출이 사용자 수신을 입증하지는 않는다. 실패·결정 알림은 중복 제거된 로컬 알림함에 보존하며 외부
   메시지 서비스 연결을 의미하지 않는다.
5. **품질 관찰.** `workflow_health.py record`가 정확한 후보의 실행 관찰을
   incident 식별자·보고서 해시·실제 사용자 메모 상태와 함께 보존한다. 같은
   등록은 중복되지 않는다. 현재 검증·수락과 과거/조회 불가 결과를 구분하며
   비율을 의미 정확도라고 하지 않는다.
6. **운영 화면.** 로컬 검토 화면은 기록된 상태, 현재 검증/수락 수, 사용자 메모
   범위, 서비스 마감 상태, 반복 incident 묶음을 읽기 전용으로 제공한다. 통합으로
   오래된 후보가 된 기록은 현재 성공으로 세지 않는다. 프로세스를 관찰하지 않은
   실행 중 기록은 실제 가동이라고 단정하지 않고 미확인으로 표시한다.
7. **회귀 재실행·재발.** `regression_replay.py`는 새 30–900초 재실행 한도 안에서
   승인된 프로젝트 브라우저 준비·비교 검사를 실행한다. 실행기·대상·설정·보호
   입력을 고정하고 브라우저 근거와 실제 결과를 보존한다. 컨트롤러에는 수정 작업자·게시·병합 단계가 없다. 신뢰한 프로젝트 명령은 호스트에서 실행되며 변경을 사후 감지할 뿐 쓰기·네트워크를 차단하거나 OS 격리를 제공하지 않는다. 저장소에 쓸 수 있다면 준비 실패도 실패 관측으로 기록한다. 성공과 포착한 실패 경로 모두 마지막 무결성 검사를 실행하며, 프로세스가 갑자기 종료되면 이후 운영자 점검이 필요하다. 실패하면 로컬 결정 알림을 남긴다. 새 수정은 승인 경로와
   incident 범위·한도가 필요하며 재발만으로 권한이 생기지 않는다.

## 같은 작업 폴더의 연속 실행에서 과거 근거 확인

다음 작업이 커밋하면 앞 작업의 현재 작업 폴더 검사는 자연히 오래된 상태가 된다.
명시적으로 연결하고 할당한 후속 작업만 이 변경을 설명할 수 있다. 완료 기록은
앞 작업 상태 해시·원시 근거 파일 해시·보고서 해시·커밋 트리를 보존한다. 최신
후속 작업에는 현재 유효한 검증 근거가 있어야 하고, 앞 작업의 후손 커밋이어야 하며,
부정적이거나 오래된 사용자 메모가 없어야 한다. 과거 근거 변조와 예상하지 못한
작업 폴더 변경은 진행을 막는다. 이 검사는 연속 실행의 이력 확인일 뿐 앞 작업을
현재 재시험 대상으로 바꾸거나 병합 권한을 부여하지 않는다. 기존 연속 실행은
엄격한 현재 후보 검사를 그대로 유지한다.

## 운영 명령과 한계

프로젝트 소유 JSON은 `projects/`, 비공개 실행 상태는 `.local/`에 둔다.

- `python tools/human_review.py --id ID --guide projects/GUIDE.json --reference REFERENCE`
- `python tools/resident_service.py activate --config projects/RESIDENT.json --reference REFERENCE`
- `python tools/resident_service.py supervise --config projects/RESIDENT.json`
- `python tools/resident_service.py stop --config projects/RESIDENT.json`
- `python tools/resident_service.py resume --config projects/RESIDENT.json --reference REFERENCE`
- `python tools/workflow_health.py status`
- `python tools/workflow_health.py record --id ID --incident INCIDENT --reference REFERENCE`
- `python tools/regression_replay.py --config projects/REPLAY.json`

감독기는 프로세스 생명주기를 다루며 운영체제 격리가 아니다. 운영자가 신뢰하는
검사는 호스트에 접근할 수 있으므로 비공개 데이터 보존은 보호 해시와 검토도
필요하다. 이메일·원격 알림 전달·모델 품질 주장·무조건 재시도·자동 운영 되돌림·
무제한 스케줄러는 구현하지 않는다. OS 서비스 로딩과 실제 두 목표 모델 실행은
해당 실행 기록이 있을 때만 보고한다. 합성 검사는 실제 모델 실험이 아니다.


### 시간 기록 잠금 충돌 수정 — 2026-12-07

실제 두 작업 전달은 완료됐으나 이후 감시에서 감독기와 실행기가 같은 시간 기록에 동시에 접근하는 문제가 드러났다. 시간 기록은 다른 기록 담당자가 잠금을 잠시 보유하면 최대1초 기다리고, 잠금 획득 후 시간을 다시 측정해 대기 시간도 원래 한도에서 차감한다. 잠금 안의 기록 실패는 재시도하지 않고 마감도 갱신하지 않는다. 중단된 서비스 근거는 보존한다. 실행기만 수정하면 이전 실행기 버전에 묶인 실행 계약은 과거 기록이 되며, 현재 검증된 코드 근거는 작업자 재실행 없이 명시적으로 재확인할 수 있다. 별도의 제한된 감시 전용 계약으로 서비스 복구를 시험하며, 새 상주 실행기는 이처럼 현재 유효하고 명시적으로 재확인된 완료 후보를 감시할 수 있지만, 실행기 변경 후 대기·미완료·미검증 작업은 계속 차단한다. 이전 계약은 덮어쓰거나 연장하지 않는다.


### 근거 전용 생명주기 검증 — 2026-12-11

명시적인 `evidence_only` 상주 실행기는 대상 작업 폴더의 후속 개발 이후에도 보존된 완료 전달 근거를 감시할 수 있다. 배정·권위 입력, 수집한 모든 근거 해시와 보고서 결합을 확인하지만 현재 대상의 검증이나 휴먼 재시험을 허용하지 않으며, 작업자나 목표 순서를 실행하지 않는다. 진행 중인 개발을 되돌리거나 이전 코드를 현재 버전으로 바꾸어 표시하지 않고 실제 서비스 생명주기를 검증하기 위한 기능이다. 기존 마감·수락·실행 게이트는 유지한다.

구현 커밋 `9252b53`의 실제 생명주기 시험은 2026-12-11에 별도 승인된 감시 300초 안에서 21.75초 만에 통과했다. 감독기 SIGKILL 이후 기존 자식이 살아 있었고 생명주기 잠금이 중복 실행을 막았으며, 영속 중지·재개 후에도 상주 실행기는 정확히1개였다. 기존 마감·배정 해시·작업 상태 해시·수정 횟수는 유지됐고 작업자 실행은0회였다. 마지막 정지와 LaunchAgent 해제도 성공했다. 원시 결과는 `.local/operational-cycle/lifecycle-drill-result.json`에 보존한다. 서비스 생명주기 근거이며 현재 CoRA나 모델 의미 품질 수락을 뜻하지 않는다. 이 결과 기록은 문서만 변경한다.
