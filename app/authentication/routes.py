# app/authentication/routes.py

from app.authentication.security import generate_password_reset_token
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.connection import get_db
from app.users.schemas import UserRegister
from app.authentication.services import (
    register_user,
    login_user,
    refresh_access_token,
    logout_user,
    create_password_reset_link,
    resetting_password,
    update_password,
    verify_email_with_code,
)
from app.authentication.dependencies import (
    get_current_user,
    get_current_active_user,
    get_refresh_token_user,
    security,
)
from app.users.models import User
from app.authentication.schemas import (
    TokenResponseAfterRegistration,
    TokenResponseAfterLogin,
    TokenResponseAfterRefresh,
    AuthMessageResponse,
    UserLogin,
    ForgotPassword,
    ResetPassword,
    ChangePassword,
    VerifyEmail,
)


# router = APIRouter(prefix="/auth", tags=["Authentication"])
router = APIRouter()


@router.post(
    "/register",
    response_model=TokenResponseAfterRegistration,
    status_code=status.HTTP_201_CREATED,
)
async def register(user_data: UserRegister, db: AsyncSession = Depends(get_db)):
    user = await register_user(user_data, db)
    return user


@router.post("/login", response_model=TokenResponseAfterLogin)
async def login(user_data: UserLogin, db: AsyncSession = Depends(get_db)):
    access_token, refresh_token = await login_user(user_data, db)
    return TokenResponseAfterLogin(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


@router.post("/refresh", response_model=TokenResponseAfterRefresh)
async def refresh_token(
    user: User = Depends(get_refresh_token_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
):
    """
    Get new access and refresh tokens using a valid refresh token.

    Send the refresh token in the Authorization header as Bearer token.
    The old refresh token will be blacklisted and a new pair of tokens will be issued.
    """
    refresh_token = credentials.credentials
    new_access_token, new_refresh_token = await refresh_access_token(refresh_token, db)

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }


@router.post("/logout", response_model=AuthMessageResponse)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Logout by blacklisting the current access token.

    Send the access token in the Authorization header as Bearer token.
    The token will be added to the blacklist and can no longer be used.
    """
    token = credentials.credentials
    await logout_user(token, user, db)

    return {"message": "Successfully logged out"}


# @router.post("/forgot-password", response_model=AuthMessageResponse)
@router.post("/forgot-password", response_model=dict)
async def forgot_password(
    forgot_data: ForgotPassword, db: AsyncSession = Depends(get_db)
):
    """
    Request a password reset token.
    - **email**: User's email address
    If the email exists, a password reset token will be generated.
    In production, this token should be sent via email.
    For development, the token is returned in the response.
    """
    try:
        reset_link, reset_token = await create_password_reset_link(
            forgot_data.email, db
        )
        return {
            "detail": "If the email exists, a password reset link has been sent.",
            "reset_link": reset_link,
            "reset_token": reset_token,
        }

    except HTTPException as e:
        raise e
    except Exception as e:
        # Log the actual error for debugging
        print(f"Error in forgot_password: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your request.",
        )


@router.post("/reset-password", response_model=AuthMessageResponse)
async def reset_password(reset_data: ResetPassword, db: AsyncSession = Depends(get_db)):
    """
    Reset password using a valid reset token.

    - **token**: Password reset token
    - **new_password**: New password (min 8 characters)

    The token will be blacklisted and a new password will be set for the user.
    """
    try:
        await resetting_password(reset_data.token, reset_data.new_password, db)
        return {"message": "Password reset successfully"}
    except HTTPException as e:
        # Re-raise HTTPException (e.g., invalid token)
        raise e
    except Exception as e:
        # Log unexpected errors and return a generic message
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while processing your request, {e}",
        )


@router.post("/change-password", response_model=AuthMessageResponse)
async def change_password(
    change_data: ChangePassword,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Change user password (requires current password).

    - **current_password**: Current password
    - **new_password**: New password (min 8 characters)

    The current password will be verified, and if valid, the password will be changed.
    """
    try:
        await update_password(
            user, change_data.current_password, change_data.new_password, db
        )
        return {"message": "Password changed successfully"}

    except HTTPException as e:

        # Re-raise HTTPException (e.g., current password is incorrect)
        raise e

    except Exception as e:
        # Log unexpected errors and return a generic message
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your request.",
        )


@router.post("/verify-email", response_model=AuthMessageResponse)
async def verify_email(
    verify_data: VerifyEmail,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Verify user email.

    - **verification_code**: Verification code

    The verification code will be verified, and if valid, the email will be verified.
    """
    try:
        await verify_email_with_code(user, verify_data.verification_code, db)
        return {"message": "Email verified successfully"}
    except HTTPException as e:
        # Re-raise HTTPException (e.g., invalid verification code)
        raise e
    except Exception as e:
        # Log unexpected errors and return a generic message
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your request.",
        )
