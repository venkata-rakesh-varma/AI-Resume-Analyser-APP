from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    hash_token,
    verify_password,
)
from app.database.connection import get_db
from app.models.models import RefreshToken, User
from app.schemas.auth_schema import (
    AuthResponse,
    LogoutRequest,
    RefreshTokenRequest,
    UserLoginRequest,
    UserProfileOut,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)

router = APIRouter()


def _user_to_out(user: User) -> UserProfileOut:
    return UserProfileOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        preferred_location=user.preferred_location,
        experience_level=user.experience_level,
        years_of_experience=user.years_of_experience,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def _issue_tokens(db: Session, user: User) -> AuthResponse:
    access_token, expires_in = create_access_token(user.id, user.email)
    refresh_token, refresh_expires_at = create_refresh_token(user.id, user.email)

    db_refresh = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=refresh_expires_at,
        revoked=False,
    )
    db.add(db_refresh)
    db.commit()

    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
        user=_user_to_out(user),
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    """Register a new user with a securely hashed password and return JWT tokens."""
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = User(
        email=payload.email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        preferred_location=payload.preferred_location.strip() if payload.preferred_location else None,
        experience_level=payload.experience_level.strip() if payload.experience_level else None,
        years_of_experience=payload.years_of_experience,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return _issue_tokens(db, user)


@router.post("/login", response_model=AuthResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticate user credentials and issue access + refresh JWT tokens."""
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    return _issue_tokens(db, user)


@router.post("/refresh", response_model=AuthResponse)
def refresh_access_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Validate and rotate a refresh token to obtain a fresh access and refresh token pair."""
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    token_digest = hash_token(payload.refresh_token)

    stored = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_digest)
        .first()
    )
    now = datetime.now(timezone.utc)
    if (
        stored is None
        or stored.revoked
        or stored.expires_at.replace(tzinfo=timezone.utc) <= now
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid, expired, or revoked",
        )

    user = db.query(User).filter(User.id == int(decoded["sub"])).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    # Rotate refresh token: revoke the old token before issuing the new pair
    stored.revoked = True
    db.add(stored)
    db.commit()

    return _issue_tokens(db, user)


@router.post("/logout")
def logout_user(
    payload: LogoutRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke the supplied refresh token (or all active refresh tokens for the user)."""
    if payload and payload.refresh_token:
        digest = hash_token(payload.refresh_token)
        stored = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == current_user.id,
                RefreshToken.token_hash == digest,
            )
            .first()
        )
        if stored is not None:
            stored.revoked = True
            db.add(stored)
    else:
        (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == current_user.id,
                RefreshToken.revoked.is_(False),
            )
            .update({"revoked": True})
        )

    db.commit()
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserProfileOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return _user_to_out(current_user)


@router.put("/me", response_model=UserProfileOut)
def update_me(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's profile preferences."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.preferred_location is not None:
        current_user.preferred_location = payload.preferred_location.strip() or None
    if payload.experience_level is not None:
        current_user.experience_level = payload.experience_level.strip() or None
    if payload.years_of_experience is not None:
        current_user.years_of_experience = payload.years_of_experience

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return _user_to_out(current_user)
