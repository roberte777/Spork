import hashlib
import secrets

# Prefixes make a leaked token easy to recognize, and tell the three kinds apart
ACCESS_TOKEN_PREFIX = "spk_oat_"
REFRESH_TOKEN_PREFIX = "spk_ort_"
AUTHORIZATION_CODE_PREFIX = "spk_oac_"


def generate_token(prefix: str) -> str:
    """A new opaque token. Store only its `hash_token`."""
    return prefix + secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """The SHA-256 hex digest a token is stored and looked up by."""
    return hashlib.sha256(token.encode()).hexdigest()
