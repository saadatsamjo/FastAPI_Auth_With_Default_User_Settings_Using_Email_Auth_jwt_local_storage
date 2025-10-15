# app/authentication/helpers.py

from app.core.config import settings


BASE_URL = settings.BASE_URL


def formulate_reset_link(token: str):
    return f"{BASE_URL}/reset-password?token={token}"
