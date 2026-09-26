# /jira-writer

> Deliberate, confirmed writes to Jira via the jira-sandbox MCP server — create issues, comment, update fields, transition status, epics, sprints, story points. Every write gets a preview + explicit confirmation first. For lookups or reports, use jira-reader.

## What it does

Handles the seven mutation tools on the jira-sandbox MCP server (`create_jira_issue`, `add_jira_comment`, `update_jira_issue`, `transition_jira_issue`, `link_issues_to_epic`, `add_issues_to_sprint`, `set_story_points`) under a strict discipline: **read → preview → confirm → write → verify**. Despite the "sandbox" name, the server fronts the org's live Data Center Jira — writes are real and team-visible, so nothing is written without an explicit yes on the specific preview, and every write is re-read afterward to prove it landed. No delete capability exists on this connection.

## When it triggers

- "Create a ticket for this in PROJ"
- "Comment on PROJ-123 that the fix is deployed"
- "Move PROJ-45 to Done"
- "Link these stories to the epic"
- "Add these to the current sprint" / "set story points to 5"

## Usage

Invoke as `/jira-writer` or just ask for a Jira change. No modes or flags. Key behaviors:

- Preview shows the exact operation and full content; confirmation approves the preview, not the original request. Non-interactive runs stop at the preview (staged, never written).
- Bulk operations enumerate every affected key before confirmation.
- Writes are attributed to a shared service account — comments get an authorship prefix when it matters; comment verification uses JQL `comment ~` search (the issue-detail tool doesn't render comments).
- Same VPN-only connectivity as jira-reader.

## Context cost

Description always in context (~420 chars); SKILL.md body loads on trigger (~4.8k chars); no references/.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | Write-tool table, the 5-step procedure, transition-ID handling, verification quirks, scope limits |
| `evals/trigger-eval.json` | Trigger-accuracy eval cases |

## Related skills

- **jira-reader** — the other half of the split: all lookups, status questions, and analytics. Writer hands pure reads to reader; reader hands any mutation request here. Reader also does the read-half fallback (context pull + paste-ready draft) when writer isn't available.

## Setup / prerequisites

This skill is entirely dependent on the **jira-sandbox MCP server** being connected — every capability is an `mcp__jira-sandbox__*` tool; there is nothing to pip/npm install for the skill itself.

- Connect the server at user or project scope (`claude mcp add jira-sandbox ...` with your org's server command/URL, or a project `.mcp.json`); for headless/eval runs pass `--mcp-config <file>` to `claude -p`.
- Auth is the org's **shared Jira service account** — configured on the MCP server side, not in this skill. Remember `currentUser()` in JQL resolves to the service account, not you.
- Verify with `claude mcp list` (server present) and a probe query like "list jira projects" — the tools appear as `mcp__jira-sandbox__*`.
- If the server is missing, the skill still triggers but every call fails — connect the server rather than debugging the skill.
