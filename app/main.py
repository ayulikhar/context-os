"""ASGI entry point: `uvicorn app.main:app`.

Routes, CORS, settings and database wiring all live in `app.factory.create_app()`. Do not register
routes or keep storage here; add routers in `app/api/router.py` instead.
"""
from app.factory import create_app

app = create_app()
