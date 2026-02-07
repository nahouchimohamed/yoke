"""Fine-grained scopes."""
from __future__ import annotations


ROLE_DEFAULTS: dict[str, list[str]] = {
    "operator": ["control:robot:*", "view:site:*", "assist:handle"],
    "supervisor": ["control:robot:*", "view:site:*", "assist:handle", "admin:*"],
    "viewer": ["view:site:*"],
}


def default_scopes_for_roles(roles: list[str]) -> list[str]:
    out: list[str] = []
    for r in roles:
        out.extend(ROLE_DEFAULTS.get(r, []))
    # unique preserve order
    seen: set[str] = set()
    uniq: list[str] = []
    for s in out:
        if s not in seen:
            seen.add(s)
            uniq.append(s)
    return uniq


def scope_allows(scopes: list[str], needed: str) -> bool:
    if "admin:*" in scopes:
        return True
    if needed in scopes:
        return True
    # wildcard robot/site
    kind, _, rest = needed.partition(":")
    for s in scopes:
        if s.endswith(":*") and s.startswith(kind + ":"):
            prefix = s[:-1]  # keep trailing path up to *
            if needed.startswith(prefix[:-1]) or needed.startswith(s[:-2]):
                # control:robot:* matches control:robot:r1
                head = s.rsplit(":", 1)[0]
                if needed.startswith(head + ":"):
                    return True
    return False


def can_control(scopes: list[str], robot_id: str) -> bool:
    return scope_allows(scopes, f"control:robot:{robot_id}") or scope_allows(
        scopes, "control:robot:*"
    )


def can_view_site(scopes: list[str], site: str) -> bool:
    return scope_allows(scopes, f"view:site:{site}") or scope_allows(scopes, "view:site:*")
