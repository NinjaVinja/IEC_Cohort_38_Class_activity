"""Issue and verify expiring access tokens."""
import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import HTTPException
from fastapi.security import HTTPBearer
from pwdlib import PasswordHash

load_dotenv()
secret = os.environ["JWT_SECRET"]
if len(secret) < 32:
    raise RuntimeError("Set a random JWT_SECRET of at least 32 characters")
bearer = HTTPBearer(auto_error=False)
passwords = PasswordHash.recommended()


def issue(user_id):
    """Generate a signed token valid for one hour."""
    expires = datetime.now(timezone.utc) + timedelta(hours=1)
    return jwt.encode({"sub": str(user_id), "exp": expires}, secret, algorithm="HS256")


def identify(credentials):
    """Reject absent, expired or malformed bearer credentials."""
    if credentials:
        try:
            data = jwt.decode(credentials.credentials, secret, algorithms=["HS256"],
                              options={"require": ["exp", "sub"]})
            return int(data["sub"])
        except (jwt.InvalidTokenError, ValueError, TypeError):
            pass
    raise HTTPException(401, "Please sign in again", headers={"WWW-Authenticate": "Bearer"})
