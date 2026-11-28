from fastapi import Request

from app.config import Settings


def app_settings(request: Request) -> Settings:
    return request.app.state.settings
