<!-- document-language: en -->
# W4 M2.1 · Mandatory project validation

The disabled [delivery example](../projects/walking-story-delivery.example.json) targets Walking Story 2855487da0b7ad72d86bdd083b6e266bdff74edc on workflow/m2-mobile-ci. Keep the M1 registration and its blockers intact. The example is a separate console profile. Its ceilings do not grant a task. Never enable it for device work.

## Delivery and verification

1. The approved project selects one adapter in tools/validation.py. Existing browser profiles retain the real Chrome JavaScript probe, protected harness, DOM and project validator. Missing, ambiguous or unknown choices block before implementation. The existing checks_and_browser entry delegates to checks_and_validate.
2. For iOS, match the repository, push job and complete [policy](../contracts/walking-story/ios-validation.json). Protect all seven files in the materialized task, including package scripts and CI. Verify their hashes before probing and running. A change requires separate policy review. Run the target's ci/ios_check.py with isolated Python imports through Recorder under the existing deadline, with a 2400-second verification cap and 120-second reserve. A missing runtime blocks execution. No alternate validator or budget extension.
3. After contract checks, use a temporary mobile snapshot, fresh DerivedData and a disposable iPhone 17 on iOS 26. Run npm ci, typecheck, TAP unit tests, lint, Expo prebuild, Pods, Release build and XCTest. Start a synthetic story and check persistence after relaunch. Archive logs, bundle hashes and smoke.xcresult in the attempt. Inspect interrupted runs manually for orphaned devices. Never reset shared simulators. Path separation and locks are cooperative.
4. Seal validation.json against the input manifest, tool versions, device UUID, test counts, UI case, command and raw artifact hashes. Check the seal before candidate publication and acceptance. Incomplete safety-reviewed saves remain unaccepted. Bind the proof to the ready report identity. Recheck it at queue completion and human handoff. Review-only recovery binds the copied proof to the original run and attempt. The console shows a Simulator gate. The digest detects changes to captured results. It cannot independently attest to an honest host or prove task semantics.

## Activation decision

The synthetic delivery test uses local fake services. Local typecheck, lint, 129 direct Node tests, prebuild and UI scheme generation succeeded. The npm test wrapper could not open its IPC socket. CoreSimulator access was denied. After an empty XCTest product name caused duplicate outputs, the harness set PRODUCT_NAME to StorySmokeTests. [Mobile checks #4](https://github.com/yeo-jin-kim/walking-story/actions/runs/49432239853) passed on 2855487 with javascript (52s) and simulator (16m 57s), including the Release build and relaunch test. GitHub lists simulator-evidence with SHA-256 fdac89302d292ea3153d51bbdf584201c864c6a6c5d770f3388d617a783f43b1. This run covers the harness on the setup branch only. The javascript push job is required on each candidate. The separate simulator job runs on setup branch pushes or manual dispatch. Local native verification remains mandatory.

Before M2.2, review both branches independently, confirm native results and exact-head CI, ensure the trusted workflow is active on the default branch and recheck the clean target and protected inputs. Obtain a revision-bound guide, task scope, device classification and time/cycle approval. Keep Foundation Models, hardware audio and sensor behavior on hold for physical-device evidence. No merge, deployment, live feature or W5 authorization.

<!-- document-language: ko -->
# 한국어 번역

# W4 M2.1 · 프로젝트별 필수 검증

비활성 [전달 예시](../projects/walking-story-delivery.example.json)는 Walking Story의 workflow/m2-mobile-ci 브랜치 2855487da0b7ad72d86bdd083b6e266bdff74edc을 대상으로 한다. M1 등록과 차단 사유는 유지한다. 예시는 별도 콘솔 프로필이다. 상한값은 작업 권한을 부여하지 않는다. 실기기 작업에는 활성화하지 않는다.

## 전달 및 검증

1. 승인된 프로젝트가 tools/validation.py에서 어댑터 하나를 선택한다. 기존 브라우저 프로필은 실제 Chrome 자바스크립트 실행 확인, 보호된 검증 도구, DOM 및 프로젝트 검증기를 유지한다. 누락·중복·미지원 설정은 구현 전에 차단한다. 기존 checks_and_browser 진입점은 checks_and_validate에 위임한다.
2. iOS에서는 저장소, push 작업 및 전체 [정책](../contracts/walking-story/ios-validation.json)을 대조한다. 생성된 작업에서 패키지 스크립트와 CI를 포함한 파일 7개를 보호한다. 환경 확인과 실행 전에 해시를 검사한다. 변경 시 별도 정책 검토가 필요하다. 기존 기한 안에서 Recorder를 통해 대상의 ci/ios_check.py를 Python 가져오기 격리 모드로 실행한다. 검증 상한은 2400초이며 120초를 남긴다. 런타임이 없으면 차단한다. 대체 검증이나 한도 연장은 없다.
3. 계약 검사 후 임시 모바일 사본, 새 DerivedData 및 일회용 iOS 26 iPhone 17을 사용한다. npm ci, 타입 검사, TAP 단위 테스트, 린트, Expo prebuild, Pods, Release 빌드 및 XCTest를 실행한다. 합성 이야기를 시작하고 재실행 후 저장을 확인한다. 로그, 번들 해시와 smoke.xcresult를 시도별로 보관한다. 중단 시 남은 기기를 수동 확인한다. 공유 시뮬레이터를 초기화하지 않는다. 경로 분리와 잠금은 협조적이다.
4. 입력 명세, 도구 버전, 기기 UUID, 테스트 수, UI 사례, 명령과 원본 산출물 해시를 validation.json에 결속한다. 후보 게시 및 수락 전에 다시 확인한다. 안전 검토 후 저장한 미완료 작업은 미수락 상태를 유지한다. 준비 완료 보고서 식별자에 근거를 포함한다. 큐 완료와 사용자 인계 시 재검사한다. 검토 전용 복구에서는 복사한 근거를 원본 실행과 시도에 연결한다. 콘솔에 시뮬레이터 검증 항목을 표시한다. 해시는 수집한 결과의 변경을 탐지한다. 호스트 신뢰성이나 작업 의미를 독립적으로 입증할 수 없다.

## 활성화 판단

합성 전달 테스트는 로컬 모의 서비스를 사용한다. 로컬 타입 검사, 린트, Node 직접 테스트 129개, prebuild와 UI 스킴 생성에 성공했다. npm test 래퍼에서 IPC 소켓을 열 수 없었다. CoreSimulator 접근이 거부됐다. XCTest 제품 이름 누락으로 출력 경로가 중복되어 검증 도구에서 PRODUCT_NAME을 StorySmokeTests로 지정했다. 2855487의 [Mobile checks #4](https://github.com/yeo-jin-kim/walking-story/actions/runs/49432239853)에서 javascript(52초)와 Release 빌드 및 재실행 검사를 포함한 simulator(16분 57초)가 통과했다. GitHub에 표시된 simulator-evidence의 SHA-256은 fdac89302d292ea3153d51bbdf584201c864c6a6c5d770f3388d617a783f43b1이다. 이 실행은 설정 브랜치의 검증 도구에 한정된다. 모든 후보에 javascript push 작업이 필수다. 별도 simulator 작업은 설정 브랜치 push 또는 수동 요청 시 실행한다. 로컬 네이티브 검증도 필수다.

M2.2 전에 두 브랜치를 독립 검토하고 네이티브 결과와 해당 커밋의 CI를 확인한다. 기본 브랜치에서 신뢰하는 워크플로가 활성화됐는지 확인하고 깨끗한 대상과 보호 입력을 재점검한다. 리비전에 연결된 안내서, 작업 범위, 기기 필요 여부와 시간·주기 승인을 확보한다. Foundation Models, 하드웨어 오디오, 센서 동작은 실기기 근거 확보까지 보류한다. 병합·배포·실제 기능 작업·W5 권한은 없다.
