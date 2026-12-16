<!-- document-language: en -->
# Development workflow controller

This repository contains project-independent orchestration, not CoRA code.
Keep controller, contracts, schemas and logs outside target repositories.
Project-specific locations and policies belong in projects/ and contracts/.
Do not import target source packages or require a target to import this project.
Preserve decision/validation/documentation gates and archived evidence.
Update README and docs/implementation.md with behavior, validation and limitations.
Never claim OS isolation or independent semantic proof from ordinary path separation.

## Commit and push after each delivery
User instruction: commit and push changes after each work delivery. The parent
controller/maintaining agent finalizes publication after validation; workers do
not change their own contracts or publish while implementation/review is running.
Keep unrelated work separate. Use a dedicated branch for incomplete/experimental
work and record passing checks, failed/missing checks and review status truthfully.
Commit/push does not mean acceptance, merge or deployment. Never force-push,
publish private logs/source data, or bypass review to claim completion.

Keep verification paths, work item IDs and run IDs in the private report.
Tracked documentation describes checks, results and limitations in both languages.
Use repository-relative links or public references. Never link to operator files.

## Solo-development delivery policy

The owner authorized the maintaining agent on 2026-12-15 to fast-forward
`dev-workflow` main after each verified stage of approved work. This covers
documentation, tests, routine fixes and features that preserve existing policy.
No further approval is needed for an eligible stage. Apply these steps in order.

1. Isolate one complete change on a dedicated branch. Update both languages,
   run relevant local checks and regressions, and commit and push after validation.
   A PR is optional unless the task explicitly requires one.
2. Obtain independent review of the exact candidate, check documentation and
   require successful push CI for that SHA on that branch. Record the base and
   candidate SHAs, diff, checks, review, limitations and decision in the stage report.
3. Recheck both remote refs and ancestry. If either ref moved, required evidence
   is missing or a check or review blocks delivery, stop integration. Resolve
   findings and revalidate the affected evidence before proceeding.
4. Fast-forward main only to the verified SHA. Never force or silently resolve
   divergence. Confirm remote main and its push CI at that SHA, record the outcome
   and stop further integration if verification fails.

Separate owner approval remains mandatory for changes to approval rules or
execution limits, live pilots, external service activation, LaunchAgent
installation or execution, deployment and destructive operations. Introducing W5
parallel execution requires separate owner approval after the owner accepts M2
as complete. If a stage mixes eligible and reserved work, separate it or hold it
for approval.

Workers and runtime jobs gain no merge rights. Target repositories still require
owner authorization for the concrete revision. Preserve human acceptance gates,
original grants, deadlines, cycle limits and immutable evidence.

## Bilingual documentation

User preference: every human-readable document starts with the complete English
version, followed by the complete Korean translation under `# 한국어 번역`.
Use `<!-- document-language: en -->` and `<!-- document-language: ko -->` markers.
Translate the whole document, including historical entries, tables and limits;
do not substitute a summary. Keep both languages synchronized in the same change.
Preserve commands, paths, identifiers, hashes, numbers and original evidence.
Machine-readable JSON contracts/schemas and immutable historical run artifacts
remain structurally intact; do not duplicate keys or rewrite accepted evidence.
Future generated Markdown reports use English first and Korean second. Raw
machine fields can be quoted verbatim as evidence, clearly labeled in each
language. Apply this policy to new and updated documents and check both versions.

---


## Checkout hygiene

Reuse existing repositories/worktrees. Do not create a checkout for every small task. Keep feature branches short and merge reviewed work when the owner authorizes it. Remove only verified unused worktrees after checking active processes, uncommitted changes and ignored/private-data backups. Preserve original sources and dirty worktrees; never delete remote repositories merely to reduce local folder count.


<!-- document-language: ko -->
# 한국어 번역

# 개발 워크플로 컨트롤러

이 저장소는 프로젝트와 독립된 실행 제어 기능을 담으며 CoRA 코드가 아니다.
컨트롤러·계약·스키마·로그는 대상 저장소 밖에 둔다.
프로젝트별 위치와 정책은 projects/ 및 contracts/에 둔다.
대상 소스 패키지를 가져오거나 대상 프로젝트가 이 저장소를 가져오도록 요구하지 않는다.
결정·검증·문서 게이트와 보관된 증거를 유지한다.
동작·검증·한계를 바꾸면 README와 docs/implementation.md를 갱신한다.
일반적인 경로 분리만으로 운영체제 수준 격리나 독립적인 의미 정확성이 입증됐다고 주장하지 않는다.

## 결과 전달마다 commit/push

사용자 지시: 작업 결과를 전달할 때마다 변경을 commit/push한다. 상위 컨트롤러 또는
유지보수 담당 에이전트가 검증 후 게시를 마무리한다. 구현·검토 중에는 작업자가 자기 계약을
바꾸거나 직접 게시하지 않는다. 관련 없는 작업은 분리한다. 미완료·실험 작업은 전용 브랜치에
보존하고 통과·실패·누락 검사와 검토 상태를 사실대로 기록한다.
commit/push는 승인·병합·배포를 뜻하지 않는다. 강제 push, 비공개 로그·원문 데이터 게시,
검토 우회를 통한 완료 주장을 하지 않는다.

검증 경로, 작업 ID와 실행 ID는 비공개 보고서에 보관한다.
저장소 문서에는 검사, 결과와 한계를 두 언어로 설명한다.
저장소 상대 링크나 공개 자료를 사용하고 운영자 파일로 연결하지 않는다.

## 1인 개발 결과 전달 정책

사용자는 2026-12-15에 유지보수 담당 에이전트가 승인된 작업을 단계별로 검증한 뒤
`dev-workflow` main에 fast-forward로 병합하도록 승인했다. 문서, 테스트, 일반 오류
수정, 기존 정책을 유지하는 기능 확장이 대상이다. 조건을 충족하는 단계는 추가 승인 없이
다음 순서로 처리한다.

1. 독립적으로 완결되는 변경 하나를 전용 브랜치에 분리한다. 두 언어의 문서를 갱신하고
   관련 로컬 검사와 회귀 검사를 실행한다. 검증 후 커밋하고 푸시한다. 작업에서 명시적으로
   요구하지 않으면 PR은 선택 사항이다.
2. 정확한 후보에 대해 독립 검토와 문서 검사를 거치고 해당 브랜치와 SHA의 푸시 CI 성공을
   확인한다. 단계별 보고서에 기준과 후보 SHA, 차이, 검사, 검토, 한계와 결정을 기록한다.
3. 원격 양쪽 참조와 조상 관계를 다시 확인한다. 참조가 바뀌거나 필수 근거가 없거나 검사
   또는 검토에서 차단 사항이 발견되면 병합을 중단한다. 문제를 해결하고 영향받은 근거를
   다시 검증한 뒤 진행한다.
4. 검증된 SHA로만 main을 fast-forward한다. 강제 푸시하거나 분기를 임의로 해소하지
   않는다. 원격 main과 해당 SHA의 푸시 CI를 확인해 결과를 기록한다. 검증 실패 시
   후속 병합을 중단한다.

승인 규칙 또는 실행 한도 변경, 실제 파일럿, 외부 서비스 활성화, LaunchAgent 설치 또는
실행, 배포와 파괴적 작업은 별도 사용자 승인이 필요하다. W5 병렬 실행 도입은 사용자가 M2 완료를
수락한 뒤 별도 사용자 승인을 받아야 한다. 한 단계에 자동 병합 대상과
별도 승인 대상이 섞이면 분리하거나 승인까지 보류한다.

작업자와 실행 중인 작업에는 병합 권한이 생기지 않는다. 대상 저장소는 구체적인 버전에 대한
사용자 승인이 여전히 필요하다. 사용자 수락 절차, 기존 승인, 마감, 수정 횟수 한도와
불변 근거를 보존한다.

## 영문·한글 병기 문서

사용자 선호: 사람이 읽는 모든 문서는 완전한 영어 버전을 먼저 두고, `# 한국어 번역`
아래에 전체 한국어 번역을 둔다. 언어 구분에는 `<!-- document-language: en -->`와
`<!-- document-language: ko -->` 표시를 사용한다.
과거 이력·표·한계를 포함한 문서 전체를 번역하며 요약으로 대신하지 않는다.
두 언어는 같은 변경에서 함께 갱신한다. 명령·경로·식별자·해시·숫자·원본 증거는 유지한다.
기계 판독 JSON 계약·스키마와 변경 불가인 과거 실행 증거는 구조를 유지하며,
키를 중복하거나 승인된 증거를 다시 쓰지 않는다.
앞으로 생성하는 Markdown 보고서도 영어를 위, 한국어를 아래에 둔다. 기계 필드의 원문은
각 언어에서 증거임을 명확히 표시해 그대로 인용할 수 있다.
새 문서와 갱신 문서에 이 정책을 적용하고 두 버전을 모두 확인한다.

## 작업 폴더 관리

기존 저장소·작업 폴더를 재사용하고 작은 작업마다 새 작업 폴더를 만들지 않는다. 기능 브랜치는 짧게 유지하고 사용자 승인 시 검토된 작업을 병합한다. 실행 프로세스·미커밋 변경·무시된 비공개 데이터 백업을 확인한 뒤 실제로 미사용인 작업 폴더만 제거한다. 원문과 미커밋 작업은 보존하며 로컬 폴더 수를 줄이기 위해 원격 저장소를 삭제하지 않는다.
