<!-- document-language: en -->
# M4 · Dependencies and integration

The owner accepted M3 and approved implementation and isolated regression on 2026-12-16. [W5](../contracts/dev-workflow/W5-parallel-development.md) retains W1–W3 approvals and separate publication, review, target merge and deployment decisions. This stage creates no live configuration, parallel AI dispatch or service. Managed dispatch still allows 1 slot.

## Prerequisites and resources

An approved [queue](../tools/approved_queue.py) keeps its sequential order among ready tasks. The queue file, project inputs and baselines remain bound by the original approval. The optional fields below belong on a task. Include them before approval. Changes invalidate the original binding.

| Input | Requirement |
|---|---|
| `depends_on` | List of upstream task IDs. Recheck their existing W1 delivery receipts. Delivery alone makes no claim about ancestry or human acceptance. |
| `code_requires` | Map upstream task IDs to exact 40-character commits. Match the verified head and repository. The approved consumer checkout must already contain that ancestor. A missing object or different revision blocks dispatch. |
| `human_requires` | Map upstream task IDs to objects containing `head` and `work_item`. Require the same delivered revision and repository plus a current W3 delivery with a passing human decision for that work item, commit and content digest. |
| `resources` | List of exclusive names. Acquire in sorted order with nonblocking controller locks. A managed ticket must also cover each claim. For both managed queue entry points the outer call holds the local locks before shared reservation. Contention returns `resource_busy` before a new charge. Resume the same queue within its original deadline. |

Reject unknown tasks and cycles across all static edge types. Recheck typed prerequisites before reservation and at final handoff. Resources are temporary leases. The controller locks coordinate cooperating users of the same controller directory. Shared admission still requires the existing trusted root. Old or unconfigured checkouts cannot enforce a global limit.

## One integration Work Item per repository

Use an independently approved W3 `delivery` route with a single allowed incident and a fresh W1 `branch_report` project. Only operator files supply the plan. Put `integration` on the route and its canonical JSON digest in the project's `integration_sha256`. See the [executable fixture](../tests/test_integration_item.py) for a complete synthetic example. Request payloads cannot choose heads, commands or scope.

- Pin `repository`, `base`, ordered `heads`, `regression`, `interaction` and `resources`. The check indices start at 0 and must select distinct trusted full regression and interaction commands. All contract checks run. Mobile validation also requires the `simulator` resource.
- Each source pins `work_item`, `branch`, `head`, `reads`, `writes`, `interfaces` and boolean `human`. Require at least 2 distinct verified W3 delivery candidates for the same repository and base. A true human flag requires a current pass. A negative or stale decision always blocks. The union of literal write files must equal the integration contract's allowed paths. Declare directory reads and shared schema or API names explicitly.
- [Scope checks](../tools/dependency_rules.py) reject write/write and read/write overlap across sources, including case, Unicode normalization and directory prefixes. Shared interface ownership conflicts even with separate paths. Compare committed history, staged changes, working files and new nonignored paths before publication. Inspect both rename endpoints. Reject private paths, traversal and redirected or hard-linked files. The controller relies on complete trusted declarations and cannot infer semantic ownership from code.
- Prepare an isolated clean checkout on a new dedicated branch at the pinned base with all source objects already present. [Preparation](../tools/integration_item.py) charges 1 cycle under the existing deadline, merges the ordered commits locally and verifies each parent pair. It compares the file objects and modes with each source tree, including deletions. It never switches the source checkouts. Preserve the dedicated checkout, conflicts, logs and existing charges on failure. No automatic repair, retry or base refresh is allowed.
- Checks may use `{test_store}`, `{derived_data}` and `{test_port}`. The first two resolve to separate per-check directories. A server must bind port 0 itself and use the assigned port. These substitutions cannot isolate a command that ignores them. The existing project validator still runs against the combined revision.
- Reuse the W1 safety review, unaccepted candidate push, exact-head push CI, independent review and final validation. Before sending, check the configured and effective fetch and push URLs of the named remote. Require a single destination. Allow only the approved GitHub HTTPS or SSH forms, or the identical canonical local path for fixtures. A late failure can leave an unaccepted remote candidate. The existing review console displays the ordered origins, combined commit and blockers. A withdrawn source decision also blocks reuse and recertification. Passing Human Review rechecks the original proof and remote refs. Remote observations are point-in-time checks. A pass authorizes no target merge or deployment.

## Regression

Run `python -B -m unittest discover -s tests -p test_dependency_rules.py`, `python -B -m unittest discover -s tests -p test_integration_item.py` and the full `python -B -m unittest discover -s tests`. Disposable Git repositories exercise actual merges, interrupted preparation, a clean merge with failing behavior and stale refs. The integration fixtures use synthetic provider, browser and CI evidence. They cannot establish OS isolation or live readiness.

<!-- document-language: ko -->
# 한국어 번역

# M4 · 의존성과 통합

소유자는 2026-12-16에 M3 완료를 수락하고 구현과 격리 회귀를 승인했습니다. [W5](../contracts/dev-workflow/W5-parallel-development.md)는 W1–W3 승인과 게시, 검토, 대상 병합 및 배포의 개별 결정을 유지합니다. 이번 단계는 운영 설정을 만들거나 실제 AI 병렬 실행 또는 서비스를 시작하지 않습니다. 관리 실행은 계속 1슬롯만 허용합니다.

## 선행 조건과 자원

승인된 [큐](../tools/approved_queue.py)는 준비된 작업 사이의 순차 실행 순서를 유지합니다. 큐 파일, 프로젝트 입력과 기준 버전에는 원래 승인이 계속 적용됩니다. 아래 선택 필드를 승인 전에 작업에 포함합니다. 변경하면 원래 승인 연결은 무효가 됩니다.

| 입력 | 요구 조건 |
|---|---|
| `depends_on` | 선행 작업 ID 목록입니다. 기존 W1 전달 영수증을 다시 확인합니다. 전달만으로 코드 포함이나 사용자 인수 여부를 판단하지 않습니다. |
| `code_requires` | 선행 작업 ID를 정확한 40자리 커밋에 연결합니다. 검증된 커밋과 저장소가 일치해야 합니다. 승인된 후속 작업 사본에 해당 조상 커밋이 이미 포함돼야 합니다. 객체가 없거나 버전이 다르면 실행을 차단합니다. |
| `human_requires` | 선행 작업 ID를 `head`와 `work_item`이 있는 객체에 연결합니다. 전달된 버전과 저장소가 같아야 하며 현재 유효한 W3 전달과 해당 작업, 커밋, 내용 해시에 대한 사용자의 통과 결정이 필요합니다. |
| `resources` | 독점 자원 이름 목록입니다. 정렬 순서에 따라 대기 없이 컨트롤러 잠금을 획득합니다. 관리 티켓도 각 요청을 포함해야 합니다. 관리 큐의 두 진입점 모두 외부 호출이 공유 예약 전에 로컬 잠금을 획득해 유지합니다. 경합 시 새 차감 전에 `resource_busy`를 반환합니다. 원래 기한 안에서 같은 큐를 재개합니다. |

모든 정적 의존성 유형을 함께 검사해 미등록 작업과 순환을 거부합니다. 예약 전과 최종 인계 시 유형별 조건을 다시 확인합니다. 자원은 일시적으로 점유합니다. 컨트롤러 잠금은 동일한 컨트롤러 디렉터리를 사용하는 협력적 실행을 조정합니다. 공유 접수에는 기존 신뢰 루트가 필요합니다. 구버전 또는 미설정 사본은 전역 한도를 강제할 수 없습니다.

## 저장소별 통합 Work Item

허용된 인시던트가 하나인 별도 승인 W3 `delivery` 경로와 새로운 W1 `branch_report` 프로젝트를 사용합니다. 계획은 운영자가 관리하는 파일에서만 받습니다. 경로의 `integration`에 계획을 두고 정규 JSON 해시를 프로젝트의 `integration_sha256`에 기록합니다. 전체 합성 예시는 [실행 가능한 시험 구성](../tests/test_integration_item.py)을 참조합니다. 요청 본문으로 커밋, 명령이나 범위를 선택할 수 없습니다.

- `repository`, `base`, 순서가 있는 `heads`, `regression`, `interaction`과 `resources`를 고정합니다. 검사 인덱스는 0부터 시작하며 서로 다른 신뢰된 전체 회귀 명령과 상호작용 검사 명령을 지정해야 합니다. 계약의 모든 검사를 실행합니다. 모바일 검증에는 `simulator` 자원도 필요합니다.
- 각 원본은 `work_item`, `branch`, `head`, `reads`, `writes`, `interfaces`와 불리언 `human`을 고정합니다. 같은 저장소와 기준 커밋의 검증된 별도 W3 전달 후보가 최소 2개 필요합니다. 사용자 확인을 요구하면 현재 유효한 통과 결정이 필요합니다. 부정적이거나 오래된 결정은 항상 차단합니다. 명시한 쓰기 파일의 합집합은 통합 계약의 허용 경로와 일치해야 합니다. 디렉터리 읽기와 공유 스키마 또는 API 이름을 명시합니다.
- [범위 검사](../tools/dependency_rules.py)는 대소문자, 유니코드 정규화와 디렉터리 접두사를 고려해 원본 사이의 쓰기·쓰기 및 읽기·쓰기 중복을 거부합니다. 경로가 달라도 같은 인터페이스를 소유하면 충돌합니다. 게시 전 커밋 이력, 스테이징 변경, 작업 파일과 무시되지 않은 새 경로를 대조합니다. 이름 변경 전후의 경로를 모두 검사합니다. 비공개 경로, 상위 이동, 경로 우회와 하드 링크 파일을 거부합니다. 컨트롤러는 신뢰할 수 있는 완전한 선언에 의존하며 코드에서 의미상의 소유권을 추론할 수 없습니다.
- 고정된 기준 커밋에서 새 전용 브랜치와 격리된 깨끗한 작업 사본을 준비합니다. 원본 객체가 모두 미리 있어야 합니다. [준비 단계](../tools/integration_item.py)는 기존 기한 안에서 1사이클을 차감하고 지정한 순서로 로컬 병합한 뒤 각 부모 쌍을 검증합니다. 삭제를 포함하여 각 원본 트리와 파일 객체 및 모드를 대조합니다. 원본 작업 사본의 브랜치를 바꾸지 않습니다. 실패하면 전용 작업 사본, 충돌, 로그와 기존 차감 내역을 보존합니다. 자동 수정, 재시도나 기준 버전 갱신은 허용하지 않습니다.
- 검사에는 `{test_store}`, `{derived_data}`, `{test_port}`를 사용할 수 있습니다. 앞의 두 값은 검사별 독립 디렉터리로 바뀝니다. 서버가 직접 포트 0에 바인딩하고 할당받은 포트를 사용해야 합니다. 치환 값을 무시하는 명령의 격리는 보장하지 않습니다. 결합 버전에 기존 프로젝트 검증기도 실행합니다.
- W1 안전 검토, 미수락 후보 푸시, 정확한 커밋의 푸시 CI, 독립 검토와 최종 검증을 재사용합니다. 전송 직전에 지정한 원격 저장소의 조회 및 푸시 주소를 설정값과 실제 해석 결과 모두에서 검사합니다. 단일 목적지를 요구합니다. 승인된 GitHub HTTPS 또는 SSH 형식이나 시험용으로 동일한 정규 로컬 경로만 허용합니다. 후반에 실패하면 미수락 원격 후보가 남을 수 있습니다. 기존 검토 콘솔에서 원본 순서, 결합 커밋과 차단 사유를 표시합니다. 원본 결정이 철회되면 재사용과 재인증도 차단합니다. 사용자의 통과 결정 시 원본 증거와 원격 참조를 다시 확인합니다. 원격 확인은 관측 시점에만 유효합니다. 통과로 대상 병합이나 배포를 승인하지 않습니다.

## 회귀 시험

`python -B -m unittest discover -s tests -p test_dependency_rules.py`, `python -B -m unittest discover -s tests -p test_integration_item.py`와 전체 `python -B -m unittest discover -s tests`를 실행합니다. 임시 Git 저장소에서 실제 병합, 준비 중단, 병합은 성공하지만 동작이 깨지는 경우와 오래된 참조를 시험합니다. 통합 시험에는 합성 제공자, 브라우저와 CI 증거를 사용합니다. 운영체제 격리나 운영 준비를 입증하지 않습니다.
