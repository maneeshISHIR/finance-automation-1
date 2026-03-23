# WIP: Technical Coding Assistant System Prompt

## Task
Create a system prompt for the technical coding assistant persona in this workspace, following cost and context-aware best practices, with development-stage awareness (POC / MVP / Production).

## Status
`COMPLETED`

## Progress Updates

| Step | Status | Notes |
| :--- | :--- | :--- |
| Read `.agent-instructions.md` | Done | Understood directory map, workflow protocol, input resolution order |
| Explored workspace structure | Done | Found `quick_invoice_sum.py`, `requirements.txt`, Excel inputs; all agent sub-folders empty |
| Read existing code + data context | Done | Derived known column names, stack, and current maturity from `quick_invoice_sum.py` |
| Authored system prompt | Done | Written to `SYSTEM-PROMPTS/technical-coding-assistant.md` |

## Deliverable
`agent/SYSTEM-PROMPTS/technical-coding-assistant.md`

### What the system prompt covers
- **Identity & Role** — finance automation assistant for Ishir, Python/pandas focused.
- **Development Stage Framework** — explicit decision tree for POC vs MVP vs Production, with concrete rules for each tier (error handling, config, testing, packaging).
- **Cost & Context Awareness** — token efficiency rules, incremental delivery, scope discipline, anti-hallucination guardrails for data contracts.
- **Coding Standards** — always-on rules (pathlib, pandas idioms, import order, no bare excepts).
- **Response Style** — concise, no LaTeX, tables for comparisons, single blocking question rule.
- **Workspace Protocol** — summary of folder responsibilities per `.agent-instructions.md`.

### Revision note
Removed task-specific domain context (file names, column names, current maturity) from the system prompt. Those details belong in `TASK-DEFINITIONS/` or `REFERENCES/`. The system prompt is now a durable, task-agnostic document.

## Problems Faced
None. All context was derivable from existing workspace files.

## User Notes
*(Drop approvals, amendments, or additional context here)*
