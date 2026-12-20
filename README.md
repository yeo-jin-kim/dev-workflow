<!-- document-language: en -->
# dev-workflow

Keep verification paths and internal IDs in the private report. Link tracked documents to repository files or public references. Branch delivery checks added documentation before validation and publication, including incomplete work. Findings use the existing repair allowance.

[M6 preflight](docs/16-pilot-preflight.md) binds registry access to the operator or one project. An inactive version 2 option checks a separately approved pair of direct deliveries against the shared journal. Isolated tests use synthetic workers. Existing grants, version 1 limits and service state remain unchanged. Real parallel execution requires separate approval.

[M5 recovery](docs/15-crash-recovery.md) links managed admission, process ownership, publication and completion proof. Synthetic crash tests verify that ambiguous delivery cannot be replayed or accepted. The original charges and 1 managed slot remain reserved. No operating service or external session is enabled.

[M4 integration](docs/14-dependencies-integration.md) checks delivery, code ancestry, exact human decisions and resource leases. A separately approved Work Item combines pinned revisions in an isolated checkout and repeats regression, interaction checks, project validation, CI and review. Tests cover stale refs and clean merges with broken behavior. No target merge, deployment or parallel AI execution is enabled.

[M3.4 synthetic overlap](docs/13-shared-journal.md) exercises 2 supervised workers in temporary Git checkouts. Tests cover contention, sibling failure, stop and loss of termination evidence. Only verified fixture processes can return slots. All charges remain spent. Managed dispatch stays at 1 slot. No AI workers or operating services are enabled.

[M3.3 admission recovery](docs/13-shared-journal.md) keeps an approved console request out of the running phase until it obtains capacity. Isolated tests cover slot loss, interrupted admission and stop recovery. Missing or conflicting proof blocks automatic recovery. No retry, refund or slot release is enabled.

[M3.3 dispatch checks](docs/13-shared-journal.md) connect existing launchers to a single pinned reservation in isolated fixtures. Tests cover parent receipts, stop, expiry and rejected retries. Configuration is absent by default. Existing grants and limits stay in force. Parallel workers and operating services remain outside this stage.

[M3.2 reservations](docs/13-shared-journal.md) account for shared seconds, cycles, slots and resources under the journal lock. Synthetic tests cover races, expiry, cancellation and interrupted writes. No dispatch or live limits are enabled.

[M3.1 shared identity](docs/13-shared-journal.md) binds approved task aliases across controller copies. Temporary tests cover duplicate grants, drift and journal loss. This stage introduced no launcher or approval changes.

The [stage merge policy](AGENTS.md) authorizes the maintainer to fast-forward verified, policy-preserving controller changes after local checks, independent review and exact-commit push CI. Verify main CI after each stage. Target merges and live operations retain separate approval requirements.

[Mac Local Runner](docs/12-mac-local-runner.md) adds an opt-in handoff for one approved console goal. The original clocks and cycle cap apply through waiting and execution. Synthetic tests cover duplicate admission, stop, recovery, expiry before branch creation and rejection of standalone intake after interrupted setup. The example is disabled. Live service and pilot verification remain pending.

[Walking Story validation](docs/11-validation-adapters.md) covers `7969f0f`. It checks 19 protected inputs before the Simulator probe and requires hashes for the embedded share extension executable and its property list. Type checking, 288 unit tests, lint and 1 Release relaunch test passed. Sharing from another app and Android behavior remain untested. The example stays disabled.

[M2.2 preflight](docs/11-validation-adapters.md) updates two reviewed package hashes for Walking Story main at `62e25c8`. The local Simulator tool probe passed. The delivery example remains disabled. No pilot, service or new allowance is authorized.

[M2.1](docs/11-validation-adapters.md) keeps Chrome mandatory for browser profiles and adds a pinned iOS Simulator adapter. Synthetic delivery passed. [Walking Story CI](https://github.com/yeo-jin-kim/walking-story/actions/runs/49432239853) passed on 2855487, including Release Simulator UI. Local CoreSimulator was unavailable during M2.1. Activation is disabled.

[W4/W5 architecture baseline and draft contracts](docs/09-w4-w5-baseline.md) · [M1 registration](docs/10-project-registration.md) is available for dry preparation. Mobile delivery and parallel execution remain disabled.

Independent local development orchestration. Target repositories do not import
or depend on this repository. Python 3.9+ on macOS/Linux; standard library only.

## Usage

Run from this repository (the script resolves defaults from its own location):

```sh
python3 tools/development_loop.py status --project projects/cora.json
python3 tools/development_loop.py run --project projects/cora.json --max-cycles 3 --total-seconds 1800
python3 -m unittest discover -s tests -q
```

`run` invokes the installed/authenticated Codex CLI and executes trusted contract
checks in the target checkout. Default model settings are preserved. The project files still point to historical F1; F1 has since completed and merged.
Select an explicit new authorized contract/isolated target before a new run; the
example command is not a newly selected goal. `pilot.json` is historical.

## Layout

- `tools/`: project-independent runner.
- `schemas/`: worker/reviewer output contracts.
- `projects/`: target root and project-specific policy/decision references.
- `contracts/<project>/`: approved goal, scope, checks, acceptance criteria.
- `.local/runs/`: durable state, subprocess logs, check and review results (ignored).
- `.local/archive/`: original historical run artifacts and migration checksums (ignored).
- `docs/implementation.md`: behavior, verification and remaining limitations.

Project root paths are relative to this repository unless absolute. Check command
arguments run relative to the target root. The project policy and decision paths
are target-relative. Add another project configuration/contract without importing
its source code into the controller. A contract cannot redefine the mandatory
`documentation_sync` review criterion. Missing/failed evidence blocks completion.

The worker uses the target as its workspace-write root; the separate reviewer
uses read-only mode. Schemas, contracts and output files are controller-owned.
Locks cover target identity across milestone runs. Target/controller trees must
be disjoint, and state must remain external. Reusing state after target or
controller changes is rejected; start a new state directory. Human decisions
remain pending until explicitly resolved in a new contract/state directory.

## Boundaries and limitations

This is path/ownership separation plus CLI workspace sandboxing, not a proof of
OS-level isolation. Local checks execute with the controller user's permissions;
use trusted checks. Protect the controller from target scripts, symlink attacks,
and arbitrary external commands with stronger OS/CI isolation before unattended
operation. Target code cannot legitimately edit contracts, controller or logs.
The legacy runner has per-invocation limits; the opt-in W1 runner persists
cumulative deadlines/cycles. Monetary budgets, installed background scheduling, notifications, next-goal
selection are not implemented. A local human-retest console is implemented below; merge authorization remains an explicit operator action. W2 adds bounded
owner-approved queue dispatch; its workflow and limits are described below.
No target merge/deploy is automatically authorized. W1 publication is limited
to the explicitly configured task repository/branch and reviewed task files.

The preserved archive is historical: original state files contain old absolute
paths. Do not resume them or rewrite their evidence. See migration.json.

## CoRA F1 history and current next milestone

F1 completed synthetic verification and merged in
[CoRA PR #1](https://github.com/yeo-jin-kim/cora/pull/1) to
`codex/workflow-foundation` (`fe4aac5`). Parent intervention supplied browser,
review/publication handoffs and a CI prerequisite fix; this was not a fully
unattended run. Its contracts and run histories remain preserved.

W1 revision 2 has an **opt-in verified implementation: 18/18 scenarios, 63 tests and all 12 final independent-review criteria passed**:
[task contract](contracts/dev-workflow/W1-reviewable-delivery.md),
[design and status](docs/01-reviewable-delivery-design.md).
`tools/delivery_loop.py` adds actual Chrome execution, version-bound evidence,
durable repair/review, dedicated-branch commit/push, exact-head push CI and a
versioned merge-decision report. No PR is created and target merge remains an
explicit owner action. The legacy runner and its historical states are unchanged.

```sh
python3 tools/delivery_loop.py run --project projects/cora-w1-pilot-v2.json --state-dir /ABSOLUTE/EXTERNAL/RUN --max-cycles 3 --total-seconds 3600
python3 tools/delivery_loop.py status --project projects/cora-w1-pilot-v2.json --state-dir /ABSOLUTE/EXTERNAL/RUN
```

The shown invocation is historical: its three-cycle allowance is exhausted.
Do not use another state directory to replenish it. The owner subsequently authorized one additional 30-minute/three-cycle trial;
that allowance is also exhausted without live acceptance. A further real pilot
needs explicit owner budget authorization. The linked v2 pilot config preserves the
original failed trial and its cumulative budget (see the implementation record). It is opt-in and host-specific (existing Chrome and CoRA Python
test environment). Use the implementation checkout described in the design.
Do not run against the original/dirty checkout or the controller itself. `status`
reports a historical snapshot; `run` rechecks current inputs/remote state, honors
persisted cumulative limits and refuses pending decisions. Browser, reviewer or
GitHub capability failures remain incomplete with actionable evidence; no manual
result-copy shortcut qualifies as unattended success. New dependencies are not
installed by the runner. Live-pilot/final-review results are recorded in
`docs/implementation.md`; do not infer completion from code presence.

## Delivery publication policy

The owner requests commit/push after each delivery. The maintaining parent
performs finalization after checking results. Incomplete milestones are pushed
to dedicated branches with their failed/missing gates stated, never merged or
reported accepted merely because they were published. Private .local logs stay
excluded; implementation workers do not push during their runs.

F1 synthetic evidence verification is available through `tools/evaluate_f1.py`.
It checks protected definitions, recorded source fingerprints and actual browser
results; see `docs/implementation.md`. Evidence completion does not bypass the
independent review gate.


The owner approved a further bounded 60-minute/five-cycle actual trial, recorded
in `projects/cora-w1-approved-trial-60m.json`. Its first review hit a phase cap;
the recovery profile preserves the same deadline/consumed cycles and guarded
missing-review evidence. This does not automatically renew either trial's budget.
The recovery reached `ready_for_merge_approval` at CoRA `81b1e21`, using two cumulative cycles with the original deadline. Its actual checks, Chrome, independent review, automatic commit/push, exact-head push CI and report passed; no PR or merge. Bootstrap repairs and prior failures remain recorded in the implementation record.

The bounded recovery milestone passed final W1 evaluation and independent audit.
It remains a constrained browser/kernel pilot, not general semantic or full UI
certification. Dedicated branches are pushed; actual merging is owner-gated.

## W2 approved task queue

`tools/approved_queue.py` drains an explicitly owner-approved W1 task queue in
order, with dependency checks, separate worktrees/heads, durable queue/repository
reservation caps and a fixed execution window. It keeps W1 checks, independent
review, actual browser, exact-head push CI and branch/report delivery. Each merge
still needs owner authorization. See [design and operator workflow](docs/02-approved-queue-design.md)
and the deliberately unconfigured [example](queues/example.json).

Approval receipts bind exact queue/project/contract/authority files and clean
target HEAD/content/branch plus observed remote base. `run` never
automatically approves a proposal. Repeat runs reconcile complete receipts but
stop ambiguous interrupted dispatch instead of replaying it. Reservations are
conservative, never refunded; separately approved queues do not share a monetary
or rolling daily meter. This is a foreground bounded drain, not an installed
background scheduler. No new CoRA work is selected or authorized by the example.

W2 handoff freshness is a timestamped remote observation. Cooperative local locks
cover engine/verification/checkpoints; external writers and future remote changes
are not locked. Revalidate exact refs before any owner-authorized merge.

W2 implementation validation: **94 tests passed**, including 31 queue cases;
independent final source review passed all eight criteria. No live queue approval,
background scheduler or merge was created as part of implementation.


## Documentation languages

All human-readable Markdown documents use a complete English version first,
followed by the complete Korean translation. Update both in the same change.
Commands, identifiers and machine-readable evidence retain their original values.
JSON contracts/schemas and immutable historical run artifacts are not duplicated
or rewritten. Future merge-decision Markdown reports follow the same language
order and quote original machine fields explicitly as evidence.

---


## Review-file repair intake

`tools/review_intake.py` accepts one explicitly selected private review export and
uses a trusted enabled policy to prepare/start one bounded W2→W1 repair. It pins
reviewed commit/source, preserves original bytes, refuses duplicates/drift/state
loss and ends at human retest. Existing independent review/browser/CI gates stay.
Examples are disabled; a project-specific trusted real-data replay check is required.
No watcher, active policy or new CoRA repair was installed. See
[guide](docs/03-review-json-intake.md).

## Data quality trials — 2026-11-12

An explicit copy-only data quality pipeline is available; see [the guide](docs/data-quality-workflow.md). It detects, optionally invokes fixed-scope W1 code repair, tests isolated graph changes and stops for owner review; source ambiguity blocks repair. No scheduler or original graph application is enabled.

## Review request intake — 2026-11-15

Review pages can submit changes_requested directly to an opt-in local intake with session token, Host/Origin checks, durable deduplication, status/result links and fixed copy-only repair contracts. See [the guide](docs/data-quality-workflow.md); generic code editing and production application are not enabled by browser notes.

## Recall-centered repair review — 2026-11-15

Submit review feedback from the existing CoRA Real-data Recall page. The quality page is a readable result/diagnostic view; source-thread IDs are details. Answer issues outside the configured removal contract are saved for scope review, never executed as removals. See docs/data-quality-workflow.md.


## Review transport correction — 2026-11-15

Real Recall traces can exceed the previous 256 KiB intake limit. Both optional relay and external intake now accept bounded JSON requests up to 8 MiB, preserving the complete review record. Relay failures return JSON; the UI reports non-JSON service responses without discarding the current judgment. Scope, authorization and original-graph restrictions are unchanged. Regression checks cover a 300 KB synthetic review and JSON relay rejection; these do not establish model answer accuracy.


## Answer/retrieval development contract — 2026-11-15

Added `contracts/cora/recall-answer-repair.json` with its bilingual guide and disabled `projects/cora-recall-answer-{repair,intake}.example.json` configuration templates. It uses the existing private review intake and W2/W1 code-development pipeline, distinct from fixed graph removal. Criteria require exact-baseline reproduction, justified expected behavior, synthetic baseline failure/candidate pass, negative neighbors, original-case before/after replay, independent review, documentation, human retest and exact-head CI. The Me omission report does not itself establish that Me belongs in the answer.

`execution_limits` freeze 3600 seconds/five cycles; both review-policy loading and direct W1 initialization reject excess before new state. Historical contracts without these fields retain prior behavior. Replay binding now includes conversation metadata. This delivery adds a contract and executable guard behavior, not a live CoRA repair: web answer reports still stage for scope review, disabled examples do not dispatch, and a concrete pinned real-data replay adapter remains required. Existing requests, mixed-node policy, prior budgets and original graphs are untouched. See `contracts/cora/recall-answer-repair.md`.


## Web answer-development dispatch — 2026-11-18

`quality_workflow.py serve --answer-policy projects/.local/answer-policy.json` optionally enables answer/retrieval dispatch alongside the unchanged fixed mixed-node policy. The additional policy must pass `review_intake.policy_inputs` and name `cora-recall-answer-repair-v1`. It is pinned separately, so enabling the route does not alter the old removal policy hash, authorize old staged reports or renew their budgets. New completed, clean/version-bound reports are dispatched through `answer_dispatch.py` to the existing W2/W1 engine in an operator-provisioned isolated checkout. The web caller cannot choose commands, paths or budget. Duplicate case identity ignores export/transport/response IDs and preserves the original deadline even after another export; changed authority requires a decision.

The dispatcher first invokes a trusted replay through `review_replay_gate.py`, pins that private baseline observation into the task, then prepares/runs the frozen development contract. `cora_review_replay.py` launches CoRA's native copy-only replay command from the target checkout, wraps source/review bindings and imports no target package. The outer execution deadline includes preflight/replay and terminates the process group on timeout; internal W1 cycles remain capped at five. Interrupted jobs are not automatically restarted. Stable graph content is checked when exported. Missing history or verified local-model identity blocks rather than changing settings or claiming correction.

Status and the private feedback page show development state. Only a successfully reviewed W1 candidate with a bound replay for its accepted digest exposes an after-answer; the original reviewed answer and reason remain visible. Human retest, semantic ambiguity, merge and production installation remain separate decisions. The browser retains review state; refreshing does not turn an old record into current authorization. A replay observation alone is not semantic acceptance. Current integration tests use synthetic worker/browser/CI fixtures; a real-data native replay probe is separate from an actual autonomous repair. No actual coding worker or original graph modification was started in this integration delivery.


## Stale-answer revalidation and bounded continuation — 2026-11-19

Answer policy may explicitly enable `allow_stale_revalidation` with a pinned `revalidation_binding` plan under ignored `.local/`. The plan fingerprint joins policy authority. The original review is retained; trusted native replay must match its snapshot, sequence and the plan's semantic graph digest. It emits a separate current context/response, which inherits the reported issue but is not a new human judgment. Current source is checked before W1 preparation. LLM-enabled requests remain LLM-enabled with explicit provider/model settings; absent historical identity is disclosed, not invented. Model identity is configuration/file metadata, not full weight attestation. The worker must establish whether the issue persists before changing code.

`tools/continue_answer_request.py --review REVIEW_FOLDER --policy QUALITY_POLICY --answer-policy ANSWER_POLICY --request REQUEST_ID --authorization OWNER_REFERENCE` explicitly continues only a stopped preflight with no W1 preparation/dispatch. It preserves the old failure and links a child request, subtracts previous execution time from the original 3600-second allowance, and reuses the same child on repeats. Already dispatched work requires its existing cumulative state; this command cannot reset it. The separate five-cycle ceiling remains unchanged. No automatic renewal or production merge is authorized. The web status/receipt follows the linked continuation and displays current replay and actual worker phases.

Validation includes stale-source refresh through synthetic W2/W1, immutable original review, trusted binding, and continuation allowance/idempotency/refusal after dispatch. Final full controller suite: 151 passed in 139.071 seconds; live worker outcomes are reported separately. Synthetic worker fixtures do not prove a real answer correction.


## Publication-audit sequencing clarification — 2026-11-19

A live answer-repair trial reproduced the original omission and produced a candidate whose real-data answer includes the evidenced owner. The candidate passed 537 controller-run tests, copy-only replay and the browser harness, but was not semantically accepted or published. Publication safety first identified newly added private absolute evidence links; those were redacted without changing original evidence. A second audit confused uncommitted WIP publication with semantic acceptance/merge authorization. The candidate and both rejection records remain private; no allowance was renewed. One operator documentation correction used the same W1 state and counted as the second cycle. This trial is not a fully autonomous successful repair.

The publication-audit prompt now explicitly describes its position before commit/CI and the existing trusted authorization to publish an UNACCEPTED dedicated branch. Pending CI, independent semantic review, human retest and withheld merge do not themselves indicate unsafe publication. Actual privacy/scope findings still block, and a passing safety audit still grants no semantic acceptance. This clarification has not yet been validated by another live reviewer. Focused delivery tests: 48 passed in 68.517 seconds. These mechanical tests do not prove model adherence.

## Development review handoff — 2026-11-26

The external controller now provides `tools/handoff_server.py`, a loopback console
for queued request progress and revision-bound before/after comparisons. It shows
the captured question, correction reason, original/candidate answers, returned
graph subsets, claims, paths and evidence. Graph layouts are presentation only;
missing candidate evidence is displayed explicitly. Existing queue/runner state
is polled every three seconds without dispatching or replenishing its allowance.

Successful answer dispatch automatically registers a private immutable handoff
from the verified publication report and matching replay. The report must pass
independent review and exact-head/base CI; replay request, source digest, snapshot
and available graph-content identity must match. Changed artifacts invalidate the
handoff. Browser retest notes are version-bound and append-only, with a latest-note
projection. They are local unauthenticated notes, not merge authority.

`tools/delivery_handoff.py merge` is an explicit operator action, requiring a
passing retest, an owner authorization reference and trusted check argv arrays.
It requires a clean target checkout, matching repository and exact local/remote
base and remote candidate. It merges the recorded commit, checks tree equality,
runs post-merge checks (600 seconds each, 3600 seconds overall), checks for dirty
or moved revisions, then uses an ordinary non-force push. A failed or interrupted
merge attempt remains recorded and cannot silently restart. Failed checks preserve
the local merge for inspection and do not push; recovery is an operator decision.
The web server exposes no merge, command execution or worker restart endpoint.

An owner may preserve explicit required/forbidden claim IDs after a passing retest.
Cases and data bindings remain private. Future matching candidate replay is checked
against these assertions before handoff; different requests/snapshots are explicitly
not applicable. The standalone regression command executes a trusted replay in a
fresh external folder and verifies source/request/data identity and assertions.
Cases are not an automatically generated gold answer or general accuracy proof.
Read-only `inspect` records Git ancestry for work already merged outside this helper;
it does not invent a new approval or rewrite the historical delivery report.

```sh
python3 tools/handoff_server.py --port 8780
python3 tools/delivery_handoff.py register --report REPORT.json --review REVIEW.json --observation REPLAY.json
python3 tools/delivery_handoff.py inspect --packet PACKET.json --target TARGET_CHECKOUT
python3 tools/delivery_handoff.py retest --packet PACKET.json --decision pass --reason 'What was tested'
python3 tools/delivery_handoff.py preserve --packet PACKET.json --required claim:STATE_ID
python3 tools/delivery_handoff.py merge --packet PACKET.json --target TARGET_CHECKOUT --approval projects/.local/merge-approvals/PACKET_ID.json
python3 tools/delivery_handoff.py regression --case CASE.json --target TARGET_CHECKOUT --command TRUSTED_REPLAY_ARGV.json --expected-head CURRENT_FULL_SHA --output .local/NEW_REGRESSION
```

All packet/report/review/replay paths must remain under controller `.local/`.
The checks file contains JSON arrays of argv arrays; the replay file contains one
argv array with `{output}` for fresh artifacts and must write `review-replay.json`.
No shell command text is accepted from browser notes. Source/review/CI checks still
belong to the existing bounded runner. This adds neither a background scheduler,
monetary metering nor arbitrary next-goal selection. No CoRA code or original data
is changed by this delivery. Private evidence is accessible to the local user;
this is loopback/session protection, not multi-user authentication or OS isolation.
The console covers answer-repair handoffs; domain graph repair retains its existing
copy-only results and separate apply policy. Preserve that boundary.

### Trust and validation details

Registration reuses the replay gate's complete observation validator, including
the exact selected-record bytes, response query/settings, trace and graph version.
It also checks the immutable report identity against controller state, raw
source-bound check/review receipts and the pinned project/contract criteria and CI
gates, including browser evidence when configured. The same proof files are pinned
in the handoff. A freely constructed success-shaped JSON is insufficient.

The operator first records an actual owner decision with `authorize`; this writes
an immutable, revision/target/check-bound approval under trusted `projects/.local/`.
`merge` consumes that file, not arbitrary authorization prose, and rechecks the
controller and protected task inputs before changing the target. It is operator
attestation, not authentication of the human: review text and web notes cannot
create it, and operators must not invent owner approval. Git calls have a 60-second
timeout; post-merge checks retain their per-check and cumulative limits.

```sh
python3 tools/delivery_handoff.py authorize --packet PACKET.json --target TARGET_CHECKOUT --reference 'Actual owner decision reference' --checks TRUSTED_CHECKS.json
python3 tools/delivery_handoff.py merge --packet PACKET.json --target TARGET_CHECKOUT --approval projects/.local/merge-approvals/PACKET_ID.json
```

Regression cases intentionally run on future revisions rather than requiring the
origin commit forever. Their origin SHA/digest is preserved, while each fresh run
requires `--expected-head CURRENT_FULL_SHA`, a clean checkout, unchanged source,
exact review bytes and a traced replay. Trusted replay argv must include both
`{review}` and `{output}`. Current-source identity is checked against the fresh
observation, not substituted with the old case's source identity.

Optional `handoff_console_url` in the trusted quality intake policy supplies the
loopback console origin. The existing feedback page links to it; its relative
result URL remains compatible with the CoRA relay. The disabled example includes
this option. This delivery does not renew old execution grants or replace their
policies. Start an explicitly configured intake for a new authorized scope.

`register --historical-only` imports a past comparison without granting retest,
regression-case acceptance or merge authority. It records any raw-proof failure
and remains read-only even when Git shows the source was merged. The live EMNLP
comparison uses this mode: its historical browser harness no longer matches the
recorded file inventory. No historical report/evidence or acceptance was rewritten.

### Delivery validation — 2026-11-26

Implemented candidate. Final local suite: **165 tests passed in 129.383 seconds**;
13 focused handoff tests cover real disposable Git merges/pushes, failed-check
push prevention, changed revisions/approvals, replay faults and HTTP boundaries.
Live CUA checks rendered the actual captured EMNLP comparison; a separately labeled
synthetic browser fixture verified saving a test, selecting/preserving a regression
assertion and restoring it after reload. This is not a new real-data repair run.
Independent re-review confirmed the initial binding/authority findings fixed;
the final focused review passed after rejecting symlinked replay evidence.
The added push CI workflow repeats the suite on the published revision.
No CoRA implementation, original graph or prior execution grant was changed.

Remote CI uses Ubuntu 22.04 for Python 3.9. The initial Ubuntu 26.04 image
could not install Python 3.9 and never ran tests; its failed run is preserved.
Only the runner image was pinned; the complete test command remains unchanged.

## Automatic quality improvement protocol — experimental

`tools/quality_improvement.py` adds bounded reproduction, causal diagnosis, repair,
fixed-case evaluation and separate review. Review feedback is automatically passed
to another attempt; regression, hidden failures, two non-accepted attempts and owner
boundaries are preserved. Successful candidates stop at human retest, without automatic
publication or merge. Stable episode IDs retain cumulative limits and interrupted runs.

The CoRA evaluator adapter combines frozen synthetic labels with real-source runtime
checks; runtime success is not semantic accuracy. The installed agent adapter uses
separate read-only diagnosis/review and bounded writable repair. It preserves default
model settings. The disabled example policy and topic contract need trusted local
paths, protected inputs and an actual scope/budget reference before live execution.
No scheduler or current-model repair was activated. Current captured CoRA results
were ingested: 30 sources, 17 with failures, still not proven causal diagnoses or gold.
See [protocol and operating instructions](docs/quality-improvement-protocol.md).


Prior step inputs, logs and result files are hashed and rechecked before later phases and human retest; changed evidence invalidates the candidate.


### Live experiment timeout configuration — 2026-11-26

Per-step limits may be configured up to 3600 seconds. Each command is still capped by the remaining cumulative episode deadline; this does not renew time or repair cycles. This permits pinned 30-source evaluations to complete within the owner-approved 60-minute experiment.


### Unattended topic experiment — 2026-11-26

A live owner-authorized experiment ran on an isolated CoRA worktree at `fc832b79a15c3149e23ae2bae7cd1280079848aa`, with a cumulative 60-minute / 5-cycle limit. The frozen 8 gold cases and 30 real sources produced 20 passes and 18 failures. Real-source errors were 8 activity-name citation failures, 7 source-grounding failures and 2 identity citation failures. Real-source runtime passes do not establish semantic accuracy.

The installed agent completed a separate read-only diagnosis and requested an owner decision about customer-work canonical names: both the longer source expression and the protected shorter expected name are source-backed, while the design lacks a shared-core naming rule. The episode stopped at `decision_required` before repair, candidate reevaluation or independent candidate review. One diagnostic cycle was consumed; no repair was applied. The original deadline and complete private evidence remain preserved. No target commit, merge, active-pool replacement or original graph modification occurred. An answer to the policy question is not itself a budget renewal.

Validation: controller focused suite 18 passed (16.366s), full suite 183 passed (162.208s); unchanged CoRA baseline 587 passed (20.35s). Timeout-support revision `4d02081ae892a7cd1df8e670c6bb6fdca7c844ba` passed push CI. Private run evidence is stored under ignored `.local/quality-improvement/topic-unattended-20261126/`. This is a reproduced-failure/decision result, not a completed repair or quality acceptance.


### Owner-approved semantic topic evaluation — 2026-11-27

The native CoRA evaluator now reports `semanticVersion: 1` and source-grounded `semanticStatus` (`pass`, `fail`, `needs_review`). The controller uses this verdict rather than diagnostic `exactMatch`; ambiguity maps to `deferred` and cannot satisfy complete acceptance. Semantic fixtures refuse fallback to the old exact-match grade. Evaluation-model completion identities are included in the observed model binding, and the example policy protects the new native semantic evaluator alongside the fixtures and evaluation command.

This is an explicitly owner-approved evaluation-policy revision, not a worker changing labels to pass. The original failed episode, source text and diagnostic expected names remain unchanged. New semantic target descriptors define referent/activity/scope and protected explicit identifiers. A new episode requires fresh frozen expectations; the old terminal state and consumed budget are not reset. The same local model in a separate call is not independent human semantic proof. No automatic merging, graph approval or correction of the previous 17 real-source failures is claimed.


Validation: controller full suite **184 tests passed**; focused quality/adapter suite **19 passed in 17.307s** after the final model-identity binding update. Native CoRA `5540e8f` passed 596 regression tests and all 8 live synthetic semantic cases; the exact-name customer-work diagnostic remained false while the semantic verdict passed. No new unattended 30-source repair episode was run.


### Real-source repair retry outcome — 2026-11-27

A new owner-authorized 60-minute/5-cycle episode froze the semantic fixtures and the same 30 original sources; baseline was 21 pass/17 fail with all 8 synthetic cases passing. The read-only agent stopped with decision requests, treating missing real semantic gold as a blocker to even source-format repair; its pytest attempt also failed because its read-only environment could not create temporary files. Parent supervision selected the already-authorized bounded prompt-format class without changing protected expectations/validators. This intervention does not count as successful unattended operation. Original episode and authority were retained.

Two supervised candidate cycles used the original deadline (three cycles including diagnosis). The first introduced a hobby regression from missing identity `reason`; its evaluation was stopped. The next explicitly specified mandatory fields and passed 602 CoRA regression tests, but its live evaluation completed only four synthetic cases before the cumulative deadline: project failed on an empty identity response, the other three passed. The supervised continuation is `budget_exhausted`. No final same-source candidate comparison, independent candidate review, semantic acceptance or merge occurred; the 17 source failures are not verified fixed. Partial/failed evidence remains under ignored `.local/quality-improvement/topic-runtime-retrial-20261127/`. CoRA experimental candidate `171ab3a` is unaccepted. An additional 30 minutes was requested, not granted at stop; neither deadline nor cycles were reset.


### Approved extension completed without acceptance — 2026-11-27

Owner approval added 30 minutes while retaining five total cycles; consumed authority is now 90 minutes/five cycles. The original episode and each failed/partial attempt remain immutable. Cycle 4 restored the baseline first-call prompt and passed 602 tests/8 synthetic cases, but partial real-source states showed no improvement and preliminary review found a potential identity switch. Cycle 5 added preservation of already-grounded identity values, a separate same-target check, exact field-specific repair feedback and adversarial regression cases.

Final evidence: CoRA `9485160`, **607 tests passed (21.34s)**; **8/8** synthetic semantic cases passed; **30/30** fixed original sources evaluated. Processing-error sources decreased **17 → 13** (38-case operational pass 21 → 25, fail 17 → 13; no case-level processing regressions). Accepted outcomes increased 14 → 17 and needs_scope 4 → 6. Case-level runtime scoring treats normal deferral as operational completion; private item-level audit records new deferrals separately, which cannot qualify semantic repair.

The candidate is not accepted: parent inspection found a reviewer notification promoted to an authored-submission candidate. Final independent review timed out with no verdict; preliminary review requested changes, and no final pass is implied by addressing its source-guard finding. All five cycles are used. No merge, canonical graph mutation or active-pool replacement occurred. Native evidence, comparison, explicit extension authority and `final-outcome.json` are under ignored `.local/quality-improvement/topic-runtime-retrial-20261127/`. Final status is budget_exhausted with thirteen processing failures and a semantic role blocker. Next priority requires source-backed owner-role/authorship validation and another explicitly approved allowance, not a silent retry/reset. This was supervised recovery after an automatic diagnostic stop, not a successful unattended closed loop.


### Contextual interpretation outcomes — 2026-11-27

CoRA supplies context-generated alternatives/conditions/questions and exact-source assessment records before topic pool insertion (design/16 in the target repository). The controller remains independent and imports no target modules. Runtime grading v2 maps `needs_scope`, `interpretation_deferred` and `interpretation_revision_required` to `deferred`, including mixed accepted/unresolved batches; they are neither verified fixes nor code failures. Invalid contextual review remains a processing failure. A baseline with no failure stops at `needs_context` if unresolved or `no_repair_needed` if fully passing, without invoking a development worker. Both terminal records retain integrity checks; they do not approve merge or Knowledge. Existing fail-to-deferred anti-hiding checks remain in force.

The optional `context_fixtures` profile field adds frozen `context:` cases through the native contextual evaluator; missing or duplicate coverage fails closed, and evaluator/model identities are preserved. The example contract allows contextual implementation/test/design fixes while protecting contextual fixtures and evaluation commands. Runtime v2 changes case expectation digests: create a fresh registry rather than reuse/rewrite historical experiments. No automatic execution, budget renewal, model training, cross-event retrieval or publication is introduced. The previous 90-minute/five-cycle experiment remains exhausted and unaccepted. This is a new owner-requested implementation, not an extension/reset of that experiment.

Validation: controller full suite **188 tests passed**; final focused suite **23 tests passed (23.393s)**. CoRA integration passed **634 tests** and a bounded four-case local-model pilot met unchanged primary-selection expectations. Uncertain original-source roles remained deferred; these results do not certify general semantic accuracy or resolve the prior 13 processing failures. Independent delivery review is pending; no merge or old-episode renewal.

Final provenance-bound repeat: CoRA **634 tests passed (21.26s)**, controller **188 tests passed (148.184s)**, unchanged four-case primary-selection pilot **4/4 passed**. The controller deadline-error attempt remains preserved; a clean full repeat passed without code or test-budget changes. Test logs and model output are bound to file hashes before/after execution. This is prototype delivery evidence, not merge approval or general semantic certification.

Delivery review completed: the separate read-only follow-up passed all five criteria with no blockers or decision requests. Earlier requested changes and failed checks remain preserved. This final status annotation changes documentation only; publication and merge are distinct gates.

### Cross-source context evaluation — 2026-11-28

The target now performs bounded original-source lookup inside its current entity
snapshot before contextual assessment; its native topic evaluator narrows lookup
to its frozen manifest only. This controller imports no target code and changes
no execution budget. Optional `additional_context_fixtures` paths append protected
source-linkage cases to the existing `context_fixtures` set through native
`--additional-fixtures` arguments. All old case digests remain unchanged; duplicate
IDs, omitted cases and extras without a primary fixture are rejected. New case
sets require a new frozen registry, not restarting/regrading old episodes.

Templates enumerate the new retrieval module/test and protect the new synthetic
source-context fixture. Incomplete related-source lookup remains normal context
`deferred`; its sources do not add pool hits. Missing/invalid model or processing
results remain failures under the unchanged anti-hiding protocol. Evaluation cases
can test conservative non-adoption, but neither the controller nor model certifies
semantic truth. Graph traversal, alternative rewriting, original source/graph
mutation and new repair-episode execution remain outside this delivery. The new
read-only review contract is `contracts/quality/contextual-source-retrieval.json`.
Actual extension validation is pending; previous 188-test results are historical.

Extension regression: controller **190 tests passed (139.761s)**, including unchanged old case digests, required coverage for additional cases and rejection of duplicates/missing primary fixtures. The target preserves failed positive-model cases as failures; ordinary context deferral is not credited as a positive semantic fix. No old episode or execution budget was renewed.

Extension validation — 2026-11-28: hash-bound CoRA **663 tests passed (22.47s)**;
controller **190 tests passed (139.761s)**. Final local Gemma pilot **5/5** met the
unchanged primary-selection expectations, including actual participation supported
by a linked original and no authorship promotion from a different submission
edition. The positive case used separate link/hypothesis assessments. Three earlier
pilots (4/5, 3/5, 4/5) remain failures in private evidence, not retroactively passed.
The source-bound real lookup probe retained three complete originals from 242 other
matching cues in a 3,840-event snapshot and recorded 239 unexamined; this is lookup
verification, not semantic accuracy. UI source inspection, JavaScript syntax and
diff formatting passed; browser interaction and active-preview replacement were
not performed. Independent read-only delivery review is pending. Existing 13-source
processing failures were not rerun or claimed fixed. No source/graph write, old
repair budget renewal, automatic rewriting, PR or merge.

Final delivery candidate — 2026-11-28: **664 CoRA tests passed (22.73s)** and
**190 controller tests passed (139.761s)**. After the native gold-isolation fix,
the unchanged five-case model suite again passed **5/5** on the fully bound
candidate. The existing ordinary synthetic gold cases now have no companion
corpus: they are independent worlds even if names coincide. Real evaluation uses
only its manifest; explicit cross-source fixtures supply their own companion set.
The CLI integration test verifies this distinction without claiming model accuracy.
Final real lookup again resolved three originals and reported 239 unexamined.

The first independent review timed out without a verdict; it is not a pass.
A concise read-only follow-up is pending. Earlier test/model failures and review
output are preserved. This extension runs only after existing extraction,
identity and semantic gates; it does not rescue an upstream `no_subject` or
semantic rejection automatically. Active preview, graph data and old repair
limits remain unchanged; graph traversal and alternative rewriting are deferred.

Post-review validation — 2026-11-28: after the primary-time correction, bound CoRA
regression **678 passed (23.44s)** and the unchanged model suite again passed
**5/5**. Controller code still matches its **190-test** bound evidence. Actual
source lookup remains three retained originals/239 unexamined. The fourteen new
invalid-primary-time cases include empty and nonmatching explicit corpora. No
companion records means no cross-source query is requested; ordinary single-source
claims retain their previous behavior without claiming temporal corroboration.
The independent correction request remains preserved; targeted follow-up is
pending. No original data, graph, expected labels, thresholds or old episode limits
changed.

Delivery review completed — 2026-11-28: independent read-only follow-up passed all five criteria with no blockers or owner decisions. Earlier timeouts, requested correction and failed pilots remain preserved. This status annotation changes documentation only; commit/push is branch delivery, not merge or semantic adoption.

## Contextual revision review integration — 2026-11-28

Added `contracts/quality/contextual-revision-candidates.json`, a read-only delivery
review contract for CoRA's owner-requested alternative revision extension. Runtime
construction, revalidation, review UI and human pool release remain entirely in
CoRA; this controller has no target import or new runtime feature. Existing source,
hit, approval, publication and exhausted repair-episode boundaries remain intact.
Current target validation and independent verdict are recorded in the private
revision-bound delivery report; prior controller 190-test result belongs to the
source-retrieval delivery, not a new test execution here. No merge is authorized.


Validation: target696-test suite and2/2 fixed synthetic Gemma revision cases pass;
final independent follow-up passes all five criteria. Prior timeout and two fixed
findings remain preserved. Controller runtime is unchanged; contract JSON and
bilingual markers were inspected. Exact commits/CI are in the private delivery report.

## Existing-node candidate dispatch — 2026-11-28

`tools/node_repair_service.py` adds an independent loopback service using the existing fixed-argv process-group deadline and file-lock primitives. Configure a trusted enabled policy under `projects/` from `projects/cora-node-correction.example.json`, then start `PYTHONPATH=/path/to/cora/src python tools/node_repair_service.py --policy projects/.local/node.json --port 8786`. CoRA connects with `--topic-workflow-endpoint http://127.0.0.1:8786`. This service is separate from the old mixed-node/Recall intake and does not renew its experiments.

Only a saved 64-hex receipt ID crosses the connection. Session token, Host/Origin, JSON size and fixed-route checks protect the local API; local notes are not authenticated identity or production authority. The configured domain command reads the receipt from the configured private review database and validates graph/snapshot/source bindings. No target package is imported by the controller. The durable `.local/node-repairs` queue dispatches once, preserves deadline and failed/interrupted evidence, and never requeues an interrupted running job. Policy/contract and target-source changes block dispatch/completion. One service lock owns the queue.

The contract `contracts/cora/node-correction.json` permits source-grounded candidate annotations only: rename, review classification or proposed exclusion. No canonical mutation, Recall fix, code editing, approval or publication is performed by this worker. Missing/large evidence, ambiguity, other requests and exhaustion stop for a scoped decision. The UI submits new requests and supports explicit start/status for saved ones. Candidate semantic checking uses the same local model, not independent proof. A source-backed candidate still requires owner review and a future separately scoped apply mechanism.

Validation and live connection evidence are recorded in the delivery annotation. This feature does not establish real-source semantic correction accuracy, OS sandbox isolation or automatic graph application.

## Node-service delivery validation — 2026-11-28

Controller full regression before the final timeout/controller-code-binding additions: **195 tests passed in 147.856 seconds**. The five focused node-service tests passed again after those additions; final exact-head push CI is a required publication check. Coverage exercises HTTP Origin/token gates, fixed-ID envelopes, real durable duplicate transitions, expired/interrupted allowance refusal, authority mutation and invalid worker identity. A copied CoRA review store on 8784 submitted a test-only receipt through the actual 8787 service and actual CoRA domain subprocess. It stopped with `decision_required` on full-source size, and the browser showed the reason; repeat Start preserved the same result/deadline. This is dispatch/failure evidence, not successful real-data repair. The later CoRA early `other`-scope guard is covered by its deterministic tests, not that historical receipt.

CoRA current tests passed 740 in 21.36 seconds; JS syntax passed. One tiny synthetic Gemma rename candidate passed after two rejected malformed proposals (wrong action, wrong source ID); preserved logs do not prove domain-general semantic quality. Actual 8783 now uses the external 8786 service with the real review DB; read-only connection checks show both enabled and zero test receipts. Tests used a separate copied store. Original graph/snapshot hashes are unchanged. Independent source/documentation reviews and publication revisions are retained in the private delivery report. No old experiment, production apply or merge was started.

## Watchdog and clock hardening — 2026-11-28

The first independent controller review requested clock-rollback and orphan-worker protection. Queue records now bind wall time and system monotonic time. Dispatch takes the smaller remaining allowance; backward wall time, incompatible boot/clock reference or monotonic reset stops for a decision. Restart and duplicate requests retain the original values.

`tools/node_job.py` supervises the fixed command in its own child process group, using a monotonic deadline and actual service-parent identity. If the service disappears, receives interruption or exceeds the deadline, the watchdog terminates the worker group, escalates after three seconds and records the outcome. Descendants in that group are also stopped when the direct worker exits. Recovery waits for watchdog evidence and refuses service restart if termination cannot be verified or the group may still exist. This is lifecycle control for trusted workers, not hostile-process OS isolation; a deliberately escaping process or forcibly killed watchdog requires operator cleanup, with no automatic resume.

Nine focused tests passed in 6.960 seconds, including actual child termination on deadline and abrupt parent SIGKILL, clock rollback and missing watchdog proof. Earlier 195-test logs predate this hardening; final current-source full suite and independent rereview are in the private delivery record and exact-head CI is required. Latest CoRA source has 742 passing tests after the rename label-grounding follow-up; its automatic worker treats unquoted semantic aliases as decision_required without changing topic-pool semantic identity rules.

## Final watchdog deadline follow-up — 2026-11-28

The second review found a polling race: a worker exiting just after the deadline could otherwise appear completed. The watchdog now conservatively rechecks monotonic time after the polling loop and marks late completion as deadline exhaustion. The service passes the original absolute monotonic deadline, so launch overhead cannot add worker time. Additional negative regressions simulate completion between polls and a process disappearing during termination; the latter still writes finished watchdog evidence. Current positive/negative and full-suite logs are paired with before/after source manifests and log hashes in the private `revision-evidence.json`; the bilingual private delivery report distinguishes earlier results from this final revision. Earlier nine-test and 199-test evidence is historical, not proof of this follow-up. A final test-only follow-up separates wrong candidate identity from nonzero worker exit, checking that even a structurally valid candidate cannot be published after a failed process. Runtime is unchanged; current focused evidence and the prior full-suite binding are distinguished in the private report, and exact-head CI remains required.


## Unknown-node investigation — 2026-11-29

The node-correction contract now explicitly permits read-only `diagnose` receipts. The same fixed domain-worker command, immutable receipt/graph binding, one invocation and existing deadline apply. CoRA scans originals sequentially (up to 200, at most 1,000,000 characters each), reports URL/body occurrences and unresolved coverage, and leaves the result `decision_required`. No semantic correction approval, graph mutation, new worker cycle or automatic deadline renewal is authorized. The controller has no domain imports; parsing and report presentation remain in CoRA. The 1–5-source/23,000-character model correction limit remains unchanged and is separate from diagnosis. Validation: source/contract inspection; controller runtime is unchanged. Initial CoRA checks before consistency review: 52 focused and 748 full passed. Final consistency-fix validation: 53 focused and 749 full passed. Current controller regression: 202 passed in 155.675 seconds. Live Usp diagnosis checked 22 of 28 originals (6 unavailable), observing 128 URL occurrences and no outside-URL occurrence in checked sources; this is not complete semantic proof. Private source excerpts remain ignored.


## Current summary-first review contract — 2026-11-29

Owner-approved policy supersedes the earlier 200-source investigation: at most 50 selected originals, summary-first reuse, no automatic raw-source fallback, explicit evidence/input plan and separate LLM opt-in. Partial extractive summaries may be persisted only in the separate private review DB. Summaries preserve source digests, event fingerprints, inspection time and omission/freshness limits; they are not Knowledge. Missing/expired summaries require an explicit original request. LLM advisory summary review does not approve a graph change or prove full-original semantics. Existing candidate corrections keep complete 1–5-source grounding plus a 23,000-character message cap. All actual model stages recheck size before a call; a smaller prior stage may already have run. The controller still uses its fixed command, immutable receipts, one invocation, durable no-renewal journal and original deadline. No target imports were added to the controller. CoRA domain source/API enforce these plans; no Python controller runtime changed.

Repository hygiene: both main branches were updated; CoRA merged the current Knowledge line without discarding it (956 merge tests, exact-head CI success). Four clean unused CoRA worktrees were removed after ignored-data archive/hash validation. Dirty/active worktrees and data were retained. Reuse existing checkouts and keep branches short; new checkouts require an actual isolation need, not one per task. Final current-source checks/reviews and exact-head publication CI are recorded separately. Summary-only topic suggestions do not add pool hits; explicit original validation remains required. Semantic summaries, external version-change notifications, token-aware budgets and multi-original contextual approval remain deferred.


### Delivery validation — conservative review

Current CoRA full regression: **972 passed in 29.42 seconds**. Controller retry: **202 passed in 152.544 seconds**; the initial suite failed one case because the cumulative deadline was exhausted during GitHub capability preflight, as preserved in the original traceback; the timing cause is not established. That unchanged case separately passed in 1.309 seconds. No production deadline or assertion was relaxed. Current controller dispatch/watchdog focus: 12 passed in 6.946 seconds. Final regressions also preserve raw URL provenance/source revision identity while masking extraction input, and discard LLM advisory output if the approved summaries change during the call. Real web dispatch inspected 22 of 28 originals (6 unavailable), saved summaries, then a separate explicit 22-source summary scope reused 22 cached inspections with **0 original reads**. Missing-summary preflight blocked execution instead of fetching originals. These results verify plumbing/guards, not general LLM topic accuracy. Final source manifests, test logs, browser captures and independent review are private ignored evidence; final publication/main CI is reported separately.

## Unified work items — 2026-11-29

A new experimental manager connects existing delivery, quality-to-delivery, answer
and node routes under one incident ID with pinned authority, one cumulative deadline,
no duplicate dispatch and revision-bound human test notes. The existing console lists
these work items. Optional trusted Recall-intake routing preserves the original
answer policy/deadline. No new checkout, scheduler, automatic merge or old-budget
renewal. See [unified design](docs/04-unified-work-items.md). Implementation and actual live-pilot acceptance
are separate; final validation is recorded in private revision-bound evidence.

## Unified trial hardening — 2026-11-29

The first real CoRA documentation trial used two automatic repair cycles. Independent
review found embedded current check outcomes and an inaccurate explanation of the
configured automatic external investigation; the worker corrected both. Its next
publication audit was positive but placed existing authorization/withheld merge
boundaries in `decision_requests`, so the trial stopped incomplete. Original outputs
and consumed limits remain preserved; no semantic acceptance or merge is claimed.

Publication review now requests one bounded format clarification for contradictory
positive metadata. It never clears decisions itself or retries a genuine negative
safety verdict. Accepted semantic-review receipts track the actual raw result file,
including a format clarification. A separate durable allocation journal prevents
whole-run-folder loss from creating another allowance. Explicit operator-only
`revalidate` rechecks a completed candidate's original proof after controller-only
updates; it cannot resume a worker, change contracts/budgets or approve merge.
The first allocation was captured before upgrading, with a dated maintainer
migration attestation, not a claim of original journal creation. See [design](docs/04-unified-work-items.md).
Final corrected-source tests, review and any newly authorized trial are recorded
separately; the first failed trial is never relabeled successful.


Publication path identity follow-up: the real pilot returned safe=true with absolute file paths. The controller incorrectly compared these with relative paths and stopped. Matching now accepts only the same exact repository-relative file identities, rejects outside/traversal/duplicate paths, and preserves raw review receipts. Focused validation is recorded externally; the live pilot remains unaccepted.


## Review-only recovery

Review-only recovery is available for interrupted generic delivery reviews through operator-only `prepare-review` and `resume-review`. It preserves original failures/repair counts and reuses pinned verification without implementation or publication. A new exact-candidate, bounded owner grant is required; negative verdicts and changed evidence cannot be bypassed. See [review-only recovery](docs/05-review-only-recovery.md). Live CoRA acceptance is still separate.

## Execution evidence hardening

Generic jobs pass their original wall deadline to the watchdog as well as the monotonic ceiling. Forward clock drift or sleep cannot extend the smaller allowance; backward drift still stops execution. Phase timeout/interrupt receipts are saved before group termination. Watchdog exit outcome distinguishes a failed child from successful completion.

Browser policy may declare `validator_outputs` as exact relative paths. Outputs must be absent before validation, present afterward, hash-bound in a separate receipt and disjoint from immutable harness inputs. Undeclared files, source mutation and changed output hashes are rejected. Legacy evidence remains strict. Focused validation and full-suite results are recorded in the delivery evidence; no CoRA pilot is reclassified or restarted.

## Human review presentation

The console separates passed, failed and missing checks and shows base/candidate revisions, change summary, code comparison and explicit coverage limits. Browser notes carry the exact displayed report binding; stale or missing bindings are rejected. Draft text is retained across background refresh. Notes remain revision-bound observations, not execution, budget or merge authority. Existing answer before/after panels remain available.

## Bounded resident execution and local notifications

`python tools/resident_runner.py run --config projects/.local/resident.json` polls only an explicit list of already allocated, approved work-item IDs. `--once` performs one poll; `stop` writes a durable stop marker. A separate immutable lifetime journal prevents restart or lost mutable state from renewing the service allowance. Changed authority stops execution; ambiguous dispatches never replay. Each job must finish within both its own original deadline and the resident lifetime. The disabled `projects/resident.example.json` grants nothing.

Deduplicated completion/failure/decision events are saved privately in `.local/notifications` and displayed in the authenticated review console. There is no email transmission, OS notification installation, autostart service or automatic grant creation. Unchanged status remains quiet. Production scheduling requires an explicit enabled configuration of actual approved work; old stopped pilots are not adopted.

## Approved goal sequences

`tools/goal_sequence.py` freezes a finite task list, contracts, baselines and shared time/cycle reservations. Default advancement waits for a current human pass; explicit `verified_delivery` may advance after all existing gates. Negative/stale notes, missing proof, changed scope/baseline and exhausted time stop execution. The operator can record an owner-approved baseline for an unallocated next task while reusing its checkout, without scope/time changes. Resident policies may poll approved `sequences` as well as existing `work_items`. See [operation and limits](docs/06-resident-goal-sequences.md). No live plan or old CoRA trial was started by this delivery.

## Independent review hardening

Completed sequence tasks now re-enter the work-item proof validator before advancement; required current human notes cannot be deleted or replaced by stale passes. Sequence-level decisions need explicit operator reconciliation, never an implicit retry. Resident errors preserve keyed immutable history and detailed service stop reasons. Fresh browser evidence binds every directory/file entry and permissions, rejecting symlinks and special entries; validator output receipts bind output metadata separately. Earlier evidence is not upgraded to a stronger tree guarantee. Synthetic integration tests exercise these failure paths; real CoRA acceptance remains separate.

## Review materials — 2026-12-06

The local review console separates current candidates, reviewed candidates, active work and incomplete/history records. It displays the exact committed patch before validation metadata, with distinct document/runtime review questions. Text is inert; previews are capped at 80,000 bytes with an explicit truncation warning. This display does not change proof, notes, execution or merge authority.

The inline patch uses the verified task baseline when available, so inherited branch changes do not obscure this task. The separate comparison link retains the full merge-base scope.

Review readability update: body text uses 1.8 line spacing, wider paragraph/card spacing and a bounded reading width. Original development instructions and file statistics are collapsed reference sections; instructions are separated into sentence paragraphs without rewriting their text. This is presentation only and changes no approval or evidence policy. Verified by browser inspection; existing presentation/handoff regressions are run separately.

## Operational cycle — 2026-12-07

Implemented revision-bound bilingual human review guides, optional required-guide pass gates, explicit same-checkout predecessor baselines with sealed historical proof, bounded resident restart/stop/resume support, read-only operational counts, and approved verification replays with local recurrence notices. See [operational design](docs/07-operational-cycle.md). Actual activation, live experiments, tests and CI are recorded separately; implementation does not imply human acceptance, OS startup, source installation or unlimited execution.



### Clock contention correction — 2026-12-07

The live two-task delivery completed, but subsequent monitoring exposed concurrent supervisor/runner access to the same clock watermark. Clock bookkeeping now waits at most one second for a cooperating writer, then samples time after acquiring the lock so waiting consumes the original allowance. It never retries a guarded write failure or renews a deadline. Interrupted service evidence remains preserved. A controller-only correction makes older controller-bound runtime grants historical; current verified code proof can be explicitly revalidated without rerunning workers, and a fresh bounded monitoring-only grant tests service recovery. A new resident may monitor such a current, explicitly recertified completed candidate; queued, incomplete or unverified work remains blocked after controller changes. No old grant is rewritten or extended.



### Evidence-only lifecycle verification — 2026-12-11

An explicit `evidence_only` resident may watch preserved completed-delivery artifacts after a target checkout advances. It checks allocation/authority, every captured proof hash and report binding, but never certifies the current target, permits retest, dispatches a worker or executes a goal sequence. This permits native service lifecycle verification without reverting ongoing development or relabeling old code as current. Existing deadlines, acceptance and execution gates remain unchanged.


Native lifecycle trial at implementation commit `9252b53` passed on 2026-12-11 in 21.75 seconds, within the separately approved 300-second monitoring grant. After supervisor SIGKILL, the original child survived and its lease prevented a duplicate; durable stop/resume restored exactly one resident. Original deadline, allocation hashes, work-item state hashes and repair-cycle counts were unchanged; zero workers were started. Final stop and LaunchAgent unloading succeeded. Raw results are preserved in `.local/operational-cycle/lifecycle-drill-result.json`. This is service lifecycle evidence, not current-CoRA or model-semantic acceptance. This result entry changes documentation only.



## Goal development console — 2026-12-11

The existing review server now serves `/develop` with an operator-owned `--goals-profile`: goal entry, read-only AI contract drafting, explicit design answers/revisions, exact-hash execution approval, existing bounded delivery-engine integration, concise current results and private hash-linked history. Commands/evaluators/publication come from the registered profile, not goal text. Approval includes original waiting time; inherited baseline publication requires explicit acknowledgement. Interrupted/changed work is not silently restarted. Follow-up drafts retain owner directions but require new approval. See [design and operation](docs/08-goal-development-console.md). Native observations and exact CI receipts remain separate from synthetic tests.


## Selectable development targets — 2026-12-11

The goal console supports an operator-owned `--goals-registry` and a CoRA/dev-workflow target selector with separate drafts/history and server-enforced goal/profile binding. dev-workflow work runs in a separate existing candidate checkout under the unchanged live controller, retaining external checks, independent review and push CI. No automatic controller adoption or merge is added. See [target selection and self-development boundaries](docs/08-goal-development-console.md).


## Safe goal cancellation — 2026-12-15

The goal console now records claim-bound cooperative stop requests, blocks further command/repair/publication admission, and shows stopped only after the root and controlled groups are verified ended. An admitted command may finish under its existing deadline. Missing proof stays stopping; changes and completed publication are preserved. Restart does not replay or renew the allowance; further work requires a new linked contract and approval. See [stop protocol and validation limits](docs/08-goal-development-console.md).

<!-- document-language: ko -->
# 한국어 번역

검증 경로와 내부 ID는 비공개 보고서에 보관합니다. 저장소 문서에는 저장소 파일이나 공개 자료 링크를 사용합니다. 브랜치 전달 시 미완료 작업을 포함해 검증과 게시 전에 새 문서 내용을 검사합니다. 수정에는 기존 한도를 적용합니다.

[M6 사전 검증](docs/16-pilot-preflight.md)은 레지스트리 접근을 운영자 또는 개별 프로젝트에 묶습니다. 비활성 버전 2 옵션은 별도 승인된 직접 전달 한 쌍을 공유 원장과 대조합니다. 격리 시험은 합성 Worker를 사용합니다. 기존 승인, 버전 1 한도와 서비스 상태는 유지합니다. 실제 병렬 실행은 별도 승인이 필요합니다.

[M5 복구](docs/15-crash-recovery.md)는 관리 실행 접수, 프로세스 소유 관계, 게시 및 완료 증거를 연결합니다. 합성 중단 시험으로 불명확한 전달 결과의 재실행과 인수가 차단되는지 확인합니다. 기존 차감과 관리 슬롯 1개의 점유를 유지합니다. 운영 서비스와 외부 세션은 활성화하지 않습니다.

[M4 통합](docs/14-dependencies-integration.md)은 전달, 코드의 조상 관계, 정확한 버전의 사용자 결정과 자원 점유를 확인합니다. 별도 승인된 Work Item에서 고정된 버전을 격리 작업 사본에 결합한 뒤 회귀, 상호작용 검사, 프로젝트 검증, CI와 검토를 다시 진행합니다. 오래된 참조와 병합이 깨끗해도 동작이 깨지는 사례를 시험합니다. 대상 병합, 배포 또는 AI 병렬 실행을 활성화하지 않습니다.

[M3.4 합성 병렬 시험](docs/13-shared-journal.md)은 임시 Git 작업 사본에서 감시 대상 Worker 2개를 겹쳐 실행합니다. 경합, 동료 작업 실패, 중지와 종료 증거 유실을 시험합니다. 종료가 검증된 시험 프로세스만 슬롯을 반환하고 모든 차감액은 유지합니다. 관리 실행은 1슬롯을 유지하며 AI Worker나 운영 서비스를 활성화하지 않습니다.

[M3.3 접수 복구](docs/13-shared-journal.md)는 승인된 콘솔 요청이 실행 자리를 확보한 뒤에만 실행 단계로 전환합니다. 슬롯 경합, 접수 중단과 중지 복구를 격리 시험합니다. 증거가 없거나 충돌하면 자동 복구를 차단합니다. 재시도, 환급이나 슬롯 반환은 활성화하지 않습니다.

[M3.3 실행 검사](docs/13-shared-journal.md)는 격리 시험에서 기존 실행 경로를 고정된 단일 예약에 연결합니다. 상위 프로세스 영수증, 중지, 만료와 재시도 차단을 시험합니다. 기본 상태에서는 설정이 없으며 기존 승인과 한도가 유지됩니다. 병렬 작업자 실행과 운영 서비스는 이번 단계에서 제외합니다.

[M3.2 예약](docs/13-shared-journal.md) 기능은 저널 잠금 아래 공유 시간, 주기, 슬롯과 자원을 계산합니다. 경합, 만료, 중지와 쓰기 중단을 모의 시험했습니다. 실행이나 운영 한도를 활성화하지 않습니다.

[M3.1 공유 식별](docs/13-shared-journal.md) 기능은 컨트롤러 사본 간에 승인된 작업 별칭을 연결합니다. 임시 환경에서 승인 중복, 입력 변경과 저널 유실을 시험했습니다. 이 단계에서는 기존 실행 경로와 승인을 변경하지 않았습니다.

[단계별 병합 정책](AGENTS.md)에 따라 유지보수 담당자는 기존 정책을 유지하는 컨트롤러 변경을 로컬 검사, 독립 검토와 해당 커밋의 푸시 CI 통과 후 fast-forward로 병합한다. 단계마다 main CI를 확인한다. 대상 저장소 병합과 실제 운영 작업은 별도 승인 요건을 유지한다.

[Mac Local Runner](docs/12-mac-local-runner.md)는 승인된 콘솔 목표 하나를 선택적으로 상주 실행기에 인계한다. 대기와 실행에 원래 두 시계와 수정 횟수 한도를 적용한다. 합성 검사로 중복 인수, 중지, 복구, 브랜치 생성 전 만료와 준비 중단 후 독립 접수 차단을 검증한다. 예시는 비활성 상태다. 실제 서비스와 파일럿 검증은 보류한다.

[Walking Story 검증](docs/11-validation-adapters.md)은 `7969f0f`을 대상으로 한다. 시뮬레이터 환경 확인 전 보호 입력 19개를 검사하며 앱에 포함된 공유 확장 실행 파일과 속성 목록의 해시를 요구한다. 타입 검사, 단위 시험 288개, 린트 및 Release 재실행 시험 1개가 통과했다. 다른 앱에서 공유하는 동작과 Android 동작은 시험하지 않았다. 예제는 계속 비활성 상태다.

[M2.2 사전 검증](docs/11-validation-adapters.md)에서 Walking Story main `62e25c8`의 패키지 해시 두 개를 검토하고 갱신했다. 로컬 시뮬레이터 도구 검사는 통과했다. 전달 예시는 비활성 상태다. 파일럿, 서비스, 새 실행 한도를 승인하지 않는다.

[M2.1](docs/11-validation-adapters.md)에서 브라우저 프로필의 Chrome 의무를 유지하고 입력을 고정한 iOS 시뮬레이터 어댑터를 추가했다. 합성 전달은 통과했다. 2855487의 [Walking Story CI](https://github.com/yeo-jin-kim/walking-story/actions/runs/49432239853)에서 Release 시뮬레이터 UI까지 통과했다. M2.1 당시 로컬 CoreSimulator에 접근할 수 없었다. 활성화는 보류한다.

# dev-workflow

[W4/W5 아키텍처 기준 및 계약 초안](docs/09-w4-w5-baseline.md) · [M1 등록](docs/10-project-registration.md)으로 실행 없이 준비할 수 있다. 모바일 전달과 병렬 실행은 아직 비활성 상태다.

독립적인 로컬 개발 실행 제어 저장소다. 대상 프로젝트는 이 저장소를 가져오거나
의존하지 않는다. macOS/Linux의 Python 3.9+와 표준 라이브러리만 사용한다.

## 사용법

이 저장소에서 실행한다. 스크립트는 자신의 위치를 기준으로 기본값을 찾는다.

```sh
python3 tools/development_loop.py status --project projects/cora.json
python3 tools/development_loop.py run --project projects/cora.json --max-cycles 3 --total-seconds 1800
python3 -m unittest discover -s tests -q
```

`run`은 설치·인증된 Codex CLI를 호출하고 대상 체크아웃에서 신뢰된 계약 검사를 실행한다.
기본 모델 설정은 유지한다. 프로젝트 파일은 여전히 과거 F1을 가리키며 F1은 이후 완료·병합됐다.
새 실행 전에는 명시적으로 승인된 새 계약/분리 대상을 선택한다. 예제 명령이 새 목표를
선택하는 것은 아니다. `pilot.json`은 과거 기록이다.

## 구성

- `tools/`: 프로젝트와 독립된 실행기.
- `schemas/`: 작업자/검토자 출력 계약.
- `projects/`: 대상 루트와 프로젝트별 정책/결정 참조.
- `contracts/<project>/`: 승인된 목표·범위·검사·수용 기준.
- `.local/runs/`: 영속 상태·자식 프로세스 로그·검사/검토 결과. Git에서 제외한다.
- `.local/archive/`: 원래 과거 실행 자료와 이전 검증용 체크섬. Git에서 제외한다.
- `docs/implementation.md`: 동작·검증·남은 한계.

프로젝트 루트는 절대 경로가 아니면 이 저장소 기준이다. 검사 명령 인자는 대상 루트에서
실행한다. 프로젝트 정책/결정 경로는 대상 기준이다. 대상 소스를 컨트롤러로 가져오지 않고
프로젝트 설정/계약을 추가할 수 있다. 계약은 필수 `documentation_sync` 검토 기준을
재정의할 수 없다. 증거 누락·실패는 완료를 막는다.

작업자는 대상을 workspace-write 루트로 사용하고 별도 검토자는 read-only 모드를 사용한다.
스키마·계약·출력 파일은 컨트롤러가 소유한다. 잠금은 마일스톤 실행 사이에도 대상 식별값을
보호한다. 대상/컨트롤러 트리는 분리하고 상태는 외부에 둔다. 대상이나 컨트롤러가 바뀐 뒤
기존 상태를 재사용하는 것은 거부하며 새 상태 디렉터리를 사용한다. 사람의 결정은 새 계약/
상태 디렉터리에서 명시적으로 해결할 때까지 대기로 유지한다.

## 경계와 한계

이는 경로/소유권 분리와 CLI 작업 공간 샌드박스이며 운영체제 수준 격리의 증명은 아니다.
로컬 검사는 컨트롤러 사용자 권한으로 실행하므로 신뢰된 검사를 사용한다.
무인 운영 전에는 더 강한 OS/CI 격리로 대상 스크립트·심볼릭 링크 공격·임의 외부 명령에서
컨트롤러를 보호한다. 대상 코드는 정당하게 계약·컨트롤러·로그를 편집할 수 없다.
기존 실행기 한도는 호출별이고 선택적 W1 실행기는 누적 마감/횟수를 유지한다.
금액 예산·설치형 백그라운드 스케줄러·알림·다음 목표 선택은 구현하지 않았다. 로컬 휴먼 테스트 화면은 아래와 같이 구현했으며 병합 승인은 작업자가 명시적으로 처리한다.
W2는 제한된 승인 대기열 처리를 추가하며 아래에 절차와 한계를 설명한다.
대상 병합/배포는 자동 승인되지 않는다. W1 게시 범위는 명시적으로 설정한 작업 저장소/
브랜치와 검토한 작업 파일로 제한한다.

보존한 아카이브는 과거 기록이다. 원래 상태 파일에는 옛 절대 경로가 들어 있으므로 재개하거나
증거를 다시 쓰지 않는다. migration.json을 참조한다.

## CoRA F1 이력과 현재 후속 마일스톤

F1은 합성 검증을 완료하고 [CoRA PR #1](https://github.com/yeo-jin-kim/cora/pull/1)을 통해
`codex/workflow-foundation`의 `fe4aac5`에 병합됐다. 부모가 브라우저·검토/게시 단계 연결·
CI 사전 의존성 수정을 제공했으므로 완전한 무인 실행은 아니었다. 계약과 실행 이력은 보존한다.

W1 revision 2는 **선택적으로 사용하는 검증된 구현이다. 시나리오 18/18, 검사 63개,
최종 독립 검토 기준 12개를 모두 통과했다.**
[작업 계약](contracts/dev-workflow/W1-reviewable-delivery.md),
[설계·상태](docs/01-reviewable-delivery-design.md)를 참조한다.
`tools/delivery_loop.py`는 실제 Chrome 실행·버전에 연결된 증거·영속 수정/검토·전용 브랜치
commit/push·정확한 HEAD의 push CI·버전별 병합 결정 보고서를 제공한다. PR은 만들지 않으며
실제 대상 병합은 사용자의 명시적 행동으로 남긴다. 기존 실행기와 과거 상태는 유지한다.

```sh
python3 tools/delivery_loop.py run --project projects/cora-w1-pilot-v2.json --state-dir /ABSOLUTE/EXTERNAL/RUN --max-cycles 3 --total-seconds 3600
python3 tools/delivery_loop.py status --project projects/cora-w1-pilot-v2.json --state-dir /ABSOLUTE/EXTERNAL/RUN
```

위 호출은 과거 기록이며 3회 한도가 소진됐다. 새 상태 디렉터리로 한도를 보충하지 않는다.
사용자는 이후 30분/3회의 추가 시험을 한 번 승인했지만 그 한도도 실제 완료 없이 소진됐다.
그 이후 추가 실제 시험에는 사용자의 명시적 예산 승인이 필요하다. 연결된 v2 설정은 원래
실패와 누적 한도를 보존한다. 구현 기록을 참조한다. 설정은 선택 사항이며 기존 Chrome과
CoRA Python 검사 환경이 있는 특정 호스트용이다. 설계에 기록한 구현 체크아웃을 사용한다.
원본/변경 중 체크아웃이나 컨트롤러 자신을 대상으로 실행하지 않는다.
`status`는 과거 스냅샷을 보여 주며 `run`은 현재 입력/원격 상태를 재검사하고 영속 누적
한도와 미해결 결정을 존중한다. 브라우저·검토자·GitHub 기능 실패는 해결 가능한 근거를 담아
미완료로 남긴다. 결과를 수동 복사하는 지름길은 무인 성공으로 인정하지 않는다.
실행기는 새 의존성을 설치하지 않는다. 실제 파일럿/최종 검토는 `docs/implementation.md`에
기록하며 코드가 있다는 사실만으로 완료를 추정하지 않는다.

## 결과 게시 정책

사용자는 결과를 전달할 때마다 commit/push하도록 요청했다. 유지보수 부모가 결과 확인 후
게시를 마무리한다. 미완료 마일스톤도 실패/누락 게이트를 명시한 전용 브랜치에 push하되,
게시됐다는 이유만으로 병합하거나 통과로 보고하지 않는다. 비공개 .local 로그는 제외하고
구현 작업자는 실행 중 push하지 않는다.

F1 합성 증거는 `tools/evaluate_f1.py`로 검증할 수 있다. 보호 정의·기록한 소스 지문·
실제 브라우저 결과를 검사한다. `docs/implementation.md`를 참조한다.
증거 완료는 독립 검토 게이트를 우회하지 않는다.

사용자는 `projects/cora-w1-approved-trial-60m.json`에 기록한 60분/5회의 추가 실제 시험을
승인했다. 첫 검토는 단계별 시간 한도에 도달했고, 복구 설정은 같은 마감 시각/사용 횟수와
보호된 미완료 검토 증거를 유지한다. 어느 시험의 예산도 자동 갱신하지 않는다.
복구 실행은 원래 마감 시각 안에서 누적 2회를 사용해 CoRA `81b1e21`의
`ready_for_merge_approval`에 도달했다. 실제 검사·Chrome·독립 검토·자동 commit/push·
정확한 HEAD의 push CI·보고서가 통과했으며 PR이나 병합은 없었다. 사전 복구와 이전 실패는
구현 기록에 보존했다.

제한된 복구 마일스톤은 최종 W1 평가와 독립 감사를 통과했다.
이는 제한된 브라우저/커널 파일럿이며 일반 의미 정확성이나 전체 UI 인증은 아니다.
전용 브랜치는 push됐고 실제 병합은 사용자 승인으로 제한한다.

## W2 승인된 작업 대기열

`tools/approved_queue.py`는 사용자가 명시적으로 승인한 W1 작업 대기열을 순서대로 처리한다.
의존성 검사·분리 작업 트리/게시 브랜치·영속 대기열/저장소 예약 한도·고정 실행 창을 사용한다.
W1의 검사·독립 검토·실제 브라우저·정확한 HEAD의 push CI·브랜치/보고서 전달은 유지한다.
각 병합에는 여전히 사용자 승인이 필요하다.
[설계·운영 절차](docs/02-approved-queue-design.md)와 의도적으로 설정하지 않은
[예제](queues/example.json)를 참조한다.

승인 기록은 정확한 대기열/프로젝트/계약/권한 파일과 깨끗한 대상의 HEAD/내용/브랜치,
관측한 원격 기준을 고정한다. `run`은 제안을 자동 승인하지 않는다.
반복 호출은 완료 증거를 복구하되 불명확한 중단 dispatch를 다시 실행하지 않고 멈춘다.
예약은 보수적으로 유지하고 환급하지 않는다. 별도 승인 대기열끼리 금액 계정이나 이동식
일일 계정을 공유하지 않는다. 이는 포그라운드의 제한 처리이며 설치된 백그라운드 스케줄러는
아니다. 예제는 새로운 CoRA 작업을 선택하거나 승인하지 않는다.

W2 전달의 최신성은 시각이 기록된 원격 관측이다. 협조적인 로컬 잠금은 엔진/검증/
체크포인트를 포함하지만 외부 작성자와 이후 원격 변경을 잠그지 않는다.
사용자가 승인한 실제 병합 전에는 정확한 ref를 다시 검증한다.

W2 구현 검증: **검사 94개 통과**, 그중 대기열 사례 31개를 포함한다.
최종 독립 소스 검토 기준 8개도 모두 통과했다. 구현 과정에서 실제 대기열 승인·
백그라운드 스케줄러·병합을 생성하지 않았다.


## 문서 언어

사람이 읽는 모든 Markdown 문서는 완전한 영어 버전을 먼저 두고 전체 한국어 번역을 아래에 둔다.
두 언어는 같은 변경에서 함께 갱신한다. 명령·식별자·기계 판독 증거의 값은 원문을 유지한다.
JSON 계약/스키마와 변경 불가인 과거 실행 자료는 복제하거나 다시 쓰지 않는다.
앞으로 생성하는 병합 결정 Markdown 보고서도 같은 언어 순서를 따르고 원래 기계 필드는
증거임을 명시해 인용한다.

## 검토 파일 기반 수정 접수

`tools/review_intake.py`는 명시적으로 선택한 비공개 검토 파일 하나를 받아 신뢰할
활성 정책으로 제한된 W2→W1 수정 하나를 준비/실행한다. 검토 커밋/소스를 고정하고
원본 바이트를 보존하며 중복·변경·상태 유실을 거부하고 사람 재검토에서 멈춘다.
기존 독립 검토/브라우저/CI 게이트는 유지한다. 예제는 비활성이며 프로젝트별로
신뢰할 실데이터 재실행 검사가 필요하다. 감시기·활성 정책·새 CoRA 수정은 설치하지
않았다. [가이드](docs/03-review-json-intake.md)를 참조한다.

## 데이터 품질 시험 — 2026-11-12

명시적으로 실행하는 복사본 전용 데이터 품질 파이프라인을 제공한다. [가이드](docs/data-quality-workflow.md)를 참고한다. 탐지, 선택적인 고정 범위 W1 코드 수정, 격리 그래프 시험 후 소유자 검토에서 멈춘다. 원본이 모호하면 복구를 차단하며 예약 실행이나 원본 그래프 적용은 활성화하지 않는다.

## 검토 요청 접수 — 2026-11-15

검토 화면에서 changes_requested를 선택적 로컬 접수로 직접 전송할 수 있다. 세션 토큰·Host/Origin 검사·지속 중복 방지·상태/결과 링크·고정 복사본 복구 계약을 제공한다. [가이드](docs/data-quality-workflow.md)를 참고한다. 브라우저 메모로 범용 코드 편집이나 원본 반영을 허용하지 않는다.

## Recall 중심 수정 검토 — 2026-11-15

기존 CoRA 실데이터 Recall 화면에서 검토 의견을 전송한다. 품질 화면은 읽기 쉬운 결과·진단용이며 원본 스레드 ID는 상세에 둔다. 설정된 제거 계약 밖의 답변 문제는 범위 검토로 저장하고 제거 작업으로 실행하지 않는다. docs/data-quality-workflow.md를 참고한다.

## 검토 전송 수정 — 2026-11-15

실제 Recall 추적은 기존 256 KiB 접수 한도를 초과할 수 있다. 선택적 중계와 외부 접수기는 전체 검토 기록을 보존하며 최대 8 MiB의 제한된 JSON 요청을 받는다. 중계 오류는 JSON으로 반환하며, 화면은 현재 판단을 버리지 않고 JSON이 아닌 서버 응답을 설명한다. 작업 범위·권한·원본 그래프 제한은 유지한다. 회귀 검사는 300 KB 합성 검토와 JSON 중계 거절을 확인하며 모델 답변의 정확성을 입증하지 않는다.

## 답변·검색 개발 계약 — 2026-11-15

`contracts/cora/recall-answer-repair.json`과 영문/한글 지침, 비활성 `projects/cora-recall-answer-{repair,intake}.example.json` 설정 템플릿을 추가했다. 고정 그래프 제거와 구분하여 기존 비공개 검토 접수 및 W2/W1 코드 개발 흐름을 사용한다. 기준 버전 재현·타당한 기대 동작·합성 사례의 기준 실패/후보 통과·부정 인접 사례·원래 질문 전후 재실행·별도 검토·문서·휴먼 재검토·정확한 커밋의 CI를 요구한다. Me 누락 보고만으로 Me가 답변에 포함되어야 한다고 정하지 않는다.

`execution_limits`는 3600초/5회를 고정하며 검토 정책 로딩과 직접 W1 초기화 모두 새 상태 생성 전에 초과를 거절한다. 이 필드가 없는 과거 계약은 기존 동작을 유지한다. 재실행 연결 검사는 이제 대화 메타데이터도 포함한다. 이번 전달은 계약과 실행 가능한 제한 검사 추가이며 실제 CoRA 수정 실행은 아니다. 웹의 답변 보고는 계속 범위 검토로 접수되고 비활성 예제는 실행하지 않으며, 구체적으로 고정된 실제 데이터 재실행 어댑터가 필요하다. 기존 요청·혼합 노드 정책·이전 예산·원본 그래프는 유지한다. `contracts/cora/recall-answer-repair.md`를 참고한다.

## 웹 답변 개발 실행 연결 — 2026-11-18

`quality_workflow.py serve --answer-policy projects/.local/answer-policy.json`은 기존 고정 혼합 노드 정책과 함께 답변·검색 실행을 선택적으로 활성화한다. 추가 정책은 `review_intake.policy_inputs`를 통과하고 `cora-recall-answer-repair-v1`을 지정해야 한다. 별도 고정하므로 경로를 활성화해도 과거 제거 정책 해시를 바꾸거나 기존 접수 기록을 승인하거나 예산을 갱신하지 않는다. 완료된 깨끗한 버전 연결의 새 보고는 `answer_dispatch.py`를 통해 운영자가 준비한 격리 체크아웃의 기존 W2/W1 실행기로 전달된다. 웹 호출자는 명령·경로·예산을 선택하지 못한다. 중복 사례 신원은 내보내기/전송/응답 ID를 제외하며 다시 내보내도 원래 기한을 유지한다. 권한 입력이 바뀌면 결정을 요구한다.

실행 연결기는 먼저 `review_replay_gate.py`로 신뢰된 재실행을 수행하고 비공개 기준 관찰을 작업 입력으로 고정한 뒤 고정 개발 계약을 준비·실행한다. `cora_review_replay.py`는 대상 체크아웃의 CoRA 네이티브 복사본 재실행 명령을 시작해 소스/검토 연결을 추가하며 대상 패키지를 가져오지 않는다. 바깥 실행 기한은 사전 확인/재실행을 포함하고 시간 초과 시 프로세스 그룹을 종료하며 내부 W1 수정 횟수는 최대 5회다. 중단된 작업을 자동 재시작하지 않는다. 내보내기에 안정된 그래프 내용 신원이 있으면 검사한다. 대화 기록이나 검증된 로컬 모델 신원이 없으면 설정을 바꾸거나 수정 완료를 주장하지 않고 차단한다.

상태 조회와 비공개 접수 화면에 개발 상태를 표시한다. 검토를 통과한 W1 후보에 승인된 내용 지문과 연결된 재실행 결과가 있을 때만 수정 후 답변을 표시하며 검토 당시 답변과 이유를 유지한다. 휴먼 재검토·의미 모호성·병합·운영 반영은 별도 결정이다. 브라우저는 검토 상태를 보존하며 새로고침이 과거 기록을 현재 승인으로 바꾸지 않는다. 재실행 관찰만으로 의미 정확성을 승인하지 않는다. 현재 통합 시험의 작업자/브라우저/CI는 합성 대체이며 실제 데이터 네이티브 재실행 시험은 실제 자율 수정과 구분한다. 이번 통합 전달에서는 실제 코드 작업자를 시작하거나 원본 그래프를 수정하지 않았다.

## 오래된 답변 재확인과 한도 내 연결 실행 — 2026-11-19

답변 정책은 무시되는 `.local/` 아래에 고정한 계획 `revalidation_binding`과 함께 `allow_stale_revalidation`을 명시적으로 켤 수 있다. 계획 지문도 정책 권한 검증에 포함된다. 원래 검토를 보존하고 신뢰된 네이티브 재실행에서 원래 스냅샷·순번 및 계획의 의미 그래프 지문을 확인한다. 별도 현재 문맥·응답은 기존 오류 보고를 계승하며 새 사람 판단이 아니다. W1 준비 전에 현재 소스를 검증한다. LLM 요청은 명시적 제공자·모델 설정으로 LLM을 유지한다. 과거 신원이 없으면 만들어내지 않고 알 수 없다고 밝힌다. 모델 신원은 설정·파일 메타데이터이며 전체 가중치 증명이 아니다. 작업자는 코드를 바꾸기 전에 문제가 여전히 재현되는지 확인해야 한다.

`tools/continue_answer_request.py --review REVIEW_FOLDER --policy QUALITY_POLICY --answer-policy ANSWER_POLICY --request REQUEST_ID --authorization OWNER_REFERENCE`는 W1 준비·실행이 시작되지 않은 중단 사전 검사만 명시적으로 이어간다. 이전 실패를 보존하고 하위 요청을 연결하며 원래 3600초 한도에서 앞선 실행 시간을 차감한다. 반복 호출은 같은 하위 요청을 사용한다. 이미 실행된 작업은 기존 누적 상태가 필요하며 이 명령으로 초기화할 수 없다. 별도 5회 한도도 유지한다. 자동 한도 갱신이나 운영 병합은 허가하지 않는다. 웹 상태와 접수 화면은 연결 실행을 따라가며 현재 재실행과 실제 작업 단계를 표시한다.

검증은 합성 W2/W1을 통한 오래된 소스 갱신, 원래 검토 보존, 신뢰된 연결, 연결 실행의 한도·중복 방지·실행 후 거절을 다룬다. 최종 컨트롤러 전체 검사 151개가 139.071초에 통과했다. 실제 작업자 결과는 별도로 보고한다. 합성 작업자 시험은 실제 답변 수정을 입증하지 않는다.

## 게시 검토 순서 명확화 — 2026-11-19

실제 답변 수정 시험은 원래 누락을 재현하고, 실데이터 답변에 근거 있는 소유자가 포함되는 후보를 만들었다. 후보는 컨트롤러가 실행한 검사 537개·복사본 재실행·브라우저 검사를 통과했지만 의미 승인을 받거나 게시되지는 않았다. 첫 게시 검토에서 새로 추가한 비공개 절대 증거 경로를 발견해 원래 증거를 바꾸지 않고 문서에서 제거했다. 두 번째 검토는 커밋 전 작업 후보의 게시와 의미 승인·병합 권한을 혼동했다. 후보와 두 거절 기록은 비공개로 보존했고 한도를 갱신하지 않았다. 운영자의 문서 수정 1회는 같은 W1 상태에서 두 번째 회차로 계산했다. 이 시험을 완전 자동 수정 성공으로 보지 않는다.

게시 검토 프롬프트는 커밋·CI보다 앞선 단계라는 점과 미승인 전용 브랜치를 게시할 기존의 신뢰된 권한을 명시한다. CI·독립 의미 검토·사람 재시험 대기와 병합 미승인 자체는 안전하지 않은 게시를 뜻하지 않는다. 실제 개인정보·범위 문제는 계속 차단하며 안전 검토 통과도 의미 승인을 부여하지 않는다. 이 명확화는 다른 실제 검토자로 아직 검증하지 않았다. 전달 집중 검사 48개가 68.517초에 통과했다. 이 기계적 검사는 모델의 지침 준수를 입증하지 않는다.

## 개발 검토 인계 — 2026-11-26

외부 컨트롤러의 `tools/handoff_server.py`는 대기 요청 진행 상태와 버전에 묶인
수정 전후 비교를 제공하는 로컬 화면이다. 저장된 질문·수정 이유·원래 답변·후보 답변,
반환 그래프 일부·답변 항목·경로·근거를 보여준다. 그래프 배치는 표시용이다.
후보 근거가 없으면 없다고 표시한다. 기존 큐·실행기 상태를 3초마다 읽으며
작업을 새로 시작하거나 한도를 보충하지 않는다.

답변 수정 실행이 성공하면 검증된 게시 보고서와 대응 재현 결과로 비공개 불변
인계 기록을 자동 생성한다. 독립 검토와 정확한 후보·기준 버전의 CI가 통과해야 하며,
재현 요청·소스 다이제스트·스냅샷·존재하는 그래프 내용 식별자가 일치해야 한다.
연결된 자료가 바뀌면 인계를 무효화한다. 브라우저 테스트 기록은 버전에 묶이며
이력을 추가로 보존하고 최신 기록을 별도로 표시한다. 로컬 비인증 메모이므로
병합 권한을 부여하지 않는다.

`tools/delivery_handoff.py merge`는 작업자의 명시적 실행으로, 통과 테스트 기록,
사용자 승인 참조와 신뢰하는 검사 명령 인자 배열이 필요하다. 대상 체크아웃이
깨끗해야 하고 저장소, 로컬·원격 기준 버전, 원격 후보 버전이 정확히 일치해야 한다.
기록된 커밋을 병합하고 트리 일치를 확인한 뒤 병합 후 검사를 실행한다.
각 검사는 600초, 전체는 3600초 한도다. 미커밋 변경이나 버전 이동을 확인한 뒤
강제 옵션 없는 일반 푸시를 수행한다. 실패·중단된 병합은 기록되고 조용히
재시작하지 않는다. 검사 실패 시 로컬 병합을 보존하고 푸시하지 않으며,
복구는 작업자가 판단한다. 웹 서버에는 병합·명령 실행·작업 재시작 API가 없다.

사용자는 통과 테스트 후 필수·금지 답변 항목 ID를 명시해 회귀 사례로 보존할 수 있다.
사례와 데이터 연결은 비공개다. 이후 같은 입력의 후보 재현 결과는 인계 전에 이 조건을
검사하며, 다른 질문·스냅샷은 적용 대상이 아니라고 표시한다. 독립 회귀 실행 명령은
새 외부 폴더에서 신뢰하는 재현을 실행하고 소스·요청·데이터 식별자와 조건을 검사한다.
사례는 자동으로 생성한 정답이나 일반 정확도 증명이 아니다. 읽기 전용 `inspect`는
다른 방식으로 이미 병합한 작업의 Git 조상 관계를 기록한다. 새로운 승인을
만들거나 과거 전달 보고서를 다시 쓰지 않는다.

```sh
python3 tools/handoff_server.py --port 8780
python3 tools/delivery_handoff.py register --report REPORT.json --review REVIEW.json --observation REPLAY.json
python3 tools/delivery_handoff.py inspect --packet PACKET.json --target TARGET_CHECKOUT
python3 tools/delivery_handoff.py retest --packet PACKET.json --decision pass --reason 'What was tested'
python3 tools/delivery_handoff.py preserve --packet PACKET.json --required claim:STATE_ID
python3 tools/delivery_handoff.py merge --packet PACKET.json --target TARGET_CHECKOUT --approval projects/.local/merge-approvals/PACKET_ID.json
python3 tools/delivery_handoff.py regression --case CASE.json --target TARGET_CHECKOUT --command TRUSTED_REPLAY_ARGV.json --expected-head CURRENT_FULL_SHA --output .local/NEW_REGRESSION
```

인계·보고서·검토·재현 파일은 모두 컨트롤러 `.local/` 아래에 있어야 한다.
검사 파일은 명령 인자 배열들의 JSON 배열이다. 재현 파일은 새 증거 폴더를 나타내는
`{output}`이 들어간 명령 인자 배열이며 `review-replay.json`을 생성해야 한다.
브라우저 메모에서 셸 명령을 받지 않는다. 소스·검토·CI 검사는 기존의 한도 있는
실행기가 담당한다. 백그라운드 스케줄러·금액 계측·임의의 다음 목표 선택은 추가하지
않았다. 이번 전달은 CoRA 코드와 원본 데이터를 바꾸지 않는다. 로컬 사용자는
비공개 증거에 접근할 수 있으며, 루프백·세션 보호는 다중 사용자 인증이나 운영체제
격리가 아니다. 화면의 승인 인계 범위는 답변 수정이다. 도메인 그래프 수정은
기존 복사본 결과와 별도 적용 정책을 유지한다.

### 신뢰 경계와 검증 세부 사항

인계 등록은 기존 재현 게이트의 전체 검증기를 재사용한다. 정확한 선택 레코드의
바이트, 응답의 질문·설정, 추적과 그래프 버전을 확인한다. 불변 보고서 식별자를
컨트롤러 상태, 소스에 묶인 실제 검사·검토 기록, 고정된 프로젝트·계약의 기준과
CI 게이트에 대조하며 설정된 브라우저 증거도 확인한다. 같은 증거 파일을 인계에
고정한다. 성공처럼 보이는 JSON을 임의로 만드는 것만으로는 충분하지 않다.

작업자는 실제 사용자 결정을 먼저 `authorize`로 기록한다. 이 명령은 신뢰하는
`projects/.local/` 아래에 버전·대상·검사에 묶인 불변 승인 파일을 만든다.
`merge`는 자유 형식 승인 문구 대신 그 파일을 사용하며, 대상 변경 전에 컨트롤러와
보호된 작업 입력도 재확인한다. 이는 작업자의 확인 기록이며 인간의 신원을
인증하지는 않는다. 검토 문구와 웹 메모로는 이 기록을 만들 수 없으며 작업자가
사용자 승인을 만들어내서는 안 된다. Git 호출은 60초 한도이며 병합 후 검사는
개별·누적 시간 한도를 유지한다.

```sh
python3 tools/delivery_handoff.py authorize --packet PACKET.json --target TARGET_CHECKOUT --reference 'Actual owner decision reference' --checks TRUSTED_CHECKS.json
python3 tools/delivery_handoff.py merge --packet PACKET.json --target TARGET_CHECKOUT --approval projects/.local/merge-approvals/PACKET_ID.json
```

회귀 사례는 과거 커밋에 영구 고정하지 않고 이후 버전에서도 실행하는 것이 목적이다.
기원 SHA·다이제스트를 보존하고, 매 실행은 `--expected-head CURRENT_FULL_SHA`,
깨끗한 체크아웃, 변경되지 않은 소스, 정확한 검토 바이트와 추적을 포함한 재현을
요구한다. 신뢰하는 재현 인자에는 `{review}`와 `{output}`이 모두 있어야 한다.
이번 소스 식별자는 새 관찰 결과에 대조하며 과거 사례의 소스 식별자로 대체하지 않는다.

신뢰하는 품질 접수 정책의 선택 항목 `handoff_console_url`로 루프백 화면 주소를
설정한다. 기존 접수 내역 화면이 이 주소로 연결하며, 상대 경로인 결과 URL은
CoRA 중계와 계속 호환된다. 비활성 예제에 이 항목을 포함했다. 이번 전달은
과거 실행 권한을 갱신하거나 정책을 대체하지 않는다. 새로운 승인 범위에는
명시적으로 설정한 접수 실행기를 사용한다.

`register --historical-only`는 과거 비교를 가져오되 테스트 통과·회귀 사례 채택·병합
권한을 부여하지 않는다. 실제 증거 재확인 실패를 기록하며 Git에서 병합을 확인해도
읽기 전용이다. 현재 EMNLP 비교는 이 모드다. 과거 브라우저 검사 폴더의 현재
파일 목록이 기록된 목록과 일치하지 않기 때문이다. 과거 보고서·증거·승인을
다시 쓰지 않았다.

### 전달 검증 — 2026-11-26

구현된 후보 상태다. 최종 로컬 전체 검사 **165개가 129.383초에 통과**했다.
인계 집중 검사 13개는 실제 임시 Git 병합·푸시, 검사 실패 시 푸시 차단,
버전·승인 변경, 재현 자료 오류와 HTTP 경계를 다룬다. 실제 CUA에서 저장된
EMNLP 전후 비교를 확인했고, 별도로 합성 사례라고 표시한 화면에서 테스트 기록,
회귀 조건 선택·보존, 새로고침 후 복원을 확인했다. 새로운 실데이터 수정 실행은 아니다.
독립 재검토는 최초의 연결·권한 지적이 수정됐음을 확인했으며, 심볼릭 링크 재현
증거를 거부한 뒤 마지막 집중 검토도 통과했다. 추가한 푸시 CI는 게시 버전에서
전체 검사를 다시 실행한다. CoRA 구현·원본 그래프·과거 실행 권한은 변경하지 않았다.

원격 CI는 Python 3.9를 위해 Ubuntu 22.04를 사용한다. 최초 Ubuntu 26.04
환경은 Python 3.9 설치 단계에서 실패해 검사를 실행하지 못했고 실패 기록을 보존했다.
실행 환경만 고정했으며 전체 검사 명령은 바꾸지 않았다.

## 자동 품질 개선 프로토콜 — 실험 단계

`tools/quality_improvement.py`에 한도 있는 재현·원인 검토·수정·고정 사례 평가·별도 검토를
추가했다. 검토 지적을 다음 시도에 자동 전달하며 회귀·실패 숨김·연속 두 번 미수락·사용자 결정
경계를 유지한다. 성공 후보도 자동 게시·병합 없이 사람 재시험에서 멈춘다. 고정 작업 ID가 누적
한도와 중단 기록을 보존한다.

CoRA 평가 연결기는 고정 합성 정답과 실원문 실행 검사를 결합한다. 실행 성공은 의미 정확도가
아니다. 설치된 에이전트 연결기는 읽기 전용 원인 검토/재검토와 한도 있는 쓰기 수정을 별도로
호출하고 기본 모델 설정을 유지한다. 비활성 예제 정책·토픽 계약은 실제 로컬 경로·보호 입력·
범위/예산 승인 참조를 설정해야 실제 실행할 수 있다. 스케줄러나 현재 모델 수정은 활성화하지
않았다. 실제 CoRA 결과 30개 원문·17개 실패를 접수했으며 아직 확정된 원인이나 정답은 아니다.
[프로토콜과 사용 순서](docs/quality-improvement-protocol.md)를 참고한다.

이전 단계의 입력·로그·결과 파일을 해시하고 이후 단계와 사람 재시험 전에 다시 대조한다. 증거가 바뀌면 후보를 무효화한다.

### 실제 실험 시간 제한 설정 — 2026-11-26

단계별 제한은 최대 3600초까지 설정할 수 있다. 각 명령은 계속 누적 실험의 남은 시간으로 제한되며, 시간이나 수정 횟수를 갱신하지 않는다. 사용자 승인 60분 실험 안에서 고정 원문 30개 평가를 완료할 수 있도록 한다.

### 무인 토픽 실험 — 2026-11-26

사용자가 승인한 실제 실험을 CoRA `fc832b79a15c3149e23ae2bae7cd1280079848aa`의 별도 작업 공간에서 누적 60분·5회 한도로 실행했다. 고정 합성 사례 8개와 실제 원문 30개의 결과는 통과 20개, 실패 18개였다. 실제 원문의 오류는 활동 이름 인용 실패 8건, 원문 근거 검증 실패 7건, 식별 이름 인용 실패 2건이었다. 실제 원문의 처리 성공은 의미 정확성의 입증이 아니다.

설치된 에이전트가 별도의 읽기 전용 진단을 완료하고 고객 업무의 대표 이름 정책에 대한 사용자 결정을 요청했다. 원문의 긴 표현과 보호된 짧은 예상 이름 모두 원문 근거가 있지만 설계에 공통 핵심 이름 규칙이 없기 때문이다. 실험은 수정·후보 재평가·별도 후보 검토 전에 `decision_required`로 중단됐다. 진단 주기 1회를 사용했으며 실제 수정은 적용하지 않았다. 원래 마감 시각과 비공개 증거 전체는 보존된다. 대상 commit·병합·활성 pool 교체·원본 그래프 변경은 없었다. 정책 질문의 답변 자체가 실행 예산 갱신을 뜻하지는 않는다.

검증: 실행기 집중 검사 18개 통과(16.366초), 전체 검사 183개 통과(162.208초), 변경 없는 CoRA 기준 검사 587개 통과(20.35초). 시간 제한 지원 버전 `4d02081ae892a7cd1df8e670c6bb6fdca7c844ba`의 push CI가 통과했다. 비공개 실행 증거는 무시된 `.local/quality-improvement/topic-unattended-20261126/`에 보관한다. 이 결과는 실패 재현과 결정 요청이며, 수정 완료나 품질 승인이 아니다.

### 사용자 승인 토픽 의미 평가 — 2026-11-27

CoRA 자체 평가기는 이제 `semanticVersion: 1`과 원문 기반 `semanticStatus`(`pass`, `fail`, `needs_review`)를 보고한다. 실행기는 진단용 `exactMatch` 대신 이 판정을 사용한다. 모호함은 `deferred`로 전달하며 전체 승인 조건을 충족하지 못한다. 의미 평가 사례를 기존 정확 일치 판정으로 대체하지 않는다. 평가 모델 응답의 식별 정보도 관측 모델 고정 검사에 포함하며 예제 정책은 기존 사례·평가 명령과 함께 새 의미 평가기를 보호한다.

이는 사용자가 명시적으로 승인한 평가 정책 변경이며 작업자가 통과하려고 정답을 바꾼 것이 아니다. 과거 실패 실험·원문·진단용 예상 이름은 유지한다. 새 의미 대상 설명은 대상·활동·범위와 보호된 명시적 식별 정보를 정의한다. 새 실험에는 새 고정 예상 기준이 필요하며 과거 종료 상태와 사용 예산은 초기화하지 않는다. 같은 로컬 모델의 별도 호출은 독립적인 사람의 의미 검증이 아니다. 자동 병합·그래프 승인·과거 실제 원문 오류 17건의 수정을 주장하지 않는다.

검증: 실행기 전체 검사 **184개 통과**, 최종 모델 식별 고정 변경 후 품질·연결 집중 검사 **19개 통과(17.307초)**. CoRA `5540e8f`는 회귀 검사 596개와 실제 합성 의미 평가 8개를 통과했다. 고객 업무의 이름 정확 일치 진단은 false를 유지하고 의미 판정은 통과했다. 새로운 원문 30개 무인 수정 실험은 실행하지 않았다.

### 실제 원문 수정 재실험 결과 — 2026-11-27

사용자가 승인한 새 60분·5회 실험에서 의미 사례와 동일 원문 30개를 고정했다. 기준 결과는 통과 21개·실패 17개이며 합성 사례 8개는 모두 통과했다. 읽기 전용 작업자는 실제 의미 정답 부재를 원문 형식 수정까지 막는 사유로 보아 결정 요청으로 중단했고, 임시 파일을 만들 수 없어 pytest 시도도 실패했다. 상위 감독은 보호된 예상 기준·검증기를 바꾸지 않고 기존 허용 범위인 제한적 prompt-format 수정을 선택했다. 이 개입은 무인 운영의 성공으로 계산하지 않는다. 최초 실험과 권한 기록은 유지했다.

감독 후보 주기 2회는 최초 마감 시각을 사용했으며 진단 포함 총 3회였다. 첫 후보는 식별 `reason` 누락으로 취미 회귀가 발생해 평가를 중단했다. 다음 후보는 필수 필드를 명시하고 CoRA 회귀 검사 602개를 통과했지만 실제 평가는 누적 마감 전에 합성 사례 4개만 완료했다. 프로젝트는 빈 식별 응답으로 실패하고 나머지 3개는 통과했다. 감독 후속 실행은 `budget_exhausted`다. 최종 동일 원문 후보 비교·독립 후보 검토·의미 승인·병합은 없었으며 원문 오류 17건은 수정 검증되지 않았다. 부분·실패 증거는 무시된 `.local/quality-improvement/topic-runtime-retrial-20261127/`에 보존한다. CoRA 실험 후보 `171ab3a`는 수락되지 않았다. 추가 30분은 요청했지만 중단 시점에 승인되지 않았으며 마감이나 횟수를 초기화하지 않았다.

### 승인 연장 완료, 수락 없음 — 2026-11-27

사용자가 총 5회를 유지하며 30분을 추가 승인했다. 사용한 권한은 이제 90분·5회다. 최초 실험과 모든 실패·부분 실행은 변경 없이 보존한다. 4번째 주기는 기준 첫 호출 프롬프트를 복원해 검사 602개·합성 사례 8개를 통과했지만 실제 원문 부분 상태에 개선이 없었고 예비 검토에서 식별 대상 변경 가능성을 지적했다. 5번째 주기는 이미 원문으로 확인된 식별 값 보존, 별도 동일 대상 검사, 정확한 필드별 수정 피드백과 적대적 회귀 사례를 추가했다.

최종 증거: CoRA `9485160`, **검사 607개 통과(21.34초)**, 합성 의미 사례 **8/8 통과**, 고정 실제 원문 **30/30 평가**. 처리 오류 원문은 **17 → 13건**(38개 처리 점수 통과 21 → 25, 실패 17 → 13, 사례 단위 처리 회귀 없음). 수락 항목은 14 → 17개, needs_scope는 4 → 6개로 늘었다. 사례 단위 실행 점수는 정상 보류를 처리 완료로 보므로 비공개 항목 단위 감사에서 새 보류를 별도로 기록하며 의미 수정으로 인정하지 않는다.

후보는 수락하지 않는다. 상위 감독 검토에서 리뷰어 알림을 저자 논문 제출 후보로 승격한 문제가 확인됐다. 최종 독립 검토는 판정 없이 시간 초과됐고 예비 검토는 수정을 요청했으며, 소스 보호 지적을 반영한 것만으로 최종 통과를 뜻하지 않는다. 5회를 모두 사용했다. 병합·정식 그래프 변경·활성 pool 교체는 없었다. 자체 실행 증거·비교·명시적 연장 권한·`final-outcome.json`은 무시된 `.local/quality-improvement/topic-runtime-retrial-20261127/`에 있다. 최종 상태는 처리 실패 13건과 의미 역할 문제를 남긴 budget_exhausted다. 다음 우선순위는 원문 기반 사용자 역할·저자 관계 검증이며 별도로 승인된 추가 한도가 필요하고, 몰래 재시도하거나 초기화하지 않는다. 자동 진단 중단 후 감독 복구였으며 무인 폐쇄 반복의 성공은 아니다.

### 맥락별 해석 결과 처리 — 2026-11-27

CoRA는 토픽 pool 저장 전에 맥락에서 생성한 대안·조건·질문과 원문 그대로의 평가 기록을 제공한다(대상 저장소 설계/16). 실행기는 독립적이며 대상 모듈을 가져오지 않는다. 실행 판정 v2는 `needs_scope`, `interpretation_deferred`, `interpretation_revision_required`를 수락·미해결이 섞인 결과까지 포함하여 `deferred`로 전달한다. 검증된 수정이나 코드 실패가 아니다. 맥락 검토 무효는 처리 실패로 유지한다. 실패가 없는 기준 평가는 미해결이면 `needs_context`, 모두 통과하면 `no_repair_needed`에서 멈추고 개발 작업자를 실행하지 않는다. 두 종료 기록도 무결성 검사를 유지하며 병합·Knowledge를 승인하지 않는다. 기존 실패→보류를 수정 성공으로 숨기지 못하는 검사는 유지한다.

선택적 `context_fixtures` 설정은 자체 맥락 평가기로 고정 `context:` 사례를 추가한다. 누락·중복 항목은 차단하며 평가기·모델 식별 기록을 보존한다. 예제 계약은 맥락 구현·검사·설계 수정을 허용하되 맥락 사례·평가 명령은 보호한다. 실행 v2는 사례 예상 해시를 바꾸므로 새 목록을 만들고 과거 실험을 재사용·덮어쓰지 않는다. 자동 실행·예산 갱신·모델 학습·다른 이벤트 검색·게시는 도입하지 않는다. 이전 90분·5회 실험은 소진·미수락 상태로 보존한다. 사용자가 새로 요청한 구현이며 과거 실험의 연장·초기화가 아니다.

검증: 실행기 전체 **188개 검사 통과**, 최종 집중 **23개 검사 통과(23.393초)**. CoRA 연결은 **634개 검사**와 변경하지 않은 primary 선택 기준의 제한적 로컬 모델 시험 4건을 통과했다. 실제 원문의 불확실한 역할은 보류했으며 일반 의미 정확성이나 기존 처리 실패 13건의 해결을 입증하지 않는다. 독립 전달 검토는 대기 상태이며 병합이나 과거 실험 한도 갱신은 없다.

최종 버전 연결 재검증: CoRA **634개 검사 통과(21.26초)**, 실행기 **188개 검사 통과(148.184초)**, 변경하지 않은 primary 선택 모델 시험 **4/4개 통과**. 실행기의 시간 한도 오류 실행은 보존했고 코드나 검사 예산을 바꾸지 않은 전체 재실행은 통과했다. 검사 로그와 모델 출력은 실행 전후 파일 해시에 연결한다. 이는 프로토타입 전달 증거이며 병합 승인이나 일반 의미 정확성의 입증은 아니다.

전달 검토 완료: 별도 읽기 전용 후속 검토가 다섯 기준을 모두 통과했고 차단 항목이나 결정 요청은 없었다. 앞선 수정 요청과 실패 검사는 보존한다. 이 최종 상태 주석은 문서만 바꾸며 게시와 병합은 별도 단계다.

### 원문 간 맥락 평가 — 2026-11-28

대상은 맥락 평가 전에 현재 개체 snapshot 안의 실제 원문을 제한적으로 검색하고,
자체 토픽 평가기는 고정 manifest만 검색한다. 실행기는 대상 코드를 가져오지 않고
실행 예산도 바꾸지 않는다. 선택적 `additional_context_fixtures` 경로는 자체
`--additional-fixtures` 인자를 통해 기존 `context_fixtures`에 보호된 원문 연결 사례를
추가한다. 기존 사례 해시는 유지하며 중복 ID·평가 누락·기본 사례 없이 추가 사례만
지정한 설정은 거부한다. 사례 집합이 달라지면 새 고정 목록을 만들며 과거 실험을
재시작하거나 다시 채점하지 않는다.

예제는 새 검색 모듈·검사를 허용 경로에 명시하고 새 합성 원문 맥락 사례를 보호한다.
관련 원문 조회가 불완전하면 정상 맥락 `deferred`로 남고 검색 원문은 pool hit를
늘리지 않는다. 모델/처리 결과 누락·무효는 기존 실패 숨김 방지 정책의 실패로 유지한다.
보수적 미채택을 검사할 수 있지만 실행기나 모델은 의미적 진실을 인증하지 않는다.
그래프 탐색·대안 재작성·원본/그래프 변경·새 수정 실험 실행은 이번 전달에 포함하지
않는다. 새 읽기 전용 검토 계약은 `contracts/quality/contextual-source-retrieval.json`이다.
확장 검증 결과는 대기 상태이며 이전 188개 검사 결과는 과거 기록이다.

확장 회귀 검증: 실행기 **190개 검사 통과(139.761초)**. 기존 사례 해시 유지·추가 사례 전체 평가·중복/기본 사례 누락 거부를 포함한다. 대상에서 실패한 긍정 모델 사례는 실패로 유지하며 정상 맥락 보류를 긍정적인 의미 수정으로 계산하지 않는다. 과거 실험이나 실행 예산을 갱신하지 않았다.

확장 검증 — 2026-11-28: 코드에 연결한 CoRA **663개 검사 통과(22.47초)**,
실행기 **190개 검사 통과(139.761초)**. 마지막 로컬 Gemma 시험은 변경하지 않은
primary 선택 기준 **5/5개**를 충족했다. 연결된 실제 원문의 참여 근거로 원래 가설을
선택하고 다른 제출 연도로 저자 참여를 승격하지 않는 경우를 포함한다. 긍정 사례는
연결과 해석을 나눠 평가했다. 앞선 시험 세 번(4/5·3/5·4/5)은 비공개 증거에 실패로
보존하며 소급해서 통과로 바꾸지 않는다. 코드에 연결한 실제 검색 시험은 이벤트
3,840개 중 검토 원문 외 일치 단서 242개에서 전체 원문 3개를 유지하고 239개를
미검토로 기록했다. 이는 검색 동작 검증이며 의미 정확성이 아니다. UI 소스 검토·
JavaScript 문법·diff 형식 검사는 통과했고 브라우저 조작이나 활성 미리보기 교체는
하지 않았다. 독립적인 읽기 전용 전달 검토는 대기 상태다. 기존 원문 처리 실패 13건은
재실험하거나 해결했다고 주장하지 않는다. 원본/그래프 쓰기·과거 수정 예산 갱신·
자동 대안 재작성·PR·병합은 없다.

최종 전달 후보 — 2026-11-28: **CoRA 664개 검사 통과(22.73초)**,
**실행기 190개 검사 통과(139.761초)**. 자체 합성 기준 평가 격리 보완 후 변경하지
않은 모델 시험 다섯 건이 전체 코드에 연결된 후보에서 다시 **5/5개 통과**했다.
일반 합성 기준 사례는 이름이 같아도 서로 독립된 상황이므로 보강 검색 범위를
비워 둔다. 실제 평가는 manifest만 사용하고 명시적인 원문 연결 사례는 자체 관련
원문 집합을 제공한다. CLI 통합 검사는 이 구분을 확인하며 모델 정확성을 주장하지
않는다. 마지막 실제 검색도 원문 3개를 조회하고 미검토 239개를 기록했다.

첫 독립 검토는 판정 없이 시간 초과됐으며 통과로 취급하지 않는다. 간결한 증거를
사용한 읽기 전용 후속 검토는 대기 상태다. 앞선 검사·모델 실패와 검토 출력은
보존한다. 이 확장은 기존 추출·동일성·의미 검증을 통과한 뒤 실행하며 앞 단계의
`no_subject`나 의미 거절을 자동 복구하지 않는다. 활성 미리보기·그래프 데이터·
과거 수정 한도는 그대로이며 그래프 탐색과 대안 재작성은 보류 상태다.

검토 후 검증 — 2026-11-28: 기준 시점 보완 후 코드에 연결한 CoRA 회귀는
**678개 통과(23.44초)**이고 변경하지 않은 모델 시험도 다시 **5/5개 통과**했다.
실행기 코드는 **190개 검사** 증거와 계속 일치한다. 실제 원문 검색도 유지 원문
3개/미검토 239개로 동일하다. 새 무효 기준 시점 사례 14개는 빈 범위와 불일치 범위의
명시적 검색도 포함한다. 관련 기록이 없으면 원문 간 검색을 요청하지 않으며 단일
원문 주장은 시간적 보강 근거를 얻었다고 주장하지 않고 기존 동작을 유지한다.
독립 검토의 수정 요청은 보존하고 해당 부분의 후속 검토를 진행할 예정이다.
원본·그래프·예상 정답·기준 횟수·과거 실험 한도는 바꾸지 않았다.

전달 검토 완료 — 2026-11-28: 독립적인 읽기 전용 후속 검토가 다섯 기준을 모두 통과했고 차단 항목이나 사용자 결정 요청은 없었다. 앞선 시간 초과·수정 요청·실패 시험은 보존한다. 이 상태 주석은 문서만 바꾸며 commit/push는 브랜치 전달이지 병합이나 의미 채택이 아니다.

## 맥락 수정 검토 연결 — 2026-11-28

사용자가 요청한 CoRA 대안 수정 확장의 읽기 전용 전달 검토 계약
`contracts/quality/contextual-revision-candidates.json`을 추가했다. 실행 시 후보 생성·
재검증·검토 UI·사용자의 pool 반영은 모두 CoRA에 있으며 컨트롤러에 대상 import나
새 실행 기능은 없다. 원문·hit·승인·게시와 소진된 과거 수정 실험 경계는 그대로다.
현재 대상 검증과 독립 검토 판정은 해당 버전의 비공개 전달 보고서에 기록한다.
컨트롤러 검사 190개 결과는 앞선 원문 검색 작업의 기록이며 이번 새 실행 결과가 아니다.
병합 권한은 없다.

검증: 대상696개 검사와 고정 합성 Gemma 수정 사례2/2 통과. 최종 독립 재검토는
다섯 기준 모두 통과했다. 앞선 시간 초과와 수정한 지적 두 건을 보존한다. 컨트롤러 실행
코드는 그대로이며 계약 JSON·언어 표시를 확인했다. 정확한 커밋·CI는 비공개 전달 보고서에 기록한다.

## 기존 노드 후보 실행 연결 — 2026-11-28

`tools/node_repair_service.py`는 기존 고정 명령·프로세스 그룹 마감·파일 잠금 기능을 사용하는 독립 루프백 서비스를 추가한다. `projects/cora-node-correction.example.json`을 참고해 `projects/` 아래에 신뢰할 수 있는 활성 정책을 설정하고 `PYTHONPATH=/path/to/cora/src python tools/node_repair_service.py --policy projects/.local/node.json --port 8786`으로 실행한다. CoRA는 `--topic-workflow-endpoint http://127.0.0.1:8786`으로 연결한다. 기존 혼합 노드·Recall 접수와 별도 서비스이며 과거 실험 한도를 갱신하지 않는다.

연결에는 저장된 접수의 64자리 16진 ID만 전달한다. 세션 토큰·Host/Origin·JSON 크기·고정 경로 검사로 로컬 API를 보호한다. 로컬 메모는 인증된 신원이나 운영 반영 권한이 아니다. 설정된 도메인 명령이 지정된 비공개 검토 DB의 기록을 읽고 그래프·snapshot·원문 연결을 검증한다. 컨트롤러가 대상 패키지를 가져오지 않는다. `.local/node-repairs`의 영속 큐가 한 번만 실행하며 마감과 실패·중단 증거를 보존하고 실행 중 중단된 작업을 재접수하지 않는다. 정책·계약·대상 소스가 달라지면 시작과 완료를 차단한다. 서비스 잠금으로 큐 소유자를 하나로 제한한다.

`contracts/cora/node-correction.json`은 원문 근거가 있는 후보 주석, 즉 이름 수정·검토 분류·제외 제안만 허용한다. 작업자는 정식 그래프 변경·Recall 수정·코드 편집·승인·게시를 하지 않는다. 근거 누락·용량 초과·모호함·기타 요청·한도 소진은 범위 판단을 위해 멈춘다. 화면에서 새 요청을 제출하고 저장된 요청의 명시적 시작·상태 확인을 할 수 있다. 후보 의미 검사는 같은 로컬 모델로 하므로 독립 증명이 아니다. 근거 있는 후보도 사용자 검토와 추후 별도 범위의 반영 기능이 필요하다.

검증과 실제 연결 증거는 전달 주석에 기록한다. 실데이터 수정 의미 정확성·운영체제 격리·자동 그래프 반영을 입증하지 않는다.

## 노드 서비스 전달 검증 — 2026-11-28

최종 연결 시간 제한·컨트롤러 코드 식별값 추가 전 전체 컨트롤러 검사에서 **195개가 147.856초에 통과**했다. 추가 후 노드 서비스 집중 검사 5개를 다시 통과했다. 게시 시 최종 커밋의 push CI도 필수로 확인한다. HTTP Origin/토큰 보호·ID 전용 입력·영속 중복 상태 전이·만료/중단 한도 재시작 거절·권한 파일 변경·잘못된 작업자 결과 식별값을 검사한다. 복사한 CoRA 검토 DB의 8784 화면에서 시험 요청을 제출해 실제 8787 서비스와 실제 CoRA 도메인 하위 프로세스까지 실행했다. 전체 원문 용량 제한으로 `decision_required`가 됐고 화면에 이유가 표시됐다. 시작을 반복해도 결과와 마감이 유지됐다. 이는 실행·실패 경로 증거이며 실데이터 수정 성공의 증거가 아니다. 이후 CoRA의 `other` 범위 조기 차단은 결정적 검사로 확인했으며 과거 시험 기록으로 주장하지 않는다.

현재 CoRA 검사는 740개가 21.36초에 통과했고 JS 문법 검사도 통과했다. 작은 Gemma 합성 이름 수정 후보 하나는 앞선 작업 유형·원문 ID 오류 두 번을 거절한 뒤 통과했다. 보존 로그로 도메인 일반 의미 품질을 입증하지 않는다. 실제 8783은 실제 검토 DB와 외부 8786 서비스에 연결했다. 읽기 전용 점검에서 양쪽 활성 상태와 시험 접수 0건을 확인했다. 시험에는 별도 복사 DB를 썼다. 원본 그래프·snapshot 해시는 그대로다. 독립 소스/문서 검토와 게시 버전은 비공개 전달 보고서에 보존한다. 과거 실험·운영 반영·병합을 시작하지 않았다.

## 감시 작업자와 시간 한도 보완 — 2026-11-28

첫 컨트롤러 독립 검토에서 시간 역행과 고아 작업자 보호를 요청했다. 큐 기록에 시계 시간과 시스템 단조 시간을 함께 연결했다. 실행 시 남은 시간 중 작은 값을 사용하며 시계 역행·호환되지 않는 부팅/시간 기준·단조 시간 초기화는 판단 필요로 멈춘다. 재시작·중복 요청은 원래 값을 유지한다.

`tools/node_job.py`는 고정 명령을 별도 하위 프로세스 그룹에서 감시하며 단조 시간 마감과 실제 서비스 부모 신원을 확인한다. 서비스가 사라지거나 중단 신호를 받거나 마감을 넘으면 작업자 그룹을 종료하고 3초 후 필요하면 강제 종료한 뒤 결과를 기록한다. 직접 작업자가 끝나도 같은 그룹의 하위 프로세스를 종료한다. 복구는 감시 작업자 증거를 기다리며 종료를 확인할 수 없거나 그룹이 남아 있을 가능성이 있으면 서비스 재시작을 거절한다. 신뢰하는 작업자의 생명주기 관리이며 악성 프로세스의 운영체제 격리는 아니다. 고의로 그룹을 벗어난 작업자나 강제 종료된 감시 작업자는 운영자 정리가 필요하고 자동 재개하지 않는다.

집중 검사 9개가 6.960초에 통과했다. 실제 하위 프로세스의 마감 종료·부모 SIGKILL 후 종료·시계 역행·감시 증거 누락을 확인한다. 앞선 195개 검증은 이 보완 전 기록이며 최종 소스 전체 검사·독립 재검토는 비공개 전달 기록에 보존하고 최종 커밋 CI도 필수다. 최신 CoRA는 이름 근거 보완 후 742개 검사를 통과했다. 자동 작업자는 인용문에 없는 의미상 별칭을 decision_required로 남기며 토픽 pool 의미상 동일성 규칙을 바꾸지 않는다.

## 최종 감시 작업자 마감 보완 — 2026-11-28

두 번째 검토에서 폴링 경계 문제가 발견됐다. 마감 직후 끝난 작업을 완료로 볼 수 있었다. 이제 폴링이 끝난 뒤에도 단조 시간을 보수적으로 재확인해 늦은 종료를 마감 소진으로 분류한다. 서비스는 원래의 절대 단조 시간 마감을 전달하므로 실행 준비 시간으로 작업 시간이 늘어나지 않는다. 폴링 사이 종료와 종료 신호 직전에 프로세스가 사라지는 상황을 모사하는 음성 회귀 검사를 추가했다. 후자도 감시 종료 증거를 기록한다. 현재 양성/음성·전체 검사 로그에는 실행 전후 소스 manifest와 로그 해시를 비공개 `revision-evidence.json`에 연결하고, 영문/한글 비공개 전달 보고서에서 과거 결과와 최종 버전을 구분한다. 앞선 9개·199개 검증은 이 후속 보완의 증거가 아닌 과거 기록이다. 최종 검사 전용 보완에서는 잘못된 후보 식별값과 작업자 실패 코드를 분리하고, 구조상 유효한 후보도 프로세스가 실패하면 게시되지 않는지 확인한다. 실행 코드는 그대로이며 현재 집중 검사와 이전 전체 검사의 버전 연결을 비공개 보고서에서 구분하고 최종 커밋 CI도 필수다.

## 의미를 모르는 노드 조사 — 2026-11-29

노드 수정 계약은 읽기 전용 `diagnose` 접수를 명시적으로 허용한다. 기존의 고정 도메인 작업자 명령, 변경 불가 접수·그래프 연결, 단일 호출과 시간 한도를 그대로 적용한다. CoRA는 전체 원문을 순차 조회하고(최대 200개·각 최대 1,000,000자) URL·본문 용례와 미해결 범위를 보고하며 결과는 `decision_required`로 남긴다. 의미 수정 승인, 그래프 변경, 추가 작업 주기나 자동 시간 연장은 허용하지 않는다. 컨트롤러는 도메인 코드를 가져오지 않으며 분석·보고서 표시는 CoRA에 둔다. 모델 수정기의 원문 1–5개·23,000자 한도는 조사와 별개로 유지한다. 검증: 소스·계약 검토이며 컨트롤러 실행 코드는 바뀌지 않았다. 일관성 검토 전 CoRA 초기 집중 검사 52개·전체 회귀 748개가 통과했다. 최종 일관성 수정 검증은 집중 53개·전체 749개 통과다. 현재 컨트롤러 회귀 202개가 155.675초에 통과했다. Usp 실원문 조사는 28개 중 22개를 확인했고(6개 조회 불가), 확인한 원문에서 URL 용례 128회·URL 외부 용례 0회이며 완전한 의미 입증은 아니다. 원문 발췌는 비공개로 유지한다.

## 현재의 요약 우선 검토 계약 — 2026-11-29

사용자가 승인한 정책은 기존 200개 조사를 대체한다. 선택 원문 최대 50개, 요약 우선 재사용, 자동 원문 전환 금지, 근거·입력량 계획과 별도 LLM 선택을 적용한다. 부분 발췌 요약은 별도 비공개 검토 DB에만 저장할 수 있다. 원문 해시·이벤트 지문·조사 시점·생략 및 최신성 한계를 보존하며 Knowledge가 아니다. 요약이 없거나 만료되면 명시적인 원문 요청이 필요하다. LLM의 요약 참고 검토는 그래프 변경 승인이나 전체 원문 의미 입증이 아니다. 기존 수정 후보는 전체 원문 1–5개 검증과 메시지 23,000자 한도를 유지한다. 실제 모델 단계마다 호출 전에 크기를 다시 확인하며 이전의 작은 단계는 이미 실행되었을 수 있다. 컨트롤러는 고정 명령·변경 불가 접수·단일 호출·예산 재시작 금지 기록·기존 시간 한도를 유지한다. 대상 코드 가져오기는 추가하지 않았다. 계획 검사는 CoRA 도메인 소스·API가 수행하며 컨트롤러 Python 실행 코드는 바꾸지 않았다.

저장소 정리: 두 main을 갱신했고 CoRA는 현재 Knowledge 개발을 버리지 않고 병합했다(통합 검사 956개·해당 커밋 CI 통과). 깨끗하고 미사용인 CoRA 작업 폴더 4개는 무시된 데이터의 보관·해시 검증 후 제거했다. 미커밋·실행 중 작업 폴더와 데이터는 보존했다. 기존 작업 폴더를 재사용하고 브랜치를 짧게 유지한다. 새 작업 폴더는 작업마다 만들지 않고 실제 격리가 필요할 때만 만든다. 최종 소스 검사·검토와 해당 커밋 게시 CI는 별도로 기록한다. 요약만으로 만든 토픽 제안은 pool hit를 추가하지 않으며 명시적 원문 검증이 필요하다. 의미 요약·외부 버전 변경 알림·토큰 기반 예산·여러 원문 맥락 승인 범위는 미구현이다.

### 전달 검증 — 보수적 검토

현재 CoRA 전체 회귀 **972개가 29.42초에 통과**했다. 컨트롤러 재실행은 **202개가 152.544초에 통과**했다. 최초 전체 검사는 GitHub 권한 사전 점검 중 누적 마감 소진으로 한 사례가 실패했으며 원본 traceback을 보존했다. 시각·시간 소진 원인은 확정하지 않았다. 동일 사례는 변경 없이 단독 실행에서 1.309초에 통과했다. 제품 시간 한도나 단언을 완화하지 않았다. 현재 컨트롤러 실행·감시 집중 검사는 12개가 6.946초에 통과했다. 최종 회귀는 추출 입력의 URL을 가리면서 원문 URL 출처·원문 버전 식별을 보존하고, LLM 호출 중 승인된 요약이 바뀌면 참고 결과를 폐기하는 경로도 검증한다. 실제 웹 실행은 원문 28개 중 22개를 확인하고(6개 조회 불가) 요약을 저장했다. 이후 별도의 명시적 22개 요약 범위에서 캐시 22개를 재사용하고 **원문 조회 0회**를 확인했다. 요약이 없는 사전 계획은 원문을 자동 조회하는 대신 실행을 막았다. 이는 연결·보호 검증이며 일반적인 LLM 토픽 정확성은 아니다. 최종 소스 목록 해시·검사 로그·브라우저 기록·독립 검토는 무시된 비공개 근거로 보존하며 최종 게시·main CI는 별도 보고한다.

## 통합 작업 — 2026-11-29

실험적 관리자가 기존 개발 전달·품질 개선 후 전달·답변·노드 경로를 문제 ID 하나로
연결한다. 권한 입력·누적 마감·중복 실행 방지·버전에 연결된 휴먼 테스트 메모를
유지한다. 기존 검토 화면에 이 작업들이 표시된다. 선택적인 신뢰된 Recall 접수
경로도 원래 답변 정책·마감을 보존한다. 새 작업 폴더·스케줄러·자동 병합·과거 한도
갱신은 추가하지 않는다. [통합 설계](docs/04-unified-work-items.md)를 따른다. 구현과 실제 파일럿 수용을 구분하며
최종 검증은 비공개 버전 연결 근거에 기록한다.

## 통합 시험 보강 — 2026-11-29

최초 실제 CoRA 문서 시험은 자동 수정 두 회를 사용했다. 독립 검토가 문서 안의 현재
검사 결과와 설정 시 자동 외부 조사가 시작되는 동작의 설명 오류를 발견해 작업자가
둘 다 수정했다. 다음 게시 검토는 긍정이었으나 기존 게시 권한·병합 보류를
`decision_requests`에 넣어 미완료로 중단됐다. 원래 결과와 소진 한도를 보존하며
의미적 수락이나 병합을 주장하지 않는다.

게시 검토는 긍정 결과의 모순된 메타정보에 대해 한 번만 한도 안에서 형식을 재확인한다.
결정 배열을 직접 비우거나 진짜 부정 안전성 판정을 재시도하지 않는다. 수락한 의미 검토는
형식 재확인을 포함해 실제 원시 결과 파일을 가리킨다. 실행 폴더 밖의 영속 할당 원장으로
폴더 전체 손실이 새 한도를 만들지 못하게 한다. 운영자 전용 `revalidate`는 실행기만
바뀐 후 완료한 후보의 원래 근거를 다시 대조하며 작업 재시작·계약/한도 변경·병합 승인은
하지 않는다. 최초 할당은 업그레이드 전에 날짜가 있는 유지보수 담당자의 이전 확인 기록으로
보존했으며 원래부터 원장이 있었다고 주장하지 않는다. [설계](docs/04-unified-work-items.md)를 따른다. 보강 소스의
검사·검토·새 승인 시험은 별도 기록하며 최초 실패를 성공으로 바꾸지 않는다.

게시 경로 식별 보완: 실제 파일럿 검토는 safe=true와 절대 파일 경로를 반환했다. 컨트롤러가 상대경로와 잘못 비교해 중단했다. 이제 동일한 저장소 상대 파일 식별만 허용하고 외부·상위 이동·중복 경로를 거절하며 원본 검토 기록을 보존한다. 집중 검증은 외부에 기록하며 실제 파일럿은 아직 수락되지 않았다.

## 검토 전용 복구

중단된 일반 전달 검토는 운영자 전용 `prepare-review`·`resume-review`로 검토만 재개할 수 있다. 이전 실패/수정 횟수를 보존하고 구현·게시 없이 고정 검증을 재사용한다. 정확한 후보와 제한 시간을 지정한 새 사용자 승인이 필요하며 부정 판정·근거 변경을 우회하지 않는다. [검토 전용 복구](docs/05-review-only-recovery.md)를 따른다. 실제 CoRA 수락은 별도다.

## 실행 근거 보강

일반 작업은 원래 실제 시각 마감과 단조 시계 한도를 함께 감시기에 전달한다. 절전이나 시각 전진은 더 짧은 한도를 늘리지 못하며 시각 후퇴는 실행을 중단한다. 단계 시간 초과·중단 기록은 프로세스 그룹 종료 전에 저장한다. 감시기는 자식 실패와 정상 완료를 구분한다.

브라우저 정책은 `validator_outputs`에 정확한 상대경로를 선언할 수 있다. 결과 파일은 검증 전에는 없어야 하고 검증 후에는 존재해야 하며 별도 기록에 해시로 연결되고 불변 시험 입력과 분리된다. 미선언 파일·입력 변경·결과 해시 변경은 거절한다. 기존 근거에도 엄격한 검증을 유지한다. 집중 검사와 전체 검사 결과는 전달 근거에 기록하며 기존 CoRA 시험을 재분류하거나 재시작하지 않는다.

## 휴먼 검토 표시

검토 화면은 통과·실패·미확인 검사를 구분하고 기준/후보 버전·변경 요약·코드 비교·검증 범위의 한계를 표시한다. 브라우저 기록은 화면에 표시된 정확한 보고서 식별 정보를 전달하며 오래되거나 없는 식별 정보는 거절한다. 작성 중인 내용은 백그라운드 갱신 시 보존한다. 기록은 해당 버전의 관찰이며 실행·한도·병합 권한이 아니다. 기존 답변 전후 비교도 유지한다.

## 제한된 상주 실행과 로컬 알림

`python tools/resident_runner.py run --config projects/.local/resident.json`은 이미 할당·승인된 작업 ID의 명시적 목록만 확인한다. `--once`는 한 번 확인하며 `stop`은 영속 중지 표시를 기록한다. 별도 불변 실행 시간 원장으로 재시작이나 가변 상태 손실이 서비스 한도를 갱신하지 못하게 한다. 권한 변경 시 중단하며 모호한 실행은 반복하지 않는다. 각 작업은 원래 마감과 상주 실행 마감 안에 끝나야 한다. 비활성 `projects/resident.example.json`은 권한을 부여하지 않는다.

완료·실패·판단 대기 이벤트는 중복 없이 `.local/notifications`에 비공개 저장하고 인증된 검토 화면에 표시한다. 이메일 전송·운영체제 알림 설치·자동 시작 서비스·자동 승인 생성은 포함하지 않는다. 상태가 같으면 조용히 유지한다. 실제 운영에는 승인된 작업을 지정한 활성 설정이 필요하며 기존 중단 파일럿을 가져와 실행하지 않는다.

## 승인된 목표 순서

`tools/goal_sequence.py`는 유한한 작업 목록·계약·기준 버전·공유 시간/주기 예약을 고정한다. 기본값은 현재 후보에 대한 휴먼 통과를 기다리며 명시적 `verified_delivery`는 기존 모든 검증을 통과한 뒤 진행할 수 있다. 부정적·오래된 기록, 누락 근거, 범위·기준 변경과 시간 소진은 실행을 중단한다. 운영자는 미할당 다음 작업의 기준에 대한 사용자 승인을 기록해 같은 폴더를 재사용할 수 있으며 범위·시간은 바꾸지 않는다. 상주 정책은 기존 `work_items`와 승인된 `sequences`를 확인할 수 있다. [운영과 한도](docs/06-resident-goal-sequences.md)를 따른다. 이번 전달로 실제 계획이나 과거 CoRA 시험을 시작하지 않았다.

## 독립 검토에 따른 보강

완료한 순서 작업도 다음 진행 전에 작업 근거 검증기를 다시 통과해야 한다. 필수 현재 휴먼 기록을 삭제하거나 오래된 통과 기록으로 바꿔 진행할 수 없다. 순서 수준의 판단 대기에는 운영자의 명시적 재확인이 필요하며 조용히 재시도하지 않는다. 상주 실행 오류는 작업별 불변 이력과 상세 서비스 종료 이유로 보존한다. 새 브라우저 근거는 모든 폴더·파일 항목과 권한을 연결하며 심볼릭 링크·특수 항목을 거절한다. 검증 결과 기록은 출력 메타데이터를 별도로 연결한다. 과거 근거를 더 강한 폴더 구조 보장으로 올려 해석하지 않는다. 합성 통합 검사로 이 실패 경로들을 확인하며 실제 CoRA 수락은 별도다.

## 검토 자료 — 2026-12-06

로컬 검토 화면은 현재 후보·검토 완료 후보·진행 중·미완료/이력을 구분한다. 검증 메타데이터 앞에 정확한 커밋 간 변경 내용을 표시하고 문서/구현에 맞는 검토 질문을 제공한다. 본문은 실행하지 않으며 미리보기는 80,000바이트로 제한하고 잘림을 명시한다. 표시 변경은 근거·메모·실행·병합 권한을 변경하지 않는다.

인라인 변경은 검증된 작업 시작 버전을 우선 사용하여 이전 브랜치 변경이 이번 작업을 가리지 않도록 한다. 별도 변경 비교 링크는 전체 병합 기준의 범위를 유지한다.

검토 가독성 개선: 본문 줄 간격을 1.8로 넓히고 문단·카드 간격과 읽기 폭을 조정했다. 원래 개발 지시문과 파일 통계는 접힌 참고 영역으로 분리하며, 지시문은 내용을 다시 쓰지 않고 문장별 문단으로 나눈다. 표시만 변경하며 승인·근거 정책은 바꾸지 않는다. 브라우저에서 확인하고 기존 표시·인계 회귀 검사는 별도로 실행한다.

## 운영 사이클 — 2026-12-07

버전에 연결된 영문·한글 휴먼 검토 가이드, 선택적인 가이드 필수 통과 게이트, 봉인된 과거 근거를 이용하는 같은 작업 폴더의 명시적 선행 기준, 제한된 상주 실행 재시작·중지·재개, 읽기 전용 운영 집계, 로컬 재발 알림을 남기는 승인된 검증 전용 회귀 재실행을 구현했다. [운영 설계](docs/07-operational-cycle.md)를 참고한다. 실제 활성화·모델 실험·검사·CI는 별도로 기록하며 구현만으로 휴먼 수락·OS 시작·원문 반영·무제한 실행을 의미하지 않는다.


### 시간 기록 잠금 충돌 수정 — 2026-12-07

실제 두 작업 전달은 완료됐으나 이후 감시에서 감독기와 실행기가 같은 시간 기록에 동시에 접근하는 문제가 드러났다. 시간 기록은 다른 기록 담당자가 잠금을 잠시 보유하면 최대1초 기다리고, 잠금 획득 후 시간을 다시 측정해 대기 시간도 원래 한도에서 차감한다. 잠금 안의 기록 실패는 재시도하지 않고 마감도 갱신하지 않는다. 중단된 서비스 근거는 보존한다. 실행기만 수정하면 이전 실행기 버전에 묶인 실행 계약은 과거 기록이 되며, 현재 검증된 코드 근거는 작업자 재실행 없이 명시적으로 재확인할 수 있다. 별도의 제한된 감시 전용 계약으로 서비스 복구를 시험하며, 새 상주 실행기는 이처럼 현재 유효하고 명시적으로 재확인된 완료 후보를 감시할 수 있지만, 실행기 변경 후 대기·미완료·미검증 작업은 계속 차단한다. 이전 계약은 덮어쓰거나 연장하지 않는다.


### 근거 전용 생명주기 검증 — 2026-12-11

명시적인 `evidence_only` 상주 실행기는 대상 작업 폴더의 후속 개발 이후에도 보존된 완료 전달 근거를 감시할 수 있다. 배정·권위 입력, 수집한 모든 근거 해시와 보고서 결합을 확인하지만 현재 대상의 검증이나 휴먼 재시험을 허용하지 않으며, 작업자나 목표 순서를 실행하지 않는다. 진행 중인 개발을 되돌리거나 이전 코드를 현재 버전으로 바꾸어 표시하지 않고 실제 서비스 생명주기를 검증하기 위한 기능이다. 기존 마감·수락·실행 게이트는 유지한다.

구현 커밋 `9252b53`의 실제 생명주기 시험은 2026-12-11에 별도 승인된 감시 300초 안에서 21.75초 만에 통과했다. 감독기 SIGKILL 이후 기존 자식이 살아 있었고 생명주기 잠금이 중복 실행을 막았으며, 영속 중지·재개 후에도 상주 실행기는 정확히1개였다. 기존 마감·배정 해시·작업 상태 해시·수정 횟수는 유지됐고 작업자 실행은0회였다. 마지막 정지와 LaunchAgent 해제도 성공했다. 원시 결과는 `.local/operational-cycle/lifecycle-drill-result.json`에 보존한다. 서비스 생명주기 근거이며 현재 CoRA나 모델 의미 품질 수락을 뜻하지 않는다. 이 결과 기록은 문서만 변경한다.


## 목표 기반 개발 콘솔 — 2026-12-11

기존 검토 서버에 운영자 소유 `--goals-profile`을 연결하면 `/develop`에서 목표 입력·읽기 전용 AI 계약 작성·명시적 설계 답변/계약 갱신·정확한 해시의 실행 승인·기존 한도 지정 전달 실행기 연결·간단한 현재 결과·비공개 해시 연결 이력을 제공한다. 명령·평가자·게시 설정은 목표 문장이 아닌 등록 설정에서 가져온다. 승인 이후 대기도 원래 시간에 포함하고 기존 기준 커밋 게시에는 명시적 확인을 요구한다. 중단·변경 작업을 몰래 재시작하지 않는다. 후속 초안은 사용자 지시를 보존하되 새 승인이 필요하다. [설계·운영 안내](docs/08-goal-development-console.md)를 참고한다. 실제 관찰·정확한 CI 기록과 합성 검사는 구분한다.

## 개발 대상 선택 — 2026-12-11

목표 콘솔에 운영자 소유 `--goals-registry`와 CoRA/dev-workflow 대상 선택기를 추가했다. 초안·이력을 분리하고 서버가 목표와 설정의 연결을 강제한다. dev-workflow 작업은 실행 중인 실행기를 유지한 채 별도의 기존 후보 작업 폴더에서 외부 검사·독립 검토·push CI를 거친다. 실행기 자동 반영이나 병합은 추가하지 않는다. [대상 선택과 자체 개발 경계](docs/08-goal-development-console.md)를 참고한다.

## 목표 안전 중지 — 2026-12-15

목표 콘솔에 실행 식별자에 묶인 협력적 중지를 추가했다. 다음 명령·수정·게시의 시작을 막고 최상위·관리 그룹의 종료를 확인한 뒤 중지 완료로 표시한다. 이미 허용한 명령은 원래 마감 안에서 끝날 수 있다. 근거가 없으면 중지 중으로 유지하며 변경·완료된 게시를 보존한다. 재시작은 재실행·한도 갱신이 아니며 이후 작업은 새 연결 계약과 승인이 필요하다. [중지 프로토콜과 검증 한계](docs/08-goal-development-console.md)를 참고한다.
