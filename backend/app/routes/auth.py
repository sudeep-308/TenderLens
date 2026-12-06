"""Authentication, registration, and role-based access control endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from ..database.connection import get_db
from ..models.user import User
from ..schemas.auth import AuthTokenOut, LoginRequest, RegisterRequest, UserOut, UserRoleUpdate

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthTokenOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthTokenOut:
    """Create a user account and return an authenticated JWT token."""
    normalized_email = payload.email.strip().lower()
    if "@" not in normalized_email or "." not in normalized_email.split("@")[-1]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please provide a valid email address.",
        )

    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user)
    return AuthTokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=AuthTokenOut, summary="Sign in with email and password")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthTokenOut:
    """Validate credentials and issue a JWT Bearer access token."""
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    token = create_access_token(user)
    return AuthTokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut, summary="Get current authenticated user")
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the profile of the currently authenticated user."""
    return UserOut.model_validate(current_user)


@router.get(
    "/users",
    response_model=list[UserOut],
    summary="List registered users (Admin only)",
)
def list_users(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    """Return all user accounts for role-based access administration."""
    users = db.query(User).order_by(User.id.asc()).all()
    return [UserOut.model_validate(item) for item in users]


@router.patch(
    "/users/{user_id}/role",
    response_model=UserOut,
    summary="Update user role or status (Admin only)",
)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update a user's RBAC role, active flag, or default company profile."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} was not found.",
        )

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)
