import os

LDAP_HOST = os.environ.get("LDAP_HOST", "ldap://samba-ad")
LDAP_BASE_DN = os.environ.get("LDAP_BASE_DN", "DC=corp,DC=local")
LDAP_BIND_DN = os.environ.get(
    "LDAP_BIND_DN", "CN=Administrator,CN=Users,DC=corp,DC=local"
)
LDAP_BIND_PASSWORD = os.environ.get("LDAP_BIND_PASSWORD", "")
LDAP_USER_SEARCH_BASE = os.environ.get(
    "LDAP_USER_SEARCH_BASE", "CN=Users,DC=corp,DC=local"
)
LDAP_MFA_REQUIRED_GROUPS = [
    g.strip()
    for g in os.environ.get("LDAP_MFA_REQUIRED_GROUPS", "MFA-Required").split(",")
    if g.strip()
]

REDIS_URL = os.environ.get("REDIS_URL", "redis://redis:6379/0")
SESSION_TTL = int(os.environ.get("SESSION_TTL", "3600"))
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
