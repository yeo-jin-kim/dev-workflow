<!-- document-language: en -->
# Mac Local Runner for one approved console goal

**Disabled by default.** Keep the [console](08-goal-development-console.md) on its direct path unless the operator deliberately selects the resident path before drafting. No change to legacy grants is required. Deployment, activation, target execution and merge each need the corresponding owner authorization. This feature does not implement W5 or a shared cross-project budget.

## Prepare without starting work

1. From the intended controller, run `python -B tools/console_resident.py` with the intended interpreter. This compares the parent and isolated child monotonic clocks and prints the interpreter, version and PATH digest. It opens no grants. macOS requires Python 3.10 or newer on this path. Use the same interpreter, version and PATH for the console, activation, supervisor and execution. The digest cannot prove the contents of the tools.
2. Keep the [example](../projects/console-resident.example.json) disabled. Use separate ignored files under `projects/.local/` for any future private settings. Never put credentials in a plist, tracked files or operator references. Verify unattended Git read and push identity, model access and the required browser or Simulator in the actual login context before a live trial. The runtime probe does not check these.
3. Rehearse [resident lifecycle](06-resident-goal-sequences.md) with a separate evidence-only grant and 0 workers after explicit authorization. Test a synthetic goal before using any project grant. Confirm disconnect, duplicate wake, stop, expiry and unload. A per-user agent depends on the logged-in session. Sleep, logout and reboot provide no continuity guarantee.

## Operation after separate approval

1. For a new contract only, select `"execution_dispatch": "resident"` in the trusted private execution profile before loading the console. Omission or `direct` retains the existing behavior. Planning stays on the console. Project registration alone grants no execution. Never switch an active job.
2. Approve the exact displayed draft, paths, limits and inherited changes through the existing console. Both clocks start at approval. In `awaiting_resident`, copy the displayed `console_goal` object into the private resident configuration. It binds profile, goal ID, claim and cancellation scope including the approved revision and deadlines. The wait consumes time and blocks a second goal in that project.
3. Only under a separate resident grant, supply a unique ID, actual authorization reference and explicit lifetime of 1–3600 seconds, enable the private configuration and use the existing `resident_service.py activate` with its operator reference. Both goal deadlines must fit the resident lifetime. Mixing work items, sequences or evidence-only monitoring is rejected. The grant cannot approve a goal, add cycles or extend the waiting period.
4. Only with installation and execution approval, use the existing `launch-agent` operation for the exact per-user destination and manage loading and unloading separately. RunAtLoad and StartInterval of 60 seconds can wake the supervisor. A wake may consume remaining time. Stop and unload after the authorized window.

## Ownership and recovery

The console rechecks both original deadlines after baseline verification, before writing execution inputs, before switching branches and at allocation. Generated policies and projects require the original console scope. A partial handoff cannot start a new Work Item through standalone intake or create an independent W1 run. Resident allocation requires the admitted process and the recorded goal claim. If a deadline passes after a command starts, inspect any resulting changes and preserve the evidence.

The resident journals admission under the goal and stop locks before starting the existing detached console process once. The console owns branch creation, Work Item allocation, watchdog, delivery, postflight and review evidence. Only the admitted process can run that job. The resident exits after handoff. Its stopped status says nothing about goal completion. Use the console for results and Human Review.

- **Service stop** prevents further admission. Explicit resume before admission keeps the original deadline and stop history. A consumed grant cannot resume the goal.
- **Goal stop** cancels a pending handoff or requests cooperative termination of the admitted process. A command already admitted may finish. Confirm termination through the normal console proofs. Preserve completed publication and evidence.
- **Missing receipt or ambiguous termination** blocks replay. Inspect the private goal history, process receipt, resident allocation and dispatch records. Never delete journals or reset a claim. Refresh the console to reconcile a waiting expiry or interrupted stop. An expired approval cannot be reused.

Synthetic tests in `tests/test_console_resident.py` and `tests/test_console_stop_process.py` cover ownership, runtime checks, expiry, competing grants, lost receipts and actual detached process cancellation with fixture providers. They do not demonstrate live launchd operation, uninterrupted service, OS isolation or task correctness.

<!-- document-language: ko -->
# 한국어 번역

# 승인된 콘솔 목표 하나를 위한 Mac Local Runner

**기본값은 비활성이다.** 운영자가 초안 작성 전에 상주 경로를 명시적으로 선택할 때만 [콘솔](08-goal-development-console.md)의 직접 실행 경로가 바뀐다. 기존 승인은 변경할 필요가 없다. 배포, 활성화, 대상 실행, 병합은 각 작업에 맞는 사용자 승인이 필요하다. 이 기능은 W5 또는 프로젝트 간 공유 한도를 구현하지 않는다.

## 실행 전 준비

1. 사용할 컨트롤러에서 예정된 인터프리터로 `python -B tools/console_resident.py`를 실행한다. 부모와 격리된 자식의 단조 시계를 비교하고 인터프리터, 버전, PATH 해시를 출력한다. 승인 원장은 열지 않는다. 이 경로는 macOS에서 Python 3.10 이상이 필요하다. 콘솔, 활성화, 감독기, 실행에 같은 인터프리터, 버전, PATH를 사용한다. 해시만으로는 도구의 내용까지 증명할 수 없다.
2. [예시](../projects/console-resident.example.json)는 비활성으로 유지한다. 향후 비공개 설정은 Git에서 무시하는 `projects/.local/` 아래 별도 파일에 둔다. plist, 추적 파일, 운영자 승인 참조에 인증 정보를 넣지 않는다. 실제 시험 전에 로그인 환경에서 무인 Git 읽기와 푸시 계정, 모델 접근, 필요한 브라우저 또는 시뮬레이터를 확인한다. 런타임 검사는 이 항목을 확인하지 않는다.
3. 명시적 승인 후 별도 근거 감시 전용 승인으로 작업자 0명의 [상주 서비스 생명주기](06-resident-goal-sequences.md)를 시험한다. 프로젝트 승인 사용 전에 합성 목표로 시험한다. 연결 해제, 중복 기동, 중지, 만료, 등록 해제를 확인한다. 사용자별 에이전트는 로그인 세션에 의존한다. 잠자기, 로그아웃, 재부팅 중 연속 실행을 보장하지 않는다.

## 별도 승인 후 운영

1. 새 계약에 한해 콘솔을 불러오기 전에 신뢰하는 비공개 실행 프로필에 `"execution_dispatch": "resident"`를 지정한다. 생략하거나 `direct`를 지정하면 기존 동작을 유지한다. 계획 작성은 콘솔이 맡는다. 프로젝트 등록만으로는 실행 권한이 생기지 않는다. 실행 중인 작업의 경로를 전환하지 않는다.
2. 기존 콘솔에서 표시한 정확한 초안, 경로, 한도와 기존 변경 포함 여부를 승인한다. 승인 시 두 시계가 시작된다. `awaiting_resident` 상태에서 표시된 `console_goal` 객체를 비공개 상주 설정에 복사한다. 프로필, 목표 ID, 실행 식별자와 승인 버전 및 두 마감을 포함한 중지 범위를 연결한다. 대기도 시간을 소모하며 같은 프로젝트의 두 번째 목표를 차단한다.
3. 별도 상주 실행 승인이 있을 때에만 고유 ID, 실제 승인 참조와 1–3600초의 명시적 실행 시간을 지정하고 비공개 설정을 활성화한 뒤 기존 `resident_service.py activate`에 운영자 승인 참조를 제공한다. 목표의 두 마감 모두 상주 실행 시간 안에 들어야 한다. 작업 항목, 순차 목표, 근거 전용 감시와 섞을 수 없다. 상주 승인으로 목표를 승인하거나 수정 횟수를 추가하거나 대기 시간을 연장할 수 없다.
4. 설치와 실행 승인이 있을 때에만 기존 `launch-agent` 작업으로 정확한 사용자별 경로에 파일을 쓰고 로드 및 해제를 별도로 관리한다. RunAtLoad와 60초 간격의 StartInterval로 감독기가 기동할 수 있다. 기동 대기도 남은 시간을 소모할 수 있다. 승인된 시간 이후 중지하고 등록을 해제한다.

## 실행 책임과 복구

콘솔은 기준 버전 확인 후, 실행 입력 기록 전, 브랜치 전환 전과 할당 시 원래 두 마감을 다시 확인한다. 생성된 정책과 프로젝트에는 원래 콘솔 실행 범위가 필요하다. 인계 중단 후 독립 접수로 새 작업 항목을 시작하거나 별도 W1 실행을 만들 수 없다. 상주 경로의 할당은 인수한 프로세스와 기록된 목표 실행 식별자를 요구한다. 명령 시작 후 기한이 지나면 결과 변경을 점검하고 근거를 보존한다.

상주 실행기는 목표와 중지 잠금을 잡고 인수를 기록한 뒤 기존 콘솔의 독립 프로세스를 한 번 시작한다. 콘솔이 브랜치 생성, 작업 항목 할당, 감시기, 전달, 사후 검증과 검토 근거를 담당한다. 인수한 프로세스만 해당 작업을 실행할 수 있다. 상주 실행기는 인계 후 종료한다. 상주 실행기의 중지 상태만으로 목표 완료를 판단할 수 없다. 결과와 사용자 검토는 콘솔에서 확인한다.

- **서비스 중지**는 추가 인수를 막는다. 인수 전 명시적으로 재개해도 원래 마감과 중지 이력을 유지한다. 이미 사용한 승인으로 목표를 다시 시작할 수 없다.
- **목표 중지**는 대기 중인 인계를 취소하거나 인수한 프로세스에 협력 중지를 요청한다. 이미 시작한 명령은 끝날 수 있다. 기존 콘솔 근거로 종료를 확인한다. 완료된 게시와 근거를 보존한다.
- **실행 기록 누락이나 불확실한 종료**는 재실행을 차단한다. 비공개 목표 이력, 프로세스 기록, 상주 할당 및 인수 기록을 점검한다. 원장을 지우거나 실행 식별자를 초기화하지 않는다. 대기 만료나 중간에 끊긴 중지 처리는 콘솔을 새로 고쳐 확인한다. 만료된 승인은 다시 사용할 수 없다.

`tests/test_console_resident.py`와 `tests/test_console_stop_process.py`의 합성 검사는 실행 주체, 런타임 검사, 만료, 경쟁 승인, 기록 누락과 모의 제공자를 사용한 실제 독립 프로세스 중지를 검증한다. 실제 launchd 동작, 무중단 서비스, 운영체제 격리나 과제의 정확성은 입증하지 않는다.
