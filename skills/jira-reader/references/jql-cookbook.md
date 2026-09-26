# JQL Cookbook & Playbooks (jira-reader)

Moved verbatim from SKILL.md. Read this before composing JQL or running a
multi-step read (catch-up, sprint status, standup prep, health check).

## JQL cookbook

```
project = PROJ AND status = "In Progress"            # active work in a project
project = PROJ AND updated >= -7d ORDER BY updated DESC   # recent activity
assignee = "Jane Smith" AND resolution = Unresolved    # someone's open work
project = PROJ AND issuetype = Bug AND resolution = Unresolved
project = PROJ AND sprint in openSprints()            # current sprint contents
text ~ "login timeout"                                 # full-text search
project = PROJ AND created >= -30d ORDER BY created DESC
status changed TO Done AFTER -14d AND project = PROJ  # recently finished
```

Quote multi-word values, use relative dates (`-7d`, `-4w`), and always `ORDER BY` when
recency matters. If a JQL errors, simplify it (drop clauses one at a time) rather than
guessing at exotic syntax.

## Playbooks

**Ticket lookup** ("what's the latest on PROJ-42?")
`get_jira_issue` → if the question implies history or stalling, add `get_issue_changelog`.
Report: status, assignee, what it's about, last movement.

**Project catch-up** ("catch me up on PROJ")
Recent activity via JQL (`updated >= -7d`) + `get_blocked_issues` + `get_wip_count`.
Report: what moved, what's stuck, who's loaded. Don't run the full analytics suite
unprompted — offer deeper metrics as a follow-up.

**Sprint status** ("how's the sprint going?")
`get_sprints` (state=active) → `get_sprint_issues`. Add `get_sprint_burndown` /
`get_sprint_scope_change` only if they ask about trajectory or churn.

**Standup prep** ("what should I bring up?")
Person-scoped JQL (open + recently updated) plus `get_blocked_issues` for the project.

**Health check** ("is project X in good shape?")
Start with `get_project_health`, then drill into whichever component scores worst.

**Unknown project key** — never guess a key into JQL; run `list_jira_projects` and match.
