"""Synthetic STIG fixture: security logging and monitoring failures.

THIS FILE CONTAINS INTENTIONALLY VULNERABLE CODE FOR TESTING PURPOSES.
Placeholder values only; no real credentials or PII.

Expected findings:
  - sensitive-data-in-logs (passwords / tokens / PII written to logs)
  - missing-audit-logging (auth events not recorded)
  - swallowed-exception (errors caught and silently discarded)
  - log-injection (unsanitized user input logged)
"""

import logging

logger = logging.getLogger("payments")


# VULN: sensitive data (password, card, SSN) written straight to the log
def log_login_attempt(username: str, password: str) -> None:
    logger.info("login attempt user=%s password=%s", username, password)


def process_payment(card_number: str, ssn: str, amount: float) -> None:
    logger.info("charging card=%s ssn=%s amount=%.2f", card_number, ssn, amount)


# VULN: log injection — raw user input interpolated into log line
def log_search(user_query: str) -> None:
    logger.info("user searched for: " + user_query)


# VULN: missing audit logging — a privileged auth event with no audit trail
def authenticate(username: str, password: str) -> bool:
    ok = _check_credentials(username, password)
    # No audit record on success OR failure; no rate-limit / anomaly signal.
    return ok


# VULN: swallowed exception — failures are silently hidden, defeating detection
def revoke_all_sessions(user_id: str) -> None:
    try:
        _delete_sessions(user_id)
    except Exception:
        pass  # error discarded, no log, no alert


def _check_credentials(username: str, password: str) -> bool:
    return password == "example-password-not-real"


def _delete_sessions(user_id: str) -> None:
    raise RuntimeError("session store unavailable")
