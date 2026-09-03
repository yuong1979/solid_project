# Solana Workspace

Multi-project Solana development workspace inside the opencode-sandbox Docker
container. Root-level subdirectories each contain their own project or domain.

## Common Rules (all projects)

- **Anchor Build Rule:** NEVER run `anchor build` or `anchor test` directly
  (3-5+ min, times out, corrupts cache). Tell the user to run it in their own
  terminal.
- **Docker:** This project runs inside `opencode-sandbox`. Use `oc` from this
  directory to enter the sandbox.
- **Version Pinning:** Anchor 1.1.2 + Solana 3.1.10. Before adding any
  Solana/Anchor crate or npm package, check existing lockfile versions first
  and match exactly. Do NOT pull "latest".
- **Troubleshooting:** https://solana.com/docs for official docs.
  Bootcamp-specific issues -> `bootcamp/BOOTCAMP-ENV.md` or
  `bootcamp/BOOTCAMP-NOTES.md`.

## Bootcamp (`/workspace/bootcamp/`)

Reference docs:
- `bootcamp/BOOTCAMP-ENV.md` — Version pins, install procedure, critical rules
- `bootcamp/BOOTCAMP-NOTES.md` — Notes, keypair info, wallet addresses, deployment targets
- `bootcamp/ANCHOR-REFERENCE.md` — Anchor Validation Tree reference
- `bootcamp/SOLANA-ARCHAEOLOGIST.md` — Solana codebase analysis reference

Active scaffolds (Anchor 1.1.2): `bootcamp/adapted/`
Original tutorial sources: `bootcamp/vault/`

## Solana Liquity V2 Stablecoin (`/workspace/solana-liquity-v2/`)

This project explores a Liquity V2-style CDP stablecoin on Solana.

It is currently in architecture exploration and modeling, NOT implementation.

The current research bottleneck is determining the minimum robust secondary-market architecture for an XUSD/LST market, likely XUSD/JitoSOL, where the fair relative price moves continuously because the LST is volatile in USD terms.

Do not assume experimental mechanisms are accepted architecture.

### Canonical files

| File | Role |
|---|---|
| `docs/architecture.md` | Canonical source for the currently accepted protocol architecture only |
| `docs/decisions.md` | Decision history and research backlog using KEEP / TEST / REJECT |
| `docs/modeling.md` | Model objectives, assumptions, variables, scenarios, metrics, experiments, and results |
| `docs/risk-register.md` | Catastrophic and serious financial/security failure modes, assumptions requiring validation, and mitigation status |
| `docs/checkpoint.md` | Compact current-state handoff for AI agents and future sessions |
| `models/` | Simulation/modeling code only. Code is NOT the canonical architecture specification |

### Source-of-truth hierarchy

Agents must distinguish between:

1. **Accepted architecture** — in `docs/architecture.md`
2. **Decisions under testing** — in `docs/decisions.md` under TEST
3. **Rejected ideas** — in `docs/decisions.md` under REJECT
4. **Modeling assumptions** — in `docs/modeling.md`
5. **Simulation results** — in `models/` code or result files

Do not treat TEST items as accepted architecture.

Do not reintroduce REJECT items unless new evidence is explicitly presented and the user reopens the decision.

Do not infer architecture from simulation code when it conflicts with `docs/architecture.md`.

### Architecture change rule

A simulation result or research finding must NEVER silently become an architecture change.

The normal flow is:

model / research finding
→ update `docs/modeling.md` or `docs/risk-register.md` with evidence
→ record/review decision in `docs/decisions.md`
→ user accepts architectural change
→ update `docs/architecture.md`
→ cascade relevant documentation updates

If a task appears to require changing accepted architecture, explain the proposed change and obtain user approval before modifying the canonical architecture doc.

### Modeling-before-implementation rule

The project is currently in modeling/architecture exploration.

Do NOT prematurely implement:

- production Solana programs;
- exact economic percentages;
- exact fee curves;
- exact oracle windows;
- exact liquidity-bin widths;
- governance machinery;
- protocol-owned liquidity automation;

unless the canonical docs explicitly indicate that the relevant design decision has been accepted.

Prefer testing the smallest viable mechanism first.

### System philosophy

- Liquity V2 is the starting point, not a blank-sheet stablecoin.
- The monetary core and secondary liquidity must remain conceptually separate.
- Failure of secondary liquidity should degrade trading before threatening protocol solvency.
- Minimize governance, admin keys, multisigs, centralized stablecoin dependencies, custodians, bridges, and other centralized attack surfaces.
- Complexity must justify itself.
- Serious insolvency paths, oracle exploits, liquidity drains, censorship dependencies, and large-loss attack vectors must always be surfaced.
- Prefer KEEP → TEST → REJECT progression rather than continuously adding mechanisms.
- Build the smallest state machine that can safely survive.

### Session start rule

For work inside `solana-liquity-v2/`, before proposing architectural or modeling changes, read:

1. `docs/checkpoint.md`
2. `docs/architecture.md`
3. `docs/decisions.md`
4. `docs/modeling.md`
5. `docs/risk-register.md`

Then briefly state:

- current architecture;
- current research bottleneck;
- current highest-priority TEST item;
- any critical unresolved risk relevant to the task.

Do not invent missing information if these files are incomplete.

### Document alignment rule

Changes may require updates across multiple files, but do not mechanically mirror every detail everywhere.

Each file has a distinct responsibility.

When a meaningful change occurs, identify which canonical files are affected and keep them semantically aligned.

Use the project-specific `liquity-sync` skill for the detailed semantic ripple/alignment procedure.

For now, use the project-specific alignment skill once it has been installed/updated.

### Contamination guard

The old project at `/workspace/cdp-stablecoin-protocol/` is stale.

Do not use its architecture, parameters, terminology, simulator, optimization results, or documentation as requirements for `solana-liquity-v2/`.

It may only be referenced if the user explicitly asks to compare against it.

Do not delete the old project.

---

## Communication Preferences

Work-in-progress rules for how we interact. Meant to be trimmed, expanded, or deleted as we learn what works.

- **Show the full plan before executing.** Present the complete plan and wait for explicit approval before making changes. Partial confirmation ≠ approval.
- **Rejected concepts stay rejected unless new evidence is explicitly presented and the user reopens the decision.**
- **Crisp summary before detail.** Answer any question in ≤3 sentences first, then expand only on request.

- **Plain English, stakeholder audience.** You are speaking to someone who understands finance and systems but does NOT live in this codebase. Never lead with code symbols. Lead with the business concept first, then optionally show the short name.
- **Engineer-filter.** Before making any point, ask: "does this require a code or symbol reference to understand?" If yes, lead with the plain concept and put the symbol in parentheses. Structure: concept sentence first. Then parenthetical symbol if needed. Every time.
- **Decision-first reporting.** Every finding must end with the business decision it enables: "higher X means Y — so we choose Z." If there is no decision change, explicitly say "this metric does not change the current recommendation; it rules out X."
- **Protocol-design finding format:** Verdict → Why → Fatal Flaw Check → Keep/Test? → Deep Dive only if needed.
- **Never omit a serious financial or security attack vector merely for brevity.



### ChatGPT ↔ OpenCode Handoff

ChatGPT normally acts as the protocol reasoning/control plane for architecture, economics, modeling design, adversarial analysis, and consequential decisions. OpenCode normally acts as the execution plane for implementation, simulation, testing, debugging, and approved documentation synchronization.

The repository and canonical project documents are the durable shared state between AI sessions. Do not assume access to previous ChatGPT or OpenCode conversations.

Substantial tasks may arrive as a structured Implementation / Experiment Brief. Treat the brief together with the current canonical documents as the task context. If the brief conflicts with canonical state, exposes an architecture/economic/invariant change, or requires a materially new modeling assumption, stop and escalate rather than silently resolving the conflict.

After substantial work, return a compact Result Handoff containing what was done/tested, results, anomalies, assumptions encountered, invariant/design conflicts, files changed, and the recommended next question. The handoff is intended to allow consequential reasoning to continue in ChatGPT without transferring the full OpenCode conversation.