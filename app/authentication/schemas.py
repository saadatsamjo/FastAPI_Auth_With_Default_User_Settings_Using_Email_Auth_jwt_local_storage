# app/authentication/schemas.py

from pydantic import BaseModel, EmailStr, Field
from app.users.schemas import UserResponse
from typing import Optional

# ✅ Auth-related input schemas
class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenRefresh(BaseModel):
    refresh_token: str

class ForgotPassword(BaseModel):
    email: EmailStr

class ResetPassword(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=100)

class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=100)

class VerifyEmail(BaseModel):
    verification_code: str


# ✅ Auth-related response schemas
class TokenResponseAfterRegistration(BaseModel):  
    user: UserResponse #this one is imported from app/users/schemas.py
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class AuthMessageResponse(BaseModel):
    message: str

class TokenResponseAfterLogin(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenResponseAfterRefresh(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


