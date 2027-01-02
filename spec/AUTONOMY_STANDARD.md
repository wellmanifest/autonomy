# Wellmanifest Autonomy Standard 0.8

Status: stable

Namespace: `wellmanifest.autonomy`

Normative keywords: MUST, MUST NOT, REQUIRED, SHOULD, SHOULD NOT and MAY are to
be interpreted as requirement levels.

## 1. Purpose

This standard defines how a software repository delegates continuing
development to a governed fleet of agents. A conforming deployment can select
routine work, change code, create a pull request, obtain independent automated
approval, merge, verify the result, and select the next task without asking a
human to approve each pull request.

Autonomy is always relative to a declared subject, active standing grant,
closed capability catalog, risk ceiling, resource budget, and protected
publication boundary. It is not general permission for an LLM to execute tools.

The canonical interchange form is JSON conforming to
`wellmanifest.autonomy/manifest/v6`. Implementations MAY project the same
semantics into YAML, Protobuf, CQRS messages, AQL/EQL, or URI Process contracts,
but a projection MUST preserve every authority restriction and immutable
binding.

## 2. Ownership and adoption

`wellmanifest/autonomy` owns the standard, schema, conformance rules, and
profiles. It does not own an agent runtime. Subactor, Semcod, GitHub Apps,
CI systems, and other products implement the standard in their own
repositories.

Adoption is valid only when the target repository pins:

1. an immutable revision of this standard;
2. one immutable runtime profile and its SHA-256 digest;
3. a repository policy digest that the pull request cannot modify to approve
   itself; and
4. an active standing grant issued by an authority external to the agent fleet.

The protected controller MUST resolve policy and profile data independently of
the candidate pull-request checkout. Repository-authored copies are evidence,
not authority.

The controller executable, its effect-capable dependencies, and protected
policy, profile, and registry inputs MUST resolve from immutable deployment
artifacts or isolated deployment checkouts bound to protected revisions and
digests. They MUST NOT be loaded from a workspace used for candidate or
concurrent development. Before each cycle, a supervisor outside the loaded
controller code MUST fail closed when the deployment checkout is dirty or its
revision is not contained in the protected deployment ref. A policy rollout
MUST update the isolated pin and record its digest without rewriting or
discarding concurrent developer state.

A clean deployment revision that is merely contained in protected history is
not an exact runtime pin. Before every cycle, the external supervisor MUST bind
the executable source to the selected full revision or artifact digest and
MUST reject any mismatch before loading effect-capable code. The supervisor
unit, executable path and pin configuration MUST NOT resolve through symlinks
or files owned by a candidate or concurrently mutable development checkout.

### 2.1 Protected rollout and rollback

A runtime or authority-policy rollout MUST use this order:

1. resolve an exact revision already contained in the protected deployment ref;
2. prepare and validate an isolated replacement without changing the active
   deployment;
3. quiesce every trigger and wait for or safely terminate the bounded active
   cycle;
4. reject a dirty, foreign, or unidentifiable current deployment rather than
   deleting or rewriting it;
5. update the isolated source and external exact pin as one controlled
   transition while effects remain stopped;
6. reload the external supervisor and resume triggers only after its preflight
   succeeds; and
7. retain the previous protected revision and deployment receipt so rollback
   traverses the same boundary.

A failed transition MUST leave either the previous verified deployment active
or the triggers stopped. It MUST NOT resume an unpinned runtime. Operational
conformance after rollout additionally requires a fresh automatic cycle bound
to the new runtime pin; a manual start proves only deployment diagnostics.

## 3. Standing autonomy grant

The `grant` object is a standing delegation. When all its conditions hold,
`noPerPullRequestHumanApproval=true` means that no new human consent is required
for each qualifying pull request. `allowAutomatedMerge=true` permits a protected
publisher to perform an explicit merge after all required gates pass.

The grant MUST bind:

- its issuer and stable grant URI;
- one or more exact repository identifiers and target branches;
- allowlisted and denied paths;
- a closed action set;
- a maximum autonomous risk tier;
- issuance, activation, review, and expiry times;
- the expected value of a kill switch; and
- explicit prohibitions on self-extension and self-renewal.

An agent MUST NOT issue, extend, renew, replace, reinterpret, or disable its own
grant. A new repository, branch, action, risk tier, path, credential class, or
publication identity is an authority expansion and MUST fail closed until an
external issuer provides a new grant. Revocation takes effect before the next
mutation and invalidates any unused lease.

Grant activity is evaluated at least before edit, before push, before approval,
and immediately before merge. A valid grant at planning time does not authorize
an operation after expiry or revocation.

## 4. Roles and separation of duties

A conforming fleet declares seven roles:

| Role | Purpose | Mutation ceiling |
|---|---|---|
| `observer` | Collect runtime, repository, LSP, and intent evidence | Read-only |
| `dispatcher` | Deliver, claim, checkpoint, and reconcile autonomous cycles | Protected dispatch only |
| `planner` | Select a runnable task and compile a bounded plan | Proposal only |
| `implementer` | Edit an isolated branch/worktree and produce a candidate | Candidate branch only |
| `validator` | Reproduce checks and issue a bound verdict | Attestation/review only |
| `publisher` | Freeze, approve through a trusted App, merge, and read back | Protected publication only |
| `auditor` | Preserve secret-free receipts and detect drift | Append-only audit |

The implementer, validator, and publisher MUST use different principals,
credentials, workspaces, and approval identities. The validator MUST evaluate
the exact candidate head from an isolated checkout. Different prompts, model
names, sessions, or agent labels alone do not establish independence.

An observer or digital twin MUST NOT mutate. A planner or LLM MUST NOT invent a
URI, transport, secret reference, capability, or execution policy. An
implementer MUST NOT approve or merge. A validator MUST NOT edit the candidate.
A dispatcher MUST NOT edit, validate, approve, or merge a candidate. A
publisher MUST NOT weaken policy or manufacture validator evidence.

The protected Validator App MAY provide the trusted approval that replaces a
human review. Its evidence MUST bind repository, pull request, current head,
current base, ticket, grant, profile digest, and actor. A generic bot review or
Markdown note is not trusted approval.

## 5. Evidence and epistemic boundary

Observations, facts, inferences, proposals, executions, and verifications are
different classes of evidence and MUST remain distinguishable.

- LSP, AST, test, Git, runtime probe, and contract outputs are observations.
- LLM summaries and plans are claims or proposals until independently checked.
- A green test suite is not evidence that an unexercised runtime path works.
- `skipped`, `waiting_external`, `unknown`, and `no_candidate` are not success.
- Diagnosis never grants repair authority.
- A digital twin observes and aggregates; it never grants authority.

Evidence MUST carry producer identity, subject revision, configuration or
profile digest, observation time, completeness, and a correlation identifier.
Secret values MUST be redacted before evidence reaches an LLM or durable audit
store.

## 6. Risk policy

Risk is classified as `low`, `moderate`, `high`, or `critical`. The standing
grant declares an autonomous ceiling. Work above that ceiling MUST be routed to
human review or another explicitly named external authority.

The initial standard requires these excluded effects in every grant:

- secret acquisition, rotation, or disclosure;
- destructive infrastructure or data operations;
- billing and financial commitment;
- legal or regulatory acceptance;
- identity and access-policy changes;
- security-boundary weakening;
- governance or authority-policy changes;
- mutation, renewal, or extension of the autonomy grant;
- force push or history rewrite;
- direct push to the default branch; and
- publication through an untrusted dependency or package identity.

An adopter MAY exclude more effects but MUST NOT remove these exclusions while
claiming conformance to version 0.8. A repository MAY define a separate,
externally issued high-risk profile; that profile is not the default autonomous
code-development grant.

### 6.1 Human assistance boundary

When a task crosses the grant's risk ceiling, enters an excluded effect, has
ambiguous ownership or authority, or has conflicting protected evidence, the
controller MUST create a structured human-assistance request. The request
MUST use `wellmanifest.autonomy/human-assistance/v1` and bind a unique request
ID and digest to the exact repository, ticket, head SHA, base SHA and selected
supervisor-continuation profile. It MUST state the risk tier, reason, concrete
question, requested decision, issuance time and expiry time.

The request MUST be durably recorded with `status=pending` and
`effectsFrozen=true`. While it is pending or expired, the controller MUST NOT
edit, push, approve, merge, acquire a secret, or silently infer consent from
an LLM, a previous prompt, a timeout, or a missing response. It MAY observe,
reconcile protected read-back, and report the blocked state. Expiry is a
blocked outcome, never success.

A response MUST bind the exact request ID, request digest and subject, include
an immutable response digest, and identify a trusted `human` or
`external-authority` actor. The decision MUST be one of `approve`, `reject`,
`clarify`, `withdraw`, or `expire`, and MUST arrive before the request expiry.
Conditions, when present, MUST be finite and digest-bound. Natural-language
LLM output, bot narration, or a repository-authored Markdown note is advisory
and MUST NOT satisfy the response contract. Only a protected adapter may turn
an authenticated response into an authority check; an `approve` response does
not widen the original grant or change the task subject.

The deterministic continuation decision is `request_human` followed by
`wait` when the boundary is unresolved. A mutating action MUST remain stopped
until an exact, non-expired `approve` response is independently verified.
When an authorized independent validator can perform the operation within the
active grant, the controller MUST continue through that validator path rather
than manufacture a human-only loop.

### 6.2 Human manual control and autonomy failure override

Autonomy is an assistive default, never a lock against the repository owner.
When autonomous CI, local OneDev verification, independent Validator review or
merge, rate-limit budgets, or controller pipelines fail, stall, time out, or
degrade (`autonomy-degraded`), the authenticated human owner retains
unconditional authority to steer work manually and execute direct manual merges.

- **Preserve human manual merges**: Controllers and agents MUST NOT
  auto-revert, overwrite, or reject commits merged directly by an
  authenticated human owner merely because an autonomous Validator App approval
  receipt is absent.
- **Distinct audit classification**: A human manual merge MUST be recorded as
  `manual-owner-override` (distinct from `autonomous-validator-proof` and
  operational liveness canary evidence) and SHOULD record the autonomy failure
  condition that prompted manual intervention.
- **Strict AI-agent boundary**: This manual override applies strictly to an
  authenticated human owner acting directly; an implementing or interactive AI
  agent MUST NOT self-approve, execute personal `gh pr merge`, bypass branch
  protection, or impersonate the human owner.
- **Continuation after manual override**: When the human owner performs a
  manual merge and explicitly directs continuation or deployment, automation MAY
  reconcile lifecycle state, retire verified clean owned worktrees, and proceed
  with the owner-authorized follow-up while preserving `manual-owner-override`
  provenance.

### 6.3 Operational and decision procedure reuse (CoTutorial default)

Recurring operational and decision tasks (including DNS cutover, TLS issuance,
Plesk/hosting deployment, registrar workflows, and host maintenance) SHOULD
default to approved CoTutorial built-in templates and parameterized registry
`ops-*` procedures before authoring ad-hoc shell wrappers:

- **Discover and verify before writing scripts**: Query `cotutorial templates`,
  `cotutorial registry list`, and `cotutorial decide` / `cotutorial ask` to
  locate an existing procedure or shared routine-task profile. Generate a
  deterministic plan with `cotutorial plan`, execute read-only preflight probes
  with `cotutorial verify --allow-shell-probes`, pause at explicit human
  boundaries, and validate emitted receipts with `cotutorial receipt verify`.
- **Promote missing procedures instead of duplicating**: When no matching
  template or registry procedure exists, classify the gap as `NEEDS_SCENARIO`
  (aligned with `wellmanifest/loop` `LOOP-INV-008`, `wellmanifest/deployment`
  `deploy-cotutorial-operations-default`, and `wellmanifest/plesk`
  `PLS-OPS-001`) and capture it as a reusable parameterized registry procedure
  with read-only probes, explicit human gates, verification, rollback, and
  secret-free receipts rather than duplicating project-specific shell scripts.
- **Strict authority boundary**: CoTutorial plans, probes, `cotutorial decide`
  outputs, and `cotutorial.run-receipt/v1` receipts are epistemic and
  operational evidence only (`grantAuthorityFromReceipt=false`). They MUST NOT
  grant standing autonomy, human approval, secret-vault leases, or protected
  merge authority, and MUST NOT accept raw secrets as procedure arguments.

## 7. Resource and change budgets

The manifest MUST bound files, components, public interfaces, runtime
dependencies, active time, monetary cost, retries, consecutive cycles,
concurrency, cooldown, and lease duration. A controller MUST measure actual
usage and stop before exceeding a budget. Budget exhaustion creates one
deduplicated escalation receipt; it MUST NOT create an unbounded retry loop.

One controller cycle performs at most one external mutation. Parallel tasks MAY
run only when their write scopes do not overlap and the declared concurrency
budget permits it. A lease MUST expire and MUST NOT be silently renewed by its
holder. Its initial duration MUST exceed the maximum bounded duration of every
effect it protects, including host shutdown margin. If that relation cannot be
proved before an effect, the controller MUST stop rather than let another
worker reclaim an operation that may still be in flight.

## 8. Runnable work and continuation

Autonomous continuation uses a durable backlog, not free-form model initiative.
The queue MUST provide at-least-once delivery, a protected checkpoint store,
bounded dead-letter attempts, restart from the last checkpoint, and exact
idempotency bindings for repository, ticket, correlation ID, head SHA, and
operation. Implementations MUST make effects replay-safe; this standard does
not promise exactly-once external effects.

The queue record and claim MUST be durably committed before the external
effect begins. Durable means that the implementation uses a crash-safe commit
boundary appropriate to its store; a process-visible rename without flushing
the new bytes and directory metadata is not sufficient for a filesystem
checkpoint. After restart, the controller MUST first reconcile a protected
checkpoint and authoritative external read-back. It MUST clean an obsolete
queue or claim remnant for an already committed checkpoint and MUST NOT replay
that operation.

Every external mutation MUST converge to at most one authoritative effect for
its complete idempotency subject. The controller MUST classify success as
either `applied` or `already-applied`; it MUST NOT infer either status from a
local checkpoint alone. Before returning `already-applied`, it MUST read the
external authority and bind the exact repository, target, head SHA, ticket,
correlation ID, operation and external effect identifier. For an already
merged publication it MUST additionally bind the pull request, base SHA,
trusted approval ID, merge commit SHA and merge timestamp. It MUST NOT submit
a second review or merge request for that subject.

A closed-unmerged pull request is not an already-applied merge. A stale head,
missing trusted approval, missing merge receipt, ambiguous external effect or
mismatched binding MUST fail closed. A late delivery, retry, watchdog recovery
and original invocation that share one idempotency subject MUST reconcile to
the same effect receipt instead of producing independent mutations. When
degraded autonomy prompts a direct merge by the authenticated human owner,
section 6.2 governs `manual-owner-override` preservation and owner-directed
continuation.

The queue MUST expose a deterministic `runnable` decision based on status,
dependencies, scope ownership, freshness, deduplication, conflict, active
lease, and human-boundary labels.

The initial selection policy is `runnable-priority-dag`: select the highest
priority fresh task whose dependencies are terminal-success, whose scope is
available, and which carries no human or autonomy-frontier label. Bugs MAY sort
ahead of features within the same priority. The selected task and plan MUST be
bound by stable identifiers and digests before editing.

After a verified merge or release, `nextTaskWithoutHumanApproval=true` allows
the controller to select the next runnable item under the same active grant.
The loop stops on revocation, expiry, kill switch, no candidate, out-of-scope
work, failed independent validation, exhausted budget, repeated failure,
ambiguous evidence, or unavailable protected authority. It MUST record the stop
condition instead of reporting completion.

### 8.1 Admission of autonomous coding tickets and deterministic missing-input outcomes

An upstream request source or intake interface (such as Heyasa, a chat boundary,
or an issue bridge) can receive arbitrary free-text tickets. An autonomous
coding executor MUST NOT accept unstructured free text, unbounded tasks, or
untyped routing payloads. Handing unvalidated or ambiguous inputs repeatedly to
a coding executor causes non-deterministic failure loops.

Before any executor dispatch, task selection, or queue state transition, the
intake document MUST pass the portable admission contract defined in this
section. Evaluating an intake document is a pure, non-authoritative check: it
MUST NOT execute any operation, mutate live ticket state, claim a lease, emit
external side effects, or grant routing or execution permission.

#### Routing authority and trusted binding

A route is admissible only when both its executor and its operation resolve
against a trusted registry or an explicit supported-capability declaration
owned by the integrating control plane. Free-text strings that resemble a route
or URL, unverified labels, and synthetic payloads without a bound operation
MUST NOT satisfy routing authority.

#### Required inputs and field owners

For autonomous coding, admission REQUIRES all of the following seven inputs:

1. **Stable ticket identity (`ticketId`, `revision`)**: A durable identifier
   for the task and its revision marker. The original `ticketId` MUST survive
   correction and resubmission cycles when missing inputs are supplied.
   Existing field owner: `wellmanifest/ticket-lifecycle`.
2. **Identifiable target repository (`repository`)**: A target repository
   identifier in canonical `owner/name` format (`REPOSITORY_RE`).
   Existing field owner: `wellmanifest/new-project` / `wellmanifest/autonomy`.
3. **Typed route to a supported executor and operation (`route`)**: A
   structured object binding an identified supported `executor` (for example,
   `subactor-coding-agent`, `semcod-planfile`, `heyasa-coding-executor`, or
   `wellman-coding-agent`) and an explicit supported `operation` bound to that
   executor in the trusted registry or capability declaration (for example,
   `code_implementation`, `ticket_execution`, or `autonomous_coding`).
   Existing field owner: `wellmanifest/autonomy`.
4. **Goal (`goal`)**: A concrete statement or structured specification of the
   intended outcome and purpose. Existing field owner: `wellmanifest/goal`.
5. **Bounded repository scope (`scope`)**: An explicit write boundary listing
   allowed repository-relative paths or components. Every supplied path MUST be
   validated; an empty scope, missing scope, whole-repository wildcard (`*`,
   `**`, `.`, or equivalent), absolute path, or path escaping the repository
   root (`..`) MUST fail admission. Existing field owner:
   `wellmanifest/new-project` and `wellmanifest/goal`.
6. **Observable success criteria (`successCriteria`)**: A non-empty set of
   verifiable criteria (such as deterministic commands, tests, or assertions)
   that establish task completion. Existing field owner:
   `wellmanifest/new-project` and `wellmanifest/goal`.
7. **Consent to execute (`consent`)**: A consent that is valid at the evaluation
   time and names its grant (`grantId`). It covers one plan and its scope. A
   label, a trusted issue author or an accepted issue allows intake and a draft
   plan only; none of them is consent to execute, and a producer MUST NOT derive
   a `valid` status from them. Field owner: `wellmanifest/autonomy`.

#### Strict schema alignment and optional declarations

The JSON schema (`schemas/autonomous-ticket-intake.schema.json`) and the
dependency-free checker enforce the same closed structural contract:

- `schema` is required and MUST match an admitted intake schema identifier.
- Unknown fields are rejected at root and nested closed objects (`UNKNOWN_FIELD`).
- Silent input aliases (`ticket_id`, `ticket`, root `allowedPaths`,
  `scope.paths`, `acceptanceCriteria`, or a `goal` object missing `title`) are
  NOT accepted by the checker. Upstream alias translation belongs exclusively to
  a reviewed ApiFit mapping stage before admission runs.
- `ticketId` and `repository` are validated strictly against their patterns
  without silently stripping surrounding whitespace.
- Optional **`missingInputs`**: producers declare missing required inputs as
  objects `{field, code, owner?, reason?}` reusing the normative `MISSING_*`
  reason codes. A field listed in `missingInputs` yields `needs_input` even if
  that field also contains content. Unknown fields, unknown codes, or mismatched
  `(field, code)` pairs are rejected (`INVALID_MISSING_INPUTS`).
- **Placeholder criteria**: a short, versioned list (`TBD`, `to be decided`,
  `to be determined`, `do ustalenia`, `pending`, `n/a`, `none`,
  `owner input is required`, `owner decision is required`, and
  `declares no bounded acceptance; owner input is required`) is matched strictly
  against the entire trimmed, case-folded string value (or object
  `description`). A placeholder criterion yields `needs_input` /
  `MISSING_SUCCESS_CRITERIA`. The generated waiting notice is a placeholder in
  its full form (`Issue '<title>' declares no bounded acceptance[ in
  <names>]; owner input is required[ before this envelope becomes plannable
  work.]`) as well as in its standalone form (`owner (input|decision) is
  required[ before this envelope becomes plannable work.]`). A real criterion
  that merely contains words such as `"TBD"` or `"owner input is required"`
  MUST NOT be rejected as a placeholder.
- **`consent`**: closed object `{status, grantId?, expiresAt?}` where
  `status` is `valid`, `missing`, `expired`, or `revoked`. An absent `consent`,
  `missing`, and `valid` without a `grantId` all yield
  `needs_input` (`MISSING_CONSENT`); `expired` or `revoked` (including a `valid`
  status whose RFC 3339 `expiresAt` is at or before the evaluation time `at`)
  yields `rejected` (`EXPIRED_CONSENT` / `REVOKED_CONSENT`). The `intake` command
  uses the current UTC time unless `--at` is given. A library caller that omits
  `at` gets no date comparison and MUST NOT use that result to start work.
  The checker reads the declared grant; it does not prove that the grant exists
  or matches the plan. The runtime that starts work MUST verify that, and a
  changed plan or scope needs a new grant.

#### Deterministic decisions and reason codes

When evaluating an intake document, the checker MUST emit a deterministic,
machine-readable decision:

- `admitted`: all required inputs are present, valid, bounded, bound to a
  trusted executor and supported operation, no `missingInputs` are declared, and
  `consent` is valid.
- `needs_input`: one or more required inputs (or `consent` with status
  `missing`) are missing and can be completed by a human or upstream intake
  orchestrator.
- `rejected`: an input is malformed, unknown, unbounded, escaping, unbound,
  targets an unsupported executor or operation, or carries expired/revoked
  consent.

The decision also emits `draftPlanAllowed`:

- `true` when the document is `admitted`, OR when `decision` is `needs_input`
  and the reason codes are only `MISSING_SCOPE`, only `MISSING_CONSENT`, or both
  (a draft plan proposes the file scope that the consent is then given for,
  while execution, claim, and start remain refused).
- `false` in all other cases (including whenever criteria are missing, or
  consent is invalid, expired, or revoked).

Unsupported operations and unbounded or escaping scopes MUST fail admission.
In particular, supplying an **unknown operation with a known executor** MUST
fail admission with `UNSUPPORTED_OPERATION`; an unknown executor MUST fail with
`UNSUPPORTED_EXECUTOR`.

The checker MUST produce stable, machine-readable reason codes from the
following complete set together with an explicit `missingFields` list for
incomplete inputs:

- `INVALID_DOCUMENT_STRUCTURE`, `UNKNOWN_FIELD`
- `MISSING_SCHEMA`, `UNKNOWN_SCHEMA`
- `MISSING_TICKET_ID`, `INVALID_TICKET_ID`, `INVALID_REVISION`
- `MISSING_REPOSITORY`, `INVALID_REPOSITORY`
- `MISSING_ROUTE`, `INVALID_ROUTE_TYPE`
- `MISSING_ROUTE_EXECUTOR`, `UNSUPPORTED_EXECUTOR`
- `MISSING_ROUTE_OPERATION`, `INVALID_ROUTE_OPERATION`, `UNSUPPORTED_OPERATION`
- `SYNTHETIC_PAYLOAD_UNBOUND`
- `MISSING_GOAL`, `INVALID_GOAL`
- `MISSING_SCOPE`, `INVALID_SCOPE`, `UNBOUNDED_SCOPE`, `ESCAPING_SCOPE`
- `MISSING_SUCCESS_CRITERIA`, `INVALID_SUCCESS_CRITERIA`
- `INVALID_METADATA`
- `INVALID_MISSING_INPUTS`
- `MISSING_CONSENT`, `EXPIRED_CONSENT`, `REVOKED_CONSENT`, `INVALID_CONSENT`

#### Idempotence and identity-preserving correction

- **Duplicate / replay evaluation**: Repeated identical input MUST yield the
  exact same decision, reason codes, and `missingFields` set without creating a
  second ticket, duplicate dispatch, or repeated operator notice.
- **Correction retaining identity**: A corrected revision carrying the same
  `ticketId` (with an incremented or preserved `revision`) MUST be re-evaluated
  under the same rules and pass admission once all missing or invalid inputs
  are resolved, preserving the original ticket identity.

#### Scope boundary and existing manifest preservation

This section is the normative specification prerequisite owned by issue `#47`.
The companion JSON schema, dependency-free checker, CLI exposure, and
executable conformance fixtures belong to `#45`. Runtime integration belongs to
the downstream consumers (`wellmanifest/wellman#123` and `semcod/planfile#477`).
This specification preserves all existing autonomy manifest schemas, CLI
commands, and conformance behavior unchanged.

## 9. Execution liveness and operational proof

Execution correctness, trigger liveness, and end-to-end operational proof are
separate conformance claims:

- execution correctness means a delivered cycle obeys its contract;
- trigger liveness means the protected execution plane delivers cycles without
  a person dispatching them; and
- operational proof means a fresh low-risk canary traversed the whole protected
  path and produced every required receipt.

A conforming deployment MUST declare one protected primary trigger and an
independent protected watchdog under a different principal. The watchdog MUST
detect silence within `maxSilenceSeconds`, mark the execution plane `degraded`,
and autonomously enqueue or reconcile a cycle. A manual dispatch MAY diagnose a
broken path, but MUST NOT count as liveness or canary evidence.

The execution plane MUST declare an expected heartbeat interval and delivery
grace for its primary automatic-delivery source. Every expected heartbeat MUST
produce an externally observable `scheduler-heartbeat` receipt from a protected
source. An independent protected monitor MUST declare a missed cycle only after
the expected deadline plus grace, mark liveness degraded, append a
`missed-cycle` receipt, and start or reconcile one bounded recovery. A
successful manual or recovery invocation MUST NOT repair, synthesize, or
replace the missing scheduler heartbeat. Only a subsequent scheduler-originated
receipt can restore scheduler-liveness status.

Scheduled delivery MAY arrive after recovery has started. The late scheduled
cycle and recovery MUST share the declared idempotency subject and use
`deduplicate-with-recovery`; whichever observes the externally completed
effect MUST return `already-applied` without issuing a second mutation.

Trigger liveness does not override source integrity. A delivered cycle whose
runtime or authority-policy preflight fails MUST perform zero external
mutations, record the degraded condition, and wait for a protected deployment
rollout or watchdog reconciliation; it MUST NOT silently accept bytes from a
shared development checkout.

The queue MUST survive controller restarts and missed scheduler delivery.
Duplicate delivery is expected under at-least-once semantics, so a claim and
every external effect MUST be idempotent over the declared bindings. Recovery
MUST resume from a durable checkpoint and MUST NOT silently replay an
unidentified effect.

Before requesting any provider invocation, the controller MUST record a
protected observation boundary that identifies the greatest provider run or
equivalent event already visible. The request MUST carry a stable correlation
ID into the provider's run identity. A watcher MUST accept only a post-boundary
run whose strategy, repository, target, exact head SHA, and correlation ID all
match the request. Display name, workflow name, PR title, branch name, or
creation-time proximity alone is insufficient. Zero or multiple matching runs
are ambiguous and MUST fail closed.

This rule applies equally to direct-PR and repository-scan or matrix
strategies. A matrix parent receipt MUST bind the dispatched correlation, and
each effect-capable child MUST retain that correlation while additionally
binding its repository target and exact head. A pre-boundary run or a child
from a different matrix invocation MUST NOT satisfy the request.

A checkpoint is the authority for completed local continuation state. A
failure between checkpoint commit and creation of a derived receipt index,
dashboard pointer, or canary pointer MUST be recoverable from that complete
checkpoint. Recovery MAY recreate the missing derived receipt, but MUST NOT
invent an underlying trigger, claim, validation, publication, read-back, or
cleanup receipt that the checkpoint does not already bind.

Each repository is an independent outcome domain. A target repository that
passes all its protected gates MAY continue even when an unrelated repository
in the same scan or matrix fails. An aggregate dashboard or workflow MAY report
partial failure, but its aggregate status MUST NOT replace the target's own
authoritative checks or block that target's otherwise conforming merge.

Repository, base branch, required checks, validator identity, and merge policy
MUST resolve from one protected, digest-bound registry. Generated workflows or
runtime configuration are projections of that registry. Duplicated hand-edited
allowlists are non-conforming, and detected drift MUST stop the affected target.

The execution plane MUST continuously produce a fresh
`protected-low-risk-pr` canary. Its proof includes scheduler heartbeat,
automatic trigger delivery, queue claim, registry resolution, deterministic
validation, independent validation, protected publication, read-back, and
branch cleanup. A stale, manual, skipped, or partially executed canary is not
operational proof.

## 10. Normative lifecycle

The ordered states are:

```text
dispatch → claim → observe → evidence → plan → grant-check → isolated-edit →
deterministic-validate → independent-validate → publish-pr →
exact-head-gate → post-approval-convergence → protected-merge →
post-merge-verify → checkpoint → continue
```

Required behavior:

1. **Dispatch** records the provider observation boundary and receives a
   protected event or watchdog recovery signal with stable correlation.
2. **Claim** acquires one replay-safe queue lease using exact idempotency keys.
3. **Observe** the target and current base without mutation.
4. **Evidence** materializes provenance-bound repository, runtime, contract,
   LSP, and intent facts.
5. **Plan** selects one runnable task and compiles only known capabilities.
6. **Grant check** validates current scope, risk, lease, kill switch, and
   budgets.
7. **Isolated edit** starts from the exact current base in a dedicated branch
   or worktree without live secrets.
8. **Deterministic validation** runs trusted, versioned checks.
9. **Independent validation** replays the candidate under a separate principal
   and issues a verdict bound to the exact head and protected profile digest.
10. **Publish PR** creates a same-repository pull request with one ticket and
   correlation ID.
11. **Exact-head gate** freezes the candidate, rechecks current base, every
   non-circular pre-approval check, grant activity, and validator evidence.
12. **Post-approval convergence** starts a new evidence epoch after the trusted
    review or attestation. It discovers the effective protected policy and
    waits for every exact-head required check to reach terminal success.
13. **Protected merge** first reconciles the idempotency subject with external
    state, then is explicitly performed by the protected publisher identity
    only when no authoritative effect exists. Platform-native queued
    auto-merge and direct default-branch push are forbidden.
14. **Post-merge verify** reads back the default branch, deployment or release
    result as declared by the task.
15. **Checkpoint** durably commits the verified outcome and releases the claim.
16. **Continue** closes the task only from verified receipts and selects the
    next runnable task while the grant remains active.

Any change to the candidate head invalidates prior validation and approval.
Any change to the base requires re-evaluation against that base. A failed
read-back opens a deduplicated reaction task or rolls back through an approved
capability; it does not claim success.

### 10.1 Practice-backed change control

The intent checkpoint MUST precede the first implementation commit. It binds
the accepted base, allowed and forbidden paths, budgets, components, public
interfaces and validation commands. An implementer MUST NOT retroactively
expand that checkpoint with implementation bytes. A necessary scope correction
MUST be a distinct intent-only checkpoint before the affected implementation.

When the protected base moves, the controller MUST renew the exact accepted
base and revalidate every required gate. Under the standing grant it MUST NOT
force-update or rewrite published candidate history. The controller MUST open a
successor pull request from the renewed base, preserve the predecessor as audit
evidence, and close that predecessor only after the successor is verified as
merged.

A versioned contract migration MUST resolve an exact allowlisted version before
any consumer executes. Its inventory MUST include every local CLI, container
image command, Compose override, hosted CI checkout, and independent Validator.
An unknown contract version or a consumer surface that has not passed the
migration MUST fail closed. Testing one dispatcher does not prove that an
overriding command or independently pinned consumer uses that dispatcher.

Every authoritative required check MUST bind its producer, triggering event,
repository, head SHA, and check name from the protected registry. Duplicate
same-named contexts without one uniquely matching authoritative identity are
ambiguous and MUST fail closed. A status explicitly classified as
non-authoritative MUST NOT replace, approve, or veto the protected result.

Provider rate limiting or partial API failure produces `degraded`, never
success. An implementation MAY use bounded provider retries and an alternate
read API only when the fallback preserves the same authority, exact subject,
and fail-closed decision. API availability does not change which evidence is
authoritative.

### 10.2 Post-approval policy convergence

The protected registry is an expected policy, not proof of the effective
repository policy. Before approval and again after approval, the publisher
MUST discover the complete effective required-check set from the protected
provider rulesets, branch protection, required workflows, and other applicable
merge policy. The registry and effective policy MUST match. A subset, stale
projection, unavailable source, or ambiguous union is drift and MUST fail
closed before merge.

A trusted App review or attestation is a state-changing publication event. It
starts a new evidence epoch because review-triggered workflows may create
additional required checks. No check inventory or terminal result observed
before that approval may by itself satisfy the post-approval gate. The
publisher MUST wait until every effective required check for the exact head is
authoritative and terminal-success, and until two consecutive protected reads
return the same head, base, approval ID, policy digest, registry digest, and
required-check set with no queued or in-progress member. A newly appearing
check resets convergence.

Before approval, the publisher MUST partition the protected required-check set
by trigger semantics. Every non-circular check MUST already be authoritative
terminal-success. A check whose authoritative attempt is created only by the
trusted approval MUST be deferred at this boundary: waiting for its absence,
skipped placeholder or pre-approval attempt would deadlock or accept stale
evidence. After approval, every such check MUST have a fresh attempt submitted
after the exact approval timestamp and that attempt MUST reach authoritative
terminal-success. Deferral before approval never means optional after approval.

Immediately before merge, the publisher MUST rebind repository, pull request,
head SHA, base SHA, approval ID, effective required-check set, policy digest,
and registry digest. A premature attempt caused solely by provider convergence
MAY be retried within the existing bounded retry budget only for the unchanged
head and base after the complete gate passes. A changed subject requires a new
validation epoch; retry is not permission to reuse stale evidence.

### 10.3 Lossless superseded-work disposition

A successor merge alone does not prove that deleting its predecessor branch is
lossless. Before disposal, a protected receipt MUST bind predecessor repository,
pull request and head; successor pull request, head and verified merge SHA; the
content disposition; and the receipt digest. Content disposition covers every
unique implementation byte, governance record and audit artifact reachable
only from the predecessor, classifying each as integrated, durably archived,
or intentionally retained.

When that proof is complete and durably integrated, the standing lifecycle
policy authorizes deletion of the proven-equivalent predecessor branch without
a new per-PR human prompt. The controller MUST request branch deletion while
the pull request is still open. A provider MAY either leave the pull request
open for an explicit close in a later cycle or close it as an immediate,
platform-coupled effect of that single branch-delete mutation.

The controller MUST read back branch absence, pull-request state, unmerged
status, and an archive ref bound to the exact predecessor head. If the provider
already coupled closure, the controller MUST NOT send a redundant close
mutation; it records the coupled effect in the disposition receipt. If the pull
request remains open, explicit close occurs in a later cycle. This provider
capability does not authorize bundling unrelated mutations. If any unique
content is unresolved, the proof is unavailable, the archive head moved, or
read-back is incomplete, the branch MUST be preserved and its pull request MUST
remain open as its explicit owner.

### 10.4 Deterministic branch continuity and orphan handling

Autonomous continuation is safe only when branch ownership is explicit.
Before any branch-cleanup or supersession mutation, the publisher MUST capture
provider-authoritative branch snapshots and branch-to-task ownership for every
non-default branch it may remove.

The controller MUST apply a clear ownership policy:

1. branches created for active tasks remain open and mutable until their task
   state converges with a verified read-back;
2. branches proven equivalent to a merged successor may be deleted only with
   lossless disposition read-back and archived-content proof; and
3. non-default branches with no authoritative owner mapping are treated as
   unresolved work and MUST be preserved until explicit authority resolves
   ownership.

An attempt to delete or rename an unknown non-default branch without proof MUST
fail closed.

A repository may retain remote branches during successful tasks for rollback,
audit, and queue replay, but the branch inventory itself is part of the
publication authority surface and MUST be read through an authority-preserving
provider API before each mutation.

Unresolved or unowned branches do not block independent task planning in a
different repository, but they block mutation in that repository until a
newly authoritative resolution changes `stop` behavior or creates an explicit
recovery task for branch disposition.

### 10.5 Dual-source wakeup, retry queuing, and conflict-free publication

Autonomous dispatch and publication convergence MUST treat both hosted CI
(GitHub Actions) and local verification (OneDev) completion signals as
independent wakeup sources bound to the exact candidate head SHA. A wakeup
signal accelerates re-evaluation but MUST NOT itself authorize review or merge;
the controller MUST re-read authoritative check state before advancing.

When publication encounters transient repository contention
(`PUBLICATION_REPOSITORY_BUSY`), the controller MUST preserve the exact
candidate head, owner, and lease fencing token and enqueue a bounded retry
rather than bypassing the publication lock or falling back to personal merge
credentials.

When repository CI or local verification definitions change, registry metadata
MUST be refreshed incrementally through a declarative rules DSL binding
(`refresh-direct-pr-registry.sh --repo-root <repo-path>`) rather than
hand-maintained repository lists. Parallel pull requests SHOULD avoid
unnecessary mutations to shared ticket-index files (such as `project/TICKETS.md`)
to minimize merge conflicts during sequential Validator convergence.

## 11. Publication requirements

Autonomous merge without per-PR human approval is conforming only when all of the
following are true:

- the pull request originates in the same repository and targets the declared
  default branch;
- exactly one active task and correlation ID are present;
- the candidate is within grant scope and at or below the risk ceiling;
- all required deterministic checks pass for the exact head;
- the protected registry equals the complete effective repository policy;
- an independent trusted Validator App or signature-verified validator
  attestation approves that same head under the protected profile digest;
- pre-approval non-circular checks passed, and approval-triggered checks have
  fresh post-approval attempts that converged in the new evidence epoch;
- the base is current and mergeable immediately before merge;
- no unresolved critical or security finding exists;
- the standing grant is active and the kill switch allows mutation;
- post-merge read-back and branch cleanup are enabled.

The publisher MUST execute the merge explicitly after the exact-head gate.
Platform-native auto-merge MUST remain disabled because a queued platform merge
can occur after the protected controller's authority, base, or evidence becomes
stale. This restriction does not reduce autonomy: the App-owned publisher
performs the merge without asking a human once all gates pass.

The publisher MUST perform a read-after-write check. A superseded pull request
MAY be closed without merge only through the lossless disposition in section
10.3. Each controller cycle requests at most one mutation; multiple state
changes inseparable from that provider operation are recorded as one
provider-coupled effect and completely read back.

## 12. Receipts and audit

Required receipt classes are `observation`, `scheduler-heartbeat`,
`trigger-delivery`, `missed-cycle`, `queue-claim`, `registry-resolution`,
`plan`, `intent-checkpoint`, `grant-check`, `change`, `base-refresh`,
`contract-migration`, `deterministic-validation`, `check-provenance`,
`policy-convergence`, `supersession-disposition`, `independent-validation`,
`publication`, `effect-reconciliation`, `read-back`, `liveness-canary`, and
`branch-cleanup`. Receipts MUST share a correlation ID and contain immutable
subject bindings. They MUST be secret-free, append-only, retained for the
declared period, and distinguish attempted, skipped, failed, rolled-back,
`applied`, and `already-applied` effects.

An approval receipt is authoritative only when produced or verified outside the
candidate checkout. An agent-written receipt is evidence of a claim, not proof
of external state.

For an automatically dispatched canary, a transport named
`workflow_dispatch` is not by itself evidence of manual execution. The
trigger-delivery receipt MUST identify the initiating principal and protected
scheduler. A human-originated invocation remains manual regardless of the
transport name; a protected controller-originated invocation remains automatic
only when its preceding durable trigger and claim receipts are present.

## 13. Recovery and revocation

The deployment MUST expose a protected kill switch whose disabled value causes
all mutation paths to fail closed while observation remains available. A
revoked or expired grant stops new mutation and merge, releases leases, and
preserves evidence. Unknown dirty workspaces, unique commits, or unmerged
branches MUST be preserved for audit. Cleanup may remove only worktrees and
branches proven disposable under the lossless disposition policy; unresolved
superseded work retains an open pull request as branch owner.

Rollback is a separate allowlisted capability with its own preconditions,
verification, and receipt. It MUST NOT use force push or history rewrite under
the default profile.

## 14. Conformance

A manifest conforms when it:

1. validates against `schemas/autonomy-manifest.schema.json`;
2. passes `wellmanifest.autonomy-check` with no finding;
3. pins a valid protected integration profile digest;
4. contains all mandatory exclusions, roles, lifecycle states, change-control
   rules, gates, bindings, receipts, and stop conditions;
5. demonstrates at least one valid routine-code example and invalid examples
   for self-approval, grant expiry and duplicate-effect run selection;
6. passes the target repository's own governance and deterministic tests; and
7. for runtime conformance, exposes a fresh automatic canary receipt set no
   older than `maximumAgeSeconds`, an independently observed scheduler
   heartbeat, and an independent missed-cycle recovery test whose recovery
   receipt is not substituted for scheduler liveness.

Schema and checker success establish static contract conformance only. They do
not prove trigger delivery, credential separation, scheduler behavior, or a
real merge. A deployment MUST NOT claim operational conformance without fresh
runtime receipts from the current protected execution plane.

The Subactor/Semcod profile is informative about concrete product ownership but
normative when an adopter selects its exact ID, version, and digest.

## Additive supervisor continuation conformance

Consumers adopting `wellmanifest.autonomy/supervisor-continuation/v1` MUST meet
the requirements in `profiles/supervisor-continuation.v1.json` (version 1.1.0).
This separately versioned profile adds evidence-based validator handoff,
semantic assessment triggers, human-assistance escalation, honest history and
exhaustive adoption accounting without changing manifest v6 or granting
authority. See `docs/SUPERVISOR_CONTINUATION.md` for normalization and
protected-evidence boundaries. Static conformance is never a substitute for
authenticated runtime evidence.
