<!-- document-language: en -->
# M5 · Crash recovery and durable evidence

The owner accepted M4 and approved M5 implementation and isolated testing on 2026-12-16. The [W5 recovery contract](../contracts/dev-workflow/W5-parallel-development.md) extends the [shared journal](13-shared-journal.md). Managed execution still has 1 slot. There is no external session adapter, service activation or parallel AI dispatch.

## Where the records apply

New managed W3 Work Items using `delivery` or `quality_delivery` bind `recovery_version` in their immutable allocation. A private copy of the original ticket allows read-only validation after ticket rotation. It cannot start work. Historical allocations and unconfigured W1–W3 controllers retain their formats. The existing review-only path now checks the interrupted parent, work identity, project and target before adopting a result. It cannot replace missing completion proof on new managed deliveries. Those cases require operator reconciliation.

- Direct admission validates the original request and authority, then checks the W3 deadline before and after writing the marker and before sealing completion. Direct Work Item admission writes an exclusive marker after capacity checks and before the reservation. A crash here can leave an unused but blocked allocation. Nested calls inherit the outer reservation. All clocks, charges, incident bindings and limits still come from the original authority.
- Managed watchdog and worker starts record `spawn_intent` before process creation. The child requires a matching transfer with the actual PID, parent, ticket, role and command binding. A Work Item parent keeps a random opening in memory and records its commitment before launch.
- Managed W1 publication records `publication_intent` for the exact commit and previous remote observation. This includes a check when the remote already matches. Only an exact remote readback permits `publication_confirmed`. An open intent blocks another publication. An unaccepted branch may already exist when evidence is incomplete.
- After the existing verification and successful watchdog wait, the original Work Item parent checks ownership, cancellation when applicable, process groups, report, work state and publication history. Only that parent writes `work_receipt` with the opening. Review materials follow the receipt. A restart never creates a missing receipt. The [reader](../tools/shared_recovery.py) checks the journal inventory and head without taking the dispatch lock. A changing snapshot can temporarily block verification.

## Operator procedure

Run `python -B tools/workflow_jobs.py status --id WORK_ITEM_ID` against the original controller. Inspect `reconciliation.phase` alongside the current status, proof and human decision. The observation never grants execution, acceptance, target merge or deployment. A read error also requires investigation.

| Phase | What the evidence establishes |
|---|---|
| `unreserved` | No direct admission marker or reservation observed. No replay permission follows. |
| `admission_uncertain` | Admission began without a matching reservation. Preserve the marker. |
| `reserved` | A charge is recorded. Do not infer termination from a missing start record. |
| `spawn_uncertain` | Process creation may have occurred. Inspect transfers, command, watchdog and group evidence. |
| `publication_uncertain` | Remote effect unknown. Compare the exact remote ref and local commit without pushing. |
| `published_unsealed` | A remote observation was confirmed. There is no verified final receipt. |
| `receipt_verified` | The original local completion proof matches. Existing review, current source and approval checks still apply. |
| `unverified` | Evidence unavailable, changing or inconsistent. Read again after writers stop. Escalate persistent conflicts. |

Keep charges, slot, deadlines and leases intact even after timeout. Never signal a recorded PID alone, recreate authority, edit a receipt, reset a checkout or republish to clear an alert. Preserve the allocation, journal, private logs, local and remote refs and dirty files. Before any separately approved reuse, verify every lease and process group, inspect `git worktree list --porcelain` and `git status --porcelain --ignored`, and verify independent backups of untracked, ignored and private data. M5 implements no automatic release or cleanup.

## Verification and limits

Run `python -B -m unittest discover -s tests -p test_shared_recovery.py` and the full `python -B -m unittest discover -s tests`. [Crash tests](../tests/test_shared_recovery.py) inject SIGKILL only into disposable controller copies, exercise actual watchdogs and Git pushes to local bare repositories, then reopen via separate CLI processes. Providers, browser and CI in these cases are synthetic. Tests cover lost state, partial writes, uncertain starts, dirty files, ignored backups, publication before and after push, lost acknowledgements and conflicting proof.

The tests cover process death on a cooperating local filesystem. They establish neither power-loss durability nor OS isolation. Remote observations are point-in-time. Loss of all trusted records requires external reconciliation. External sessions require demonstrated identity, liveness and stop behavior plus separate approval. The M6 pilot and production activation remain pending.

<!-- document-language: ko -->
# 한국어 번역

# M5 · 장애 복구와 영속 증거

소유자는 2026-12-16에 M4 완료를 수락하고 M5 구현과 격리 시험을 승인했습니다. [W5 복구 계약](../contracts/dev-workflow/W5-parallel-development.md)에 따라 [공유 저널](13-shared-journal.md)을 확장합니다. 관리 실행은 계속 1슬롯으로 제한합니다. 외부 세션 어댑터, 서비스 활성화 및 실제 AI 병렬 실행은 도입하지 않습니다.

## 기록 적용 범위

신규 관리형 W3 Work Item 중 `delivery` 또는 `quality_delivery`를 사용하는 작업은 변경할 수 없는 할당에 `recovery_version`을 연결합니다. 원래 티켓의 비공개 사본을 보존해 티켓 교체 후에도 읽기 전용으로 검증합니다. 사본으로 작업을 시작할 수 없습니다. 과거 할당과 공유 관리 설정이 없는 W1–W3 컨트롤러의 형식은 유지합니다. 기존 검토 전용 경로에서 결과를 채택하기 전에 중단된 부모, 작업 식별자, 프로젝트와 대상을 확인합니다. 신규 관리형 전달에서 누락된 완료 증거를 검토 전용 경로로 대체할 수 없습니다. 이 경우 운영자 조정이 필요합니다.

- 직접 접수 시 원래 요청과 승인 자료를 확인하고 표식 기록 전후와 완료 확정 직전에 W3 기한을 검사합니다. Work Item을 직접 실행할 때는 용량 검사 후 예약 직전에 표식을 한 번만 기록합니다. 이 시점에 중단되면 미사용 할당도 차단될 수 있습니다. 중첩 호출은 상위 예약을 상속합니다. 모든 시간 기준, 차감, 사건 연결과 한도는 원래 승인에서 가져옵니다.
- 관리형 감시 프로세스와 Worker는 프로세스 생성 전에 `spawn_intent`를 기록합니다. 자식은 실제 PID, 부모, 티켓, 역할 및 명령이 일치하는 인계 기록을 요구합니다. Work Item 부모는 임의의 비밀값을 메모리에 두고 실행 전에 해시를 기록합니다.
- 관리형 W1 게시는 정확한 커밋과 직전 원격 관측값을 `publication_intent`에 기록합니다. 원격이 이미 일치하는 경우도 검사합니다. 원격을 다시 읽어 정확히 일치할 때만 `publication_confirmed`를 기록합니다. 미확인 게시가 있으면 다음 게시를 차단합니다. 증거가 불완전해도 원격에는 인수되지 않은 브랜치가 존재할 수 있습니다.
- 기존 검증과 감시 프로세스의 정상 종료 후 원래 Work Item 부모가 소유 관계, 해당하는 경우 취소 상태, 프로세스 그룹, 보고서, 작업 상태와 게시 이력을 확인합니다. 해당 부모만 비밀값을 포함한 `work_receipt`를 기록합니다. 이후 검토 자료를 연결합니다. 재시작 시 빠진 영수증을 만들지 않습니다. [조회 코드](../tools/shared_recovery.py)는 실행 잠금을 획득하지 않고 저널 목록과 마지막 기록을 검사합니다. 조회 중 상태가 변하면 검증이 일시 차단될 수 있습니다.

## 운영자 절차

원래 컨트롤러에서 `python -B tools/workflow_jobs.py status --id WORK_ITEM_ID`를 실행합니다. `reconciliation.phase`를 현재 상태, 증거 및 사용자 결정과 함께 확인합니다. 조회 결과로 실행, 인수, 대상 병합이나 배포 권한이 생기지 않습니다. 읽기 오류가 발생한 경우에도 조사가 필요합니다.

| 단계 | 증거로 확인할 수 있는 사항 |
|---|---|
| `unreserved` | 직접 접수 표식이나 예약이 관측되지 않았습니다. 재실행 권한은 없습니다. |
| `admission_uncertain` | 접수를 시작했으나 일치하는 예약이 없습니다. 표식을 보존합니다. |
| `reserved` | 차감이 기록됐습니다. 시작 기록 누락으로 종료를 판단하지 않습니다. |
| `spawn_uncertain` | 프로세스가 생성됐을 수 있습니다. 인계, 명령, 감시 프로세스 및 그룹 증거를 확인합니다. |
| `publication_uncertain` | 원격 반영 여부가 불분명합니다. 푸시 없이 정확한 원격 참조와 로컬 커밋을 대조합니다. |
| `published_unsealed` | 원격 관측은 확인했지만 검증된 최종 영수증이 없습니다. |
| `receipt_verified` | 원래 로컬 완료 증거가 일치합니다. 기존 검토, 현재 소스 및 승인 검사는 계속 적용됩니다. |
| `unverified` | 증거가 없거나 변동 중이거나 서로 다릅니다. 쓰기가 끝난 후 다시 조회합니다. 지속되는 충돌은 운영자가 조정합니다. |

시간이 초과돼도 차감, 슬롯, 기한 및 자원 점유를 유지합니다. 기록된 PID만 보고 신호를 보내거나 경고를 없애려고 승인 재생성, 영수증 수정, 작업 사본 초기화 또는 재게시를 하지 않습니다. 할당, 저널, 비공개 로그, 로컬과 원격 참조 및 미커밋 파일을 보존합니다. 별도 승인된 재사용 전에는 모든 자원 점유와 프로세스 그룹을 검증하고 `git worktree list --porcelain`과 `git status --porcelain --ignored`를 확인한 뒤 미추적·무시·비공개 데이터의 독립 백업을 검증합니다. M5는 자동 반환이나 정리를 구현하지 않습니다.

## 검증 및 한계

`python -B -m unittest discover -s tests -p test_shared_recovery.py`와 전체 `python -B -m unittest discover -s tests`를 실행합니다. [장애 시험](../tests/test_shared_recovery.py)은 폐기 가능한 컨트롤러 사본에만 SIGKILL을 주입하고 실제 감시 프로세스와 로컬 bare 저장소 푸시를 거친 후 별도 CLI 프로세스로 다시 조회합니다. 이 시험의 제공자, 브라우저와 CI는 합성입니다. 상태 누락, 부분 기록, 시작 여부 불명, 미커밋 파일, 무시된 백업, 푸시 전후 게시, 응답 유실 및 증거 충돌을 검사합니다.

시험은 협력하는 로컬 파일 시스템에서의 프로세스 종료를 다룹니다. 전원 손실 시 내구성이나 운영체제 격리는 입증하지 않습니다. 원격 관측은 특정 시점에만 유효합니다. 신뢰할 수 있는 기록이 전부 사라지면 외부 조정이 필요합니다. 외부 세션에는 식별, 생존 확인 및 중단 동작의 입증과 별도 승인이 필요합니다. M6 파일럿과 운영 활성화는 보류합니다.
