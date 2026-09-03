---
name: liquity-sync
description: Sync linked docs after a Liquity V2 protocol design change in solana-liquity-v2. Walk the semantic ripple checklist (classification → scope → boundary check → edit → contradiction check) for architecture, research decision, modeling design, simulation finding, risk, or terminology changes. Trigger when user says "sync liquity docs", "liquity sync", "ripple checklist", or any meaningful protocol-design/research/modeling change is made.
---

# Skill: liquity-sync

_Use this skill whenever a meaningful protocol-design, research-status, modeling, simulation-finding, risk, or terminology change may affect the documentation in `/workspace/solana-liquity-v2/`._

**Triggers:** sync Liquity docs · update protocol docs · propagate/cascade a design change · record a KEEP / TEST / REJECT decision · record a modeling result · update the risk register · change accepted architecture · rename a protocol concept.

**Scope:** `/workspace/solana-liquity-v2/` only.

---

## Core principle

Do not mechanically copy every change into every document.

Each canonical file has a distinct responsibility:

| File | Responsible for |
|---|---|
| `docs/architecture.md` | Currently ACCEPTED architecture only |
| `docs/decisions.md` | KEEP / TEST / REJECT decisions, reasoning, and open research backlog |
| `docs/modeling.md` | Modeling objectives, assumptions, variables, scenarios, metrics, experiments, and simulation findings |
| `docs/risk-register.md` | Catastrophic/serious risks, validation assumptions, mitigations, and status |
| `docs/checkpoint.md` | Compact current state required for another AI agent/session to resume correctly |
| `models/` | Executable modeling/simulation code and generated results. Code and results are **evidence**, NOT canonical architecture |

---

## Step 1 — Read current state

Before processing a meaningful project change, read:

1. `docs/checkpoint.md`
2. `docs/architecture.md`
3. `docs/decisions.md`
4. `docs/modeling.md`
5. `docs/risk-register.md`

Read relevant model code/results as well if the requested change originates from a simulation.

Do not use `/workspace/cdp-stablecoin-protocol/` as a source unless the user explicitly requests a comparison.

---

## Step 2 — Classify the change

Classify the requested change yourself. Do NOT ask the user to choose the category unless the evidence genuinely cannot distinguish it.

### A. Accepted architecture change

A protocol mechanism, component, relationship, or invariant has been explicitly accepted by the user.

**Potentially affects:** architecture.md, decisions.md, modeling.md, risk-register.md, checkpoint.md

Architecture changes require explicit user approval before modifying `architecture.md`.

### B. Research decision/status change

An idea becomes KEEP / TEST / REJECT / reopened for investigation.

**Primary owner:** decisions.md

**May also affect:** modeling.md (if TEST requires experiments), risk-register.md (if rejection/retention depends on a risk), checkpoint.md (if it changes current priorities).

Do NOT place a TEST item into accepted architecture.

### C. Modeling design change

Changes to assumptions, variables, scenarios, metrics, experimental comparisons, or model scope.

**Primary owner:** modeling.md

**May affect:** checkpoint.md (if it changes the immediate research plan), risk-register.md (if a new failure scenario is introduced).

A modeling assumption is NOT architecture.

### D. Simulation result / research finding

New evidence produced by a model, simulation, test, or investigation.

**Primary owner:** modeling.md

**May affect:** risk-register.md, decisions.md (if the evidence changes KEEP/TEST/REJECT status).

A result must NEVER silently change `architecture.md`. Normal flow:

simulation/research evidence → modeling/risk record → decision review → explicit user acceptance → architecture change

### E. Risk change

New or modified insolvency path, oracle exploit, liquidity-drain scenario, censorship/centralization dependency, smart-contract/systemic risk, unresolved safety assumption, mitigation, severity/status.

**Primary owner:** risk-register.md

**May affect:** decisions.md, modeling.md, checkpoint.md. architecture.md only if the user accepts an architectural response.

Never suppress a serious risk merely because the associated mechanism is promising.

### F. Terminology / rename

A protocol concept is renamed. Update all affected canonical documents where that concept appears. Do not change meaning while performing a rename.

---

## Step 3 — Determine ripple scope

Before editing, state:

- change classification
- source fact/evidence
- files that **should** change
- files that should **NOT** change
- whether architecture approval is required

Follow the workspace AGENTS.md requirement to present the full mutation plan and wait for explicit user approval before editing files.

Do not manufacture ripple updates merely to make every file change.

Synchronization is not design expansion. Do not introduce new mechanisms, assumptions, parameters, dependencies, or architectural components merely to make an approved change appear complete. If an approved change exposes a missing dependency or unresolved question, record it in the appropriate TEST/open-question or risk section instead of silently designing the solution.

---

## Step 4 — Preserve status boundaries

These boundaries are mandatory:

- TEST ≠ ACCEPTED
- KEEP ≠ necessarily implemented. KEEP = retain as a promising candidate or research direction. KEEP does not imply inclusion in accepted architecture unless the user explicitly accepts it as architecture.
- Modeling assumption ≠ protocol rule
- Simulation result ≠ architecture decision
- Risk mitigation proposal ≠ accepted mitigation
- Rejected concepts remain rejected unless new evidence is explicitly presented and the user reopens the decision

If a requested edit would violate one of these boundaries, stop and explain the conflict rather than silently promoting the information.

---

## Step 5 — Apply approved updates

After user approval, update only the documents whose responsibilities are affected. Maintain semantic alignment, not duplicated prose.

- **architecture.md** — compact, current accepted design only
- **decisions.md** — sufficient reasoning to explain why ideas were kept, tested, rejected, or reopened
- **modeling.md** — clearly separate assumptions from experimental results
- **risk-register.md** — distinguish unresolved risks from mitigated/accepted risks
- **checkpoint.md** — update when the change materially affects: current architecture, current research bottleneck, priority TEST items, major rejected ideas, critical unresolved risks, next actions

---

## Step 6 — Check for contradictions

After editing, inspect the canonical files for semantic contradictions. Examples:

- architecture says a mechanism exists while decisions says it is only TEST
- decisions says REJECT but modeling treats it as baseline architecture
- checkpoint describes a stale research priority
- risk-register says a risk is unresolved while architecture claims the issue is solved
- model code assumes a mechanism that canonical architecture does not contain without labeling it as an experimental scenario

Do not require identical wording between documents. Consistency means compatible meaning and correct status.

---

## Step 7 — Report the synchronization

Report:

1. classification of the change
2. files changed
3. important ripple updates
4. files deliberately NOT changed and why
5. any remaining contradiction or unresolved issue
6. whether the canonical architecture changed

If architecture changed, explicitly state the user-approved decision that authorized it. If architecture did NOT change, explicitly say:

> Accepted architecture unchanged.

---

## Modeling/code alignment

When simulation code exists, models must identify whether mechanisms/parameters are:

- accepted architecture
- baseline modeling assumptions
- experimental TEST variants

Experimental code must not be presented as protocol implementation. If model behavior conflicts with `docs/modeling.md`, report the discrepancy before deciding which representation should change. Do not automatically modify accepted architecture to match code.

Distinguish raw generated outputs from interpreted findings:
- Raw/generated simulation outputs may live in `models/`
- Interpreted findings and conclusions belong in `docs/modeling.md`
- Decision changes resulting from those findings belong in `docs/decisions.md`

Agents should not require inspection of historical raw output files merely to understand the current reasoning behind a documented decision.

---

## Safety principle

For any mechanism involving meaningful financial risk, explicitly check whether the change introduces or modifies:

- insolvency risk
- oracle manipulation/exploitation
- protocol capital drain
- liquidity exhaustion
- bad-debt propagation
- censorship or centralized dependency
- irreversible loss under immutable rules

Any serious new risk must be reflected in `risk-register.md` even if the mechanism remains KEEP or TEST.