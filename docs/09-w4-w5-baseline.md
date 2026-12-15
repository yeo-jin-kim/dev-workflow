<!-- document-language: en -->
# W4/W5 · Architecture baseline

2026-12-15 · M0 Human Review. No implementation, target mutation, pilot, service restart, merge or deployment. Proposed contracts are non-executable pending separate scope and budget approval.

## What changed since main

GitHub and local main agreed at 9486041. The inspected workflow/safe-cancellation HEAD 9f871dc adds 8 commits (41 files), including operational cycle, clock contention handling, historical monitoring, goal planning and a registry. Two other checkouts were on workflow/console-target at 9f871dc and codex/automation-handoff-20261126 at bab1d89. Cancellation, console tests and evaluator edits were changing during inspection. Exclude all working edits and unpublished assumptions from acceptance. Process enumeration was denied. Do not infer idle worktrees.

Docs 01–06 and W1–W3 contracts support the earlier module inventory. Docs 07–08 and development_console.py at 9f871dc add registered target selection, distinct root checks and revision-bound approval. Local registry lists cora and dev-workflow. Reuse that work after review. This docs branch starts on main to exclude unrelated feature commits. Reconcile README and implementation history when combining branches.

## Module decisions

1. Preserve development_loop.py target/state locks and legacy execution. W1 Delivery has its own preflight and run path. W2 approved_queue.py constructs Delivery directly, reserves queue/repository seconds and cycles, selects ready[0] and rechecks dependencies under target locks. Keep sequential defaults and final ref revalidation. Add opt-in parallel selection through W3 with one reservation, one job and one proof chain per task. Do not hold the whole queue lock across parallel workers.

2. workflow_jobs.py keys policy path plus incidentId, checks the separate allocation journal and dispatch lock, then supervises workflow_job_stage.py. Retain queued → running → delivering → ready_for_merge_approval (W1) → awaiting_human_retest (W3). Keep decision_required on ambiguous failure. A new ID or policy path changes the key. Bind it to a stable grant above those aliases. Target path locks alone cannot coordinate related branches, ports or devices.

3. Keep goal_sequence.py approval snapshots, dispatch claims, explicit successor baselines and reconciliation. Keep resident_runner.py allocation, tick and service leases. Neither provides a shared cross-plan cap. Extend contract_limits.py ceiling checks and bounded_clock.py watermarks with W5 journal admission. Audit direct Delivery, legacy CLI, queue, quality, review intake, answer, node, planner and review-only calls. Preserve review_resume.py proof-only recovery without implementation or publication.

4. delivery_loop.py preflight requires Chrome executing JavaScript. Replace browser-specific selection in console profile/context/materialization, checks_and_browser and reviewer prompts. Keep delivery_evidence.py manifests and browser_artifacts.py seals. Route approved_queue.verify_browser, delivery_handoff.py, review_resume.py and delivery_publish.py verification summaries through the same required plan. Version new receipts and verify old ones unchanged. Extend handoff_server.py, handoff_console.html and review_presentation.py with project-bound views and integration history.

5. Keep CoRA F1, source-review fixtures, decision ledger, answer replay and node semantics in their profiles or domain routes. Walking Story main db030da has Expo SDK 58, React Native, TypeScript, npm and local native modules. mobile/ios contains a workspace but 0 tracked files. No tracked UI harness was identified in the filename scan. Target instructions require bilingual guide and instruction log updates and SDK-matched documentation before API changes. No Git remote was configured. Publisher preflight needs an approved remote, base and active push workflow. Confirm privacy and publication scope before provisioning anything.

6. At 9f871dc registered_projects permits 1–8 profiles. handoff_server.py selects with X-Goal-Project. Treat selection as routing only. Require project-bound permissions and recheck the report's project, reviewed digest, base and head when recording a decision. Reject stale tabs and direct foreign IDs. Route ceilings of 3600 seconds and 5 cycles in workflow_jobs.configuration are maxima. No allowance is issued here.

7. M1 may validate a disabled registration without publication capability. Do not construct a runnable profile with dummy Chrome settings. Separate registration validation from launch readiness. At M2 pin validation policy before enabling actual delivery. Missing remote, CI, UI harness, build prerequisites or required hardware must block dispatch. Recheck concurrent cancellation changes before implementing slot release.

## Regression record and gates

macOS Python 3.9.6, clean git archive snapshots, temporary HOME, python3 -m unittest discover -s tests -q. 9486041 ran 289 in 291.184s, 266 passed, 22 loopback bind errors and 1 ps denial. 9f871dc ran 347 in 349.309s, 321 passed, 24 bind errors and 2 ps denials. No assertion failures. Both local suites failed. Repeat on a permitted host. Existing GitHub push CI succeeded on both snapshots. This does not certify these document changes, live Chrome, Simulator, device behavior or the dirty checkout.

M0 exit requires a traceable baseline, gaps, failed checks and reviewable contracts. Review [W4 M1–M2](../contracts/dev-workflow/W4-multi-project.md) and [W5 M3–M6](../contracts/dev-workflow/W5-parallel-development.md). Decide M1 controller SHA, allowed files, seconds and cycles separately. Decide mobile publication repository, push gates, device coverage and pilot task before M2. No W5 launch before M2 owner acceptance.

<!-- document-language: ko -->
# 한국어 번역

# W4/W5 · 아키텍처 기준

2026-12-15 · M0 Human Review. 구현·대상 변경·파일럿·서비스 재시작·병합·배포 없음. 제안 계약은 별도 범위와 한도 승인 전 실행할 수 없다.

## main과의 차이

GitHub와 로컬 main은 9486041로 일치했다. 조사 시 workflow/safe-cancellation HEAD 9f871dc에는 운영 주기, 시계 경합 처리, 이력 모니터링, 목표 계획 및 등록 기능 등 8커밋(41개 파일)이 추가돼 있었다. 다른 작업 폴더는 workflow/console-target의 9f871dc와 codex/automation-handoff-20261126의 bab1d89였다. 취소 기능·콘솔 테스트·평가기 변경이 조사 중에도 진행됐다. 미커밋 변경 및 미확정 가정은 인수 근거에서 제외한다. 프로세스 열람이 거부돼 작업 폴더가 유휴 상태라고 판단할 수 없다.

문서 01–06과 W1–W3 계약은 이전 모듈 분석과 일치한다. 9f871dc의 문서 07–08과 development_console.py는 등록 대상 선택, 루트 분리 검사 및 버전별 승인을 추가한다. 로컬 등록 대상은 cora와 dev-workflow다. 검토 후 재사용한다. 이 문서 브랜치는 관련 없는 기능 커밋을 제외하려고 main에서 시작한다. 브랜치 결합 시 README와 구현 이력을 대조한다.

## 모듈별 결정

1. development_loop.py의 대상·상태 잠금과 기존 실행을 유지한다. W1 Delivery에는 자체 사전점검·실행 경로가 있다. W2 approved_queue.py는 Delivery를 직접 생성하고 큐·저장소 초와 주기를 예약하며 ready[0]을 고르고 대상 잠금 아래 의존성을 재검사한다. 순차 기본값과 최종 참조 재확인을 유지한다. 선택한 병렬 실행은 W3를 거쳐 작업당 예약·작업 기록·근거 계보를 하나씩 둔다. 병렬 Worker 실행 내내 큐 전체를 잠그지 않는다.

2. workflow_jobs.py는 정책 경로와 incidentId로 키를 만들고 별도 할당 저널 및 실행 잠금을 확인한 후 workflow_job_stage.py를 감독한다. queued → running → delivering → ready_for_merge_approval (W1) → awaiting_human_retest (W3)를 유지한다. 모호한 실패 시 decision_required를 유지한다. ID나 정책 경로가 바뀌면 키도 달라진다. 별칭 상위에 고정 승인 식별자를 둔다. 대상 경로 잠금만으로 관련 브랜치·포트·기기를 조정할 수 없다.

3. goal_sequence.py의 승인 스냅샷, 실행 선점, 명시된 후속 기준 및 조정을 유지한다. resident_runner.py의 할당·주기·서비스 임대를 유지한다. 어느 쪽도 계획 간 공유 한도를 제공하지 않는다. contract_limits.py 상한과 bounded_clock.py 시계 기록에 W5 저널 진입 검사를 결합한다. 직접 Delivery, 기존 CLI, 큐, 품질, 검토 접수, 답변, 노드, 계획 및 검토 전용 호출을 점검한다. review_resume.py의 근거 기반 복구는 구현·게시 없이 유지한다.

4. delivery_loop.py 사전점검은 Chrome의 실제 JavaScript 실행을 요구한다. 콘솔 프로필·컨텍스트·설정 생성, checks_and_browser 및 검토 프롬프트의 브라우저 고정 선택을 변경한다. delivery_evidence.py 매니페스트와 browser_artifacts.py 봉인은 유지한다. approved_queue.verify_browser, delivery_handoff.py, review_resume.py 및 delivery_publish.py 검증 요약에 동일한 필수 계획을 적용한다. 새 영수증에 버전을 부여하고 기존 것은 그대로 검증한다. handoff_server.py, handoff_console.html 및 review_presentation.py에 프로젝트별 보기와 통합 이력을 추가한다.

5. CoRA F1, 원문 검토 픽스처, 결정 기록, 답변 재생 및 노드 의미는 해당 프로필이나 도메인 경로에 둔다. Walking Story main db030da는 Expo SDK 58, React Native, TypeScript, npm 및 로컬 네이티브 모듈을 사용한다. mobile/ios에 workspace가 있으나 추적 파일은 0개다. 파일명 조사에서 추적된 UI 하네스를 찾지 못했다. 대상 지침은 영한 가이드와 지시 로그 갱신 및 API 변경 전 해당 SDK 문서 확인을 요구한다. Git 원격 설정이 없었다. 게시 사전점검에는 승인된 원격·base·활성 push 워크플로가 필요하다. 준비 전에 비공개 조건과 게시 범위를 확정한다.

6. 9f871dc의 registered_projects는 프로필 1–8개를 허용한다. handoff_server.py는 X-Goal-Project로 선택한다. 선택은 라우팅 용도에 한정한다. 프로젝트별 권한을 요구하고 결정 기록 시 보고서의 프로젝트·검토 해시·base·head를 재확인한다. 오래된 탭과 다른 프로젝트 ID 직접 접근은 거부한다. workflow_jobs.configuration의 3600초·5주기는 경로별 상한이다. 여기서 실행량을 부여하지 않는다.

7. M1에서는 게시 기능 없이 비활성 등록을 검증할 수 있다. 가짜 Chrome 설정을 넣은 실행 프로필은 만들지 않는다. 등록 검증과 실행 준비 검사를 분리한다. M2에서 실제 전달을 활성화하기 전에 검증 정책을 고정한다. 원격·CI·UI 하네스·빌드 전제 조건·필수 하드웨어 누락 시 실행을 차단한다. 슬롯 반환 구현 전에 병행 중인 취소 기능 변경을 다시 확인한다.

## 회귀 기록과 게이트

macOS Python 3.9.6, 깨끗한 git archive 스냅샷, 임시 HOME, python3 -m unittest discover -s tests -q. 9486041은 291.184초에 289개 실행, 266개 통과, 루프백 바인딩 오류 22개와 ps 거부 1개였다. 9f871dc는 349.309초에 347개 실행, 321개 통과, 바인딩 오류 24개와 ps 거부 2개였다. 단언 실패는 없었다. 로컬 전체 검사는 둘 다 실패했다. 권한이 있는 환경에서 재검사한다. 두 스냅샷의 기존 GitHub push CI는 성공했다. 이번 문서 변경·실제 Chrome·Simulator·기기 동작·미커밋 작업은 이 결과로 인증되지 않는다.

M0 종료에는 추적 가능한 기준, 격차, 실패 검사와 검토 가능한 계약이 필요하다. [W4 M1–M2](../contracts/dev-workflow/W4-multi-project.md) 및 [W5 M3–M6](../contracts/dev-workflow/W5-parallel-development.md)를 검토한다. M1 컨트롤러 SHA·허용 파일·초·주기를 별도로 결정한다. M2 전에 모바일 게시 저장소·push 게이트·기기 범위·파일럿 작업을 결정한다. M2 사용자 인수 전 W5 실행은 금지한다.
