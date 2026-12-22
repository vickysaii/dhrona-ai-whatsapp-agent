from fastapi import APIRouter, HTTPException, status, Depends
from app.config import settings
from app.schemas.auth import UserLogin, Token
from app.repositories.db_repo import DatabaseRepository
from app.utils.security import (
    verify_password,
    hash_password,
    create_access_token,
)
from app.middleware.auth_middleware import get_current_user

router = APIRouter()


def ensure_default_admin_exists():
    """
    Creates the first admin from ADMIN_EMAIL and ADMIN_PASSWORD.
    Does nothing if either is not set, or if that account already exists.
    """
    email = settings.ADMIN_EMAIL
    password = settings.ADMIN_PASSWORD
    if not email or not password:
        return

    try:
        if not DatabaseRepository.get_user_by_email(email):
            DatabaseRepository.create_user(
                email=email,
                password_hash=hash_password(password),
                role="admin",
            )
            print("[AUTH] Admin account created.")

    except Exception as e:
        print(f"[AUTH] Failed to seed admin: {e}")


# Run once on startup
ensure_default_admin_exists()


@router.post("/login", response_model=Token)
async def login(payload: UserLogin):
    """
    Admin login endpoint.
    """

    ensure_default_admin_exists()

    try:
        user = DatabaseRepository.get_user_by_email(payload.email)

        print("\n" + "=" * 50)
        print(f"[AUTH] Login attempt for: {payload.email}")
        print(f"[AUTH] User found in DB: {user is not None}")

        if not user:
            print("[AUTH] Login failed: User not found")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        valid = verify_password(
            payload.password,
            user["password_hash"],
        )

        print(f"[AUTH] Password valid: {valid}")

        if not valid:
            print("[AUTH] Login failed: Password mismatch")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        access_token = create_access_token(
            {
                "email": user["email"],
                "role": user["role"],
            }
        )

        print("[AUTH] Login successful. Access token generated.")
        print("=" * 50 + "\n")

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "role": user["role"],
        }

    except HTTPException:
        raise

    except Exception as e:
        print("\n" + "=" * 50)
        print(f"[AUTH ERROR] {type(e).__name__}: {str(e)}")
        print("=" * 50 + "\n")

        raise HTTPException(
            status_code=500,
            detail=f"Internal Server Error: {str(e)}",
        )


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """
    Logout endpoint.
    JWT logout is handled client-side by deleting the token.
    """

    return {
        "success": True,
        "message": "Logged out successfully",
    }