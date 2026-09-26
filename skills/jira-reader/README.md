# /jira-reader

> Read-only Jira navigation and analytics via the jira-sandbox MCP server (`mcp__jira-sandbox__*` tools). Never calls Jira write tools — for changes (create, comment, transition, sprint moves), use jira-writer.

## What it does

Answers any Jira question through the org's jira-sandbox MCP server without ever mutating anything: single-ticket lookups, JQL searches, sprint/backlog status, standup prep, and ~30 analytics tools (velocity, cycle time, burndown, bug metrics, project health). The read-only contract is the whole point — seven named write tools on the same server are explicitly forbidden here, even on direct request; write requests get handed to jira-writer. Auth is a shared service account, so `currentUser()` in JQL means the service account, not you.

## When it triggers

- "What's the status of PROJ-123?"
- "What's in the current sprint for PROJ?"
- "Prep my standup — what did the team move yesterday?"
- "What's blocked right now?"
- "What's our velocity / cycle time / project health for TEAM?"
- Any Jira question that doesn't ask for a change

## Usage

Invoke as `/jira-reader` or just ask a Jira question — the description triggers on ticket keys, sprint/backlog language, and metric names. No modes or flags. Requires the org VPN: connection errors/timeouts mean the VPN is off, not a broken server. MCP tools load on demand via ToolSearch if not already in session.

## Context cost

Description always in context (~430 chars); SKILL.md body loads on trigger (~5.1k chars); `references/jql-cookbook.md` (~2k chars) loads on demand before composing JQL or multi-step reads.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | Read-only contract, connectivity/auth notes, tool tables (navigation + analytics), reporting style |
| `references/jql-cookbook.md` | JQL recipes and step-by-step playbooks (ticket lookup, catch-up, sprint status, standup, health check) |
| `evals/trigger-eval.json` | Trigger-accuracy eval cases |

## Related skills

- **jira-writer** — the other half of the split: any request to change Jira (create a ticket, comment, transition, epic/sprint/points writes). Reader never writes; writer never fires for a pure question.

## Setup / prerequisites

This skill is entirely dependent on the **jira-sandbox MCP server** being connected — every capability is an `mcp__jira-sandbox__*` tool; there is nothing to pip/npm install for the skill itself.

- Connect the server at user or project scope (`claude mcp add jira-sandbox ...` with your org's server command/URL, or a project `.mcp.json`); for headless/eval runs pass `--mcp-config <file>` to `claude -p`.
- Auth is the org's **shared Jira service account** — configured on the MCP server side, not in this skill. Remember `currentUser()` in JQL resolves to the service account, not you.
- Verify with `claude mcp list` (server present) and a probe query like "list jira projects" — the tools appear as `mcp__jira-sandbox__*`.
- If the server is missing, the skill still triggers but every call fails — connect the server rather than debugging the skill.
