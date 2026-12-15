<!-- document-language: en -->
# Shared allocation journal

## M3.1 · Identity

[W5](../contracts/dev-workflow/W5-parallel-development.md) planning follows the owner's M2 acceptance. The owner approved inactive M3.1 and M3.2 helpers on 2026-12-16. Those stages did not connect launchers. Existing W1–W3 grants, deadlines, journals and evidence remain in place. Parallel dispatch, new limits and service activation remain unapproved.

- Only a trusted operator may provision a new private directory outside the complete checkout inventory. Keep the returned `Root` pin in trusted configuration outside the directory. Every controller copy must use exactly that pin. Never initialize from a request, retry, missing pin or failed read.
- Supply `Binding` from already verified approval inputs. Use stable per-task allocation and original grant references, project-scoped task and incident names, plan identity and SHA-256 digests of request, scope, baseline, controller, policy and limits. A grant reference identifies one approved allocation within a parent grant. Bind the allowed aliases in advance. Keep session, attempt, branch and checkout observations in the existing subordinate records. Copies and path names cannot issue new identifiers.
- `Root.bind` returns the original allocation for an exact match. Changed inputs, reused allocations or grants, conflicting tasks or aliases and unknown incidents fail. The exclusive nonblocking directory lock protects a hash chain. Each entry is durable before its head advances. On contention leave the attempt uncharged. On partial writes, missing records or changed storage preserve everything for operator reconciliation.
- Run `python -B -m unittest discover -s tests -p test_shared_journal.py` for synthetic identity, drift, loss, interruption and contention tests. Storage assumes a cooperating local filesystem and trusted writers. Hashes detect inconsistency but cannot authenticate a person, prevent privileged replacement or detect a coherent rollback of all records. Reads scan the full journal. Reconcile old controllers and active grants before any future activation.

## M3.2 · Reservation

The accounting helper in `tools/shared_reservation.py` accepts a projection of previously verified authority. Supply the complete `Terms` digest as the limits binding. Freeze the original wall and monotonic origins and deadlines, seconds and cycles for each of global, project, plan, queue, repository and task. Use stable keys for shared budgets. Preserve any local reservation by binding that same operation once. This helper does not import previous spending or reconcile live controllers.

- `reserve` requires a bound task. A trusted local observer supplies the baseline digest and stop state without waiting under the lock. Missing clearance, drift, a changed shared ceiling, expired clocks or duplicate charges block admission. The full seconds and cycles count once at every level. The earliest deadline wins, including elapsed time since task approval. The existing W3 maxima of 3600 seconds and 5 cycles confer no allowance.
- Pin canonical checkout and repository-qualified branch digests and sorted exclusive resource IDs, including a common Simulator ID where applicable. The operator must resolve aliases and scope conflicts before binding. The journal checks exact conflicts and live slots under the same lock. One durable reservation records the charges and claims together. No refund or slot release is available. Even interrupted or expired reservations hold capacity pending reconciliation.
- `inherit` checks the original receipt digest, binding, clocks, stop and baseline. It records a clock observation without another charge. Neither operation grants launch permission. Process ownership, final stop and expiry checks at spawn, release after verified termination and all launch wiring remain outside this stage.
- Run `python -B -m unittest discover -s tests -p 'test_shared*.py'` to exercise synthetic accounting, cross-process contention from separate directories, elapsed time, resource conflicts, lost receipts and interrupted writes. New journal entries exceeding the 32 MiB reader bound are rejected before writing. No real worker, external service or operating root is needed.


## M3.3 · Single-task dispatch

The owner approved implementation and isolated regression on 2026-12-16. The opt-in adapter in `tools/shared_dispatch.py` uses the existing controller, approval gates, supervision and journal. This change provisions no operating configuration. Do not start parallel workers or activate services.

- The private controller files `projects/.local/dispatch.json` and `.local/dispatch-pin.json` hold a version 1 projection of verified inputs and its canonical JSON digest. A trusted operator must pin the original authority files, controller manifest, task binding, incident, root, limits, clean target, branch, entry and exact step identities. See the synthetic builder in [tests](../tests/test_shared_dispatch.py). No request can select a root. A partial pair, changed pin or absent registration fails closed.
- Unconfigured copies retain W1–W3 behavior. Managed W3 intake checks the request and records the pin in its existing immutable allocation. Submission grants no dispatch rights. A managed work item, active context or inherited child receipt blocks local fallback. Loss of both files on an otherwise unmarked copy is indistinguishable from an unmanaged checkout. Keep old copies out of managed execution. The trust boundary assumes cooperating local writers and complete operator bindings.
- Pin the initial branch separately from the execution branch. Hash the canonical target path and execution branch together for the resource claim. The console binds profile, stable goal ID, operation, revision, original request, directions, draft hash and inherited-commit decision before launch. Before recording direct approval, verify the incident, target, cycles and available capacity. Recheck capacity under the reservation lock. Verify the fresh random claim against the recorded goal and stop scope at handoff. A resident must obtain its service lease and pass stop checks before reserving. For a resumed or linked delivery, reject a persisted remaining cycle count larger than the reservation before accepting that state.
- The outer call reserves once with a slot limit of 1. Each nested role claims its step once. A watchdog, quality agent or replay can have distinct command or output steps. The parent records a private transfer key, process IDs, arguments and reservation after spawning a known controller child. The child verifies these before dispatch. A detached console may outlive its parent. It retains the recorded child identity and original console claim. Other commands receive no transfer key.
- Direct work, console handoff, resident and sequence launch retain their local locks and approval deadlines. A managed resident makes one pass. The queue admits one task. Legacy development, delivery, quality, node, answer and review routes require matching parents or explicit entry bindings. Missing ownership blocks execution. Drafting and review recovery use a zero-repair task ceiling. Recovery still requires its separate grant. Simulator execution requires the `simulator` claim. Existing publication, validation, CI and human review rules apply.
- The earliest applicable deadline bounds command time. Stop and expiry are checked again before launch. A proven stop or timeout escaping the outer route before any dispatch attempt records `not_started`. An ambiguous attempt retains its reservation. No retry, refund or slot release follows either outcome. Preserve all process and publication evidence. Controlled overlap and release after verified termination remain outside M3.3.
- Run `python -B -m unittest discover -s tests -p 'test_shared*.py'` and `python -B -m unittest discover -s tests`. Temporary Git repositories, synthetic providers and controlled subprocesses exercise nested dispatch, drift, deadlines, denial, stop and human handoff. These tests cannot establish operating readiness, OS isolation or safe parallel execution.


### Admission recovery before M3.4

Only managed direct console requests use this transition. The original grant, planning or approval clocks, cycle limit, cancellation scope and shared charges survive contention and restarts. The resident handoff retains its own existing admission protocol. After checking the target, direct dispatch acquires the cancellation boundary before the journal lock. It checks the original stop and local clocks again immediately before charging. A stop accepted first or an expired local deadline prevents that charge.

| Observation | Controller action |
|---|---|
| The slot or resource is occupied at preview | Refuse before recording direct approval. Preserve the draft and all earlier records. |
| The slot or resource is taken after preview | The request is in `admitting`. Keep the approval and record `dispatch_not_started` after verifying the evidence. Show `decision_required` for execution or `draft_failed` for planning. No worker or branch starts. |
| The caller disappears during admission | Refresh the goal in the original console. If the intake lock is free, the controller checks the claim, scope, last event, original pin, allocation and process evidence under the cancellation and action locks. A pending request with verified non-launch closes once. A completed charge stays spent. |
| A stop arrives during admission | Store the stop before waiting for proof. A busy journal defers confirmation. Refresh after contention clears. Only matching `not_started` evidence can complete this pending stop. |
| `dispatch_admitted` exists, or the evidence conflicts | A process may have started. Preserve the existing stop and termination checks. No missing receipt proves termination. |

**Operator procedure.** Refreshing reads or reconciles the original request without relaunching. If the owner still holds the intake lock, leave the request in place. If pins or records are missing, inconsistent or unreadable, keep the goal blocked. Compare the original console history, scope, process and stop receipts, shared reservation and transfers, work-item allocation and any publication evidence. Use the existing stop path for a live claim. Never delete evidence, signal an unverified PID, recreate a grant or free a slot to clear an alert. Older `executing` or `stopping` records lack the new admission proof and still require operator reconciliation. A follow-up needs separate approval.

Run `python -B -m unittest discover -s tests -p test_shared_dispatch.py` for deterministic ordering of distinct allocations, restart before and after a charge, conflicting receipts and stop interruption. The competing allocation only writes a reservation. The tests do not start parallel workers or activate operating services.

## M3.4 · Controlled synthetic overlap

The owner approved isolated synthetic overlap on 2026-12-16. Run `python -B -m unittest discover -s tests -p test_shared_overlap.py` on an unconfigured controller. [Fixtures](../tests/test_shared_overlap.py) create disposable repositories, scopes and a private journal. [The probe](../tools/shared_overlap.py) uses the existing reservation, cancellation and watchdog paths. It accepts no worker command. The worker reads one approved file and waits at a barrier. Managed tickets still require 1 slot. The fixture journal cannot mix ordinary and synthetic reservations.

- Only the fixture has 2 slots. Each task charges 60 seconds and 1 cycle against the original parent ceilings. Under the admission lock compare checkout identity, branch, file and any exclusive `simulator` claim. Treat all repositories as copies of one logical source. Require clean standalone checkouts, simple lowercase branches and flat tracked lowercase text files. Refuse directory scopes, symlinks and hard links. No device starts.
- With both workers waiting, check distinct live process groups and refuse a third reservation. Compare peer evidence after a failure or stop. Verify that replacing the cancellation scope cannot bypass a stop. A proven interruption before watchdog launch after charging records `not_started` and retains the lease.
- Record the observed owner, watchdog, worker and scope in `probe_running`. Require the original handle, matching registration and completion, and independent group checks before appending `probe_release`. Check the witnessed worker group separately and reread the registration before release. Journal replay verifies the completion fields and matches a secret disclosed on release to its digest in the live record. Only occupancy changes. Never refund time or cycles, replay a task or inherit a closed receipt. A lost watchdog, missing barrier witness or inconsistent evidence holds capacity for reconciliation even if the worker exits.
- These tests assume cooperating local writers. They do not prove OS isolation, general path analysis, parallel AI safety or operating readiness. No approval, live limit, service or publication policy changes.

<!-- document-language: ko -->
# 한국어 번역

# 공유 할당 저널

## M3.1 · 식별

사용자가 M2 완료를 수락한 후 [W5](../contracts/dev-workflow/W5-parallel-development.md)를 준비합니다. 2026-12-16에 사용자가 비활성 M3.1 및 M3.2 보조 기능을 승인했습니다. 이 두 단계에서는 실행 경로를 연결하지 않았습니다. 기존 W1–W3 승인, 마감, 저널과 증빙을 유지합니다. 병렬 실행, 신규 한도와 서비스 활성화는 승인되지 않았습니다.

- 신뢰된 운영자만 전체 작업 사본 목록과 겹치지 않는 새 비공개 디렉터리를 구성할 수 있습니다. 반환된 `Root` 식별 정보를 이 디렉터리 외부의 신뢰된 설정에 보관합니다. 모든 컨트롤러 사본이 같은 식별 정보를 사용해야 합니다. 요청, 재시도, 식별 정보 누락이나 읽기 실패를 이유로 초기화하지 않습니다.
- 이미 검증된 승인 입력으로 `Binding`을 구성합니다. 작업별 고정 할당 및 최초 승인 참조, 프로젝트별 작업과 사건 이름, 계획 식별자, 요청·범위·기준·컨트롤러·정책·한도의 SHA-256 해시를 사용합니다. 승인 참조는 상위 승인 내의 개별 할당 하나를 식별합니다. 허용 별칭은 미리 연결합니다. 세션, 시도, 브랜치와 작업 사본 정보는 기존 하위 기록에 둡니다. 사본과 경로 이름으로 새 식별자를 발급할 수 없습니다.
- `Root.bind`는 정확히 일치하면 원래 할당을 반환합니다. 입력 변경, 할당이나 승인 재사용, 작업·별칭 충돌과 미등록 사건은 거부합니다. 대기 없는 배타적 디렉터리 잠금으로 해시 체인을 보호합니다. 각 항목을 영속화한 뒤 최신 위치를 갱신합니다. 경합 시 해당 시도는 차감하지 않습니다. 부분 쓰기, 기록 유실이나 저장소 변경 시 모두 보존하고 운영자가 대조합니다.
- `python -B -m unittest discover -s tests -p test_shared_journal.py`로 식별, 변경, 유실, 중단과 경합을 모의 시험합니다. 저장소는 협조적 로컬 파일 시스템과 신뢰된 기록 주체를 전제합니다. 해시로 불일치를 감지할 수 있으나 사용자 인증, 권한 있는 주체의 교체 방지나 전체 기록의 일관된 과거 복원 감지는 할 수 없습니다. 조회 시 전체 저널을 검사합니다. 향후 활성화 전에 기존 컨트롤러와 진행 중인 승인을 대조합니다.

## M3.2 · 예약

사용량 계산 보조 기능인 `tools/shared_reservation.py`에 이미 검증한 권한 정보를 전달합니다. 전체 `Terms`의 해시를 한도에 연결합니다. 전역, 프로젝트, 계획, 큐, 저장소와 작업마다 최초 벽시계·단조 시계의 시작과 마감, 초와 주기를 고정합니다. 공유 한도에는 고정된 키를 사용합니다. 기존 로컬 예약이 있으면 동일 작업을 한 번만 연결해 유지합니다. 이 기능은 과거 사용량을 가져오거나 운영 중인 컨트롤러의 기록을 대조하지 않습니다.

- `reserve`는 등록된 작업에만 적용합니다. 신뢰된 로컬 관측 함수가 잠금 상태에서 대기 없이 기준 해시와 중지 상태를 제공합니다. 중지 여부가 불명확하거나 기준 변경, 공유 상한 변경, 마감 만료 또는 중복 차감이 있으면 거절합니다. 각 수준에서 초와 주기 전부를 한 번씩 차감합니다. 작업 승인 이후 경과 시간을 포함해 가장 이른 마감을 적용합니다. 기존 W3의 3600초와 5회 상한은 실행 한도를 부여하지 않습니다.
- 정규화된 작업 사본과 저장소별 브랜치 해시를 고정하고, 해당하는 경우 공통 Simulator ID를 포함해 배타적 자원 ID를 정렬해 고정합니다. 운영자는 연결 전에 별칭과 범위 충돌을 해소해야 합니다. 저널은 같은 잠금 아래 정확한 자원 일치와 사용 슬롯을 검사합니다. 하나의 영속 예약에 차감과 점유를 함께 기록합니다. 환급이나 슬롯 반환 기능은 없습니다. 중단되거나 만료된 예약도 대조할 때까지 자리를 유지합니다.
- `inherit`는 원래 영수증 해시, 승인 연결, 시계, 중지와 기준을 확인합니다. 추가 차감 없이 시계 관측값을 기록합니다. 두 동작 모두 실행 권한을 주지 않습니다. 프로세스 소유권, 시작 시점의 최종 중지·만료 확인, 종료 검증 후 반환과 모든 실행 경로 연결은 이번 단계에서 제외했습니다.
- `python -B -m unittest discover -s tests -p 'test_shared*.py'`로 모의 차감, 서로 다른 디렉터리에서의 프로세스 경합, 경과 시간, 자원 충돌, 영수증 유실과 쓰기 중단을 시험합니다. 새 저널 항목이 32 MiB 읽기 한도를 넘으면 쓰기 전에 거절합니다. 실제 작업자, 외부 서비스나 운영 루트가 필요하지 않습니다.

## M3.3 · 단일 작업 실행

사용자가 2026-12-16에 구현과 격리 회귀 시험을 승인했습니다. 선택적으로 사용하는 `tools/shared_dispatch.py`는 기존 컨트롤러, 승인 절차, 실행 감독과 저널을 사용합니다. 이번 변경은 운영 설정을 생성하지 않습니다. 병렬 작업자를 시작하거나 서비스를 활성화하지 마세요.

- 컨트롤러 비공개 파일 `projects/.local/dispatch.json`과 `.local/dispatch-pin.json`은 검증한 입력을 담은 버전 1 설정과 그 정규 JSON 해시를 보관합니다. 신뢰된 운영자가 최초 권한 파일, 컨트롤러 목록 해시, 작업 연결, 사건, 루트, 한도, 깨끗한 대상, 브랜치, 시작 경로와 단계별 정확한 식별자를 고정해야 합니다. [시험](../tests/test_shared_dispatch.py)의 모의 구성 함수를 참고하세요. 요청으로 루트를 선택할 수 없습니다. 파일 한쪽이 없거나 해시가 바뀌거나 등록 기록이 없으면 차단합니다.
- 미설정 사본은 W1–W3 동작을 유지합니다. 관리 대상 W3 접수는 요청을 확인하고 기존 불변 할당에 설정 해시를 기록합니다. 접수로 실행 권한이 생기지 않습니다. 관리 대상 작업 항목, 활성 실행 문맥이나 상위 프로세스에서 받은 영수증이 있으면 기존 로컬 방식으로 돌아갈 수 없습니다. 다른 표시가 없는 사본에서 두 파일이 모두 유실되면 미설정 사본과 구분할 수 없습니다. 이전 사본을 관리 대상 실행에서 제외하세요. 로컬 기록 주체의 협조와 운영자의 완전한 연결 정보를 전제합니다.
- 최초 브랜치와 실행 브랜치를 구분해 고정합니다. 자원 점유에는 정규화된 대상 경로와 실행 브랜치를 함께 해시합니다. 콘솔은 실행 전 프로필, 고정 목표 ID, 동작, 리비전, 최초 요청, 지시, 초안 해시와 기존 커밋 포함 결정을 연결합니다. 직접 승인을 기록하기 전에 사건, 대상, 횟수와 남은 용량을 확인합니다. 예약 잠금 안에서 용량을 다시 확인합니다. 인계 시 새로 만든 난수 실행권을 기록된 목표 및 중지 범위와 대조합니다. 상주 실행기는 예약 전 서비스 잠금을 확보하고 중지 검사를 통과해야 합니다. 이어서 실행하거나 상위 예산을 연결할 때는 저장된 잔여 횟수가 예약을 넘으면 해당 상태를 채택하기 전에 거절합니다.
- 최상위 호출이 슬롯 상한 1로 한 번 예약합니다. 중첩 역할은 단계별로 한 번만 실행권을 확보합니다. 감시 프로세스, 품질 에이전트나 재현 검사는 명령이나 출력별로 구분된 단계를 가질 수 있습니다. 상위 프로세스가 알려진 컨트롤러 하위 프로세스를 시작하면 비공개 인계 키, 프로세스 식별자, 인수와 예약을 기록합니다. 하위 프로세스는 실행 전에 이를 확인합니다. 분리된 콘솔은 상위 프로세스가 종료된 후에도 동작할 수 있어 기록된 하위 프로세스 식별자와 원래 콘솔 실행권을 유지합니다. 다른 명령에는 인계 키가 전달되지 않습니다.
- 직접 실행, 콘솔 인계, 상주 실행과 순차 실행은 기존 로컬 잠금과 승인 마감을 유지합니다. 관리 대상 상주 실행은 한 차례만 확인합니다. 큐는 작업 하나만 허용합니다. 기존 개발, 전달, 품질, 노드, 답변과 검토 경로에는 일치하는 상위 실행이나 명시적인 시작 경로 등록이 필요합니다. 소유권이 불명확하면 차단합니다. 초안 작성과 검토 복구는 작업의 수리 횟수 상한이 영입니다. 복구는 별도 승인이 계속 필요합니다. Simulator 실행에는 `simulator` 점유가 필요합니다. 기존 게시, 검증, CI와 사람의 검토 규칙이 적용됩니다.
- 적용되는 마감 중 가장 이른 시점으로 명령 시간을 제한합니다. 시작 직전에 중지와 만료를 다시 확인합니다. 실행 시도 전에 중지나 시간 초과가 확인되어 최상위 호출이 중단되면 `not_started`를 기록합니다. 시작 여부가 불명확하면 예약을 유지합니다. 두 경우 모두 재시도, 환급이나 슬롯 반환은 없습니다. 모든 프로세스와 게시 증거를 보존하세요. 통제된 동시 실행과 종료 확인 후 반환은 M3.3 범위 밖입니다.
- `python -B -m unittest discover -s tests -p 'test_shared*.py'`와 `python -B -m unittest discover -s tests`를 실행합니다. 임시 Git 저장소, 모의 공급자와 통제된 하위 프로세스로 중첩 실행, 입력 변경, 마감, 거부, 중지와 사람에게 인계하는 과정을 시험합니다. 이 시험으로 운영 준비, 운영체제 격리 또는 안전한 병렬 실행을 입증할 수 없습니다.

### M3.4 진입 전 접수 복구

관리 대상의 직접 콘솔 요청에만 이 전환을 적용합니다. 경합과 재시작이 발생해도 원래 승인, 계획 또는 승인 시계, 주기 한도, 중지 범위와 공유 차감을 유지합니다. 상주 인계는 기존 접수 절차를 유지합니다. 직접 실행은 대상 확인 후 저널 잠금에 앞서 중지 경계 잠금을 확보합니다. 차감 직전에 원래 중지 요청과 로컬 시계를 다시 확인합니다. 먼저 수락된 중지 요청이 있거나 로컬 기한이 만료됐으면 차감하지 않습니다.

| 관측 상황 | 컨트롤러 동작 |
|---|---|
| 사전 검사에서 슬롯이나 자원이 사용 중임 | 직접 승인을 기록하기 전에 거절합니다. 초안과 이전 기록은 모두 보존합니다. |
| 사전 검사 후 다른 할당이 슬롯이나 자원을 선점함 | 요청은 `admitting` 단계입니다. 승인을 유지하고 증거를 확인한 뒤 `dispatch_not_started`를 기록합니다. 실행 요청은 `decision_required`, 계획 요청은 `draft_failed`로 표시합니다. 작업자를 시작하거나 브랜치를 만들지 않습니다. |
| 접수 중 호출자가 종료됨 | 원래 콘솔에서 목표를 새로 고칩니다. 접수 잠금이 비어 있으면 중지 경계와 동작 잠금 아래에서 실행권, 범위, 마지막 이벤트, 원래 설정 해시, 할당과 프로세스 증거를 대조합니다. 시작되지 않았음이 확인된 대기 요청은 한 번만 정리합니다. 이미 차감한 한도는 유지합니다. |
| 접수 중 중지 요청이 도착함 | 증거 확인에 앞서 중지를 저장합니다. 저널 사용 중에는 확인을 미룹니다. 경합이 해소되면 새로 고칩니다. 이 대기 상태에서는 일치하는 `not_started` 증거가 있어야 중지를 완료합니다. |
| `dispatch_admitted` 기록이 있거나 증거가 충돌함 | 프로세스가 시작됐을 수 있습니다. 기존 중지와 종료 검사를 유지합니다. 영수증이 없다는 사실만으로 종료를 입증할 수 없습니다. |

**운영자 절차.** 새로 고침은 원래 요청을 조회하거나 대조하며 다시 실행하지 않습니다. 기존 호출자가 접수 잠금을 유지하면 요청을 그대로 둡니다. 설정 해시나 기록이 누락되거나 일치하지 않거나 읽을 수 없으면 해당 목표를 차단한 상태로 유지합니다. 원래 콘솔 이력, 범위, 프로세스와 중지 영수증, 공유 예약과 인계, 작업 항목 할당 및 게시 증거를 대조합니다. 활성 실행권에는 기존 중지 절차를 사용합니다. 경고 해제를 위해 증거를 삭제하거나 미확인 PID에 신호를 보내거나 승인을 재생성하거나 슬롯을 반환하지 않습니다. 이전 `executing` 또는 `stopping` 기록에는 새 접수 증거가 없으므로 계속 운영자의 대조가 필요합니다. 후속 작업은 별도 승인을 받아야 합니다.

`python -B -m unittest discover -s tests -p test_shared_dispatch.py`로 서로 다른 할당의 실행 순서, 차감 전후 재시작, 영수증 충돌과 중지 처리 중단을 시험합니다. 경쟁 할당은 예약만 기록합니다. 시험에서 병렬 작업자를 시작하거나 운영 서비스를 활성화하지 않습니다.

## M3.4 · 통제된 합성 병렬 시험

소유자가 2026-12-16에 격리된 합성 병렬 시험을 승인했습니다. 관리 설정이 없는 컨트롤러에서 `python -B -m unittest discover -s tests -p test_shared_overlap.py`를 실행합니다. [시험 구성](../tests/test_shared_overlap.py)은 임시 저장소, 중지 범위와 비공개 저널을 생성합니다. [시험 모듈](../tools/shared_overlap.py)은 기존 예약, 취소, 감시 경로를 사용하며 Worker 명령을 입력받지 않습니다. Worker는 승인된 파일 하나를 읽고 동기화 지점에서 대기합니다. 관리 티켓은 여전히 1슬롯만 허용합니다. 시험 저널에서 일반 예약과 합성 예약을 섞을 수 없습니다.

- 시험에만 2슬롯을 사용합니다. 각 작업은 원래 상위 한도에서 60초와 1사이클을 차감합니다. 접수 잠금 안에서 작업 사본 식별자, 브랜치, 파일과 독점 `simulator` 요청을 비교합니다. 모든 저장소를 같은 원본의 사본으로 취급합니다. 변경 없는 독립 작업 사본, 단순 소문자 브랜치와 최상위의 추적 중인 소문자 텍스트 파일만 허용합니다. 디렉터리 범위, 심볼릭 링크와 하드 링크를 거부합니다. 기기는 시작하지 않습니다.
- 두 Worker가 대기하는 동안 서로 다른 프로세스 그룹의 생존을 확인하고 세 번째 예약을 거부합니다. 실패 또는 중지 뒤 동료 작업의 증거를 비교합니다. 중지 범위를 바꿔 중지를 우회할 수 없는지 확인합니다. 차감 뒤 감시 프로세스가 시작되기 전에 중단이 입증되면 `not_started`를 기록하고 점유를 유지합니다.
- 확인한 소유자, 감시 프로세스, Worker와 범위를 `probe_running`에 기록합니다. 원래 프로세스 핸들, 일치하는 등록과 완료 기록 및 독립적인 그룹 검사를 요구한 뒤 `probe_release`를 추가합니다. 관측한 Worker 그룹을 별도로 확인하고 반환 직전에 등록을 다시 읽습니다. 저널을 다시 읽을 때 완료 필드를 검증하고 반환 시 공개한 비밀값이 실행 중 기록한 해시와 일치하는지 확인합니다. 점유만 변경합니다. 시간과 사이클 환급, 작업 재실행 및 종료된 영수증 상속은 금지합니다. 감시 프로세스 유실, 동기화 지점 증거 누락 또는 증거 불일치 시 Worker가 종료돼도 대조를 위해 점유를 유지합니다.
- 협력하는 로컬 기록자를 가정한 시험입니다. 운영체제 격리, 일반 경로 분석, AI 병렬 실행 안전성이나 운영 준비를 입증하지 않습니다. 승인, 실제 한도, 서비스 및 게시 정책은 변경하지 않습니다.
