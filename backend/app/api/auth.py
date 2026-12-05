"""Login routes (MVP item 4). The session lives only in an HttpOnly, Secure, SameSite=Strict cookie.

The screens come in week 4; these routes are what they call. Refused → 401, locked out → 429.
"""

from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import JSONResponse

from backend.app.safety.auth import AuthError, AuthService, LockedOut

COOKIE_NAME = "argus_session"
Credential = Annotated[dict, Body()]
Field = Annotated[str, Body()]


def _refusal(exc: AuthError) -> HTTPException:
    return HTTPException(status_code=429 if isinstance(exc, LockedOut) else 401, detail="refused")


def build_router(service: AuthService) -> APIRouter:
    router = APIRouter(prefix="/auth")
    max_age = service.config.session_days * 24 * 3600

    async def _guard(call):
        try:
            return await call
        except AuthError as exc:
            raise _refusal(exc) from None

    @router.post("/register/options")
    async def register_options(pc_token: Annotated[str, Body(embed=True)]):
        return await _guard(service.registration_options(pc_token))

    @router.post("/register")
    async def register(pc_token: Field, credential: Credential):
        return {"recovery_codes": await _guard(service.register(pc_token, credential))}

    @router.post("/reenrol")
    async def reenrol(pc_token: Field, recovery_code: Field, credential: Credential):
        await _guard(service.reenrol(pc_token, recovery_code, credential))
        return {"ok": True}

    @router.post("/login/options")
    async def login_options():
        return await service.login_options()

    @router.post("/login")
    async def login(credential: Credential):
        session = await _guard(service.login(credential))
        response = JSONResponse({"ok": True})
        response.set_cookie(
            COOKIE_NAME, session, max_age=max_age, path="/", secure=True, httponly=True, samesite="strict"
        )
        return response

    @router.post("/logout")
    async def logout(request: Request):
        session = request.cookies.get(COOKIE_NAME)
        if session:
            await service.logout(session)
        response = JSONResponse({"ok": True})
        response.delete_cookie(COOKIE_NAME, path="/", secure=True, httponly=True, samesite="strict")
        return response

    @router.get("/session")
    async def session(request: Request):
        value = request.cookies.get(COOKIE_NAME)
        if not value or not await service.session_valid(value):
            raise HTTPException(status_code=401, detail="no session")
        return {"ok": True}

    @router.post("/fresh/options")
    async def fresh_options(request: Request):
        value = request.cookies.get(COOKIE_NAME)
        if not value or not await service.session_valid(value):
            raise HTTPException(status_code=401, detail="no session")
        return await service.fresh_options()

    @router.post("/fresh")
    async def fresh(request: Request, credential: Credential):
        session = request.cookies.get(COOKIE_NAME, "")
        return {"fresh_token": await _guard(service.fresh_check(session, credential))}

    return router
