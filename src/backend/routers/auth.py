"""
Authentication endpoints for the High School Management System API
"""

import os
from datetime import datetime, timezone, timedelta
from typing import Dict, Any

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..database import teachers_collection, verify_password

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)

# Secret key for signing JWTs. Override via the JWT_SECRET environment variable
# in production; the fallback value is only for local development.
_JWT_SECRET: str = os.environ.get(
    "JWT_SECRET", "change-me-in-production-use-a-long-random-secret"
)
_JWT_ALGORITHM = "HS256"
_JWT_EXPIRY_HOURS = 8

_bearer_scheme = HTTPBearer(auto_error=False)


def create_access_token(username: str) -> str:
    """Create a signed JWT for the given teacher username."""
    payload = {
        "sub": username,
        "exp": datetime.now(timezone.utc) + timedelta(hours=_JWT_EXPIRY_HOURS),
    }
    return jwt.encode(payload, _JWT_SECRET, algorithm=_JWT_ALGORITHM)


def decode_access_token(token: str) -> str:
    """Decode a JWT and return the username (subject), or raise 401."""
    try:
        payload = jwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALGORITHM])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def get_current_teacher(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> Dict[str, Any]:
    """FastAPI dependency: validate the ****** and return the teacher document."""
    if credentials is None:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action"
        )

    username = decode_access_token(credentials.credentials)
    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")
    return teacher


@router.post("/login")
def login(username: str, password: str) -> Dict[str, Any]:
    """Login a teacher account and return a JWT access token."""
    teacher = teachers_collection.find_one({"_id": username})

    if not teacher or not verify_password(teacher.get("password", ""), password):
        raise HTTPException(
            status_code=401, detail="Invalid username or password")

    token = create_access_token(teacher["username"])
    return {
        "token": token,
        "username": teacher["username"],
        "display_name": teacher["display_name"],
        "role": teacher["role"],
    }


@router.get("/check-session")
def check_session(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> Dict[str, Any]:
    """Validate the ****** and return teacher information."""
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    username = decode_access_token(credentials.credentials)
    teacher = teachers_collection.find_one({"_id": username})

    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found")

    return {
        "token": credentials.credentials,
        "username": teacher["username"],
        "display_name": teacher["display_name"],
        "role": teacher["role"],
    }
