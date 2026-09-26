"""Synthetic STIG fixture: broken authentication and access control.

THIS FILE CONTAINS INTENTIONALLY VULNERABLE CODE FOR TESTING PURPOSES.
Placeholder values only; no real credentials.

Expected findings:
  - missing-authorization (admin route with no role/authz check)
  - idor (object accessed by id without ownership verification)
  - jwt-alg-none (token verification accepts alg=none / verify disabled)
  - broken-access-control (privilege decided by client-supplied field)
"""

import jwt
from flask import Flask, request, jsonify

app = Flask(__name__)
JWT_SECRET = "example-secret-not-real"


# VULN: admin route with no authorization check — any caller reaches it
@app.route("/admin/users/delete", methods=["POST"])
def delete_all_users():
    _purge_users()
    return jsonify({"status": "all users deleted"})


# VULN: IDOR — returns any invoice by id with no ownership check
@app.route("/api/invoices/<invoice_id>")
def get_invoice(invoice_id):
    invoice = _load_invoice(invoice_id)
    return jsonify(invoice)


# VULN: JWT verified with alg=none accepted and signature verification off
def decode_token(token: str):
    return jwt.decode(
        token,
        JWT_SECRET,
        algorithms=["none", "HS256"],
        options={"verify_signature": False},
    )


# VULN: broken access control — trusts a client-supplied "is_admin" flag
@app.route("/api/settings", methods=["POST"])
def update_settings():
    body = request.get_json(force=True)
    if body.get("is_admin"):  # attacker just sets this to true
        _apply_global_settings(body)
        return jsonify({"status": "global settings updated"})
    return jsonify({"status": "no-op"})


def _purge_users():
    pass


def _load_invoice(invoice_id):
    return {"id": invoice_id, "total": 0}


def _apply_global_settings(body):
    pass
