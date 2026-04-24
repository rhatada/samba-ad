import re

import ldap
import ldap.filter

from config import (
    LDAP_BIND_DN,
    LDAP_BIND_PASSWORD,
    LDAP_HOST,
    LDAP_MFA_REQUIRED_GROUPS,
    LDAP_USER_SEARCH_BASE,
)


def _connect():
    conn = ldap.initialize(LDAP_HOST)
    conn.set_option(ldap.OPT_PROTOCOL_VERSION, 3)
    conn.set_option(ldap.OPT_REFERRALS, 0)
    return conn


def authenticate_user(employee_id: str, password: str) -> dict | None:
    conn = _connect()
    try:
        conn.simple_bind_s(LDAP_BIND_DN, LDAP_BIND_PASSWORD)
    except ldap.INVALID_CREDENTIALS:
        return None

    search_filter = f"(sAMAccountName={ldap.filter.escape_filter_chars(employee_id)})"
    try:
        results = conn.search_s(
            LDAP_USER_SEARCH_BASE,
            ldap.SCOPE_SUBTREE,
            search_filter,
            ["dn", "sAMAccountName", "displayName", "mail", "memberOf"],
        )
    except ldap.LDAPError:
        conn.unbind_s()
        return None

    user_entry = None
    for dn, attrs in results:
        if dn is not None:
            user_entry = (dn, attrs)
            break

    if user_entry is None:
        conn.unbind_s()
        return None

    user_dn, attrs = user_entry
    conn.unbind_s()

    auth_conn = _connect()
    try:
        auth_conn.simple_bind_s(user_dn, password)
    except ldap.INVALID_CREDENTIALS:
        auth_conn.unbind_s()
        return None
    except ldap.LDAPError:
        auth_conn.unbind_s()
        return None
    auth_conn.unbind_s()

    def _decode(val):
        if isinstance(val, bytes):
            return val.decode("utf-8")
        return val

    member_of_raw = attrs.get("memberOf", [])
    member_of = [_decode(m) for m in member_of_raw]

    return {
        "dn": user_dn,
        "employee_id": _decode(attrs.get("sAMAccountName", [b""])[0]),
        "display_name": _decode(attrs.get("displayName", [b""])[0]),
        "email": _decode(attrs.get("mail", [b""])[0]),
        "member_of": member_of,
        "groups": get_user_groups(member_of),
    }


def get_user_groups(member_of: list[str]) -> list[str]:
    groups = []
    for dn in member_of:
        match = re.match(r"CN=([^,]+)", dn)
        if match:
            groups.append(match.group(1))
    return groups


def is_mfa_required(groups: list[str]) -> bool:
    return any(g in LDAP_MFA_REQUIRED_GROUPS for g in groups)
