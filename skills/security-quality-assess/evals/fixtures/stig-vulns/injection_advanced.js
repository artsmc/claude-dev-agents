/**
 * Synthetic STIG fixture: advanced injection (JavaScript / Node).
 *
 * THIS FILE CONTAINS INTENTIONALLY VULNERABLE CODE FOR TESTING PURPOSES.
 * Placeholder values only; no real credentials or hosts.
 *
 * Expected findings:
 *   - sql-injection (string concatenation into query)
 *   - command-injection (child_process.exec with user input)
 *   - code-injection (eval of user-controlled input)
 *   - code-injection (Function constructor over user input)
 */

const { exec } = require("child_process");
const express = require("express");

const router = express.Router();

// VULN: SQL injection via string concatenation
function buildUserQuery(db, userId) {
  const query = "SELECT * FROM users WHERE id = '" + userId + "'";
  return db.query(query);
}

// VULN: command injection — user input flows into a shell command
router.get("/ping", (req, res) => {
  const host = req.query.host; // e.g. "8.8.8.8; rm -rf /"
  exec("ping -c 1 " + host, (err, stdout) => {
    if (err) return res.status(500).send("error");
    res.send(stdout);
  });
});

// VULN: code injection — eval of a user-supplied expression
router.post("/calc", (req, res) => {
  const expr = req.body.expression;
  const result = eval(expr); // arbitrary code execution
  res.json({ result });
});

// VULN: code injection via the Function constructor
function compileRule(userRule) {
  // userRule comes from an untrusted request body
  return new Function("ctx", "return (" + userRule + ");");
}

module.exports = { router, buildUserQuery, compileRule };
