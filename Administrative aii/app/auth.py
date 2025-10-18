"""
Authentication and authorization for the Educator Administrative Assistant
"""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.models.database import Educator, get_db

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT token scheme
security = HTTPBearer()


class Token(BaseModel):
    """Token response model"""
    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Token data model"""
    email: Optional[str] = None


class EducatorCreate(BaseModel):
    """Educator creation model"""
    email: str
    name: str
    department: str
    position: str
    password: str


class EducatorLogin(BaseModel):
    """Educator login model"""
    email: str
    password: str


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generate password hash"""
    return pwd_context.hash(password)


def get_educator(db: Session, email: str) -> Optional[Educator]:
    """Get educator by email"""
    return db.query(Educator).filter(Educator.email == email).first()


def authenticate_educator(db: Session, email: str, password: str) -> Optional[Educator]:
    """Authenticate educator with email and password"""
    educator = get_educator(db, email)
    if not educator:
        return None
    if not verify_password(password, educator.password_hash):
        return None
    return educator


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


async def get_current_educator(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> Educator:
    """Get current authenticated educator"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(credentials.credentials, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception
    
    educator = get_educator(db, email=token_data.email)
    if educator is None:
        raise credentials_exception
    
    return educator


async def get_current_active_educator(
    current_educator: Educator = Depends(get_current_educator)
) -> Educator:
    """Get current active educator"""
    if not current_educator.is_active:
        raise HTTPException(status_code=400, detail="Inactive educator")
    return current_educator


def create_educator(db: Session, educator: EducatorCreate) -> Educator:
    """Create a new educator"""
    # Check if educator already exists
    existing_educator = get_educator(db, educator.email)
    if existing_educator:
        raise HTTPException(
            status_code=400,
            detail="Educator with this email already exists"
        )
    
    # Create new educator
    hashed_password = get_password_hash(educator.password)
    db_educator = Educator(
        email=educator.email,
        name=educator.name,
        department=educator.department,
        position=educator.position,
        password_hash=hashed_password,
        is_active=True
    )
    
    db.add(db_educator)
    db.commit()
    db.refresh(db_educator)
    return db_educator
