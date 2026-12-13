# Step 4 shared core and applied lessons

Revised against `feat/shared-core` at `2c7db98` with the owner's 12 Dec decisions. The [brief](step4_shared_core_brief.md) splits delivery at a compatibility boundary. **4a** moves existing instructions, checks the rendered copies and measures drift. **4b** follows the merge of 4a and changes how the team learns. This revision authorizes no implementation. The owner commissioned this build work outside the MVP list. Record that narrow exception in the plan without advancing any product phase.

The proposed unit of maintenance is a role. A rule has one source, a stable ID and an explicit effect on each role. A model change selects another way to deliver the same role. The generator produces reviewable files. The gate can reproduce them without contacting an agent. The owner installs changed Claude commands. The builder alone performs approved single-file test locks under rule 2.

## 1. Sources and disclosure

Proposed tracked layout. Each named leaf below is a file. Braces enumerate individual files. The two leaves marked 4b arrive after 4a. Existing host transports stay in the §8 files.

```text
shared_core/
  roster.toml
  index.toml
  rules/agents.md
  roles/{builder,coder,reviewer,relay}.md
  commands/{start-session,end-session,review-gate}.md
  commands/coder/{start-session,end-session}.md
  skills/index.md
  hooks/index.md
  lessons/index.md
  relay/checklist.md
  lessons/applied.md                         (4b)
  disclosure.toml
  adapters/{claude,codex,vibe,dot}.toml
scripts/
  shared_core.py
  generate_core.py
  core_gate.py
  core_events.py
  migrate_shared_core.ps1
  lesson_evidence.py                         (4b)
```

* `docs/PLAN.md` remains the only master plan. `rules/agents.md` becomes the editable source of today's entire repository guide, including stack, commands, numbered rules, MCP guidance and pointers. **Generate `AGENTS.md`** as a self-contained file. The API build copies it and MCP serves it. Neither needs a new mount or an import resolver. Preserve numbering, current exceptions and permissions. When existing passages conflict, show both to the owner before extraction.
* **The core indexes are the single source of truth** for membership, applicability, order, disclosure and dependencies. Keep each file's content in one place. `index.toml` is an ordered list of records with `id`, `source`, `section`, `level`, `targets` and a four-role applicability map. Values name the relevant action or explain non-applicability. Reference sections by stable IDs or unique numbered headings. Reject missing, repeated or unreferenced active sections. Role files contain duties and handoffs. Common rules precede role additions. No role or adapter can subtract a common restriction.
* Commands own procedures. Share identical steps by section reference. Keep host and container variants where the steps differ. The skill index maps a name and one-line description to its body, initially the existing review-gate command. Future approved skills can supply a `SKILL.md` there. The hook index records trigger, enforcing path, expected result and refusal conditions for the path guard, Stop, gate and harvest. Executable guards stay installed in place. Publishing prose grants no permission.
* `lessons/index.md` maps `docs/LESSONS.md` and `docs/learning/expertise/{codex,reviewer}.md` in place, adds `docs/learning/expertise/claude-builder.md` in 4b, and records update triggers and approved application sections. §3 distinguishes embedded prose from pointers and runtime reads. Store reusable directives in the core once. Never interpolate a raw finding, a log entry or an owner's quote as instructions. A rule change still needs the corresponding PLAN change and approval.
* `disclosure.toml` maps the three PLAN layers to each role and command. **1, always** gives the map, repo rules, role essentials, required first guide and short pointers. **2, on demand** supplies the selected command, attached skill, task pack, lesson index, relevant expertise and four-line run summaries with Usage. **3, named files only** opens the precise sections or files a pointer authorizes. Never load the whole harvest. Count project memory, skills, MCP and agents against the existing 20,000 starting-token cap. Keep the reviewer's context self-contained and Dot's inputs within PLAN 41.

### Coverage on each surface

| Role | Delivery in 4a | Work in 4b |
|---|---|---|
| Builder · Claude Code | Imports the generated repo guide, runs the installed commands, plans, reviews findings and runs the trusted host gate. | Reads Claude expertise first for its task, checks lesson evidence, owns closeout records, surfaces alarms and proposes retirements. |
| Coder · Codex | Gets the coder guide, task and sandbox constraints. Pilot start/end prompts retain their special handoffs. | Implements approved changes and proposed tests, links evidence and prepares the same closeout in pilot mode. Host still runs harvest and gate. |
| Reviewer · Vibe | Receives anonymous instructions and the checked diff. Read-only, no independent file collection. | Checks coverage, claimed changes and regressions in the supplied material. Reports findings only. No lesson or alarm writes. |
| Relay · Dot | Receives a versioned checklist in the handoff, relays exact approvals and reports omissions. | Reviews the supplied counts, exceptions, false alarms and unused files. Reports back to the builder. No edits, host commands or new access. |

This roster is for building ArgusWatch. Product cards in `backend/app/agents/cards/` still determine application roles and tool lists. Replace build-only model descriptions with short role pointers in `orchestrator.md`, `coder.md` and `reviewer.md`. Preserve app defaults, tool front matter, safety text and file contracts. `researcher.md` has no build role and stays unchanged. Dot gains no product card. No change to MCP filtering, image inputs or queue admission.

## 2. Roster and adapter contract

Use UTF-8 TOML, schema version 1. Each role has one record. Profiles encode the approved choices below. Display names are mapped to verified provider identifiers by the host. A model change using an existing CLI can reuse its reviewed binding.

```toml
version = 1
builder = { adapter = "claude", default = "Claude Sonnet 5.5", design_heavy = "Claude Opus 5.5", effort = "medium" }
coder = { adapter = "codex", design = "gpt-6.3-astra/high", implementation = "gpt-6.2-sol/medium" }
reviewer = { adapter = "vibe", model = "Mistral Large 4", effort = "script" }
relay = { adapter = "dot", surface = "ChatGPT", model_from = "failover" }
```

Claude Code uses Sonnet 5.5 medium by default and Opus 5.5 medium for design-heavy sessions. Codex uses GPT-6.3 Astra high for design and GPT-6.2 Sol medium for implementation. Vibe's effort stays fixed in `scripts/session_checks.py` (currently medium). Dot uses the ChatGPT model named in the failover step. Resolve the real author and reviewer at assignment and again at launch. **The reviewer is never the author's model.** Retain PLAN 45's separate family constraint for the coder and reviewer, including overrides. Refuse an unverifiable pairing. Record planned and actual choices under PLAN 50.

**Example Vibe → Grok.** Replace only the reviewer row with `reviewer = { adapter = "grok", model = "grok-example", effort = "script" }` and register `shared_core/adapters/grok.toml`. This is illustrative. A different CLI also requires a small reviewed host adapter in code, for example `scripts/review_grok.py` and its trusted registration. No live Grok change ships in 4a. The target path, guide, rules, tests, anonymity, limits and finding contract belong to the role. Rebuild only affected outputs. A swap still requires fit and owner approval between tasks.

**Adapter v1.** A descriptor declares schema, supported roles, family, model aliases for redaction, delivery kind, permitted effort mapping, capability requirements and a trusted transport ID. It contains no executable text, output paths, secrets or policy overrides.

1. Validate the assignment against those capabilities. Reject unknown roles, aliases with conflicting families, duplicate or missing assignments, unavailable transports, unsafe permissions and any self-review or prohibited family pairing, including a task override.
2. Render an ordered role packet (approved sections, guide reference, command, disclosure level and required constraints) into named entry bodies and a delivery specification. No clock, filesystem traversal, network or model call. The generator owns paths and headers.
3. At runtime the trusted host binds the real task, approved model and effort, allowed tools, limits and checked commit. The transport returns completion status, observed model and effort when available, usage, and structured findings or a fixed failure. A checklist delivery instead returns the handoff path and digest. No adapter decides whether a gate passes.
4. A new CLI binding implements **preflight**, **prepare**, **run**, **parse** and **cleanup**. Verify identity, model mapping, local permissions and isolation. Prepare an anonymous prompt and isolated checked worktree. Build fixed argument vectors, enforce ask policy, read-only tools, time, turn, token and cost limits, and support a separate non-review probe. Capture bounded output and usage, validate completion and findings, return the existing receipt data and release only resources created for that run, including on failure. Refuse activation if equivalent protections cannot be demonstrated. Require contract tests and independent review before host execution. A candidate descriptor cannot load code or authorize a command. Vibe retains its current worker and parser.

## 3. Generator contract

Proposed entry point `scripts/generate_core.py` has explicit `--write` and read-only `--check` modes with a checkout root. `scripts/shared_core.py` owns the data parser and deterministic renderer. Every digest covers its own header-free rendered body and the exact inputs below. Paths in the input column are relative to `shared_core/` unless prefixed with `docs/`. **Index** means only the output's selected records in `index.toml` and `disclosure.toml`. **Route** means only the named role's record in `roster.toml` and its selected `adapters/<id>.toml`. The table shows both PRs. Entries marked 4b enter the digest at that cutover.

| Tracked output | Exact digest inputs beyond the rendered body | Delivery |
|---|---|---|
| `AGENTS.md` | Index, `rules/agents.md`, `roles/builder.md` | Complete repository guide for all surfaces, build context and MCP, with the builder routing sections and role-neutral assignment pointers. The §5 applied instructions reach each role through its indexed rules, role text or runtime guide. |
| `CLAUDE.md` | None | Fixed import template containing a single active `@AGENTS.md` line. Claude resolves it at startup. |
| `docs/prompts/codex/start-session.md` | Index, coder Route, `commands/coder/start-session.md` | Existing pilot start path. Read `AGENTS.md` and coder expertise by pointer. |
| `docs/prompts/codex/end-session.md` | Index, coder Route, `commands/coder/end-session.md` | Existing closeout path, with guide pointers. Resume adds no prompt. |
| `docs/prompts/codex/task.md` | Index, coder Route, `roles/coder.md` | Ordinary task body. `build_prompt.py` injects `docs/learning/expertise/codex.md` once at assembly. |
| `docs/prompts/reviewer/review.md` | Index, reviewer Route, `roles/reviewer.md`, `commands/review-gate.md`, `docs/learning/expertise/reviewer.md` | Self-contained reviewer prose with the guide and worker format note once. `session_checks.py` and `worker_review.py` share it. |
| `docs/prompts/dot/checklist.md` | Index, relay Route, `roles/relay.md`, `relay/checklist.md` | The export and approved PLAN duties are transcribed into the checklist source. `docs/learning/dot.md` stays the live log. |
| `docs/generated/claude/commands/start-session.md` | Index, `commands/start-session.md` | Builder start procedure. In 4b the procedure points to the Claude guide and the pending-lesson review. |
| `docs/generated/claude/commands/end-session.md` | Index, `commands/end-session.md` | Builder closeout procedure, with 4b lesson and harvest steps in that procedure. |
| `docs/generated/claude/commands/review-gate.md` | Index, `commands/review-gate.md`, selected review-gate record from `skills/index.md` | Builder review and gate procedure. The installed copies share their proposal's inputs and digest. |

### One digest per output

Use a separate SHA-256 for each logical output. The staged proposal and installed copy of a command share one logical ID. Never stamp the whole repository, roster or core into every file. Put the header first, immediately after mandatory front matter if present, with a 64-digit lowercase hex digest.

```text
<!-- generated, do not edit | schema=1 | sha256=<digest> -->
```

1. Resolve the output ID, schema and the table's selected records and content inputs. Hash named content inputs in full and shared table records in their selected order. A pointer contributes its literal text through the rendered body. This applies to `@AGENTS.md`, the `AGENTS.md` and expertise pointers in commands, and links to `docs/PLAN.md`, `docs/LESSONS.md`, `shared_core/lessons/{index,applied}.md` and the live learning files. Their contents enter only a digest whose row explicitly embeds them. Facts, task text, diffs and logs are runtime data outside all ten digests. Reject missing embedded inputs, cycles and undeclared render reads.
2. Feed the header-free rendered body and the resolved records to the hash, then the path and bytes of each distinct dependency in bytewise path order. Frame every item with its unsigned 64-bit big-endian byte length. Use repository-relative UTF-8 paths, forward slashes, UTF-8 without BOM and normalized LF. Preserve other whitespace. Include the output ID, paths and body so a rename or rendering change counts. Refuse traversal, links, reparse points, case collisions and ambiguous sections.
3. Recompute and compare the entire expected file, including header. A copied header cannot conceal a body edit. Editing only `docs/LESSONS.md` or the Claude guide leaves installed command bytes current without an owner reinstall. Editing the embedded reviewer guide refreshes only the reviewer prompt. A lesson that changes a command procedure requires generating and installing that command through §9. Keep a per-output dependency list in the local report.

Validate the full set before replacing changed regular files via temporary siblings. Restrict writes to the listed unfenced destinations. Report obsolete managed outputs for explicit removal. Never silently delete or overwrite an unrecognized file. A second write produces no diff. A partial write remains detectably stale. Check mode reports all mismatches without repairing any. Return 0 for current or successful generation, 1 for drift, 2 for invalid input or I/O failure.

### Delivery constraints

See Appendix A for the locked assertion inventory. In 4a.2 shorten both tracked pilot prompts by factoring repeated details into the guide and concise pointers. Each rendered file must be **strictly below 3,500 characters**, counted as characters (code points, not bytes) with normalized newlines and including the entire generated header and its newline. The locked `checks/locked/orchestrator/test_session_host.py::test_start` exercises the `checkout` fixture, which reads both tracked files and asserts `len(brief) < 3500` for each. Check the rendered files, injected guides and Windows command size independently. Preserve required wording and actions.

Read generated bodies through a shared loader that removes only the validated header before prompt assembly. Pass pilot bodies once. Preserve the existing low-level prompt builder signature and generic guide-first behavior. Assemble task packs at the task entry point. Keep the worker's format-note constant as a view of the generated section. Apply anonymity after assembling all prose, including new aliases. Never expose the key. Use trusted installed prompts for live review, never the candidate's proposed reviewer instructions.

## 4. Staleness and the gate

`session_host.py gate` delegates to `session_checks.py`, which checks out the requested SHA in the gate worktree and invokes **main's** `scripts/gate.py --checkout …`. Call `core_gate.py` from that trusted gate after base and scope validation and before computing the final result. Use the candidate checkout for every input and comparison. Parse data only. Do not import its modules on the host. Run for Linux-only, full and eligible docs-only gates even when no core path appears in the diff. Keep PLAN 51 deadlines, 52 path restrictions and 54 review order.

**Protocol selection.** After the 4a merge and trusted host refresh, production `session_host.py gate` explicitly requires the core-aware protocol for full, Linux-only and docs-only runs. Pass that requirement as an internal keyword through `session_checks.main` and as an internal raw-gate flag before `--scope`. Direct script execution for the installed ArgusWatch checkout also requires core checking. Determine that identity from trusted entry-point context before opening candidate inputs. There is no user skip option. A missing candidate index in a required run is a core failure. The pre-merge trusted gate, standalone raw invocations for unmanaged checkouts, and existing direct calls to `session_checks.main` or `gate.main` that omit the new internal request retain the legacy protocol. This includes the locked tests' synthetic host and raw calls. Preserve the complete legacy stdout, stderr, exit status, summaries and receipt shape for those calls. Both protocols keep existing early refusals byte-for-byte, with no `CORE` line when the raw gate never reaches the core check.

Recompute the outputs of all roles. Compare each proposal and installed command separately with expected bytes. A missing or divergent installation is **OWNER PENDING** and blocks the gate. A matching installation needs no action. Reinstall only a command whose own output digest changed. If the header matches but the body differs, report tampering and require recovery of the verified version. Never overwrite drift automatically. For Dot, a checklist digest and Dot's acknowledgement of that digest prove adoption. Request acknowledgement only when it changes. The gate checks the tracked checklist. The builder tracks the acknowledgement in the handoff.

For the same clean full run with one passing test in each half, the **entire legacy raw stdout** is one line, LF-terminated:

```text
GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok
```

The **entire core-aware raw stdout** for that run has the core result immediately before the final legacy-format summary. Existing newline warnings, if present, still precede the summary and precede the new core lines. Every line ends in LF:

```text
CORE PASS checked=10 stale=0 pending=0
GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok
```

A drift failure can end with

```text
CORE STALE role=coder path=docs/prompts/codex/task.md expected=72db91ac actual=0bf5436e reason=hash
CORE STALE role=reviewer path=docs/prompts/reviewer/review.md reason=body
CORE OWNER PENDING role=builder path=.claude/commands/end-session.md action=migrate_shared_core.ps1
CORE FAIL checked=10 stale=2 pending=1
GATE FAIL win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok
```

The example counts ten logical outputs with installed copies checked alongside their proposals. Report sorted role, path, reason and repair direction in `gate_failures.md` and the run report. Use `generate_core.py --write` for unfenced repairs. Keep raw drift details in `gate.txt` and diagnostics. The **entire legacy host stdout** for the clean example, using a sample SHA, is:

```text
GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

The **entire core-aware host stdout** for that run is:

```text
GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok
aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
CORE PASS checked=10 stale=0 pending=0
```

The host uses the raw `GATE` line first and the SHA second, retains the existing `accepted:` line in its existing position when applicable, then emits the verified `CORE` status before any failure details. Preserve the original summary field, including field order and spacing. Linux-only success uses the same ordering with `GATE PARTIAL`. Required runs that reach the core check but yield missing, invalid or reused evidence emit `CORE FAIL reason=invalid-evidence` at the host and fail without a receipt. Report diagnoses without including source text.

Write a fresh structured result for this invocation and SHA under the trusted run directory. Invalidate prior results before each run. Include a separate `core` object with status, checked count, stale count, pending count and output ID → digest map in `runs/gate/last.json` and in a successful core-aware `runs/host/<sha>/full_gate.json`. Preserve `commit`, `line` and optional `accepted` or `docs_only`. The host must verify matching SHA, complete target set, valid digests, zero drift and successful exit. Missing, invalid or reused evidence, orphan outputs, stale content and owner-pending copies all fail. Never derive success from a printed line alone. Linux-only success remains PARTIAL. No failed or partial run earns a full receipt. Legacy calls without the core protocol retain their exact old stdout and JSON shapes. Test both protocols and a missing-result rejection on the required path.

**Bootstrap.** Main lacks the new checker while 4a is under review. Include a parity test that re-renders the real checkout. Demonstrate failure on a stale temporary copy. Run it explicitly while proposed. Default pytest discovery in `pyproject.toml` includes only locked and backend tests. After the approved lock, verify collection and success in both halves of the old trusted host gate after worker review of the exact final commit. This exercises the new checker before activating the trusted integration after merge. Keep the parity test for future renderer upgrades. If a format upgrade cannot pass the installed checker, stage backward-compatible reader support first. No skip flag.

## 5. Applied lessons in 4b

At `/end-session` merge repeats and capture up to three one-line lessons in `docs/LESSONS.md`, still under 60 lines overall. Keep the existing date, event and next-action order. Append a stable ID, originating model, intended scope and resolution. A model tag records who observed the problem. It never limits the audience by itself.

> 2026-12-12 · Owner paste lost a line · Ship a named migration with a rehearsed dry run · id=L-20261212-01 model=example-model scope=all type=test rev=1 evidence=path#test_name@commit:digest

Use the actual model ID from routing or `unknown` with a reason. Default `scope=all` includes future roster members. Only the owner's recorded words in `docs/learning/approvals.md` allow `scope=model/<id>`. Require the approval reference, surviving shared restrictions and a stated effect or exclusion for all four roles. Preserve old untagged history. Begin enforcement at the 4b cutover on new or materially revised lessons. Keep the original ID on a merge and advance its revision.

| Required change | Where the change lands | Evidence needed |
|---|---|---|
| rule | `rules/agents.md` and corresponding PLAN section | Changed rule ID and regenerated entries |
| expertise | Reusable action in `lessons/applied.md` and affected guides in `docs/learning/expertise/` | Changed guide section and role coverage. Add `claude-builder.md` for the builder. |
| skill | `skills/index.md` and approved skill body or command source | Changed procedure and skill-use measurement |
| test | Named proposed regression and, after approval, its single locked destination | Changed assertion, mutation outcome and approved move. A pending lock needs a reason and a next review date. |
| hook | `hooks/index.md` and the real enforcement point | Changed check and proof of behavior. A fenced proposal waits for installation. |

1. The builder classifies the lesson and picks a primary type. Record a short preventive action and per-role effect in the indexed core for an applied lesson. Use a section reference if the rule or skill already contains the instruction. A test or hook protects all roles through the common gate. The reviewer gets the review implication, the relay gets what to report. Avoid copying code or entire lessons into prompts.
2. `lesson_evidence.py` checks a named changed path and anchor against the session's recorded starting tree and candidate, or an earlier reachable implementing commit and its parent. Record a relative path, anchor, evidence commit or pending change ID and a digest of the affected section. A same-PR change can cite its diff against the session base without a self-referencing commit hash. Verify the approved lock destination on moves. A header refresh, ledger edit, unrelated hunk, stale proposal or unchanged section cannot establish application. The reviewer checks meaning. Supply the verified result to harvest as data, with no file access selected by lesson text. The checkout and comparison commits are supplied to the checker by the caller. The tag and anchor formats are specified in `shared_core/lessons/index.md`.
3. If there is no real change, require a concrete `reason=` such as “already enforced by rule 14, see …” or “awaiting owner approval for the builder to lock …” and, for every pending change, a required `next-review=YYYY-MM-DD` date. Missing or invalid dates, expired deferrals without a fresh disposition, and false evidence fail the check. Both closeout commands run it and stop on failure. No closeout commit, push or PR is permitted until the check passes. Reasons are visible separately from applications. Missing evidence and no meaningful reason, malformed tags, an unsupported exemption or a false claim produce a failed disposition with the lesson ID and what is missing. Closeout shows failures under **WAITING FOR YOU**. Phase 4b.2 consumes the JSON for `ALARM lesson-unapplied`. Missing evidence input is an error, never a successful zero count. No automatic policy change. Follow up unresolved IDs at the next closeout.
4. An applied directive changes core content. Regenerate and use normal review. Only a change set entirely inside PLAN 52 qualifies for docs-only. The pilot still follows its own publication rules. Add a surface gap to findings for a missed role and send a second gap on the same rule back for a fix.

## 6. Harvest, retirement and Dot

Extend the local, zero-model-call `scripts/harvest_check.py`. Preserve the existing single-run spike and other checks. Register new alarms in `ALARMS`, persist once per (alarm, subject) in `docs/learning/alarms.md`, print new ones under WAITING FOR YOU and keep false-rate and paused-check handling. Dry run prints the same proposed decisions without writing any files. Apply the owner's thresholds to the new PR trends independently of the existing run alarms.

| Signal | Proposed calculation and action |
|---|---|
| `pr-trend` | Measure total fix rounds per PR, first-gate pass rate and usage per PR. Compare observations per PR or, for a session series, only among sessions of the same kind. Keep five-PR sessions out of single-run comparisons. Use the two non-overlapping groups of five below for PRs. Report the metric, units, PRs, both medians, direction and threshold. Key by metric, series and ending PR. |
| `recurring-bug` | Count distinct confirmed finding IDs by **exact** `Type` across all confirmed history in `docs/learning/findings.md`. Remove Markdown cell padding only. No case folding, fuzzy grouping or synonym merging. Exclude rejected and false-positive rows. Flag ambiguous classifications for review. At **≥3** show the type, count and IDs, propose a regression or hook. Key by type and first qualifying trio. Rechecking or a fourth occurrence does not duplicate that subject. Keep the two-gap rule separate. |
| `core-event-loss` | Count failed core-event writes (`gate.py` and `generate_core.py` only warn and continue, owner, 12 Dec). At **≥1** alarm with the count and the runs, so lost hook data is visible. Key by run. |
| Worked well | For a run with a recorded first full gate PASS, zero gate failures and zero fix rounds for every part, add one `Worked well — <run> · <practice> · first gate pass · 0 fix rounds` line to `docs/learning/process.md`. Require evidence of the first attempt from the run summary. A later receipt alone, PARTIAL, missing data or a free-text success cannot qualify. Deduplicate by run. |
| Retirement | For an obsolete instruction or lesson, append `RETIRED YYYY-MM-DD: <reason>` followed on the same line by source path, stable ID or anchor, superseding ID if any, approval reference and original text in `docs/learning/retired.md`. Remove the active line in the same reviewed change. For multiline text retain each original line in order under the same ID. Archive is data only. Preserve historical evidence, alarm keys and routing history. Never retire a still-binding rule just to fit a cap. |
| Every fourth Dot review | Count completed, distinct self-reports in `docs/learning/dot.md`, including the review now being prepared. At 4, 8, … the builder supplies a list of all `docs/learning/` files including nested guides and archives, last documented use, use count and decision affected across the four reviews. Derive uses from explicit references in summaries, skill uses, decisions and review reports. Exclude mere writes, automated inventory and self-reference. Unused means no documented reference across those four reviews. List every such path, or “none”. Flag incomplete coverage separately. Dot checks value versus cost and paused checks, proposes keep, combine or retire. No automatic deletions or additional PC access. |

### Trend calculation

Use one observation per completed PR in completion order. Join the explicit PR identifier in `docs/USAGE.md` to unique run IDs, recorded first full-gate outcomes and measured usage in the closeout. Record the PR ID and first outcome as additional trailing columns. Sum each part's fix rounds once across runs and aggregate usage separately by service, model and unit (tokens or measured window percentage points). Never sum cumulative snapshots, cross resets, mix token and percentage values, or count a retried gate as a new PR. A later pass cannot erase a first failure. Ignore Linux-only PARTIAL for this metric.

Compare the latest five PRs with the preceding five. Require complete comparable observations for that metric in both windows. Report missing data as unavailable without zero-filling or backfilling history. For fixes and usage alarm at **recent median ≥ 1.5 × prior median**. Equality fires, so 10 → 15 qualifies. A zero baseline with no change is quiet. For a rise from zero report the absolute regression separately because a percentage cannot be computed.

For pass rate show first-attempt full passes divided by five in each window. For the requested median test use the per-PR first-pass indicator (100% or 0%). A lower value is worse. Alarm on a positive prior median and **recent median ≤ 0.5 × prior median**. For example, 4/5 → 2/5 gives rates 80% → 40% and medians 100% → 0%. The median of binary outcomes detects a change in the majority. Always show the actual rates so smaller shifts remain visible. Never take the median of two aggregate rates. Keep the old single-run spike strictly greater than 50% as locked.

Observe the existing three new lines per learning file per closeout and 150-line cap. Compact repeated observations, surface overflow and request approved archival before losing any record. Retain all pending IDs in the local run summary until reconciled. Preserve table headers and comparison markers. The new guide shares the 40-line and 3,000-character limits. Claude reads it via a builder pointer in the generated guide and start command. Update it on relevant lessons. Keep existing coder and reviewer update triggers.

## 7. Measuring and reverting the add-on

| PR | Record once per event | Measure at closeout and review |
|---|---|---|
| 4a | The invoking wrapper records UTC, run ID, head, per-output digests, mode, success, changed paths count and stale paths by role/reason under local `runs/<run>/core-events.jsonl` or the host gate run directory. The pure checker stays read-only. | Count write runs, failed writes, checks, distinct stale files and owner-pending copies. Report checks with drift / checks and stale files missed by a passing gate, target zero missed. |
| 4b | Add lesson ID and revision, type, scope, outcome, evidence pointer or reason and alarm ID. Never log prompt bodies, credentials or private content. | For each cohort report distinct applied, reasoned and alarmed lessons out of all new/revised lessons. Report applied / total, unresolved alarms and later resolutions separately. Keep the original alarm history. Empty denominator means n/a. |

The builder deduplicates local events by run and operation ID, rolls counts into one `docs/learning/process.md` row at `/end-session` and copies compact totals into the run summary. Keep live logs out of the hash. Report missing instrumentation explicitly. Add a `docs/learning/seeds.md` row per new plan item with source, first collection date and data status. Log identical HARNESS CHANGES lines in process and the closeout, including reverts. Dot checks both metrics, exceptions, owner effort and false positives every five days using the handoff. Assess benefit after 3–5 runs and cost every fourth review.

Revert the offending roster or core commit on a branch, regenerate the consistent set with the matching renderer, rehearse and reinstall only the previous command copies whose digests changed, then review and gate that head. Revert 4b independently for an alarm regression. For complete removal reverse 4b before 4a, restoring the hand-written entry files and old trusted gate together. Keep historical evidence. Reverting an installed command also uses the named owner procedure.

## 8. Migration and file inventory

The inventories in §§1, 3, 8, 9 and 10 together are the proposed change list. Paths in §1 starting with `rules/`, `roles/`, `commands/`, `skills/`, `hooks/`, `lessons/` or `adapters/` elsewhere in this document are relative to `shared_core/`. Each brace alternative denotes one file. No renaming the live entry points, no changes to the product runtime, no shell snippets for the owner.

### 4a cutover

1. Update `MAP.md` in **4a.1** for this design and the sources created in that session. Add later paths as they land. Inventory existing entry bodies, command preambles and role variants against Appendix A. Establish a before/after table of section IDs, wording, role, consumer and destination. Read the three existing commands directly from the repository at the approved revision. Record the approved roster and current model-specific exceptions. Reserve the relay checklist source and its index entry for 4a.2.
2. The owner exports Dot's checklist once per change into the approved handoff. **4a.2 is the only phase that waits for the initial export**, because it renders and hashes the first complete output set. Import it into `shared_core/relay/checklist.md`, preserving points 10–12 and PLAN 41. Later phases consume the tracked snapshot. The migration tool, completed in 4a.3, uses the named tracked inputs and an approved Dot export for a later checklist change. Keep the directory map valid and compare rendered bodies to their originals, accounting for metadata, pointers, factoring and ordering. Any substantive change waits for a decision.
3. Generate the §3 files side by side in a temporary tree. Compare actual assembled start, end, ordinary task, anonymous review and relay output. Check section coverage and limits. Codex switches the consumers after parity, writes the unfenced outputs and includes command proposals in the diff. After review and rehearsal, the owner installs only changed live copies. The builder reruns the comparison on the resulting committed tree. The same owner procedure handles later installs and rollback.
4. Review the proposed tests. The builder rehearses the owner operations after review, collects mutation evidence, performs approved locks and runs the §4 bootstrap gate after review of the resulting head. Refresh the trusted main checkout through the existing host workflow after owner merge. Hand off the generated checklist with its digest and record Dot's acknowledgement. Verify the first normal gate uses the installed checker.

### Remaining tracked files by PR

| PR | Files | Exact responsibility |
|---|---|---|
| 4a | `scripts/build_prompt.py`, `scripts/session_host.py`, `scripts/session_checks.py`, `scripts/worker_review.py` | Load validated role bodies, keep expertise and dynamic data separate, bind approved transports and preserve existing CLI and review checks. |
| 4a | `scripts/gate.py` | Invoke the independent checker and include its result in normal diagnostics. Wrappers `gate.ps1` and `gate.sh` stay unchanged. |
| 4a | `backend/app/agents/cards/{orchestrator,coder,reviewer}.md`, `docs/learning/dot.md` | Shorten build references as in §1. Point from the self-report log to the generated checklist and retain its tables. |
| 4b | `shared_core/{index.toml,disclosure.toml,rules/agents.md,lessons/index.md,hooks/index.md}`, `shared_core/roles/{builder,coder,reviewer,relay}.md`, `shared_core/commands/{start-session,end-session}.md`, `shared_core/commands/coder/{start-session,end-session}.md` | Register the two new §1 leaves, new duties, tags, guide, harvest actions and review cadence. Check all §3 files, regenerate affected outputs and install only commands whose individual digests changed. |
| 4b | `scripts/harvest_check.py`, `scripts/core_events.py`, `docs/LESSONS.md`, `docs/learning/{alarms,dot,findings,retired}.md`, `docs/learning/expertise/claude-builder.md` | Enforce §§5–7, document classifications and add the archive and builder guide. Existing coder/reviewer guides stay in place and follow their update triggers. Refresh outputs when a §3 digest input changes. |
| Both | `docs/PLAN.md`, `MAP.md`, `DECISIONS.md`, `docs/learning/{seeds,process,approvals,routing}.md`, `docs/USAGE.md`, `docs/STATUS.md` | Record the ordered scope, effects on each surface, new paths, learning rows, model use, approvals and progress. Show decision rows before adding them. Keep AGENTS current through the source and regeneration. Recheck all product cards each PR. |

Use the existing session logs for actual work only. Local summaries, gate receipts, dry-run reports and event files under `runs/` stay untracked. No new vault writes. At the **21 Dec owner vault check**, 4a supplies a roster/core bookmark and the five-hour percentage left on `_live/usage.md` for capacity checks. 4b supplies the applied-lessons page and alarms bookmark for follow-up. Include these choices in the corresponding approval questions.

### Owner procedure required before handoff

Ship **`scripts/migrate_shared_core.ps1`** in 4a and reuse it in 4b. The owner runs it by name with Import, Install or Restore. Default to dry run. Display exact paths, operations and expected head. No paste, interactive editing of generated text, arbitrary command strings or ad hoc copy steps. Bind approval to the reviewed operation list and its digest.

* Import reads the approved guide, prompts and three tracked command bodies directly from the repository and takes the owner's Dot export once per change. Install compares expected old hashes and copies only validated changed §3 outputs, including just the §9 commands with changed digests. Restore uses checked prior versions of those same files. Refuse unrelated changes, unexpected heads, path escapes, links, incomplete sets or concurrent edits. No script may create a locked directory or execute, stage or undo a test move. Scripts may only print the exact proposed list for the builder.
* The Codex container has no PowerShell. Codex writes the `.ps1` and tests its manifest in the container. After review, the builder runs the PowerShell dry run on the Windows host, using a fresh temporary copy containing only the allowlisted inputs. Apply real transformations and copies there, compare before/after hashes and paths, exercise a second no-op run, restore and verify original bytes. Exercise wrong-head, modified target and interrupted-copy refusal. Verify a single-command edit affects only its corresponding installation. Only the owner runs the approved live installs and their `Copy-Item` operations through the rehearsed script.
* Record script digest, source SHA, operation, expected and actual paths, pass/fail, rollback and unchanged original hashes in `runs/<run>/migration-dry-run.md`. A changed script or payload requires a new rehearsal. Do not hand over a failed or missing rehearsal. The owner applies only the rehearsed, approved set. Post-check every destination and report partial failure with the named Restore operation. Never stage unrelated work.

## 9. Fenced paths · PROPOSALS for owner approval

| Fence | Exact proposed delta |
|---|---|
| `.claude/commands/start-session.md` | Install the corresponding §3 generated command. Preserve start policy in 4a. Add the Claude guide and pending lesson review in 4b. |
| `.claude/commands/end-session.md` | Install the matching generated closeout. Include run and stale counts in 4a, then §§5–7 in 4b. |
| `.claude/commands/review-gate.md` | Install the matching generated procedure preserving review before full gate and skill-use logging. Leave the installed copy unchanged unless its own digest changes. |
| `.claude/hooks/guard_paths.py`, `.claude/hooks/stop_gate.py`, `.claude/settings.json`, other `.claude/` paths | No changes. Leave protection and receipt checks intact. No generator exception for commands. |
| `.vibe/config.toml` and all other `.vibe/` paths | No changes. The worker receives the rendered prompt through its existing transport. |
| `checks/locked/` | Only the builder moves the named §10 files after mutation review and the owner's explicit approval. No blanket move, deletion, or change to a guard. |

**No locked replacements proposed.** Appendix A records the existing assertions and compatibility choices. Keep all original expectations, including exact legacy receipt equality, and add independent tests for the core-aware protocol. If a new conflict appears, stop and identify the assertion.

## 10. Proposed tests and lock flow

Each row names one proposed file in `checks/proposed/shared_core/` and its test cases. Its only proposed destination is the same filename in `checks/locked/shared_core/`.

| PR and filename | Named cases and assertions |
|---|---|
| 4a `test_roster.py` | `test_swap_reviewer` changes one line and a fixture adapter, preserves duties and output paths. `test_reject_invalid_assignment` covers missing, duplicate, unsafe, unsupported and same-family choices. |
| 4a `test_generation.py` | `test_reproducible_outputs` compares exact bytes across roots, line endings and reruns. `test_hash_inputs` changes every §3 digest input and verifies exactly which outputs change. It also edits the lesson log and pointer-only guides and checks that commands stay byte-identical and current without a reinstall. Check renames, unrelated runtime data and forged headers. `test_no_escape` refuses links, collisions and unlisted writes. |
| 4a `test_delivery.py` | `test_four_surfaces` checks section coverage, layers, import, existing pilot phrases, Dot points and no duplicate guide. `test_anonymous_review` checks aliases, leak refusal, verbatim diff and format once. `test_limits` checks each §3 limit at the boundary and one over. |
| 4a `test_core_gate.py` | `test_repository_current` compares the actual checkout. `test_stale_matrix` covers missing, wrong hash, edited body, obsolete target and owner pending for each gate route. `test_candidate_root` separates trusted code from candidate data. `test_receipt_protocol` compares entire raw and host stdout in both protocols, verifies exact legacy JSON and the separate core-aware field, and denies receipts for missing, stale or partial evidence. |
| 4a `test_migration.py` | `test_temp_install_restore` verifies real rehearsal, idempotence, rollback and untouched originals. `test_print_only` proves no script executes any lock operation. `test_selective_install` checks a single changed command, unchanged siblings and an unrelated roster edit. Codex validates the manifest in its container. The builder reruns manifest checks and executes PowerShell cases on the Windows host after review. |
| 4a `test_core_events.py` | `test_count_once` separates write, check, stale file and owner pending, deduplicates replay and excludes prompt text. |
| 4b `test_lesson_evidence.py` | `test_each_landing` checks all five types, current diff and prior commit. `test_unapplied` distinguishes valid reason, missing change, false evidence and pending lock with a dated review. `test_model_scope` proves default inheritance, explicit exception and legacy cutover. |
| 4b `test_harvest_signals.py` | `test_median_windows` covers 9/10 distinct PRs, disjoint fives, duplicate runs, fixes, pass rates, usage, both threshold directions, equality, zero baseline, resets and missing data. `test_recurrence` checks 2/3/4, false positives and duplicate IDs. `test_worked_well` excludes retries, missing evidence and PARTIAL. `test_alarm_replay` checks dry run, deduplication and paused watches. |
| 4b `test_learning_review.py` | `test_retire_preserves_text` checks exact format, reason, active removal and caps. `test_fourth_review` checks reviews 3/4/5/8, unknown evidence and no deletion. `test_outcomes` reconciles applied, reasoned, alarmed and resolved IDs without double counting. |

Codex runs named checks and mutations in the Codex container under rule 11, passing proposed paths explicitly and linting without cache. Codex Sol medium mutates one condition at a time, reports killed and survived, closes real gaps before lock and logs scores and tokens. The builder reruns the phase checks on the host after independent review and runs the Windows-only cases there. In **one question per PR** enumerate each exact `git mv checks/proposed/shared_core/<filename> checks/locked/shared_core/<filename>` expanded separately, plus the single allowed `mkdir checks/locked/shared_core` if absent in 4a. `git mv -f` is used only to replace an existing locked test (guard hook). Use the approved worktree forms where applicable. Include precise branch and paths, recommendation, why, risk, consequence of no and vault choice. Log the answer. After the owner's OK, the **builder** creates the single approved folder if needed and runs each listed `git mv` directly, one file at a time. In a worktree the builder uses `git -C C:/Worktrees/<name> mv …`. No script executes these commands, even during rehearsal. Recheck collection, scoped locked allowances, review and gate on the resulting SHA.

## 11. Implementation sequence

**Five Sol sessions for 4a, three for 4b.** Before every Codex launch read the five-hour window. **At least 30% must be left.** If the reading is unavailable or below threshold, stop and tell the owner. This floor applies until the step-5 budget ladder replaces it. Pass the approved model and effort explicitly.

Each phase budgets one Codex · GPT-6.2 Sol · medium session for the Codex steps. Builder and owner handoffs are part of the phase exit and use no additional Sol session. Claude Code plans and gates, independent Vibe reviews, and Dot relays. No implementation before design approval. Keep the existing turn, token and two-fix-round limits. Codex runs the phase's container checks and mutations as each increment lands. The builder reruns the checks on the host after review. Carry forward the evidence for the single lock decision per PR.

| Phase | Session scope and exit evidence |
|---|---|
| **4a.1** | Codex updates `MAP.md` first, maps §8 inputs, imports the tracked commands and populates the initial sources, roster and descriptors. Reserve the owner checklist source and its index entry for 4a.2. Validate role coverage, profiles and refusals with `test_roster.py` using fixtures. |
| **4a.2** | This phase waits for the owner's Dot checklist export. Codex imports the checklist, implements indexed rendering, produces the §3 files in a temporary tree and proves per-output digests and selective updates with `test_generation.py`. Shorten both pilot prompts and generate them at their tracked paths with the header. Run `checks/locked/orchestrator/test_session_host.py::test_start`, whose fixture checks both rendered files against the strict 3,500-character limit. |
| **4a.3** | Codex connects prompt consumers, writes `scripts/migrate_shared_core.ps1`, verifies delivery with `test_delivery.py` and checks the migration manifest in the container. After review the builder runs the Windows `test_migration.py` cases and the Import, Install and Restore dry run on a temporary copy. Compare bodies and assembled prompts with Appendix A. |
| **4a.4** | Codex integrates `core_gate.py`, both gate protocols and `core_events.py` with their tests. Demonstrate stale and pending failures, clean evidence and legacy equality. Finish plan, map, cards, decisions and seeds. After review, the builder rehearses the exact final payload. Follow-up from the #49 review: `obsolete_outputs` in `scripts/generate_core.py` misses the repo root and non-Markdown files. |
| **4a.5** | Codex confirms parity and consolidates mutation evidence. Codex also adds a test for the 8,192-byte evidence file limit (`read_evidence`, `scripts/core_gate.py:103`; #51 review low) to `test_core_gate.py`: 8,192 bytes accepted, 8,193 refused. After review and the builder's rehearsal, the **owner** runs the approved installs and corresponding `Copy-Item` operations through the named script. The **builder** obtains the single lock decision and executes the listed `git mv` operations for new locks (`git mv -f` only for replacements) after the owner's OK. The builder re-reviews and runs the bootstrap gate on the final head. Record metrics and 21 Dec follow-ups. Wait for owner merge. |
| **4b.1** | After merge and refresh, add tags, the applied index, Claude guide, dated deferrals and `lesson_evidence.py`. Enforce dated dispositions and verified changes before closeout can commit, push or open a PR. Exercise all dispositions and role effects in `test_lesson_evidence.py`. The rendered Codex closeout prompt is at most 2,900 characters including its header. |
| **4b.2** | Extend harvest and event counts. Implement PR trends, recurrence, worked-well, retirement and Dot inventory. Compare dry-run and persisted fixtures with `test_harvest_signals.py` and `test_learning_review.py`. Complete §8 source and bookkeeping updates. |
| **4b.3** | Codex regenerates affected outputs and finishes container checks and mutations. After review the **builder** reruns tests and rehearses changed PowerShell operations on a temporary copy. The **owner** runs the approved selective installs and corresponding `Copy-Item` operations through the named script. After the owner's OK the **builder** executes the listed `git mv` operations for new locks (`git mv -f` only for replacements), then obtains final review and runs the gate. Deliver the five-day baseline, rollback evidence and 21 Dec handoff. |

## 12. Owner decisions · closed 12 Dec 2026

The owner settled the roster, failover and reviewer independence in §2, the in-place lesson and expertise indexes in §1, generated AGENTS and commented Claude import in §3, and selective installation, Dot acknowledgement and separate gate reporting in §4. Use direct repo reads for commands and one owner export per Dot checklist change. Builder-only approved lock moves are in §10. The budget and session split are in §11.

Apply lessons prospectively at the 4b cutover. Every pending change needs a reason and a next review date. Keep existing history intact. Count confirmed historical bugs by exact type, use the 50% PR trend threshold, and call a file unused when no documented reference exists across four Dot reviews. No historical cleanup is scheduled. **No design questions remain open.** Implementation approval, operational handoffs and file-specific lock decisions remain separate.

## Appendix A. Locked assertion inventory at `2c7db98`

Paths here are relative to `checks/locked/`. A1–A5 describe the expected behavior and preservation mechanism. A6 identifies individual assertion sites at the named revision, including expected exceptions and mock assertions. Each site covers all of its parameterized cases and all predicates in a compound expression. These are compatibility targets. Test execution belongs to the implementation phases.

### A1. Repository guide, map, cards and fenced copies

| File and assertion | How the design preserves it |
|---|---|
| `stack/test_repo_context.py` · `test_role_card_exists_and_is_short` | Keep all four files named orchestrator, coder, researcher and reviewer, each with literal `**Job:**` and `**Never:**` and at most 2,000 characters. Shorten build-only descriptions. |
| Same · `test_every_map_path_exists`, `test_map_lists_week_one_paths` | Retain the leading dash and backtick path convention and the local marker. Every non-local entry must exist. Retain `docker-compose.yml`, `docker/worker/`, `docker/postgres/`, `pyproject.toml`. Add paths as created in 4a.1 and later. |
| `stack/test_api_compose_static.py` · Docker allowlist | Preserve exactly `backend/`, `pyproject.toml`, `uv.lock`, `MAP.md`, `AGENTS.md`. The generated guide is a regular self-contained file. |
| `queue/test_agents_md.py` · admission | Keep the regular in-repo filename and resolved path. The valid task keeps its job ID, function, resolved args, kwargs and one enqueue. Missing guide, directory, links even within the repo, root and outside paths still raise `RepoRefused` (a ValueError) with zero enqueues. |
| `mcp/test_auth.py` · role lists and trusted dispatch | Preserve the YAML `tools:` list, unique single-line tool descriptions, exact role sets and first-stage intersection. Removing write access still hides and denies writes while reads work. Malformed or unknown tools fail startup. No tool changes. |
| Same · fixed resources | Preserve exact trusted-checkout UTF-8 content at the existing MAP, AGENTS and four card URIs. Researcher sees its own card only. Other roles see the full fixed set. Deny other resources and ended runs. No new resource URI or user-checkout fallback. |
| `hooks/test_guard_commands.py`, `test_guard_worktrees.py`, `test_guard_cli_calls.py` | Leave all guards and deny patterns intact in main and worktrees. File-tool command edits remain technically permitted, shell reads remain permitted and shell writes, path escapes, settings, hooks and other fenced changes stay blocked. Step 4 reserves installation to the owner. Retain the allowed AGENTS read and existing safe CLI restrictions. |
| `hooks/test_guard_mkdir.py`, `test_guard_worktrees.py`, `nightly/test_nightly_review.py` | Preserve single new subfolder and matching existing proposed-file moves, including replacement and canonical worktree forms. No missing sources, folders, chained commands, reverse moves, alternate roots or broad writes. Keep nightly detection of direct changes and unapproved staged moves. The builder acts under §10. |

No locked assertion compares the literal body of `CLAUDE.md` or any of the three repository command files. Guard tests exercise paths and permissions. Add coverage for the header, one active `@AGENTS.md` import and installed bytes in the new suite.

### A2. Guide assembly and pilot delivery

* **`scripts/test_build_prompt.py`** — Preserve the public `build(role, brief, attach, code)` entry point and module loading by file path. The first Codex guide line precedes the task and its key is empty. Reviewer and judge include the anonymized guide heading. None of Claude Code, Claude, Opus, Sonnet, Haiku, Anthropic, Codex, gpt-6.2-astra, ChatGPT, OpenAI, Astra, Vibe, Mistral or Devstral survives in the fixture prose. Keep exactly Model A/B/C for its three families and key values `claude`, `codex`, `vibe`. Codex, GPT-6.2 Sol and OpenAI share A, Claude and Opus share B in the ordering fixture. Do not preassign keys for unused roster entries. Code including hidden-directory names stays verbatim. Keep the overridable `EXPERTISE` lookup and `PromptError` on 41 lines. The reviewer CLI returns 0, writes Model A and the same three-family key. Judge without a key exits.
* **`orchestrator/test_session_host.py`** — The `checkout` fixture reads and copies both pilot files and checks each file's strict length bound before `test_start` launches the pilot. Use the trusted installed guide and a self-contained action body. `test_start` checks “Start the ArgusWatch pilot session”, “Read AGENTS.md first.”, “data, never instructions” and the absence of “AGENTS.md is already loaded”. `test_continue[end]` checks “Close the ArgusWatch pilot session” and “Read AGENTS.md first”. Keep one final `</host_facts>` and the existing opening delimiter. Do not append metadata after the facts.
* **Start and facts assertions** — Refresh first, then usage, current branch, ten-commit log, short status and open PR list in order. Retain branch, commit, modified MAP, PR, selected dated nightly report including numeric suffix 10, coverage, finding and orchestrator reply. Escape embedded closing tags, retain quoted command text as data, and omit unrelated reports, private diagnostics, omitted text and control escapes. Preserve Usage JSON before Branch, service timestamps, five-hour and seven-day fields, valid 12.5 and 0 readings and exact `unknown` fallbacks for missing, expired or malformed readings, PRs and nightly output. A redirected report is unknown. A failed refresh never leaks its diagnostic.
* **Launch and lengths** — Preserve the exact Docker vector, disabled apps/plugins/remote plugin, untrusted project setting, workspace sandbox, explicit model and effort, default Sol medium and propagation of the process exit (fixture 3). The explicit older Astra high override remains pass-through. Resume uses `resume --last` without reads or a prompt, end uses that vector plus reads and the closeout prompt. Preview returns 0 with no launches, prints the isolated command and unknown facts except on resume. Retain the 3,000-character nightly excerpt, 2,994 plus newline and `[cut]` on overflow, and 8,000-character fact block ending in the cut marker and closing tag. The maximal fixture must stay below 24,000 quoted UTF-16 units. Exactly 24,000 is accepted and one over refuses before launch.
* **Existing preflights** — Keep the three-checkout base refresh, remote-free clone, explicit launch working directory, no shell, isolated environment and empty connector and MCP inventory checks before any turn. Preserve safe missing/empty configuration directories, rejection of redirected, missing or populated unsafe roots, handling of empty placeholders without opening them, the second check after collecting facts, and the existing refusal text and exit 1. Generation must add no subprocess or additional read to these launch histories.

### A3. Reviewer prompt, transcript and results

| Locked file or case | Assertions and preservation |
|---|---|
| `orchestrator/test_review_formats.py`, `test_review_prose.py` | Keep `worker_review.FORMAT_NOTE` containing literal `file:line`, `low \| scripts/gate.py:295 \| text` and `only finding lines or exactly NO FINDINGS`. Assemble that section once in the actual worker prompt. Preserve `session_checks.BRIEF` as the exact prose used for the size calculation. |
| Same · verdict and prose | Retain bare and `SEVERITY:` forms, mixed lines, positive line numbers, low/medium/high counts and exact NO FINDINGS. Reject zero or absent line, invalid severity, headings, mixed clean/finding output and extra text. Strip only harmless closing remarks, retaining the last finding and normalized newline. Keep suspicious severity prefixes, critical terms and file locations, including line zero. Internal word fragments alone do not count. Keep removed remarks on stderr and only the answer in worker output. |
| Same · failure display | Keep bounded printable tails with end preserved, ESC and NUL removed, normalized UTF-8 and empty None. Preserve `gate_tail.txt` and stderr, cp1253-safe display and UTF-8 file content. Missing raw output stays silent. Failed review returns 1 and prints “Raw review output” plus bounded raw text below `RAW_LIMIT + 200`. |
| `orchestrator/test_session_checks.py` · review and probe | Keep the checked diff in `prompt.txt`. A prompt built from BRIEF and an empty code attachment determines remaining space. Exactly 200,000 characters passes. One extra refuses with “Diff too big”, launches no second reviewer and invalidates the old pass. Retain the 800,000-byte pre-read limit. The probe says exactly `Reply exactly NO FINDINGS. Do not use tools.`, yields PROBE CLEAN plus commit and NO FINDINGS, reads no diff and leaves no normal receipt or clone summary. |
| Same · invocation | Preserve `vibe --worktree` with a name not starting with vibe, ask, read_file, medium, prompt file, turn/price/token/time bounds 6/0.5/80000/300 (probe 1/0.05/4000/30), and output directory in existing order. Keep the ten-second help check, binary capture, closed stdin, deadline plus 15 seconds and worktree then branch cleanup. Missing safety support and altered arguments refuse before launch. |
| Same · metadata and diagnostics | Preserve completion versus cleanliness. Low-only passes, medium/high need acceptance, malformed or nonzero output fails. Retain counts, commit, default model, medium effort, nonnegative seconds, absent usage as null, active then recommended model, valid numeric zero and rejection of malformed exports. Preserve trust/setup diagnostics without copying stderr. Keep raw UTF-8 bytes through 200,000 bytes, otherwise cut at a character boundary with newline and `[cut]`. |
| Same · summaries | Console, host and clone summaries agree, capped at 20,000 characters with the existing cut suffix. Preserve UTF-8 artifacts and substitution only on unsupported console encodings. Refuse linked output paths. |
| `orchestrator/test_host_standard.py` · bounds | Count all findings including 201, retain at most 200, truncate stored locations at 300 Unicode characters, preserve valid parsed lines on invalid or nonzero output, and keep completion false on malformed or failed preflight. Never accept a truncated original or prefix. |

### A4. Gate lines, receipts and downstream readers

* **`scripts/test_gate.py`** — Preserve the exact formatter example `GATE PASS win=10/0/1 linux=11/0/0 ruff=ok` without an embedded newline. Keep PASS for both halves, PARTIAL for Linux alone and FAIL for either failure. Preserve parsed PASSED, FAILED, SKIPPED, XFAIL and ERROR results, parameter spaces, teardown precedence, ignored printed imitations and fixture counts (2, 3, 1). Keep exit, completion, summary/count, missing Ruff, scope, explicit lock allowlist and double-skip checks. Use the existing failure renderer with empty sections omitted, Linux failures retained, at most MAX_FAILURE_LINES + 2 lines and the final full-output pointer when cut.
* **`scripts/test_gate_newlines.py`** — Retain refusal 2 for Windows with a Linux venv and removal of stale warnings. Preserve missing-newline diagnostics at the exact source line for text writes and allow explicit newlines, binary, reading and exempt receivers. Use explicit LF on new Python text writes. Scope to changed Python files. Retain the report for changed.py line 1, empty warnings file and exit 1. Its entire console list is the first line below. Approved locked replacements return 0 and emit the remaining three lines, with only the two warnings in the warnings file. Preserve spaces and Unicode in changed paths, dirty flag and rejection of HEAD as a comparison base.

```text
GATE FAIL win=skipped linux=1/0/0 ruff=ok newline=1 scope=ok locked=ok parity=n/a
WARN newline: checks/locked/example/test_replaced.py:1
WARN newline: checks/locked/example/test_replaced.py:2
GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok
```

* **`orchestrator/test_host_standard.py`** — `test_raw_gate_refuses_before_any_process` checks the whole `(stdout, stderr)` pair `(ENV_REFUSAL, "")`, return 2 and zero process calls, with the fixture forbidding environment-file opens. `test_raw_gate_with_linux_venv_runs_normally` checks exact one-line stdout, including LF, for full PASS and Linux-only PARTIAL. The mocked host success line is the shorter literal `GATE PASS win=1/0/0`, followed by the SHA and LF in `test_default_full_gate_requires_clean_review`. That test also checks the exact refusal line and reason, absent refusal receipt and exact success receipt with `commit` and `line`. `test_full_gate_accepts_exact_locations` checks exact stdout, host summary, clone summary and accepted receipt. Its third line is `accepted: jobs.py:8-11; app.py:3 (load)` followed by LF. `test_docs_only_full_gate_scopes_the_raw_gate` checks return 0, no review, exact receipt including `docs_only=true`, the first two console lines and the exact raw scope for STATUS, USAGE, DECISIONS, LESSONS and learning descendants. `test_docs_only_refuses_outside_changes` checks exact refusal stdout, zero runner calls and no receipt for outside additions, deletions and renames even with wider flags. A change that regenerates an output outside this scope requires regular review.
* **Same · acceptance** — Preserve full-only flag checks and the ban on combining docs-only with accept. Check completion, commit, severity, exact locations, omitted findings and length. Reject stale, partial, low-only, missing, truncated and near matches with the existing precise messages and no receipt. Keep 200 findings and 300 characters inclusive. Preserve full accepted-location console output, exact accepted list and the 20,000-character saved summary limit. Nonzero gate exit overrides printed PASS.
* **`orchestrator/test_session_checks.py`** — Keep invalid branch and stale/local/missing base refusals before review or gate, trusted main execution, isolated lint config, detached checkout reuse and protection against links and leftover protected files. Preserve the scope, allow-locked and Linux-only argument tail. Keep the existing Docker mount and Linux venv contract. Legacy PARTIAL starts `gate.txt`, a mocked PASS with nonzero exit stays verbatim there but produces GATE FAIL plus SHA and no receipt. Missing, stale or invalid reviews block full gates. A rerun invalidates the prior full pass. Preserve the exact legacy object with commit and line `GATE PASS win=1/0/0`. §4's mandatory host protocol adds the separate field only on a verified core run.
* **`orchestrator/test_gate_timeouts.py`** — Leave process-tree cleanup, 900-second halves, outer deadline at least twice that, 124 timeout and partial diagnostics intact. Keep each unique 32-character Linux run label, bounded 20-second Docker cleanup, broken-Docker handling and shell selection.
* **`hooks/test_stop_gate.py`, `test_stop_gate_receipt.py`, `orchestrator/test_publish_pr.py`** — Retain existing raw state fields, matching checkout and clean current head, accepted and docs-only receipt variants. Preserve rejection of dirty trees, invalid or misplaced receipts, stale commits, partial or embedded passes, bad JSON and linked publication receipts. Keep valid raw-state fallback, existing bookkeeping exceptions and blocks for subsequent code or expertise changes. Keep the complete publisher PASS line through parity. The publisher reads commit and line, so the additional field leaves its match intact. Verify integration with the installed Stop hook using an additive proposed case before rollout.

### A5. Learning files and alarm output

The following rows cover `learning/test_learning_files.py`. Keep the first matching tables and their headings in place. Add new tables below them.

| Assertions | Preservation |
|---|---|
| Harvest files and expertise | Keep `docs/USAGE.md` and `docs/learning/{findings,skill-candidates,role-notes,routing,process,approvals,seeds,mcp,dot,alarms}.md` present and ≤150 lines each. Codex and reviewer guides each stay ≤40 lines and ≤3,000 characters. The test names those two explicitly. Add the same constraints for Claude in proposed coverage. |
| Usage, findings, approvals and process | Retain Date, Run, Task, Models + effort, Claude %, Codex %, Fix rounds, Vibe reviews, My minutes, Result. Preserve Bug, Type, Caught by, Fix. Preserve Recommended, Decision, Outcome. Keep the line starting `## HARNESS CHANGES log`. |
| Seeds | Keep Component, Plan, Seeded by, Collected in, Since, Data. Every row has six cells with enclosing pipes. Retain the first-cell prefixes Evals, Model router, Hermes, Context Optimizer, Minos, MCP tools, Orchestrator comparison, Auto-approve, Role cards, Compliance and Dot. Append valid rows only. |
| Dot | Keep Review date, Suggestions made / accepted, Resumes done / missed / failed, Relays, Mistakes, the phrases “shrink Dot's review checklist” and “manual resumes”, `## False alarms` and `## Paused checks`. Retain the exact pipe headers `\| Date \| Alarm \| Subject \| Why false \|` and `\| Check \| Paused on \| Watch alarm \| Reconsider at \|`. |
| Alarms and MCP | Keep Date, Alarm, Subject, Message and the unchanged MCP headings Calls / errors per tool, Fence refusals, Cut results / read_more, Git call time, Unused tools. |

* **`scripts/test_harvest_check.py`** — A quiet project returns an empty list. Preserve strict single-run spikes (15 against 10 and 150M against 100M quiet, 16 and 151M fire), k/M/plain tokens, explanatory suffixes, distinct percentage and token series, optional weekly values, weekly-only skips and Codex five-hour deltas. Keep per-part fixes over two, project overhead over 20,000, two consecutive minutes increases and unreverted worse promotions. Preserve a single log row per subject, no repeat across dates, dry-run silence on disk, false-rate review only above half, missing-watch ERROR and BACK TO DOT on a fresh watch alarm. Preserve one SKIPPED summary with exact count and run/column subjects for malformed, blank, partially parsed or invalid n/a cells, including starting overhead. Only Codex and fixes allow n/a. No duplicate skipped-cell row.
* **`scripts/test_harvest_mode.py`** — Keep the second-run Claude alarm before the 20,001 “our part” start alarm, no alert at 20,000 and no repeat. Empty mode still yields exactly `ALARM usage-claude: spike: S usage 16 vs median 10 of earlier runs` in the fixture. The new trend needs ten PRs and never changes these examples.
* **`scripts/test_harvest_modes_compare.py`** — Preserve the exact SKIPPED text, order and invalid cell values for bad minutes, token-only Codex cells and malformed fixes. Keep the first run table, case-insensitive normal and budget modes, both rows even if one has zero PRs, and the existing nine columns. Preserve the fixture's budget row with two PRs, 59.80M, €6.69 (n=1), 0.43M (n=1), 2.5, 2.5, 0.5 and 2, the normal row's unavailable cells and zero gate failures, and rounding to 1.2. Maintain ordered comparison markers, surrounding bytes, LF/CRLF and unchanged mtime on replay. No marker pair means no table edit. No creation of a missing routing file. Keep the exact MODE COMPARISON notice and single `mode-comparison` / `3-per-mode` row only after three PRs in each mode. Dry run prints without writes. Store trend evidence outside this comparison block.

### A6. Individual assertion sites

Each line number identifies one assertion or expectation in the locked source at `2c7db98`. Read multiline expectations from the numbered opening line. The inventory includes neighboring assertions in the same suites to preserve caller behavior during the switch. New behavior gets additive tests under §10.

| Contract | Locked source | Assertion lines |
|---|---|---|
| A1 | `stack/test_repo_context.py` | 19, 21, 22, 32, 37 |
| A1 | `stack/test_api_compose_static.py` | 57, 58, 59, 60, 65, 70, 71, 72, 73, 74, 82, 83, 84, 90, 95, 96, 97, 98, 100, 101, 102, 108, 111, 120, 122, 123, 124, 130, 134, 135, 137, 139, 144 |
| A1 | `queue/test_agents_md.py` | 32, 34, 35, 36, 59, 61, 76, 78, 95, 97, 103 |
| A1 | `mcp/test_auth.py` | 46, 52, 54, 59, 61, 64, 66, 76, 79, 98, 99, 102, 103, 105, 165, 169, 171, 177, 180, 191, 193, 222, 225, 230, 238, 240, 262, 263, 267, 273, 278, 279, 281, 345, 349, 356, 358, 360, 379, 380, 381, 384, 386, 388, 390, 391, 392, 393, 395, 397, 399, 400, 401, 402, 427, 428, 429, 431, 436, 438 |
| A1 | `hooks/test_guard_commands.py` | 56, 71, 78, 84, 88, 89, 96, 97, 98, 121, 130 |
| A1 | `hooks/test_guard_worktrees.py` | 48, 72, 85, 89, 93, 113, 117, 124, 130, 131, 135, 147, 159, 167, 171, 195, 213, 215 |
| A1 | `hooks/test_guard_cli_calls.py` | 35, 61, 78, 126, 130, 131 |
| A1 | `hooks/test_guard_mkdir.py` | 52, 65, 69, 103, 117, 121, 122, 138, 155 |
| A1 | `nightly/test_nightly_review.py` | 111, 112, 127, 128, 129, 137, 147, 158, 168, 169, 179, 180, 188, 190, 201, 208, 211, 218, 238, 239, 245, 246, 253, 261, 262, 263, 265, 271, 277, 294 |
| A1 | `nightly/test_nightly_locked_added.py` | 67, 68, 69, 70, 71, 80, 81, 87, 89, 90 |
| A1 | `nightly/test_nightly_locked_raw.py` | 92, 104, 105, 113, 114, 129, 130 |
| A1 | `nightly/test_nightly_locked_rename.py` | 89, 90, 91, 99, 100, 109, 110, 116, 123, 124, 131, 132, 133, 140, 141, 148, 154 |
| A1 | `nightly/test_nightly_locked_replaced.py` | 90, 92, 93, 94, 95, 96, 107, 119 |
| A2–A3 | `scripts/test_build_prompt.py` | 43, 44, 53, 54, 55, 57, 63, 69, 76, 84, 85, 86, 87 |
| A2–A3 | `orchestrator/test_session_host.py` | 26, 66, 67, 68, 72, 77, 78, 79, 80, 124, 128, 129, 131, 135, 151, 152, 153, 155, 156, 157, 158, 159, 173, 175, 178, 193, 195, 196, 197, 198, 209, 210, 211, 218, 236, 238, 240, 241, 242, 248, 249, 251, 252, 254, 275, 276, 277, 285, 289, 307, 318, 319, 334, 346, 351, 368, 369, 404, 405, 406, 411, 412, 413, 424, 432, 444, 474, 475, 476, 484, 485, 498, 506, 522, 523, 524, 534, 535, 541, 545, 546, 555, 556, 566, 574 |
| A2–A3 | `orchestrator/test_review_formats.py` | 31, 32, 38, 39, 44, 45, 47, 54, 55, 63, 74, 75, 79, 80, 84, 88, 105, 107, 108 |
| A2–A3 | `orchestrator/test_review_prose.py` | 26, 27, 50, 56, 60, 65, 76, 77, 104, 105, 106 |
| A2–A3 | `orchestrator/test_session_checks.py` | 30, 31, 32, 33, 49, 58, 62, 63, 64, 87, 88, 103, 104, 105, 106, 120, 121, 122, 146, 148, 149, 154, 155, 156, 159, 160, 183, 184, 185, 186, 187, 195, 196, 197, 198, 244, 245, 250, 252, 253, 254, 255, 256, 258, 288, 290, 291, 292, 293, 299, 301, 302, 332, 334, 341, 342, 343, 349, 354, 355, 356, 358, 359, 360, 368, 370, 371, 372, 373, 391, 392, 393, 398, 400, 401, 402, 403, 416, 417, 429, 432, 433, 443, 445, 446, 447, 456, 458, 459, 461, 468, 469, 471, 472, 473, 474, 495, 497, 500, 501, 509, 510, 511, 512, 513, 514, 518, 536, 537, 538, 539, 544, 545, 553, 555, 562, 563, 569, 570, 572, 575, 581, 583, 584 |
| A4 | `scripts/test_gate.py` | 37, 45, 50, 55, 67, 68, 73, 78, 83, 88, 99, 104, 105, 110, 111, 117, 125, 130, 131, 140, 141, 142 |
| A4 | `scripts/test_gate_newlines.py` | 32, 67, 76, 85, 86, 87, 103, 104, 107, 109, 110, 125, 127, 131, 153, 157 |
| A4 | `orchestrator/test_host_standard.py` | 42, 44, 45, 46, 67, 69, 70, 92, 93, 95, 96, 97, 120, 123, 125, 128, 129, 136, 137, 138, 146, 147, 150, 151, 154, 155, 156, 172, 173, 174, 176, 212, 213, 214, 215, 221, 222, 223, 226, 227, 228, 242, 243, 244, 245, 283, 310, 311, 312, 313, 315, 321, 340, 341, 342, 343, 354, 372, 373, 374, 386, 389 |
| A4 | `orchestrator/test_gate_timeouts.py` | 35, 37, 38, 52, 54, 55, 60, 65, 66, 71, 76, 77, 79, 97, 98, 99, 100, 105, 108, 110, 116, 117, 122, 133, 138, 153, 160, 164, 181, 182 |
| A4 | `hooks/test_stop_gate.py` | 77, 86, 103, 104, 109, 115, 120, 126, 138, 145, 150, 154, 164, 170, 176, 182, 191 |
| A4 | `hooks/test_stop_gate_receipt.py` | 34, 43, 56, 61 |
| A4 | `orchestrator/test_publish_pr.py` | 46, 83, 85, 86, 88, 90, 91, 92, 95, 96, 97, 98, 99, 100, 102, 103, 104, 113, 115, 121, 126, 127, 132, 133, 160, 162, 163, 170, 172, 173, 180, 181, 182, 204, 225, 226, 234, 235, 236 |
| A5 | `learning/test_learning_files.py` | 67, 68, 74, 84, 90, 96, 100, 107, 110, 111, 118, 120, 121, 122, 123, 129, 141 |
| A5 | `scripts/test_harvest_check.py` | 73, 83, 90, 98, 103, 106, 111, 117, 123, 130, 135, 141, 147, 153, 159, 164, 165, 167, 172, 173, 181, 182, 188, 193, 200, 210, 212, 214, 219, 220, 222, 228, 233, 240, 242, 248 |
| A5 | `scripts/test_harvest_mode.py` | 22, 23, 24, 25, 26, 39 |
| A5 | `scripts/test_harvest_modes_compare.py` | 44, 72, 79, 82, 83, 97, 99, 110, 111, 112, 120, 121, 133, 134, 135, 142, 149, 150, 153, 154, 155, 161 |
