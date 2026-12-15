<!-- document-language: en -->
# Shared allocation journal

## M3.1 · Identity

[W5](../contracts/dev-workflow/W5-parallel-development.md) planning follows the owner's M2 acceptance. The owner approved inactive M3.1 and M3.2 helpers on 2026-12-16. No launcher imports this module. Existing W1–W3 grants, deadlines, journals and evidence remain in place. Parallel dispatch, new limits and service activation remain unapproved.

- Only a trusted operator may provision a new private directory outside the complete checkout inventory. Keep the returned `Root` pin in trusted configuration outside the directory. Every controller copy must use exactly that pin. Never initialize from a request, retry, missing pin or failed read.
- Supply `Binding` from already verified approval inputs. Use stable per-task allocation and original grant references, project-scoped task and incident names, plan identity and SHA-256 digests of request, scope, baseline, controller, policy and limits. A grant reference identifies one approved allocation within a parent grant. Bind the allowed aliases in advance. Keep session, attempt, branch and checkout observations in the existing subordinate records. Copies and path names cannot issue new identifiers.
- `Root.bind` returns the original allocation for an exact match. Changed inputs, reused allocations or grants, conflicting tasks or aliases and unknown incidents fail. The exclusive nonblocking directory lock protects a hash chain. Each entry is durable before its head advances. On contention leave the attempt uncharged. On partial writes, missing records or changed storage preserve everything for operator reconciliation.
- Run `python -B -m unittest discover -s tests -p test_shared_journal.py` for synthetic identity, drift, loss, interruption and contention tests. Storage assumes a cooperating local filesystem and trusted writers. Hashes detect inconsistency but cannot authenticate a person, prevent privileged replacement or detect a coherent rollback of all records. Reads scan the full journal. Reconcile old controllers and active grants before any future activation.

<!-- document-language: ko -->
# 한국어 번역

# 공유 할당 저널

## M3.1 · 식별

사용자가 M2 완료를 수락한 후 [W5](../contracts/dev-workflow/W5-parallel-development.md)를 준비합니다. 2026-12-16에 사용자가 비활성 M3.1 및 M3.2 보조 기능을 승인했습니다. 이 모듈을 가져오는 실행 경로는 없습니다. 기존 W1–W3 승인, 마감, 저널과 증빙을 유지합니다. 병렬 실행, 신규 한도와 서비스 활성화는 승인되지 않았습니다.

- 신뢰된 운영자만 전체 작업 사본 목록과 겹치지 않는 새 비공개 디렉터리를 구성할 수 있습니다. 반환된 `Root` 식별 정보를 이 디렉터리 외부의 신뢰된 설정에 보관합니다. 모든 컨트롤러 사본이 같은 식별 정보를 사용해야 합니다. 요청, 재시도, 식별 정보 누락이나 읽기 실패를 이유로 초기화하지 않습니다.
- 이미 검증된 승인 입력으로 `Binding`을 구성합니다. 작업별 고정 할당 및 최초 승인 참조, 프로젝트별 작업과 사건 이름, 계획 식별자, 요청·범위·기준·컨트롤러·정책·한도의 SHA-256 해시를 사용합니다. 승인 참조는 상위 승인 내의 개별 할당 하나를 식별합니다. 허용 별칭은 미리 연결합니다. 세션, 시도, 브랜치와 작업 사본 정보는 기존 하위 기록에 둡니다. 사본과 경로 이름으로 새 식별자를 발급할 수 없습니다.
- `Root.bind`는 정확히 일치하면 원래 할당을 반환합니다. 입력 변경, 할당이나 승인 재사용, 작업·별칭 충돌과 미등록 사건은 거부합니다. 대기 없는 배타적 디렉터리 잠금으로 해시 체인을 보호합니다. 각 항목을 영속화한 뒤 최신 위치를 갱신합니다. 경합 시 해당 시도는 차감하지 않습니다. 부분 쓰기, 기록 유실이나 저장소 변경 시 모두 보존하고 운영자가 대조합니다.
- `python -B -m unittest discover -s tests -p test_shared_journal.py`로 식별, 변경, 유실, 중단과 경합을 모의 시험합니다. 저장소는 협조적 로컬 파일 시스템과 신뢰된 기록 주체를 전제합니다. 해시로 불일치를 감지할 수 있으나 사용자 인증, 권한 있는 주체의 교체 방지나 전체 기록의 일관된 과거 복원 감지는 할 수 없습니다. 조회 시 전체 저널을 검사합니다. 향후 활성화 전에 기존 컨트롤러와 진행 중인 승인을 대조합니다.
