<!-- document-language: en -->
# M1 · Register a project without granting execution

The owner accepted [M0](09-w4-w5-baseline.md) for planning and approved M1 only. This branch uses the registry at 9f871dc and carries the M0 documents from 4dca789. It excludes concurrent uncommitted cancellation changes. Reconcile the console, server and documentation changes before combining branches.

## Prepare Walking Story

From the controller, replace the sample path with the canonical checkout path.

```sh
python3 tools/project_registration.py --profile projects/walking-story.json --target "/absolute/path/to/walking-story"
```

For a combined registry append `--registry projects/.local/console-registry.json` using an existing operator registry in this controller. Keep the original file. The command returns a new private registry path for the existing handoff server's `--goals-registry` option. Registration itself starts no server. The standalone form needs no CoRA checkout, credentials or dependency installation. Combined registration preserves the original default, rejects duplicate or overlapping targets and retains the 8-profile ceiling.

The working tree must be clean at main and match the cached origin/main. The command checks fetch and push URL identity locally. It never fetches or establishes remote freshness. It checks tracked guides, protected input hashes, mobile/package.json and npm script names. Executable discovery checks PATH only. Missing tools are reported. No npm script, native build, Worker or publication runs. Changing the checkout revision or profile requires fresh preparation from the original registry. On reload a dirty checkout or a new revision leaves the prepared entry disabled with checkout_drift. The controller checks its original inputs against the pinned Git blobs. Missing proof, policy changes, unsafe paths or a wrong remote still block the generated registry. The original registry remains usable.

## Boundaries

The tracked profile and [registration contract](../contracts/walking-story/registration.json) declare scope, environment, documentation, required validation and review. Machine-specific bindings and generated registries use content-derived names in projects/.local/. Existing files are never replaced. To prepare another npm project use a separate projects/SLUG.json and contracts/SLUG/ registration contract with its own repository, working directory, tracked inputs, scripts and policy. Other toolchains need their own inspector.

The prepared entry has no execution methods or approval budget. The server returns limits of 0 and rejects planning, approval, follow-up and review writes. Existing executable profiles still require Browser and push gates. No profile activation, target integration, merge or deployment is authorized. M2 must separately establish the mobile validator, clean native generation, approved device coverage, push CI, review guide and task grant.

Project review links carry the slug. The session supplies the operator key. Scoped requests can read and retest only Work Items matching the target and protected profile hash in the original allocation. Foreign IDs, legacy packet writes and global notifications are excluded from this view. Existing policy path plus incident identity continues to separate job journals, logs and evidence. Historical IDs and receipts remain intact. On servers containing prepared projects the unfiltered owner overview also requires the operator key. Original registries retain their existing overview. One trusted operator can select multiple projects. This is cooperative routing, not separate user authentication or OS isolation.

## Evidence

Local inspection at cd1ce70 found the configured remote, matching cached base, tracked guides and scripts, and all 4 tool names. A temporary copy of the operator configuration loaded cora, dev-workflow and walking-story with cora still the default. The live registry was untouched. The first standalone registration was superseded during development when protected file hashes were added. Use the latest command output. Tests cover dirty or stale inputs, changed policy, aliases, overlapping targets, identical incident names, disabled HTTP routes and an existing synthetic delivery. Check the revision report for suite outcomes. No live mobile or CoRA delivery was attempted.

<!-- document-language: ko -->
# 한국어 번역

# M1 · 실행 권한 없이 프로젝트 등록하기

사용자가 [M0](09-w4-w5-baseline.md) 계획을 수락하고 M1만 승인했다. 이 브랜치는 9f871dc의 등록 기능을 사용하며 4dca789의 M0 문서를 포함한다. 병행 중인 미커밋 취소 기능 변경은 제외했다. 브랜치를 결합하기 전에 콘솔·서버·문서 변경을 대조한다.

## Walking Story 준비

컨트롤러에서 예시 경로를 실제 작업 폴더의 정규 경로로 바꾼다.

```sh
python3 tools/project_registration.py --profile projects/walking-story.json --target "/absolute/path/to/walking-story"
```

결합 등록은 이 컨트롤러의 기존 운영자 등록 파일을 사용해 `--registry projects/.local/console-registry.json`을 덧붙인다. 원본 파일은 유지한다. 명령은 기존 인계 서버의 `--goals-registry` 옵션에 사용할 새 비공개 등록 파일 경로를 반환한다. 등록 자체는 서버를 시작하지 않는다. 단독 등록에는 CoRA 작업 폴더나 인증 정보, 의존성 설치가 필요 없다. 결합 등록은 기존 기본값을 유지하고 중복·중첩 대상을 거부하며 프로필 상한 8개를 유지한다.

작업 폴더는 main에서 깨끗해야 하며 캐시된 origin/main과 일치해야 한다. 명령은 로컬에서 가져오기와 게시 URL의 저장소 식별자를 확인한다. 원격을 가져오지 않으며 최신 상태를 보증하지 않는다. 추적되는 안내 문서, 보호 입력 해시, mobile/package.json과 npm 스크립트 이름을 검사한다. 실행 파일 탐색은 PATH만 확인하며 누락 도구를 보고한다. npm 스크립트·네이티브 빌드·Worker·게시는 실행하지 않는다. 작업 폴더 버전이나 프로필이 변경되면 원본 등록 파일에서 다시 준비한다. 재로드할 때 미커밋 변경이나 새 버전이 있으면 준비 항목을 checkout_drift 상태로 비활성화한다. 컨트롤러는 고정된 Git 블롭으로 기존 입력을 확인한다. 근거 누락·정책 변경·위험한 경로·잘못된 원격은 여전히 생성된 등록 파일 로드를 차단한다. 원본 등록 파일은 계속 사용할 수 있다.

## 경계

추적되는 프로필과 [등록 계약](../contracts/walking-story/registration.json)에 범위, 환경, 문서, 필수 검증 및 검토 정책을 선언한다. 기기별 연결 정보와 생성된 등록 파일은 projects/.local/ 아래 내용에서 계산한 이름을 사용한다. 기존 파일은 교체하지 않는다. 다른 npm 프로젝트를 준비하려면 별도 projects/SLUG.json과 contracts/SLUG/ 등록 계약에 해당 저장소, 작업 디렉터리, 추적 입력, 스크립트와 정책을 지정한다. 다른 도구 체인에는 별도 검사기가 필요하다.

준비된 항목에는 실행 메서드와 승인 한도가 없다. 서버는 한도 0을 반환하고 계획·승인·후속 작업·검토 기록을 거부한다. 기존 실행 프로필은 Browser 및 push 게이트를 계속 요구한다. 프로필 활성화·대상 통합·병합·배포는 승인되지 않았다. M2에서 모바일 검증기, 깨끗한 환경의 네이티브 생성, 승인된 기기 범위, push CI, 검토 안내 및 작업 승인을 별도로 준비해야 한다.

프로젝트 검토 링크에 식별자가 포함된다. 세션이 운영자 키를 제공한다. 범위가 지정된 요청은 원래 할당의 대상과 보호 프로필 해시가 일치하는 Work Item만 읽고 재검토할 수 있다. 다른 프로젝트 ID, 기존 패킷 쓰기 및 전역 알림은 이 보기에서 제외한다. 기존 정책 경로와 사건 식별자의 조합으로 작업 저널·로그·근거를 계속 분리한다. 과거 ID와 영수증은 유지한다. 준비된 프로젝트가 있는 서버에서는 필터 없는 소유자 전체 보기에도 운영자 키가 필요하다. 기존 등록 파일은 종전 전체 보기를 유지한다. 신뢰받는 운영자 한 명이 여러 프로젝트를 선택할 수 있다. 협조적 라우팅이며 별도 사용자 인증이나 OS 격리를 제공하지 않는다.

## 근거

cd1ce70에서 로컬 검사로 설정된 원격, 일치하는 캐시 기준, 추적 문서·스크립트 및 도구 이름 4개를 확인했다. 운영 설정의 임시 복사본에서 cora, dev-workflow, walking-story를 함께 로드했으며 기본값은 cora로 유지됐다. 운영 등록 파일은 변경하지 않았다. 개발 중 보호 파일 해시 추가로 최초 단독 등록을 대체했다. 최신 명령 출력을 사용한다. 테스트는 미커밋 또는 오래된 입력, 정책 변경, 별칭, 대상 중첩, 같은 사건명, 비활성 HTTP 경로 및 기존 합성 전달을 다룬다. 전체 결과는 해당 버전 보고서를 참조한다. 실제 모바일·CoRA 전달은 시도하지 않았다.
