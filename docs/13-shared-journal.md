<!-- document-language: en -->
# Shared allocation journal

## M3.1 · Identity

[W5](../contracts/dev-workflow/W5-parallel-development.md) planning follows the owner's M2 acceptance. The owner approved inactive M3.1 and M3.2 helpers on 2026-12-16. No launcher imports this module. Existing W1–W3 grants, deadlines, journals and evidence remain in place. Parallel dispatch, new limits and service activation remain unapproved.

- Only a trusted operator may provision a new private directory outside the complete checkout inventory. Keep the returned `Root` pin in trusted configuration outside the directory. Every controller copy must use exactly that pin. Never initialize from a request, retry, missing pin or failed read.
- Supply `Binding` from already verified approval inputs. Use stable per-task allocation and original grant references, project-scoped task and incident names, plan identity and SHA-256 digests of request, scope, baseline, controller, policy and limits. A grant reference identifies one approved allocation within a parent grant. Bind the allowed aliases in advance. Keep session, attempt, branch and checkout observations in the existing subordinate records. Copies and path names cannot issue new identifiers.
- `Root.bind` returns the original allocation for an exact match. Changed inputs, reused allocations or grants, conflicting tasks or aliases and unknown incidents fail. The exclusive nonblocking directory lock protects a hash chain. Each entry is durable before its head advances. On contention leave the attempt uncharged. On partial writes, missing records or changed storage preserve everything for operator reconciliation.
- Run `python -B -m unittest discover -s tests -p test_shared_journal.py` for synthetic identity, drift, loss, interruption and contention tests. Storage assumes a cooperating local filesystem and trusted writers. Hashes detect inconsistency but cannot authenticate a person, prevent privileged replacement or detect a coherent rollback of all records. Reads scan the full journal. Reconcile old controllers and active grants before any future activation.

## M3.2 · Reservation

The inactive helper in `tools/shared_reservation.py` accepts a projection of previously verified authority. Supply the complete `Terms` digest as the limits binding. Freeze the original wall and monotonic origins and deadlines, seconds and cycles for each of global, project, plan, queue, repository and task. Use stable keys for shared budgets. Preserve any local reservation by binding that same operation once. This helper does not import previous spending or reconcile live controllers.

- `reserve` requires a bound task. A trusted local observer supplies the baseline digest and stop state without waiting under the lock. Missing clearance, drift, a changed shared ceiling, expired clocks or duplicate charges block admission. The full seconds and cycles count once at every level. The earliest deadline wins, including elapsed time since task approval. The existing W3 maxima of 3600 seconds and 5 cycles confer no allowance.
- Pin canonical checkout and repository-qualified branch digests and sorted exclusive resource IDs, including a common Simulator ID where applicable. The operator must resolve aliases and scope conflicts before binding. The journal checks exact conflicts and live slots under the same lock. One durable reservation records the charges and claims together. No refund or slot release is available. Even interrupted or expired reservations hold capacity pending reconciliation.
- `inherit` checks the original receipt digest, binding, clocks, stop and baseline. It records a clock observation without another charge. Neither operation grants launch permission. Process ownership, final stop and expiry checks at spawn, release after verified termination and all launch wiring remain outside this stage.
- Run `python -B -m unittest discover -s tests -p 'test_shared*.py'` to exercise synthetic accounting, cross-process contention from separate directories, elapsed time, resource conflicts, lost receipts and interrupted writes. New journal entries exceeding the 32 MiB reader bound are rejected before writing. No real worker, external service or operating root is needed.

<!-- document-language: ko -->
# 한국어 번역

# 공유 할당 저널

## M3.1 · 식별

사용자가 M2 완료를 수락한 후 [W5](../contracts/dev-workflow/W5-parallel-development.md)를 준비합니다. 2026-12-16에 사용자가 비활성 M3.1 및 M3.2 보조 기능을 승인했습니다. 이 모듈을 가져오는 실행 경로는 없습니다. 기존 W1–W3 승인, 마감, 저널과 증빙을 유지합니다. 병렬 실행, 신규 한도와 서비스 활성화는 승인되지 않았습니다.

- 신뢰된 운영자만 전체 작업 사본 목록과 겹치지 않는 새 비공개 디렉터리를 구성할 수 있습니다. 반환된 `Root` 식별 정보를 이 디렉터리 외부의 신뢰된 설정에 보관합니다. 모든 컨트롤러 사본이 같은 식별 정보를 사용해야 합니다. 요청, 재시도, 식별 정보 누락이나 읽기 실패를 이유로 초기화하지 않습니다.
- 이미 검증된 승인 입력으로 `Binding`을 구성합니다. 작업별 고정 할당 및 최초 승인 참조, 프로젝트별 작업과 사건 이름, 계획 식별자, 요청·범위·기준·컨트롤러·정책·한도의 SHA-256 해시를 사용합니다. 승인 참조는 상위 승인 내의 개별 할당 하나를 식별합니다. 허용 별칭은 미리 연결합니다. 세션, 시도, 브랜치와 작업 사본 정보는 기존 하위 기록에 둡니다. 사본과 경로 이름으로 새 식별자를 발급할 수 없습니다.
- `Root.bind`는 정확히 일치하면 원래 할당을 반환합니다. 입력 변경, 할당이나 승인 재사용, 작업·별칭 충돌과 미등록 사건은 거부합니다. 대기 없는 배타적 디렉터리 잠금으로 해시 체인을 보호합니다. 각 항목을 영속화한 뒤 최신 위치를 갱신합니다. 경합 시 해당 시도는 차감하지 않습니다. 부분 쓰기, 기록 유실이나 저장소 변경 시 모두 보존하고 운영자가 대조합니다.
- `python -B -m unittest discover -s tests -p test_shared_journal.py`로 식별, 변경, 유실, 중단과 경합을 모의 시험합니다. 저장소는 협조적 로컬 파일 시스템과 신뢰된 기록 주체를 전제합니다. 해시로 불일치를 감지할 수 있으나 사용자 인증, 권한 있는 주체의 교체 방지나 전체 기록의 일관된 과거 복원 감지는 할 수 없습니다. 조회 시 전체 저널을 검사합니다. 향후 활성화 전에 기존 컨트롤러와 진행 중인 승인을 대조합니다.

## M3.2 · 예약

비활성 보조 기능인 `tools/shared_reservation.py`에 이미 검증한 권한 정보를 전달합니다. 전체 `Terms`의 해시를 한도에 연결합니다. 전역, 프로젝트, 계획, 큐, 저장소와 작업마다 최초 벽시계·단조 시계의 시작과 마감, 초와 주기를 고정합니다. 공유 한도에는 고정된 키를 사용합니다. 기존 로컬 예약이 있으면 동일 작업을 한 번만 연결해 유지합니다. 이 기능은 과거 사용량을 가져오거나 운영 중인 컨트롤러의 기록을 대조하지 않습니다.

- `reserve`는 등록된 작업에만 적용합니다. 신뢰된 로컬 관측 함수가 잠금 상태에서 대기 없이 기준 해시와 중지 상태를 제공합니다. 중지 여부가 불명확하거나 기준 변경, 공유 상한 변경, 마감 만료 또는 중복 차감이 있으면 거절합니다. 각 수준에서 초와 주기 전부를 한 번씩 차감합니다. 작업 승인 이후 경과 시간을 포함해 가장 이른 마감을 적용합니다. 기존 W3의 3600초와 5회 상한은 실행 한도를 부여하지 않습니다.
- 정규화된 작업 사본과 저장소별 브랜치 해시를 고정하고, 해당하는 경우 공통 Simulator ID를 포함해 배타적 자원 ID를 정렬해 고정합니다. 운영자는 연결 전에 별칭과 범위 충돌을 해소해야 합니다. 저널은 같은 잠금 아래 정확한 자원 일치와 사용 슬롯을 검사합니다. 하나의 영속 예약에 차감과 점유를 함께 기록합니다. 환급이나 슬롯 반환 기능은 없습니다. 중단되거나 만료된 예약도 대조할 때까지 자리를 유지합니다.
- `inherit`는 원래 영수증 해시, 승인 연결, 시계, 중지와 기준을 확인합니다. 추가 차감 없이 시계 관측값을 기록합니다. 두 동작 모두 실행 권한을 주지 않습니다. 프로세스 소유권, 시작 시점의 최종 중지·만료 확인, 종료 검증 후 반환과 모든 실행 경로 연결은 이번 단계에서 제외했습니다.
- `python -B -m unittest discover -s tests -p 'test_shared*.py'`로 모의 차감, 서로 다른 디렉터리에서의 프로세스 경합, 경과 시간, 자원 충돌, 영수증 유실과 쓰기 중단을 시험합니다. 새 저널 항목이 32 MiB 읽기 한도를 넘으면 쓰기 전에 거절합니다. 실제 작업자, 외부 서비스나 운영 루트가 필요하지 않습니다.
