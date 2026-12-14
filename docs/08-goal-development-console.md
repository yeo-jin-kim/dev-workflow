<!-- document-language: en -->
# Goal development console

## User workflow

Open the private `/develop#access=…` startup link on the existing loopback review server. The access key stays in the tab session; it is removed from the displayed URL. Enter an outcome and an
execution time/cycle ceiling. **Draft contract** starts a bounded, read-only
Codex planning process; it does not start implementation. The planner reads
relevant public project code/design, not private corpora or previous long logs.

The draft shows scope, exact files, measurable completion criteria and trusted
verification/publication settings. Important unresolved design questions appear
with answer fields. Additional directions and answers generate a new revision;
earlier drafts and decisions remain in the timeline. Accepted directions immediately invalidate the prior approval target, even if preparing the new draft fails. Browser session storage
preserves unsubmitted text during polling/reload. It is a convenience copy, not
an approval record.

**Approve this contract and run** approves only the displayed draft hash and
captured baseline/controller/profile/dependency identities. Existing commits
between the remote base and the selected baseline require a separate explicit
publication acknowledgement. This is candidate publication, not a merge.
Execution time starts at approval and includes waiting, checks and review.
One goal may be actively planning/executing per configured project.

The controller creates a dedicated candidate branch in the existing clean target
checkout, materializes private contracts/policies, then calls the existing
`workflow_jobs.submit/run` delivery engine. Its repair limits, actual project
browser comparator, independent review, candidate commit/push, exact-head CI and
human-review gates remain in place. No PR, merge, production graph installation
or automatic acceptance is added.

The planner is instructed to write owner-facing text in English followed by Korean. Results show actual current engine status and link to the existing evidence and
human-test screen. Missing/stale proof never becomes success. A stopped approved
attempt cannot be edited or restarted from a text box. A follow-up inherits owner
directions and links the prior goal, but creates an unapproved draft with an
explicit new allowance; it requires a new displayed-contract approval. Dirty
checkouts or changed dependencies require reconciliation rather than deletion or
silent rebasing.

## Project registration

The server accepts an operator-owned single profile or registered profile mapping,
never a browser-supplied command, repository path or evaluator. Start with `projects/console-project.example.json`
(disabled), configure an enabled private file under `projects/.local/`, then run:

```sh
python tools/handoff_server.py --port 8788 --goals-profile projects/.local/cora-console.json
```

The profile selects the target, allowed public path prefixes, fixed checks,
browser prepare/validate adapter, push-CI requirements, dependency repositories,
protected files and read-only planner timeout. The planner may only select exact
files within that ceiling and propose criteria/questions/a bilingual human guide.
It cannot choose commands, increase budgets or replace publication policy.
Current CoRA/Core checks need a compatible Python environment; profile-specific
coverage must be described honestly. The supplied source-review comparator covers
14 existing UI transport/plan regressions, not arbitrary future goal semantics.

Controller/profile/target/dependency movement between drafting and execution
invalidates approval. Existing dependency files are protected by the delivery
engine; repository content identities are also checked before/after execution.
This detects drift and does not prevent host-level writes or network access.

## History and process lifetime

Private state is under `.local/development-console/`. Each goal has a hash-linked,
numbered, exclusively created event journal and a checked state snapshot. Events
include the goal, contract revisions, owner directions, exact approval, allocated
engine identity/deadline and actual result/failure. The UI exposes summaries and
expandable structured events; raw planner/worker traces stay private and are not
served by an arbitrary-file endpoint. Original source documents are not copied
into history automatically. Owner-entered sensitive text remains private local
history; this is not an audit system with automatic secret redaction.

Short journal locks prevent readers seeing partially updated records. Torn or
modified journals appear as needing verification and block new active work;
they are not erased or silently repaired. This is application-level append-only
history, not signed/WORM storage or protection against a hostile local operator.

Planning and execution run in detached, claim-bound processes. Workers wait for a durable launch acknowledgement before proceeding; an allocation-request event binds the expected engine ID before allocation. Final success rechecks current authority/protected inputs/dependencies and the actual candidate under the target lock; later views recheck those identities before showing a current verified candidate. Planning uses the
existing watchdog to terminate descendants after its parent disappears or its
original planning window expires. The existing execution watchdog/budget governs
implementation. Server restart does not renew work. Missing/dead launch receipts
show interruption; ambiguous execution is never replayed automatically. Restart
the same configured server to reopen history. Login startup is not installed by
the UI. The console now supports claim-bound cooperative Stop; existing execution deadlines/watchdogs remain in force.

The existing Host/Origin/session-token checks protect all new API routes. Goal history, drafting and execution approval additionally require a private operator capability key stored with mode0600 inside the private console directory; `/api/session` never supplies that key. The server prints the private startup link locally. Do not share that capability link. The
server binds only `127.0.0.1`. Session tokens prevent cross-site requests; the separate operator key limits access to its holder. Neither establishes an account-backed human identity or makes this a multiuser/remote service.

## Verification boundaries

Regression tests exercise goal → owner answers → exact approval → the real
work-item engine → report/human-guide handoff using temporary Git repositories
and explicitly synthetic model/browser/GitHub providers. They also check stale
approval, drift, timeout, inherited publication acknowledgement, history tampering,
duplicate launches and HTTP origin/token restrictions. Live browser/planner
observations and exact push-CI outcomes are recorded separately. Synthetic
providers are not evidence of real model quality or real GitHub delivery.


## Delivery validation — 2026-12-11

The controller full suite passed 340 tests before the final view hardening; the
final console-focused suite passed 17 tests, including the added dependency-file
drift regression. Independent scoped source review passed; the final view/replan increments also passed a separate source-snapshot review. Exact pushed-revision CI is the final
repository receipt, separate from these local observations.

The actual in-app browser exercised draft questions, retained inputs after reload,
revision, exact approval, existing-engine result and the human-guide link in an
isolated temporary Git project with synthetic model/browser/GitHub providers.
Those providers do not certify real model/browser semantics or remote CI.
The actual configured CoRA checkout at `614579c` passed its fixed pytest command:
990 passed in 25.52 seconds. A real read-only Codex planner also drafted a CoRA/Core
documentation contract and left two unresolved design questions; no CoRA goal
was approved or implemented by this console validation. A later native replan correctly refused concurrent uncommitted CoRA work and invalidated the previous draft while retaining history. This is usable local
plumbing evidence, not proof that an arbitrary future development goal is correct.


## Multiple targets and controller development — 2026-12-11

The **Development target** selector chooses an operator-registered project such as
CoRA or dev-workflow. Unsubmitted goal text, selected history, contract revisions
and limits belong to that target. Every goal action carries a registered slug;
the server never accepts a repository/configuration path from the browser. An
unknown slug or a goal from another profile is refused. The operator capability
covers the configured registry; it is not a separate account identity per target.
Existing `--goals-profile` single-project startup and old default-project goal
links remain compatible.

Use `projects/console-registry.example.json` to configure private profiles, then:

```sh
python tools/handoff_server.py --port 8791 --goals-registry projects/.local/console-registry.json
```

Registry entries map bounded stable IDs to existing operator-owned profiles.
Only registered IDs appear in the selector. Project selection immediately clears
the previous detail/approval, preserves each target's input and ignores older
in-flight responses. Switching is disabled during a submitted action. History
links include the project; approved scope/hash cannot migrate to another target.
The existing result-review page remains an operator-wide evidence view.

For dev-workflow itself, use `projects/dev-workflow-console.example.json` and a
**separate candidate checkout**. The live controller path remains forbidden as a
target. The local installation reuses the verified idle, clean
`../dev-workflow-contextual-review` worktree; its former branch is preserved and
ignored/private data is not deleted. No new repository or checkout is required.
The candidate uses the existing delivery engine, branch/report publication,
independent review, fixed external browser evaluator and exact-head push CI. Its
registered boundary is displayed and included in the execution contract. Candidate
code is tested in separate verification processes, never imported into the live
server. Candidate completion does not restart, replace, merge into or promote the
running controller. Adopting a concrete controller revision requires a separate
owner decision and maintenance action. Worktrees still share Git metadata;
path separation is not an OS-level write or network restriction.

The fixed controller test check discovers the whole candidate suite and partitions
case IDs deterministically across three registered groups. All three groups run;
this retains full discovered coverage while avoiding the existing per-check
300-second ceiling on slower machines. The immutable helper/evaluator lives in
the running controller, not in the candidate. Actual Chrome exercises candidate
HTML with synthetic API replies for target selection, retained drafts, stale
list/detail responses and approval routing. It does not prove arbitrary future
features, live-model quality or resistance to a malicious host process. Backend
integration additionally uses distinct temporary Git targets and synthetic
model/browser/GitHub providers to exercise real engine dispatch and prove that
candidate output does not change the controller's public-file identity. These
providers are plumbing evidence, not real remote/model certification.


Local validation for this extension: full controller suite 346 passed in 366.964 seconds before the final evaluator fix; five focused checks passed afterward, including optimized-Python failure rejection. Eleven actual-Chrome scenarios passed with controlled API replies. Independent review identified the evaluator assertion issue; the explicit-check correction passed independent source follow-up. These counts are regression evidence, not arbitrary development-goal correctness. Exact pushed-revision CI is recorded separately.


## Safe stop — 2026-12-15

Active planning and execution expose **Stop this goal**. The UI distinguishes
stop requested, stopping and stopped. Its request carries the current immutable
scope hash (project profile, goal, revision, draft hash, operation and random claim)
plus a bounded reason. Stale/cross-project requests are refused and repeated
requests retain the first durable request rather than adding execution or time.
Older runs without a cancellation scope cannot be retroactively signaled.

The shared boundary lock orders stop acceptance against command admission and
actual spawn. Whichever obtains that boundary first wins: an already admitted
command may finish under its original time limit; a recorded stop prevents the
next command, allocation or repair cycle. This is cooperative cancellation, not
an immediate-force-kill button or a new latency guarantee. Existing timeout and
parent-death watchdog behavior remains. Read-only termination inspections and
record writes remain allowed. A stop is persisted before the goal journal update;
a crash between those writes recovers the original request without renewing work.

Claim-bound process receipts track commands and watchdogs. A worker acknowledges
stop and confirms controlled child groups quiescent, then exits. Only after the
root process has ended and the current group/receipt checks pass does the console
record **Stopped**. A command killed by its owning deadline watchdog may retain
an incomplete raw receipt; that watchdog's finished/quiescent group proof, not an
invented command success, closes the termination check. Missing receipts, unknown
launch windows or still-active groups remain **Stopping / verification required**
and block a new active goal. A live recorded root PID, including possible PID reuse, blocks completion without signaling it. The stop endpoint never signals a supplied PID.
Known Popen-owned watchdog groups retain their existing deadline/exit cleanup;
processes escaping those groups are not contained by an OS security boundary. Scoped shared-group commands additionally require a matching running watchdog receipt and a dedicated session; an environment string alone is insufficient.

Cancellation uses a dedicated control exception so generic failure recovery does
not retry, repair or publish an incomplete candidate after a stop. The allocated
work item becomes terminal stopped without changing its allocation journal,
deadline, cycle ceiling or captured evidence. The original allocation journal pins the cancellation binding; direct runner and stage entry points enforce it even without inherited environment. A completed in-flight commit/push
is preserved and its command receipt remains visible; a successful push command
is not a fresh remote-state verification or human acceptance. No rollback,
discard, graph apply, merge or live-controller adoption is added.

Server restart keeps the request and detached execution scope. The same console
can reconcile completion from bound acknowledgements, never by replaying work.
A stopped goal cannot be rewritten/reapproved. **Draft follow-up contract** creates
a new linked, unapproved goal retaining owner directions. A dirty partial candidate
still requires explicit reconciliation before drafting against a clean baseline;
stop does not commit or erase unfinished changes automatically.

Validation uses temporary Git targets and actual subprocess groups with synthetic
model/browser/GitHub CLIs: planning stop rejects draft adoption, implementation
stop blocks checks/retries/publication, and an already admitted push to a temporary
bare remote finishes and remains preserved without subsequent CI. An unrelated
sleeper stays alive. Separate cases check stale claims, another project's stop,
pre-launch stop, duplicate requests, crash-before-journal recovery, missing
watchdog proof and new follow-up approval. Unknown/incomplete process receipts and shared commands without a verified owning group fail closed. A watchdog rechecks interruption, parent and its original deadline inside the admission boundary before spawning. Actual Chrome exercises the rendered
production UI with controlled API replies; this is not live-model quality proof.


Validation: 361 tests passed in three fixed groups before final proof hardening. A subsequent 363-test full run exposed one existing deadline-reason compatibility failure; the original reason was restored, then 16 stop/process and five watchdog tests passed. Fifteen actual-Chrome controlled-API scenarios passed; a separate disposable local-server rehearsal reached verified stopped with real process groups. These checks use synthetic providers, not live-model quality certification. Final independent source review passed for the documented managed-group contract. Failed/timed-out review attempts remain private; final source review and exact-head push CI are recorded in the revision-bound delivery receipt.

<!-- document-language: ko -->
# 한국어 번역

# 목표 기반 개발 콘솔

## 사용자 흐름

기존 로컬 검토 서버의 비공개 `/develop#access=…` 실행 링크를 연다. 접근키는 탭 세션에 보관하고 표시 URL에서 제거한다. 원하는 결과와 실행 시간·수정 주기
한도를 입력한다. **작업 계약 작성**은 한도가 있는 읽기 전용 Codex 계획
프로세스를 시작하며 구현을 실행하지 않는다. 계획기는 관련 공개 코드·설계를
읽으며 비공개 원문이나 과거의 긴 실행 로그를 읽도록 하지 않는다.

초안에는 범위·정확한 수정 파일·측정 가능한 완료 조건·고정 검증 및 게시 설정을
표시한다. 중요한 미결 설계 질문에는 답변 입력란을 제공한다. 추가 지시·답변은
새 버전의 계약에 반영하고 이전 계약·결정은 타임라인에 보존한다. 지시를 접수하면 새 초안 준비가 실패해도 이전 계약의 승인 대상을 즉시 무효화한다. 입력 중인
내용은 브라우저 세션 저장소에 보관해 갱신·새로 고침 때 유지한다. 이는 편의용
복사본이며 승인 기록은 아니다.

**이 계약 범위로 실행 승인**은 표시한 초안 해시와 고정된 기준선·실행기·프로젝트
설정·의존성에 대해서만 유효하다. 원격 기준 브랜치와 현재 기준선 사이에 기존
커밋이 있으면 후보 게시에 포함하는 것을 별도로 명시 승인해야 한다. 후보
게시이며 병합이 아니다. 승인 시점부터 대기·검사·검토가 실행 시간에 포함된다.
설정한 프로젝트에서는 한 번에 목표 하나만 계획 또는 실행한다.

컨트롤러는 기존의 깨끗한 대상 작업 폴더에 전용 후보 브랜치를 만들고 비공개
계약·정책을 생성한 뒤 기존 `workflow_jobs.submit/run` 전달 실행기를 호출한다.
수정 한도·프로젝트의 실제 브라우저 비교 검사·독립 검토·후보 commit/push·정확한
커밋의 CI·휴먼 검토 게이트를 유지한다. PR·병합·운영 그래프 적용·자동 수락은
추가하지 않는다.

계획기에 계약의 사용자 표시 문구를 영어 다음 한국어로 작성하도록 지시한다. 결과에는 실제 현재 실행 상태와 기존 근거·휴먼 테스트 화면 링크를 표시한다.
누락되거나 오래된 근거를 성공으로 바꾸지 않는다. 승인된 실행이 중단되면 입력창
지시만으로 덮어쓰거나 재시작할 수 없다. 후속 작업은 이전 사용자 지시를 계승하고
이전 목표에 연결하지만, 명시적인 새 한도를 가진 미승인 초안이며 표시된 계약에
대한 새 승인이 필요하다. 미커밋 변경이나 의존성 변경은 삭제·몰래 재배치하지
않고 정합성 확인을 요구한다.

## 프로젝트 등록

서버는 운영자가 소유한 단일 프로젝트 설정 또는 등록 목록을 받으며, 브라우저가
보낸 명령·저장소 경로·평가자를 사용하지 않는다. 비활성 예제 `projects/console-project.example.json`을
참고해 `projects/.local/` 아래 활성 비공개 설정을 준비한 뒤 실행한다.

```sh
python tools/handoff_server.py --port 8788 --goals-profile projects/.local/cora-console.json
```

설정은 대상·허용 공개 경로의 상한·고정 검사·브라우저 준비/검증 어댑터·push CI·
의존 저장소·보호 파일·읽기 전용 계획 시간 한도를 정한다. 계획기는 이 상한 안의
정확한 파일과 완료 조건·질문·영문/한글 휴먼 가이드만 제안한다. 명령을 선택하거나
한도를 늘리거나 게시 정책을 교체할 수 없다. 현재 CoRA/Core 검사는 호환 Python
환경이 필요하며 설정별 검증 범위를 정확히 설명해야 한다. 제공하는 원문 검토
비교기는 기존 UI 통신·계획 회귀14개를 확인하며 임의의 새 목표 의미를 검증하지 않는다.

계약 작성과 실행 사이에 실행기·설정·대상·의존성이 바뀌면 승인은 무효가 된다.
실행기는 기존 의존 파일을 보호하고 실행 전후 저장소 내용 식별자도 비교한다.
변경 감지이며 호스트 쓰기나 네트워크 접근을 운영체제에서 차단하는 기능은 아니다.

## 이력과 프로세스 수명

비공개 상태는 `.local/development-console/`에 둔다. 목표마다 번호·해시로 연결하고
배타적으로 생성하는 이벤트 기록과 무결성을 확인하는 상태 스냅샷을 가진다.
목표·계약 버전·사용자 지시·정확한 승인·배정 실행기 식별자와 마감·실제 결과 또는
실패를 기록한다. UI는 요약과 펼칠 수 있는 구조화 기록을 제공한다. 계획기·작업자의
원시 추적 로그는 비공개로 보존하며 임의 파일 조회 API로 제공하지 않는다.
원문을 자동으로 이력에 복제하지 않는다. 사용자가 입력한 민감한 내용도 비공개
로컬 이력에 남으므로 자동 비밀정보 삭제 기능이 있는 감사 시스템은 아니다.

짧은 기록 잠금으로 읽기 도중 부분 갱신을 보지 않게 한다. 쓰기 중단·변조 기록은
확인 필요 상태로 표시하고 새 활성 작업을 막으며 지우거나 몰래 고치지 않는다.
애플리케이션 수준의 추가 전용 이력이며 서명·WORM 저장소나 악의적인 로컬 운영자에
대한 보호를 뜻하지 않는다.

계획·실행은 실행 청구에 묶인 별도 프로세스로 진행한다. 작업은 영속적인 실행 시작 확인을 기다린 뒤 진행하며 배정 전 예상 실행기 ID를 이력에 먼저 고정한다. 성공 판정 직전에 대상 잠금을 획득해 권위·보호 입력·의존성·실제 후보를 다시 확인하고, 이후 화면 조회에서도 이 식별자를 확인한 뒤 현재 검증 후보로 표시한다. 계획은 기존 감시기를
사용해 부모 종료나 원래 계획 시간 만료 시 자식들을 종료한다. 구현은 기존 실행
감시기와 한도를 사용한다. 서버 재시작은 작업 시간을 갱신하지 않는다. 실행 기록이
없거나 프로세스가 사라지면 중단으로 표시하며 불명확한 실행을 자동 재시도하지
않는다. 같은 설정으로 서버를 다시 열면 이력을 조회할 수 있다. UI가 로그인 자동
시작을 설치하지는 않는다. 콘솔은 실행 식별자에 묶인 협력적 중지를 지원하며 기존 실행 마감·감시기는 유지한다.

새 API도 기존 Host·Origin·세션 토큰 검사를 사용한다. 목표 이력·계약 작성·실행 승인에는 별도의 비공개 운영자 접근키도 필요하며 콘솔의 비공개 디렉터리 안에 mode0600으로 저장한다. `/api/session`은 이 키를 제공하지 않는다. 서버가 로컬에 출력하는 비공개 실행 링크를 공유하지 않는다. 서버는 `127.0.0.1`에만
바인딩한다. 세션 토큰은 교차 사이트 요청을 막고 별도 운영자 키는 소지자에게 접근을 제한한다. 어느 쪽도 계정에 연결된 사람의 신원을 인증하거나 다중 사용자·원격 서비스로 만드는 기능은 아니다.

## 검증 범위

회귀 검사는 임시 Git 저장소와 명시적인 합성 모델·브라우저·GitHub 제공자를 사용해
목표 → 사용자 답변 → 정확한 승인 → 실제 작업 실행기 → 보고서·휴먼 가이드 인계를
확인한다. 오래된 승인·기준 변경·시간 초과·기존 커밋 게시 확인·이력 변조·중복 실행·
HTTP Origin/토큰 제한도 확인한다. 실제 브라우저·계획기 관찰과 정확한 push CI
결과는 별도로 기록한다. 합성 제공자가 실제 모델 품질이나 실제 GitHub 전달을
입증하지는 않는다.

## 전달 검증 — 2026-12-11

마지막 조회 보강 전 실행기 전체 검사340개가 통과했고, 최종 콘솔 집중 검사17개도
추가 의존 파일 변경 회귀를 포함해 통과했다. 범위를 제한한 독립 소스 검토가
통과했으며 최종 조회·계약 갱신 보강도 별도 소스 스냅샷 검토를 통과했다. 실제 push한 버전의 CI를
최종 저장소 검증 기록으로 사용하며 이 로컬 관찰과 구분한다.

실제 앱 내 브라우저에서 격리된 임시 Git 프로젝트와 합성 모델·브라우저·GitHub
제공자를 사용해 계약 질문·새로 고침 후 입력 보존·계약 갱신·정확한 승인·기존
실행기 결과·휴먼 가이드 링크를 확인했다. 이 합성 제공자는 실제 모델·브라우저의
의미 정확성이나 원격 CI를 입증하지 않는다. 실제 등록 CoRA 작업 폴더
`614579c`에서 고정 pytest 명령은25.52초에990개 통과했다. 실제 읽기 전용
Codex 계획기도 CoRA/Core 문서 계약을 작성하고 미결 설계 질문 두 개를 남겼다.
이 콘솔 검증에서 CoRA 목표를 승인하거나 구현하지 않았다. 이후 실제 화면의 계약 갱신은 CoRA의 동시 미커밋 변경을 올바르게 거부하고 이력을 보존하면서 이전 초안을 무효화했다. 로컬 연결이 사용
가능하다는 근거이며 앞으로의 임의 개발 목표가 정확하다는 증명은 아니다.

## 여러 개발 대상과 실행기 자체 개발 — 2026-12-11

**개발 대상** 선택기는 CoRA 또는 dev-workflow처럼 운영자가 등록한 프로젝트를
선택한다. 미제출 목표 문구·선택한 이력·계약 버전·한도는 해당 대상에 속한다.
모든 목표 동작은 등록된 식별자를 전달하며 브라우저가 저장소·설정 경로를 지정할
수 없다. 알 수 없는 식별자와 다른 설정에 속한 목표는 거부한다. 운영자 접근키는
등록 목록 전체에 적용하며 대상별 별도 계정 신원을 뜻하지 않는다. 기존
`--goals-profile` 단일 프로젝트 실행과 기본 대상의 과거 목표 링크도 호환한다.

`projects/console-registry.example.json`을 참고해 비공개 설정을 준비한 뒤 실행한다.

```sh
python tools/handoff_server.py --port 8791 --goals-registry projects/.local/console-registry.json
```

등록 목록은 한도가 있는 고정 식별자를 기존 운영자 소유 설정에 연결한다. 등록된
식별자만 선택기에 표시한다. 대상 변경 즉시 이전 상세·승인 화면을 비우고 대상별
입력은 보존하며 이미 진행 중이던 과거 응답은 무시한다. 제출 동작 중에는 대상
변경을 막는다. 이력 링크에도 대상을 포함하며 승인 범위·해시를 다른 대상에
이전할 수 없다. 기존 결과 검토 페이지는 운영자 전체의 근거 조회 화면으로 유지한다.

실행기 자체 개발은 `projects/dev-workflow-console.example.json`과 **분리된 후보
작업 폴더**를 사용한다. 실행 중인 실행기 경로는 대상으로 허용하지 않는다.
로컬 설치는 미사용·깨끗한 상태를 확인한 기존 `../dev-workflow-contextual-review`
작업 폴더를 재사용하고 이전 브랜치를 보존하며 무시된 비공개 자료를 삭제하지
않는다. 새 저장소나 작업 폴더는 필요하지 않다. 후보는 기존 전달 실행기·브랜치/
보고서 게시·독립 검토·고정 외부 브라우저 평가·정확한 커밋의 push CI를 사용한다.
등록한 경계를 화면에 표시하고 실행 계약에 포함한다. 후보 코드는 별도 검증
프로세스에서 검사하며 실행 중인 서버에 가져오지 않는다. 후보가 완료돼도 실행
중인 실행기를 재시작·교체·병합·승격하지 않는다. 특정 실행기 버전을 반영하려면
별도의 사용자 결정과 유지보수 작업이 필요하다. 작업 폴더끼리는 Git 메타데이터를
공유하므로 경로 분리는 운영체제의 쓰기·네트워크 차단이 아니다.

고정 실행기 검사는 후보의 전체 테스트를 탐색한 뒤 사례 ID로 결정론적으로 세
그룹에 나눈다. 세 그룹을 모두 실행하므로 탐색된 전체 검증 범위를 유지하면서
느린 환경에서 기존 검사당300초 한도를 피한다. 고정 검사 도우미와 평가기는 후보가
아닌 실행 중인 실행기에 둔다. 실제 Chrome에서 후보 HTML과 합성 API 응답을 사용해
대상 선택·초안 보존·오래된 목록/상세 응답·승인 경로를 검사한다. 임의의 새 기능·
실제 모델 품질·악의적인 호스트 프로세스에 대한 저항을 입증하지는 않는다. 백엔드
통합 검사는 서로 다른 임시 Git 대상과 합성 모델·브라우저·GitHub 제공자로 실제
실행기 배정을 확인하고 후보 결과가 실행기의 공개 파일 식별자를 바꾸지 않는지
확인한다. 이 합성 제공자는 연결 근거이며 실제 원격·모델 인증이 아니다.

이번 확장의 로컬 검증: 마지막 평가기 수정 전 실행기 전체346개가366.964초에 통과했고, 이후 최적화 Python 실패 거부를 포함한 집중 검사5개가 통과했다. 합성 API 응답을 사용하는 실제 Chrome 시나리오11개도 통과했다. 독립 검토가 평가기의 assertion 문제를 찾아냈으며 명시적 판정으로 바꾼 수정은 독립 소스 재검토를 통과했다. 이 숫자는 회귀 근거이며 임의 개발 목표의 정확성을 보증하지 않는다. 실제 push 버전의 CI는 별도로 기록한다.

## 안전한 중지 — 2026-12-15

계약 작성·실행 중인 목표에 **이 작업 중지**를 제공한다. 화면은 중지 요청됨·중지 중·
중지 완료를 구분한다. 요청에는 현재 고정 범위 해시(프로젝트 설정·목표·개정·초안
해시·동작·무작위 실행 식별자)와 길이가 제한된 사유를 포함한다. 오래된 요청과
다른 대상의 요청은 거부하며 반복 요청은 실행·시간을 추가하지 않고 최초 저장
요청을 유지한다. 중지 범위가 없는 이전 실행에 소급해서 신호를 보내지 않는다.

공유 경계 잠금이 중지 접수와 명령 허용·실제 시작의 순서를 정한다. 경계를 먼저
획득한 동작이 우선하며 이미 허용된 명령은 원래 시간 한도 안에서 끝날 수 있다.
저장된 중지는 다음 명령·배정·수정 주기를 막는다. 즉시 강제 종료나 새로운 지연
시간 보장이 아닌 협력적 중지다. 기존 시간 초과·부모 종료 감시를 유지한다.
종료를 확인하는 읽기 전용 조회와 기록 쓰기는 허용한다. 중지를 먼저 저장한 뒤
목표 기록을 갱신하므로 두 쓰기 사이에 죽어도 원래 요청을 복구하고 작업을 갱신하지 않는다.

실행 식별자에 묶인 프로세스 기록으로 명령·감시기를 추적한다. 작업자가 중지를
확인하고 관리하는 하위 그룹의 종료를 확인한 뒤 자신도 종료한다. 최상위 프로세스가
끝나고 현재 그룹·기록 검사를 통과한 뒤에만 **중지 완료**로 기록한다. 소유한 시간
감시기에 의해 종료된 명령의 원시 기록은 미완료로 남을 수 있으며, 명령 성공을
만들어내지 않고 해당 감시기의 종료·그룹 비활성 근거로 종료 검사를 마친다.
기록 누락·불명확한 시작 구간·활성 그룹은 **중지 중·확인 필요**로 유지하고 새 활성
목표를 막는다. 기록된 루트 PID에 살아 있는 프로세스가 있으면 번호 재사용 가능성도 포함해 완료를 막고 신호를 보내지 않는다. 중지 API는 전달받은 PID에 신호를 보내지 않는다. 실제 Popen으로
소유한 감시 그룹은 기존 마감·종료 정리를 유지하며 그룹 밖으로 벗어나는 프로세스를
운영체제 보안 경계로 가두지는 않는다. 범위가 있는 공유 그룹 명령은 일치하는 실행 중 감시 기록과 독립 세션도 확인하며 환경 변수 문자열만으로 허용하지 않는다.

중지는 전용 제어 예외를 사용하므로 일반 실패 복구가 중지 후 재시도·수정·미완료
후보 게시를 하지 않는다. 배정된 작업은 원래 배정 기록·마감·수정 주기 상한·근거를
바꾸지 않고 종료 상태가 된다. 원래 배정 기록에 중지 연결을 고정하고 실행기·단계의 직접 진입에서도 환경 변수 계승 여부와 무관하게 강제한다. 이미 진행 중이던 commit/push가 끝나면 해당 결과와
명령 근거를 보존하며, push 명령 성공을 새로운 원격 상태 확인이나 사용자 수락으로
취급하지 않는다. 되돌림·폐기·그래프 적용·병합·실행 중인 실행기 반영은 추가하지 않는다.

서버를 재시작해도 요청과 분리 실행 범위를 유지한다. 같은 콘솔에서 고정 확인
기록으로 종료를 확인하며 작업을 재실행하지 않는다. 중지한 목표를 덮어쓰거나 다시
승인할 수 없다. **후속 계약 작성**은 사용자 지시를 계승한 새 연결 미승인 목표를
만든다. 부분 후보에 미커밋 변경이 있으면 깨끗한 기준선의 계약 작성 전에 명시적인
정리가 필요하며, 중지가 미완료 변경을 자동 커밋하거나 지우지 않는다.

검증은 임시 Git 대상·실제 별도 프로세스 그룹과 합성 모델·브라우저·GitHub CLI를
사용한다. 계획 중지는 초안 채택을 막고 구현 중지는 검사·재시도·게시를 막으며,
이미 허용된 임시 bare 원격 push는 완료·보존하면서 이후 CI를 시작하지 않는다.
무관한 대기 프로세스는 살아 있다. 오래된 실행 식별자·다른 대상의 중지·시작 전
중지·중복 요청·목표 기록 전 중단 복구·감시 근거 누락·후속 새 승인도 별도로 검사한다. 알 수 없거나 불완전한 프로세스 기록과 검증된 소유 그룹이 없는 공유 명령은 완료로 처리하지 않는다. 감시기는 실제 시작 직전의 승인 경계 안에서 중단·부모·원래 마감을 다시 확인한다.
실제 Chrome은 합성 API 응답으로 운영 UI 렌더링을 검사하며 실제 모델 품질 증명은 아니다.

검증: 최종 종료 근거 보강 전 고정 세 그룹으로 361개 검사를 통과했다. 이후 전체 363개 검사에서 기존 마감 상태명 호환성 실패 1건이 나왔고, 원래 상태명을 복원한 뒤 중지·프로세스 16개와 감시기 5개 검사를 통과했다. 실제 Chrome의 통제된 API 시나리오 15개를 통과했고, 별도의 임시 로컬 서버 시험에서는 실제 프로세스 그룹으로 중지 완료까지 확인했다. 합성 제공자를 사용한 검사이며 실제 모델 품질 인증은 아니다. 문서에 명시한 관리 그룹 범위에 대한 최종 독립 소스 검토를 통과했다. 실패·시간 초과 검토 기록은 비공개로 보존하고 최종 소스 검토와 정확한 HEAD의 push CI는 버전에 연결된 전달 기록에 남긴다.
