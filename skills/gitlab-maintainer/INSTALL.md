# Install — SonarQube MCP (for Workflow 4)

`gitlab-maintainer`'s SonarQube quality-gate workflow needs the `sonarqube`
MCP server registered. It's machine-local (like all MCP registrations) and
lives in `~/.claude.json`, not in this repo.

## 1. Register the MCP

```bash
claude mcp add --scope user --transport http sonarqube \
  http://your-sonarqube-mcp-host.example.com/mcp
```

No auth token needed — reachability is the only gate. If it fails to connect,
check VPN/network access to the internal ELB before anything else (same
failure shape as the jira-sandbox MCP: a hang or connection refused usually
means you're off the required network, not a config problem).

## 2. Verify

```bash
claude mcp list
```

Should show `sonarqube: ... (HTTP) - ✔ Connected`.

## 3. Restart Claude Code

MCP tools only load on a fresh session start. After restart, `/mcp` should
list the `sonarqube` server's tools.
