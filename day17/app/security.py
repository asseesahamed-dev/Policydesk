"""Password hashing, sign-in lockout, JWT sessions, and role checks."""

import base64
import hashlib
import hmac
import secrets

import jwt

from app import repo
from app.db import Database
from app.domain import AuthError, Forbidden, User

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1
MAX_FAILED_LOGINS = 5
LOCK_SECONDS = 15 * 60
LOGIN_FAILED = "Email or password is wrong, or the account is locked."


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P)


def hash_password(password: str) -> str:
    """Hash a password with scrypt and a fresh random 16-byte salt."""
    salt = secrets.token_bytes(16)
    return "scrypt$" + "$".join(
        base64.b64encode(part).decode() for part in (salt, _scrypt(password, salt))
    )


def verify_password(password: str, stored: str) -> bool:
    """Verify a password against a stored scrypt hash in constant time."""
    try:
        scheme, salt_text, hash_text = stored.split("$")
        salt, expected = base64.b64decode(salt_text), base64.b64decode(hash_text)
    except ValueError:
        return False
    return scheme == "scrypt" and hmac.compare_digest(_scrypt(password, salt), expected)


# Verified for unknown emails so response timing resembles a real password check.
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def authenticate(db: Database, email: str, password: str, now: float) -> User:
    """Verify credentials and enforce lockout, raising one uniform error on failure."""
    user: User | None = None
    with db.session(write=True) as conn:
        found = repo.get_login_row(conn, email)
        if found is None:
            verify_password(password, _DUMMY_HASH)
        else:
            candidate, row = found
            correct = verify_password(password, row["password_hash"])
            locked = row["locked_until"] > now
            if correct and not locked:
                user = candidate
                repo.set_login_state(conn, candidate.id, 0, 0)
                repo.add_audit(conn, candidate.tenant_id, candidate.id, "login", "ok", now)
            elif not locked:
                failed = row["failed_logins"] + 1
                until = now + LOCK_SECONDS if failed >= MAX_FAILED_LOGINS else 0
                repo.set_login_state(conn, candidate.id, 0 if until else failed, until)
                if until:
                    repo.add_audit(
                        conn, candidate.tenant_id, candidate.id, "account_locked", "", now
                    )
    # Raise outside the transaction so failed attempt counts and lockouts commit.
    if user is None:
        raise AuthError(LOGIN_FAILED)
    return user


def issue_token(user: User, secret: str, now: float, minutes: int) -> str:
    """Sign a short-lived HS256 JWT containing user subject and expiry."""
    claims = {"sub": user.id, "iat": int(now), "exp": int(now + minutes * 60)}
    return jwt.encode(claims, secret, algorithm="HS256")


def user_from_token(db: Database, token: str, secret: str) -> User:
    """Validate JWT signature/expiry and reload the user's current state from SQLite."""
    try:
        claims = jwt.decode(
            token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]}
        )
    except jwt.InvalidTokenError as error:
        raise AuthError("Please sign in again.") from error
    with db.session() as conn:
        user = repo.get_user(conn, claims["sub"])
    if user is None:
        raise AuthError("Please sign in again.")
    return user


def require_role(user: User, *roles: str) -> None:
    """Ensure the authenticated user holds one of the allowed roles."""
    if user.role not in roles:
        raise Forbidden("Your role is not allowed to do this.")
