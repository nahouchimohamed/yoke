"""Auth and audit tests."""
from yoke.auth.audit import AuditLog
from yoke.auth.revocation import RevocationList
from yoke.auth.tokens import issue_token, verify_token


SECRET = "dev-only-change-me-please-32chars!!"


def test_token_roundtrip():
    tok = issue_token(SECRET, "alice", ["operator"], ["site-a"])
    claims = verify_token(tok, SECRET)
    assert claims["sub"] == "alice"
    assert "control:robot:*" in claims["scopes"]


def test_revocation():
    tok = issue_token(SECRET, "bob", ["viewer"], ["site-a"])
    jti = verify_token(tok, SECRET)["jti"]
    rev = RevocationList()
    rev.revoke(jti)
    assert rev.is_revoked(jti)


def test_audit_detects_tamper():
    log = AuditLog()
    log.append("a", "claim", "r1")
    log.append("a", "release", "r1")
    ok, _ = log.verify()
    assert ok
    # edit
    log._entries[0].action = "estop"
    ok, reason = log.verify()
    assert not ok
    # restore via re-hash break on reorder
    log2 = AuditLog()
    log2.append("a", "claim", "r1")
    log2.append("a", "release", "r1")
    log2._entries[0], log2._entries[1] = log2._entries[1], log2._entries[0]
    ok, _ = log2.verify()
    assert not ok
