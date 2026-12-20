<!-- document-language: en -->
# W4 M2.1 · Mandatory project validation

The disabled [delivery example](../projects/walking-story-delivery.example.json) originally targeted Walking Story 2855487da0b7ad72d86bdd083b6e266bdff74edc on workflow/m2-mobile-ci. Keep the M1 registration and its blockers intact. The example is a separate console profile. Its ceilings do not grant a task. Never enable it for device work.

## Delivery and verification

1. The approved project selects one adapter in tools/validation.py. Existing browser profiles retain the real Chrome JavaScript probe, protected harness, DOM and project validator. Missing, ambiguous or unknown choices block before implementation. The existing checks_and_browser entry delegates to checks_and_validate.
2. For iOS, match the repository, push job and complete [policy](../contracts/walking-story/ios-validation.json). Protect all 19 files in the materialized task, including package scripts and CI. Verify their hashes before probing and running. A change requires separate policy review. Run the target's ci/ios_check.py with isolated Python imports through Recorder under the existing deadline, with a 2400-second verification cap and 120-second reserve. A missing runtime blocks execution. No alternate validator or budget extension.
3. After contract checks, use a temporary mobile snapshot, fresh DerivedData and a disposable iPhone 17 on iOS 26. Run npm ci, typecheck, TAP unit tests, lint, Expo prebuild, Pods, Release build and XCTest. Start a synthetic story and check persistence after relaunch. Archive logs, bundle hashes and smoke.xcresult in the attempt. Inspect interrupted runs manually for orphaned devices. Never reset shared simulators. Path separation and locks are cooperative.
4. Seal validation.json against the input manifest, tool versions, device UUID, test counts, UI case, command and raw artifact hashes. Check the seal before candidate publication and acceptance. Incomplete safety-reviewed saves remain unaccepted. Bind the proof to the ready report identity. Recheck it at queue completion and human handoff. Review-only recovery binds the copied proof to the original run and attempt. The console shows a Simulator gate. The digest detects changes to captured results. It cannot independently attest to an honest host or prove task semantics.

## Activation decision

The synthetic delivery test uses local fake services. Local typecheck, lint, 129 direct Node tests, prebuild and UI scheme generation succeeded. The npm test wrapper could not open its IPC socket. CoreSimulator access was denied. After an empty XCTest product name caused duplicate outputs, the harness set PRODUCT_NAME to StorySmokeTests. [Mobile checks #4](https://github.com/yeo-jin-kim/walking-story/actions/runs/49432239853) passed on 2855487 with javascript (52s) and simulator (16m 57s), including the Release build and relaunch test. GitHub lists simulator-evidence with SHA-256 fdac89302d292ea3153d51bbdf584201c864c6a6c5d770f3388d617a783f43b1. This run covers the harness on the setup branch only. The javascript push job is required on each candidate. The separate simulator job runs on setup branch pushes or manual dispatch. Local native verification remains mandatory.

Before M2.2, review both branches independently, confirm native results and exact-head CI, ensure the trusted workflow is active on the default branch and recheck the clean target and protected inputs. Obtain a revision-bound guide, task scope, device classification and time/cycle approval. Keep Foundation Models, hardware audio and sensor behavior on hold for physical-device evidence. No merge, deployment, live feature or W5 authorization.

## M2.2 · Disabled preflight on 2026-12-15

Compared with `4793dcc`, [Walking Story main](https://github.com/yeo-jin-kim/walking-story/commit/62e25c8cc0998013e244a3afdaec44b8ef0d4609) adds `expo-image-manipulator` (~58.0.16, locked at 58.0.16) to the manifest and lockfile for export. The Expo SDK version map agrees. The package uses the existing image loader. No script, override, other locked package, CI file or verification harness changed among the protected inputs. Update only those two hashes together in the controller policy and disabled example. Keep all seven mandatory. A changed input must fail before the probe. Review future dependency changes individually and never regenerate pins automatically.

The current Mac could list iOS 26.3 and run `python -I ci/ios_check.py probe` for iPhone 17. A disposable source archive passed typecheck, 149 tests and lint after installing with lifecycle scripts disabled and running the reviewed project postinstall explicitly. [Main push CI](https://github.com/yeo-jin-kim/walking-story/actions/runs/49528172772) passed javascript and skipped simulator. These checks do not establish a Release build, XCTest result or feature acceptance.

For macOS processes exchanging monotonic deadlines, use the same tested interpreter for parent and child. On this host Python 3.9.6 rejected cross-process clock samples. Python 3.13.13 passed the process-stop checks. Preserve the original clock guards. Check noninteractive `git ls-remote origin refs/heads/main`, repository identity, Git author configuration and active push CI in the intended environment. Keep credentials outside tracked files. Repeat [disabled registration](10-project-registration.md) on a clean current base. Registration alone cannot activate delivery, authorize a task or reset a deadline.

## Camera dependency review · 2026-12-17

[Walking Story main](https://github.com/yeo-jin-kim/walking-story/commit/963aacf629892fb1c034db14a3c0277c3bd269f9) adds `expo-camera` for still photos. The locked 58.0.15 satisfies both the Expo SDK range `~58.0.14` and the app range `~58.0.15`. The lockfile also adds `barcode-detector` 3.2.6, `zxing-wasm` 3.1.9 and `@types/emscripten` 1.41.6. Existing package entries, scripts and overrides are unchanged from `ddfb44a`. The camera plugin disables barcode scanning and its Android audio recording option. These settings do not remove permissions used by other modules.

Only the 2 package hashes change in the policy and disabled delivery example. All 7 inputs remain mandatory. Tests rejected each changed file before probing and rejected both mixed versions. Keep historical evidence with its original controller and policy. The new policy rejects old plans. Never rewrite an existing grant or proof to match new hashes.

On iOS 26.3, a disposable iPhone 17 passed `testStorySurvivesRelaunch` in a Release build after type checking, 265 unit tests and lint. The build included `ExpoCamera` and the local `WalkingPhotos` metadata reader. Prebuild reported the existing React Native 0.88.1 versus recommended 0.88.2. The dependency stayed pinned. The test covers persistence of a synthetic story. It does not exercise photo capture, EXIF results, audio, device AI or Android. Keep the registration read-only pending a separately reviewed rollout and task approval.

## Mail, contacts and calendar review · 2026-12-17

[Walking Story main](https://github.com/yeo-jin-kim/walking-story/commit/165b84872b65ae8785ceec5ac317f51331858eb1) advanced during the camera checks. The contract at that point superseded the camera-only snapshot. It replaced the 2 package hashes and added `mobile/scripts/patch-mail.cjs` as the 8th mandatory input. The disabled example must match the full policy. The read-only registration remains separate and grants no authority.

From `963aacf`, the lock adds `expo-calendar` 58.0.8, `expo-contacts` 58.0.12, `htmlparser2` 10.1.0, its nested `entities` 7.0.1 and `postal-mime` 4.2.1. Both native versions match the Expo SDK ranges. The postinstall runs the existing JSI patch and then joins MIME byte chunks without a native Blob. An offline inspection confirmed changes only to the 4 expected decoder files, a stable second run and rejection of an unfamiliar decoder. Review this script and its pinned package together on future changes.

All 8 individual input changes failed before probing. Omitting the script or mixing package revisions also failed. Type checking, 279 unit tests, lint and a Release build passed. On iOS 26.3.1 a disposable iPhone 17 passed `testStorySurvivesRelaunch`. This verifies synthetic story persistence. It does not verify live contact or calendar permissions, personal email, camera hardware or Android. Do not migrate historical approvals or proofs to this policy.

## Native sharing review · 2026-12-20

[Walking Story](https://github.com/yeo-jin-kim/walking-story/commit/7969f0f3dbf7ced5cd75c1cbb29268a0ff46a67d) removed `htmlparser2`, its nested `entities`, `postal-mime` and `mobile/scripts/patch-mail.cjs` since `165b848`. All retained dependency entries match. Installation now runs only the existing JSI patch. The platform launch scripts changed, but verification still uses the pinned harness.

The contract and disabled example require 19 inputs. They retain 7 paths with refreshed package hashes and add `mobile/app.json`, `mobile/plugins/withWalkingShare.cjs` and 10 files under `mobile/modules/walking-share`. The Android files are checked for changes only. Check the module inventory when reviewing a new revision. Keep old plans and proofs with their original policy.

The build must record hashes for the app executable, `main.jsbundle`, `PlugIns/WalkingStoryShare.appex/WalkingStoryShare` and `PlugIns/WalkingStoryShare.appex/Info.plist`. The [validator](../tools/validation.py) rejects missing or malformed entries. [Regression tests](../tests/test_validation.py) exercise each protected input and both extension entries. The generated app and extension declared the same inbox access group.

Type checking, 288 unit tests, lint and the Release build passed. A disposable iPhone 17 on iOS 26.3.1 passed `testStorySurvivesRelaunch`. This confirms synthetic story persistence and extension packaging. It does not exercise the share sheet, signed keychain handoff, actual PDF extraction, video export or Android. Registration stays read-only. No task, service or deployment is authorized.

<!-- document-language: ko -->
# 한국어 번역

# W4 M2.1 · 프로젝트별 필수 검증

비활성 [전달 예시](../projects/walking-story-delivery.example.json)는 Walking Story의 workflow/m2-mobile-ci 브랜치 2855487da0b7ad72d86bdd083b6e266bdff74edc을 처음 대상으로 삼았다. M1 등록과 차단 사유는 유지한다. 예시는 별도 콘솔 프로필이다. 상한값은 작업 권한을 부여하지 않는다. 실기기 작업에는 활성화하지 않는다.

## 전달 및 검증

1. 승인된 프로젝트가 tools/validation.py에서 어댑터 하나를 선택한다. 기존 브라우저 프로필은 실제 Chrome 자바스크립트 실행 확인, 보호된 검증 도구, DOM 및 프로젝트 검증기를 유지한다. 누락·중복·미지원 설정은 구현 전에 차단한다. 기존 checks_and_browser 진입점은 checks_and_validate에 위임한다.
2. iOS에서는 저장소, push 작업 및 전체 [정책](../contracts/walking-story/ios-validation.json)을 대조한다. 생성된 작업에서 패키지 스크립트와 CI를 포함한 파일 19개를 보호한다. 환경 확인과 실행 전에 해시를 검사한다. 변경 시 별도 정책 검토가 필요하다. 기존 기한 안에서 Recorder를 통해 대상의 ci/ios_check.py를 Python 가져오기 격리 모드로 실행한다. 검증 상한은 2400초이며 120초를 남긴다. 런타임이 없으면 차단한다. 대체 검증이나 한도 연장은 없다.
3. 계약 검사 후 임시 모바일 사본, 새 DerivedData 및 일회용 iOS 26 iPhone 17을 사용한다. npm ci, 타입 검사, TAP 단위 테스트, 린트, Expo prebuild, Pods, Release 빌드 및 XCTest를 실행한다. 합성 이야기를 시작하고 재실행 후 저장을 확인한다. 로그, 번들 해시와 smoke.xcresult를 시도별로 보관한다. 중단 시 남은 기기를 수동 확인한다. 공유 시뮬레이터를 초기화하지 않는다. 경로 분리와 잠금은 협조적이다.
4. 입력 명세, 도구 버전, 기기 UUID, 테스트 수, UI 사례, 명령과 원본 산출물 해시를 validation.json에 결속한다. 후보 게시 및 수락 전에 다시 확인한다. 안전 검토 후 저장한 미완료 작업은 미수락 상태를 유지한다. 준비 완료 보고서 식별자에 근거를 포함한다. 큐 완료와 사용자 인계 시 재검사한다. 검토 전용 복구에서는 복사한 근거를 원본 실행과 시도에 연결한다. 콘솔에 시뮬레이터 검증 항목을 표시한다. 해시는 수집한 결과의 변경을 탐지한다. 호스트 신뢰성이나 작업 의미를 독립적으로 입증할 수 없다.

## 활성화 판단

합성 전달 테스트는 로컬 모의 서비스를 사용한다. 로컬 타입 검사, 린트, Node 직접 테스트 129개, prebuild와 UI 스킴 생성에 성공했다. npm test 래퍼에서 IPC 소켓을 열 수 없었다. CoreSimulator 접근이 거부됐다. XCTest 제품 이름 누락으로 출력 경로가 중복되어 검증 도구에서 PRODUCT_NAME을 StorySmokeTests로 지정했다. 2855487의 [Mobile checks #4](https://github.com/yeo-jin-kim/walking-story/actions/runs/49432239853)에서 javascript(52초)와 Release 빌드 및 재실행 검사를 포함한 simulator(16분 57초)가 통과했다. GitHub에 표시된 simulator-evidence의 SHA-256은 fdac89302d292ea3153d51bbdf584201c864c6a6c5d770f3388d617a783f43b1이다. 이 실행은 설정 브랜치의 검증 도구에 한정된다. 모든 후보에 javascript push 작업이 필수다. 별도 simulator 작업은 설정 브랜치 push 또는 수동 요청 시 실행한다. 로컬 네이티브 검증도 필수다.

M2.2 전에 두 브랜치를 독립 검토하고 네이티브 결과와 해당 커밋의 CI를 확인한다. 기본 브랜치에서 신뢰하는 워크플로가 활성화됐는지 확인하고 깨끗한 대상과 보호 입력을 재점검한다. 리비전에 연결된 안내서, 작업 범위, 기기 필요 여부와 시간·주기 승인을 확보한다. Foundation Models, 하드웨어 오디오, 센서 동작은 실기기 근거 확보까지 보류한다. 병합·배포·실제 기능 작업·W5 권한은 없다.

## M2.2 · 2026-12-15 비활성 사전 검증

`4793dcc` 대비 [Walking Story main](https://github.com/yeo-jin-kim/walking-story/commit/62e25c8cc0998013e244a3afdaec44b8ef0d4609)에서 내보내기를 위해 패키지 명세와 잠금 파일에 `expo-image-manipulator`(~58.0.16, 고정 버전 58.0.16)를 추가했다. Expo SDK 버전 목록과 일치한다. 이 패키지는 기존 이미지 로더를 사용한다. 보호 입력 중 스크립트, 버전 재정의, 다른 잠금 패키지, CI 파일과 검증 도구에는 변경이 없다. 컨트롤러 정책과 비활성 예제에서 이 두 해시만 함께 갱신한다. 일곱 개 모두 필수로 유지한다. 입력 변경은 도구 검사 전에 차단해야 한다. 이후 의존성 변경도 개별 검토하고 해시를 자동으로 다시 생성하지 않는다.

현재 Mac에서 iOS 26.3 목록을 조회하고 iPhone 17을 대상으로 `python -I ci/ios_check.py probe`를 실행했다. 일회용 소스 아카이브에 설치 단계 스크립트를 비활성화한 채 의존성을 설치한 뒤 검토한 프로젝트 postinstall을 명시적으로 실행했다. 타입 검사, 테스트 149개와 린트가 통과했다. [main push CI](https://github.com/yeo-jin-kim/walking-story/actions/runs/49528172772)에서 javascript는 통과했고 simulator는 생략했다. 이 검사로 Release 빌드, XCTest 결과나 기능 수락을 입증할 수 없다.

macOS에서 단조 시계 기준 기한을 공유하는 부모와 자식 프로세스에 동일한 검증된 인터프리터를 사용한다. 이 환경의 Python 3.9.6은 프로세스 간 시간 표본을 거부했다. Python 3.13.13은 프로세스 중단 검사를 통과했다. 기존 시계 보호 로직은 유지한다. 실제 사용할 환경에서 비대화형 `git ls-remote origin refs/heads/main`, 저장소 식별 정보, Git 작성자 설정과 push CI 활성 상태를 검사한다. 인증 정보는 추적 파일 밖에 둔다. 깨끗한 최신 기준에서 [비활성 등록](10-project-registration.md)을 다시 수행한다. 등록만으로 전달을 활성화하거나 작업을 승인하거나 기한을 초기화할 수 없다.

## 카메라 의존성 검토 · 2026-12-17

[Walking Story main](https://github.com/yeo-jin-kim/walking-story/commit/963aacf629892fb1c034db14a3c0277c3bd269f9)에 사진 촬영용 `expo-camera`가 추가됐다. 고정 버전 58.0.15는 Expo SDK 범위 `~58.0.14`와 앱 범위 `~58.0.15`를 모두 충족한다. 잠금 파일에는 `barcode-detector` 3.2.6, `zxing-wasm` 3.1.9, `@types/emscripten` 1.41.6도 추가됐다. 기존 패키지 항목, 스크립트, 버전 재정의는 `ddfb44a`와 같다. 카메라 플러그인에서 바코드 스캔과 Android 녹음 옵션을 껐다. 이 설정으로 다른 모듈이 사용하는 권한까지 제거되지는 않는다.

정책과 비활성 전달 예제에서 패키지 해시 2개만 변경한다. 필수 입력 7개를 유지한다. 각 파일이 바뀌면 도구 검사 전에 차단되며 이전 값과 새 값을 섞은 두 경우도 거부됐다. 과거 증빙은 원래 컨트롤러와 정책에 연결해 보존한다. 새 정책은 이전 계획을 거부한다. 새 해시에 맞추기 위해 기존 승인이나 증빙을 다시 쓰지 않는다.

타입 검사, 단위 시험 265개와 린트를 통과한 뒤 iOS 26.3의 일회용 iPhone 17에서 Release 빌드의 `testStorySurvivesRelaunch`가 통과했다. 빌드에는 `ExpoCamera`와 로컬 사진 메타데이터 판독 모듈 `WalkingPhotos`가 포함됐다. 사전 빌드에서 React Native 현재 버전 0.88.1과 권장 버전 0.88.2의 차이를 안내했다. 고정 버전은 유지했다. 시험 범위는 합성 이야기의 저장과 복구다. 사진 촬영, EXIF 결과, 오디오, 기기 AI와 Android 동작은 시험하지 않았다. 별도 운영 반영 검토와 작업 승인 전까지 등록 항목을 읽기 전용으로 유지한다.

## 메일·연락처·캘린더 검토 · 2026-12-17

카메라 검증 중 [Walking Story main](https://github.com/yeo-jin-kim/walking-story/commit/165b84872b65ae8785ceec5ac317f51331858eb1)이 갱신됐다. 당시 계약은 카메라만 추가된 시점의 기준을 대체했다. 패키지 해시 2개를 바꾸고 `mobile/scripts/patch-mail.cjs`를 8번째 필수 입력으로 추가했다. 비활성 예제는 정책 전체와 일치해야 한다. 읽기 전용 등록은 별도로 유지하며 실행 권한을 부여하지 않는다.

`963aacf` 이후 잠금 파일에 `expo-calendar` 58.0.8, `expo-contacts` 58.0.12, `htmlparser2` 10.1.0, 그 하위의 `entities` 7.0.1과 `postal-mime` 4.2.1을 추가했다. 네이티브 모듈 두 버전은 Expo SDK 범위에 맞는다. 설치 후 기존 JSI 패치를 실행한 뒤 네이티브 Blob 없이 MIME 바이트 조각을 합치도록 수정한다. 오프라인 검사에서 예상한 디코더 파일 4개만 바뀌고 재실행 결과가 같으며, 알 수 없는 디코더에서는 중단되는 것을 확인했다. 이후 변경 시 이 스크립트와 고정 패키지를 함께 검토한다.

입력 8개를 각각 변경한 경우 모두 도구 검사 전에 차단했다. 스크립트 누락과 패키지 버전 혼합도 거부했다. 타입 검사, 단위 시험 279개, 린트와 Release 빌드가 통과했다. iOS 26.3.1의 일회용 iPhone 17에서 `testStorySurvivesRelaunch`가 통과했다. 합성 이야기의 저장·복구를 확인했다. 실제 연락처·캘린더 권한, 개인 메일, 실기기 카메라와 Android는 검증하지 않았다. 과거 승인이나 증빙은 새 정책으로 옮기지 않는다.

## 네이티브 공유 검토 · 2026-12-20

[Walking Story](https://github.com/yeo-jin-kim/walking-story/commit/7969f0f3dbf7ced5cd75c1cbb29268a0ff46a67d)는 `165b848` 이후 `htmlparser2`, 그 하위의 `entities`, `postal-mime`과 `mobile/scripts/patch-mail.cjs`를 제거했다. 나머지 의존성 항목은 모두 일치한다. 설치 시 기존 JSI 패치만 실행한다. 플랫폼 시작 스크립트가 바뀌었지만 검증은 계속 고정한 검증 도구를 사용한다.

계약과 비활성 예제는 입력 19개를 요구한다. 기존 경로 7개를 유지하면서 패키지 해시를 갱신하고 `mobile/app.json`, `mobile/plugins/withWalkingShare.cjs`와 `mobile/modules/walking-share` 아래 파일 10개를 추가했다. Android 파일은 변경 여부만 검사한다. 새 리비전을 검토할 때 모듈 파일 목록을 확인한다. 이전 계획과 증빙은 원래 정책과 함께 보존한다.

빌드는 앱 실행 파일, `main.jsbundle`, `PlugIns/WalkingStoryShare.appex/WalkingStoryShare`와 `PlugIns/WalkingStoryShare.appex/Info.plist`의 해시를 기록해야 한다. [검증기](../tools/validation.py)는 누락되거나 형식이 잘못된 항목을 거부한다. [회귀 시험](../tests/test_validation.py)은 각 보호 입력과 공유 확장 항목 두 개를 검사한다. 생성된 앱과 공유 확장은 같은 수신함 접근 그룹을 선언했다.

타입 검사, 단위 시험 288개, 린트 및 Release 빌드가 통과했다. iOS 26.3.1의 일회용 iPhone 17에서 `testStorySurvivesRelaunch`가 통과했다. 합성 이야기의 저장·복구와 공유 확장 포함 여부를 확인했다. 공유 시트, 서명된 앱과 확장 간 키체인 전달, 실제 PDF 추출, 동영상 내보내기와 Android는 시험하지 않았다. 등록은 읽기 전용이며 작업 실행, 서비스 또는 배포 권한은 부여하지 않는다.
