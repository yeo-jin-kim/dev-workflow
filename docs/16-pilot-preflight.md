<!-- document-language: en -->
# M6 · Parallel pilot preflight

The owner accepted M5 and approved implementation and isolated verification on 2026-12-16. No live pilot or service is authorized. Unconfigured controllers retain W1–W3 behavior. Version 1 dispatch stays limited to 1 slot. This change provisions no keys on operating copies, tickets, approvals, new time or cycles.

## Registry access

On a registry server, the session token alone cannot access candidate data. The private operator key covers the registry and permits aggregate operations. It is stored separately from single-profile keys. Reopen the private startup link when changing registry membership. Single-profile and standalone servers retain their historical behavior. Do not serve a shared evidence directory through a legacy listener.

The trusted local host can use `server.project_access_keys` for temporary project-specific operator sessions. Use `/develop?project=SLUG` with the matching key in a separate browser profile. The server never lists keys over HTTP. A project key requires its exact `X-Goal-Project` header, including for discovery. It cannot reach another project's goals or reviews, change the header to gain access, or use aggregate operations. Project operators still require the exact draft or retest binding. A damaged history is visible only to its verified project. Unknown ownership hides the entry and blocks new admission until reconciliation. Never give any key to a worker. This is a capability boundary with no account authentication or OS isolation.

## Separate approval and shared admission

Only a trusted operator may project an exact owner-approved pair into version 2 tickets. Use separate clean controller and target checkouts, branches, repositories, plans, project and grant IDs. Resolve aliases, cross-repository scope conflicts and all private storage, port and resource claims before binding. Keep the [original journal rules](13-shared-journal.md). Never edit, copy or reissue a prior grant for a pilot.

The ticket and pin remain private. `pilot_approval` references a private canonical file outside both pairs of checkouts and the journal. Require its own canonical `path`, `parallel_delivery` true, a nonempty `authorization_reference` and exactly 2 `members`. Each member names its controller path, repository and complete ticket projection without the approval path or request digest. Bind the same approval digest into both requests with `sha(['work', steps, approval_digest])`. Only direct W3 `delivery` with the approved branch and exact authority files is supported. No console, resident, recovery, integration or alternate launch entry may spend this pair.

Each member has one attempt. The existing journal must contain only the 2 original bindings. Check combined capacity before charging and reserve under its lock before spawn. Contention retries only lock acquisition for up to 2 seconds within the original clocks. Claims include `simulator` for mobile. No slot reuse, refund or automatic replay. Withdrawing a local dispatch pin interrupts that watchdog's group. Withdrawing shared approval affects both. Stop does not undo external effects. Preserve all evidence and reconcile uncertainty under [M5 recovery](15-crash-recovery.md). A peer append during termination checks permits repeating observation only after verifying the prefix and excluding changes to the local receipt. Completion still requires a stable final check.

## Verification limits

[Console tests](../tests/test_console_projects.py) check missing and swapped scopes, approval and retest. [Pilot tests](../tests/test_pilot_dispatch.py) use temporary remotes, synthetic providers and separate watchdogs. They exercise simultaneous implementation, denial, independent receipts, revocation and peer failure. The tests cannot certify real model behavior, an actual browser and device pair, deployment or operator identity. Actual overlap and per-repository integration decisions remain pending under [W5](../contracts/dev-workflow/W5-parallel-development.md).

<!-- document-language: ko -->
# 한국어 번역
# M6 · 병렬 Pilot 사전 준비

사용자는 M5를 수락하고 2026-12-16에 구현과 격리 검증을 승인했다. 실제 Pilot과 서비스 실행은 승인되지 않았다. 미설정 제어기는 W1–W3 동작을 유지한다. 버전 1 실행은 1슬롯을 유지한다. 이번 변경으로 운영 사본에 키, 티켓, 승인, 신규 시간이나 주기를 부여하지 않는다.

## 레지스트리 접근

레지스트리 서버에서 세션 토큰만으로는 후보 자료에 접근할 수 없다. 비공개 운영자 키는 레지스트리 전체 및 통합 작업을 허용한다. 단일 프로필 키와 별도 저장한다. 등록 구성이 바뀌면 비공개 시작 링크를 다시 연다. 단일 프로필 및 독립 서버는 기존 동작을 유지한다. 공유 증거 디렉터리를 기존 독립 서버로 제공하지 않는다.

신뢰하는 로컬 호스트는 `server.project_access_keys`로 프로젝트별 임시 운영자 세션을 사용할 수 있다. 분리된 브라우저 프로필에서 `/develop?project=SLUG`와 해당 키를 사용한다. 서버는 HTTP로 키를 공개하지 않는다. 프로젝트 키는 목록 요청을 포함해 정확히 일치하는 `X-Goal-Project` 헤더가 필요하다. 다른 프로젝트 목표·검토에 접근하거나 헤더를 바꿔 권한을 얻거나 통합 작업을 사용할 수 없다. 프로젝트 운영자도 정확한 초안 또는 재시험 바인딩이 필요하다. 손상된 이력은 소유가 확인된 프로젝트에만 표시한다. 소유가 불명확하면 항목을 숨기고 조정 전까지 신규 접수를 차단한다. Worker에게 키를 제공하지 않는다. 키 기반 접근이며 계정 인증이나 OS 격리는 제공하지 않는다.

## 별도 승인 및 공유 실행 접수

신뢰하는 운영자만 사용자가 정확히 승인한 한 쌍을 버전 2 티켓에 반영한다. 제어기와 대상의 깨끗한 사본, 브랜치, 저장소, 계획, 프로젝트와 승인 ID를 각각 분리한다. 별칭, 저장소 간 범위 충돌, 개인 저장소, 포트 및 자원 점유를 바인딩 전에 확인한다. [기존 원장 규칙](13-shared-journal.md)을 유지한다. 기존 승인을 Pilot용으로 수정·복제·재발급하지 않는다.

티켓과 고정값은 비공개로 유지한다. `pilot_approval`은 두 쌍의 작업 사본과 원장 밖에 있는 정규 경로의 비공개 파일을 가리킨다. 자체 정규 경로 `path`, `parallel_delivery` 참, 비어 있지 않은 `authorization_reference`, 정확히 2개 항목의 `members`가 필요하다. 각 항목은 제어기 경로, 저장소 및 승인 경로와 요청 해시를 뺀 전체 티켓 내용을 명시한다. `sha(['work', steps, approval_digest])`로 같은 승인 해시를 양쪽 요청에 묶는다. 승인된 브랜치와 정확한 권한 파일을 쓰는 직접 W3 `delivery`만 지원한다. 콘솔, 상주 실행, 복구, 통합 또는 다른 경로에서 이 한도를 사용할 수 없다.

각 항목은 한 번만 시도한다. 기존 원장의 바인딩은 원본 2개뿐이어야 한다. 차감 전 합산 용량을 검사하고 실행 전 원장 잠금 아래 예약한다. 경합 시 원래 기한을 유지하며 최대 2초 동안 잠금 획득만 재시도한다. 모바일은 `simulator` 점유를 포함한다. 슬롯 재사용, 환급, 자동 재실행은 없다. 개별 실행 고정값 회수는 해당 감시 프로세스가 소유한 그룹을 중단하고 공유 승인 회수는 양쪽에 적용된다. 중단으로 이미 발생한 외부 효과는 취소되지 않는다. 증거를 모두 보존하고 불확실한 상태는 [M5 복구](15-crash-recovery.md)에 따라 조정한다. 종료 검증 중 상대 기록이 추가되면 기존 기록의 연결과 해당 영수증의 불변을 확인한 후 관찰만 반복한다. 완료에는 여전히 최종 확인 중 변경이 없어야 한다.

## 검증 한계

[콘솔 시험](../tests/test_console_projects.py)은 범위 누락·교체, 승인과 재시험을 확인한다. [Pilot 시험](../tests/test_pilot_dispatch.py)은 임시 원격 저장소, 합성 제공자와 별도 감시 프로세스로 동시 구현, 실행 거부, 독립 영수증, 권한 회수와 상대 실패를 확인한다. 실제 모델 동작, 실제 브라우저와 기기 조합, 배포 또는 운영자 신원을 보증하지 않는다. [W5](../contracts/dev-workflow/W5-parallel-development.md)에 따른 실제 중첩과 저장소별 통합 결정이 남아 있다.
