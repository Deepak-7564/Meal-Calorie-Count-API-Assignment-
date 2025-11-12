from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
from .config import getSettings
from .database import getDb
from .models import User


settings = getSettings()
pwdContext = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
bearerScheme = HTTPBearer(auto_error=False)


def hashPassword(rawPassword: str) -> str:
    """Hash a password. passlib picks good defaults for us."""
    return pwdContext.hash(rawPassword)


def verifyPassword(rawPassword: str, hashedPassword: str) -> bool:
    """Check a raw password against a stored hash."""
    return pwdContext.verify(rawPassword, hashedPassword)


def createAccessToken(data: dict, expiresMinutes: Optional[int] = None) -> str:
    """Small JWT helper: add exp and sign."""
    toEncode = data.copy()
    expireMinutes = expiresMinutes or settings.accessTokenExpireMinutes
    expire = datetime.now(tz=timezone.utc) + timedelta(minutes=expireMinutes)
    toEncode.update({"exp": expire})
    return jwt.encode(toEncode, settings.jwtSecret, algorithm=settings.jwtAlgorithm)


def getCurrentUser(tokenCreds: Optional[HTTPAuthorizationCredentials] = Depends(bearerScheme), db: Session = Depends(getDb)) -> User:
    """Resolve the current user from a Bearer token.

    Short and to the point; we only store user id in `sub`.
    """
    if tokenCreds is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing credentials")
    token = tokenCreds.credentials
    try:
        payload = jwt.decode(token, settings.jwtSecret, algorithms=[settings.jwtAlgorithm])
        userId = payload.get("sub")
        if userId is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = db.query(User).filter(User.id == int(userId)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


