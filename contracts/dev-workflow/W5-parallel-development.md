<!-- document-language: en -->
# W5 · Parallel development orchestration

Revision 1 · Human Review draft. No dispatch authority. [W4](W4-multi-project.md) M2 acceptance is mandatory. Retain W1–W3 approvals, watchdogs, documentation and delivery gates.

## M3 · Safety before concurrency

Extend the allocation journal under one trusted local root shared across controller checkouts. Bind a stable owner grant and task key to the approved scope, baseline, policy and plan. Map incident IDs to that key. Reject unbound IDs and duplicate grants for the same allocation. Session, agent, attempt, branch and checkout are subordinate records. Workers cannot edit authority or publish.

Under one admission lock check all parent deadlines, global/project/plan seconds and cycles, task uniqueness, scope, resources and live slots. Persist one durable reservation with all charges before spawn. Derive counters from that record. Never refund seconds or cycles. Cap child deadlines at the earliest ancestor deadline. Release a slot only after verified process termination. Two 10-minute grants overlapping for 10 minutes reserve 20 worker-minutes and occupy 2 slots. This measures time, not account usage or tokens.

Gate direct, sequential, resident, console and recovery launches too. Nested stages inherit a validated reservation without double charging. Block unverifiable paths. Acquire ordered resource leases without waiting under the admission lock. Initially require disjoint approved scopes, unique clean worktrees and branches and serialized Simulator access. Use managed codex exec only. Prove two overlapping tasks, refusal of a third, same-task races, missing approval, stale baseline, exhausted budget, stop-before/after-spawn and one failed sibling with intact peer evidence before rollout.

## M4 · Dependencies and integration

Keep depends_on as verified delivery. Require pinned ancestor inclusion in the approved baseline for code edges and an exact revision decision for human edges. Detect cycles across static edges. Treat resource availability as a lease. Block write/write and read/write overlap including directory aliases, renames and shared schema or API ownership. Compare staged, unstaged, new and committed paths with scope before publication. Reject escapes. Isolate test stores, ports and DerivedData.

Authorize a separate integration Work Item per repository with base, ordered heads and preparation scope pinned. Preserve originals on conflict. Run full regression, semantic interaction cases, project validation, independent review, push CI and Human Review again on the combined revision. Test clean textual merges with broken behavior and stale base rejection. Display lineage and blockers in the existing console. Preparation, review, target merge and deployment are distinct decisions.

## M5–M6 · Recovery and pilot

M5 extends M3 crash handling. Kill the controller at each reservation, spawn, publication and receipt boundary. Reconcile only matching durable proof. Missing state, unknown process ownership or conflicting receipts freeze dispatch and charges for operator reconciliation. Never replay on timeout. Keep dirty files, refs and evidence. Reuse only after checking leases, processes, Git status and ignored/private backups. Require demonstrated external session identity, liveness and stop semantics before any separate opt-in.

M6 requires approved CoRA and Walking Story jobs with real overlap, distinct validation and evidence, independent integration decisions, shared cap enforcement across plans and a green W1–W3 suite. Verify one project cannot read or approve the other's candidate through the console. Cooperative controls cannot enforce OS isolation or survive loss of every trusted authority record. Fail closed pending external reconciliation.

<!-- document-language: ko -->
# 한국어 번역

# W5 · 병렬 개발 조율

개정 1 · Human Review 초안. 실행 권한 없음. [W4](W4-multi-project.md) M2 통과가 필수다. W1–W3 승인, 감시 프로세스, 문서 및 전달 게이트를 유지한다.

## M3 · 동시 실행 전 안전 조건

컨트롤러 작업 폴더들이 공유하는 신뢰된 단일 로컬 루트에서 할당 저널을 확장한다. 고정된 사용자 승인 및 작업 키를 승인 범위·기준 버전·정책·계획에 결합한다. 사건 ID를 해당 키에 연결한다. 미등록 ID와 같은 할당의 중복 승인을 거부한다. 세션·에이전트·시도·브랜치·작업 폴더는 하위 기록이다. Worker는 권한을 편집하거나 게시할 수 없다.

단일 진입 잠금 아래 모든 상위 마감, 전역·프로젝트·계획별 초와 주기, 작업 유일성, 범위, 자원 및 사용 슬롯을 확인한다. 시작 전 모든 차감을 하나의 영속 예약으로 기록하고 여기서 합계를 산출한다. 초와 주기는 환급하지 않는다. 하위 마감은 가장 이른 상위 마감으로 제한한다. 프로세스 종료 확인 후에만 슬롯을 반환한다. 10분 승인 두 건이 10분 겹치면 Worker 20분을 예약하고 2슬롯을 점유한다. 계정 사용량·토큰과 구별한다.

직접·순차·상주·콘솔·복구 실행에도 적용한다. 중첩 단계는 검증된 예약을 중복 차감 없이 상속한다. 확인 불가 경로는 차단한다. 진입 잠금을 잡고 대기하지 않도록 정렬된 자원 임대를 확보한다. 초기에는 겹치지 않는 승인 범위, 별도 깨끗한 작업 폴더와 브랜치, Simulator 직렬 사용을 요구한다. 관리형 codex exec만 사용한다. 도입 전 두 작업 중첩, 세 번째 거절, 동일 작업 경합, 승인 누락, 기준 변경, 한도 소진, 시작 전후 중단 및 한 작업 실패 시 다른 작업 근거 보존을 입증한다.

## M4 · 의존성과 통합

depends_on은 검증된 전달 의미를 유지한다. 코드 의존성은 승인 기준에 고정 선행 커밋 포함을, 사람 의존성은 해당 버전 결정을 요구한다. 정적 간선 전체에서 순환을 탐지한다. 자원 가용성은 임대로 처리한다. 디렉터리 별칭·이름 변경·공유 스키마 또는 API 소유권을 포함해 쓰기 간 및 읽기·쓰기 중첩을 차단한다. 게시 전 스테이징·미스테이징·신규·커밋 경로를 범위와 비교한다. 이탈을 거부한다. 테스트 저장소·포트·DerivedData를 분리한다.

저장소별로 base·순서가 고정된 head 목록·준비 범위를 명시한 별도 통합 Work Item을 승인한다. 충돌 시 원본을 보존한다. 결합 버전에서 전체 회귀, 의미적 상호작용 사례, 프로젝트 검증, 독립 검토, push CI 및 Human Review를 다시 수행한다. 텍스트 병합 성공 후 동작 실패와 오래된 기준 거부를 시험한다. 기존 콘솔에 계보와 차단 사유를 표시한다. 준비·검토·대상 병합·배포는 별도 결정이다.

## M5–M6 · 복구와 파일럿

M5는 M3 중단 처리를 확장한다. 예약·시작·게시·영수증 경계마다 컨트롤러를 중단한다. 일치하는 영속 근거로만 조정한다. 상태 누락·프로세스 소유 불명·영수증 충돌 시 실행과 차감 상태를 동결하고 운영자 조정을 요구한다. 시간 초과로 자동 재실행하지 않는다. 미커밋 파일·참조·근거를 보존한다. 임대·프로세스·Git 상태·무시된 파일 및 비공개 백업 확인 후에만 재사용한다. 외부 세션은 별도 선택 전에 식별·생존·중단 의미를 입증해야 한다.

M6는 승인된 CoRA와 Walking Story 실제 작업 중첩, 별도 검증과 근거, 독립 통합 결정, 계획 간 공유 한도 적용 및 W1–W3 전체 통과를 요구한다. 콘솔에서 다른 프로젝트 후보 조회·승인 차단을 검증한다. 협조적 제어로 OS 격리나 모든 신뢰 권한 기록 소실 후 복구를 보장할 수 없다. 외부 조정까지 실행을 차단한다.
