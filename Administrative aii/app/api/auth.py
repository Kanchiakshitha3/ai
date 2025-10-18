"""
Authentication API endpoints
"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.auth import (
    authenticate_educator,
    create_access_token,
    get_password_hash,
    get_current_active_educator,
    Token
)
from app.models.database import Educator, get_db
from app.config import settings
from app.auth import EducatorCreate, EducatorLogin

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=dict)
async def register_educator(
    educator: EducatorCreate,
    db: Session = Depends(get_db)
):
    """Register a new educator"""
    try:
        # Check if educator already exists
        existing_educator = db.query(Educator).filter(Educator.email == educator.email).first()
        if existing_educator:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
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
        
        return {
            "success": True,
            "message": "Educator registered successfully",
            "educator_id": db_educator.id,
            "email": db_educator.email
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )


@router.post("/login", response_model=Token)
async def login_educator(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login educator and return access token"""
    try:
        educator = authenticate_educator(db, form_data.username, form_data.password)
        if not educator:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
        access_token = create_access_token(
            data={"sub": educator.email}, expires_delta=access_token_expires
        )
        
        return {"access_token": access_token, "token_type": "bearer"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )


@router.post("/login-json", response_model=Token)
async def login_educator_json(
    login_data: EducatorLogin,
    db: Session = Depends(get_db)
):
    """Login educator using JSON data"""
    try:
        educator = authenticate_educator(db, login_data.email, login_data.password)
        if not educator:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
        access_token = create_access_token(
            data={"sub": educator.email}, expires_delta=access_token_expires
        )
        
        return {"access_token": access_token, "token_type": "bearer"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )


@router.get("/me", response_model=dict)
async def get_current_educator_info(
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Get current educator information"""
    return {
        "id": current_educator.id,
        "email": current_educator.email,
        "name": current_educator.name,
        "department": current_educator.department,
        "position": current_educator.position,
        "is_active": current_educator.is_active,
        "created_at": current_educator.created_at.isoformat()
    }


@router.put("/me", response_model=dict)
async def update_educator_info(
    name: str = None,
    department: str = None,
    position: str = None,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Update current educator information"""
    try:
        if name:
            current_educator.name = name
        if department:
            current_educator.department = department
        if position:
            current_educator.position = position
        
        db.commit()
        
        return {
            "success": True,
            "message": "Educator information updated successfully",
            "educator_id": current_educator.id
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Update failed: {str(e)}"
        )
