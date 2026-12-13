import logging
import secrets

import httpx
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field

from app.auth import google
from app.auth.deps import db_dep, get_current_user, require_csrf_header
from app.auth.service import (
    REFRESH_COOKIE,
    authenticate,
    clear_refresh_cookie,
    create_user,
    detect_platform,
    issue_session,
    revoke_session,
    rotate_session,
    user_out,
)
from app.config import get_settings
from app.database import collections as c
from app.schemas.auth import (
    ConnectedAccount,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.services.audit import log_action
from app.services.rate_limit import auth_limiter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])

OAUTH_STATE_COOKIE = "saige_oauth_state"
OAUTH_ROLE_COOKIE = "saige_signup_role"


@router.post("/register", response_model=TokenResponse, status_code=201,
             dependencies=[Depends(auth_limiter.dependency("register"))])
async def register(body: RegisterRequest, response: Response, request: Request,
                   db: AsyncIOMotorDatabase = Depends(db_dep)):
    user = await create_user(db, email=body.email, name=body.name, password=body.password, role=body.role)
    await seed_profile(db, user["_id"], body)
    return await issue_session(db, user, response, request=request)


async def seed_profile(db: AsyncIOMotorDatabase, uid: str, body: RegisterRequest) -> None:
    """Start the master profile with what the user typed at sign-up (their own statements)."""
    from app.profiles.service import update_profile
    from app.schemas.profile import ProfileUpdate

    extras = (body.phone, body.current_designation, body.total_experience_years, body.target_role, body.current_location,
              body.country, body.notice_period_days, body.linkedin_url)
    if all(v in (None, "") for v in extras):
        return
    personal = {k: v for k, v in {"name": body.name, "email": body.email, "phone": body.phone,
                                  "current_designation": body.current_designation,
                                  "total_experience_years": body.total_experience_years,
                                  "current_location": body.current_location, "country": body.country,
                                  "notice_period_days": body.notice_period_days}.items() if v not in (None, "")}
    patch: dict = {"personal": personal}
    if body.target_role:
        patch["preferences"] = {"target_roles": [r.strip() for r in body.target_role.split(",") if r.strip()][:5]}
    if body.current_location:
        patch.setdefault("preferences", {})["preferred_locations"] = [body.current_location]
    if body.linkedin_url:
        personal["linkedin_url"] = body.linkedin_url
    try:
        await update_profile(db, uid, ProfileUpdate.model_validate(patch), source="signup")
    except Exception:  # noqa: BLE001, S110 - sign-up must succeed even if a detail is rejected
        pass


@router.post("/login", response_model=TokenResponse,
             dependencies=[Depends(auth_limiter.dependency("login"))])
async def login(body: LoginRequest, response: Response, request: Request, db: AsyncIOMotorDatabase = Depends(db_dep)):
    user = await authenticate(db, body.email, body.password)
    await log_action(db, user_id=user["_id"], action="auth.login", entity="user",
                     entity_id=user["_id"], details={"provider": "password", **detect_platform(request)})
    return await issue_session(db, user, response, request=request)


@router.post("/guest", response_model=TokenResponse, status_code=201,
             dependencies=[Depends(auth_limiter.dependency("register"))])
async def guest_login(response: Response, request: Request, db: AsyncIOMotorDatabase = Depends(db_dep)):
    """One-click demo account for judges and visitors (sample data; nothing can be sent). Deleted after 24 hours."""
    from app.auth.guest import create_guest

    user = await create_guest(db)
    await log_action(db, user_id=user["_id"], action="auth.guest_login", entity="user", entity_id=user["_id"],
                     details=detect_platform(request))
    return await issue_session(db, user, response, request=request)


@router.post("/refresh", response_model=TokenResponse, dependencies=[Depends(require_csrf_header)])
async def refresh(response: Response, request: Request, db: AsyncIOMotorDatabase = Depends(db_dep),
                  saige_refresh: str | None = Cookie(default=None, alias=REFRESH_COOKIE)):
    try:
        return await rotate_session(db, saige_refresh, response, request)
    except HTTPException:
        clear_refresh_cookie(response)
        raise


@router.post("/logout", status_code=204, dependencies=[Depends(require_csrf_header)])
async def logout(response: Response, db: AsyncIOMotorDatabase = Depends(db_dep),
                 saige_refresh: str | None = Cookie(default=None, alias=REFRESH_COOKIE)):
    await revoke_session(db, saige_refresh)
    clear_refresh_cookie(response)
    response.status_code = 204
    return response


@router.get("/me", response_model=UserOut)
async def me(user: dict = Depends(get_current_user)):
    return user_out(user)


@router.get("/connections", response_model=list[ConnectedAccount])
async def connections(user: dict = Depends(get_current_user)):
    """Connected external accounts. Gmail / LinkedIn / Naukri connectors land in later phases;
    credentials for those platforms are never stored - only OAuth grants where officially offered."""
    return [
        ConnectedAccount(provider="google", connected=bool(user.get("google_sub")),
                         scopes=google.SIGNIN_SCOPES if user.get("google_sub") else [],
                         status="connected" if user.get("google_sub") else "not_connected"),
        ConnectedAccount(provider="gmail", connected=False, status="planned_phase_5"),
        ConnectedAccount(provider="linkedin", connected=False, status="planned_phase_7"),
        ConnectedAccount(provider="naukri", connected=False, status="planned_phase_7"),
    ]


# ---------------------------------------------------------------- Google OAuth

@router.get("/google/authorize")
async def google_authorize(role: str | None = None):
    s = get_settings()
    if not s.google_oauth_enabled:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google sign-in is not configured")
    state = secrets.token_urlsafe(24)
    resp = RedirectResponse(google.authorization_url(state), status_code=302)
    resp.set_cookie(OAUTH_STATE_COOKIE, state, max_age=600, httponly=True,
                    secure=s.cookie_secure, samesite="lax", path="/api/auth/google")
    if role == "recruiter":  # the sign-up choice survives the Google round trip
        resp.set_cookie(OAUTH_ROLE_COOKIE, role, max_age=600, httponly=True,
                        secure=s.cookie_secure, samesite="lax", path="/api/auth/google")
    return resp


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str | None = None, state: str | None = None, error: str | None = None,
    saige_oauth_state: str | None = Cookie(default=None, alias=OAUTH_STATE_COOKIE),
    saige_gmail_link: str | None = Cookie(default=None, alias="saige_gmail_link"),
    saige_signup_role: str | None = Cookie(default=None, alias=OAUTH_ROLE_COOKIE),
    db: AsyncIOMotorDatabase = Depends(db_dep),
):
    s = get_settings()
    if error or not code or not state:
        # Google sends ?error=access_denied when the user cancels or the account isn't an approved tester.
        target = "/integrations?gmail=error" if saige_gmail_link and not saige_oauth_state else "/login?error=google_denied"
        return RedirectResponse(f"{s.frontend_url}{target}", status_code=302)
    if saige_gmail_link and not saige_oauth_state:
        from app.email.router import complete_gmail_link
        return await complete_gmail_link(db, code, state, saige_gmail_link)
    fail = RedirectResponse(f"{s.frontend_url}/login?error=google", status_code=302)
    if not s.google_oauth_enabled or not saige_oauth_state or \
            not secrets.compare_digest(state, saige_oauth_state):
        return fail
    try:
        info = await google.exchange_code(code)
    except (httpx.HTTPError, KeyError):
        logger.warning("Google code exchange failed")
        return fail
    if not info.get("email") or not info.get("email_verified"):
        return fail
    if await db[c.USERS].find_one({"email": info["email"].lower(), "is_active": False}, {"_id": 1}):
        return RedirectResponse(f"{s.frontend_url}/login?error=disabled", status_code=302)

    user = await db[c.USERS].find_one({"google_sub": info["sub"]})
    if not user:
        existing = await db[c.USERS].find_one({"email": info["email"].lower()})
        if existing:
            # Link only because Google asserts the email is verified.
            await db[c.USERS].update_one({"_id": existing["_id"]},
                                         {"$set": {"google_sub": info["sub"]}})
            user = {**existing, "google_sub": info["sub"]}
        else:
            user = await create_user(db, email=info["email"], name=info.get("name") or "",
                                     google_sub=info["sub"],
                                     role="recruiter" if saige_signup_role == "recruiter" else "jobseeker")
    await log_action(db, user_id=user["_id"], action="auth.login", entity="user",
                     entity_id=user["_id"], details={"provider": "google", **detect_platform(request)})
    resp = RedirectResponse(f"{s.frontend_url}/auth/callback", status_code=302)
    await issue_session(db, user, resp, request=request)  # sets refresh cookie; frontend then calls /refresh
    resp.delete_cookie(OAUTH_STATE_COOKIE, path="/api/auth/google")
    resp.delete_cookie(OAUTH_ROLE_COOKIE, path="/api/auth/google")
    return resp


class GoogleMobileRequest(BaseModel):
    id_token: str = Field(min_length=20, max_length=4096)
    role: str | None = None


@router.post("/google/mobile", response_model=TokenResponse,
             dependencies=[Depends(auth_limiter.dependency("login"))])
async def google_mobile(body: GoogleMobileRequest, response: Response, request: Request, db: AsyncIOMotorDatabase = Depends(db_dep)):
    """Native app sign-in: exchange a Google ID token (audience = the web client id) for a Saige session."""
    if not get_settings().google_client_id:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google sign-in is not configured")
    try:
        info = await google.verify_id_token(body.id_token)
    except google.InvalidIdToken:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid Google sign-in") from None
    except httpx.HTTPError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Could not reach Google, try again") from None
    email = info["email"].lower()
    if await db[c.USERS].find_one({"email": email, "is_active": False}, {"_id": 1}):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is disabled")
    user = await db[c.USERS].find_one({"google_sub": info["sub"]})
    if not user:
        existing = await db[c.USERS].find_one({"email": email})
        if existing:  # link by email: Google asserts it is verified
            await db[c.USERS].update_one({"_id": existing["_id"]}, {"$set": {"google_sub": info["sub"]}})
            user = {**existing, "google_sub": info["sub"]}
        else:
            user = await create_user(db, email=email, name=info.get("name") or "", google_sub=info["sub"],
                                     role="recruiter" if body.role == "recruiter" else "jobseeker")
    await log_action(db, user_id=user["_id"], action="auth.login", entity="user",
                     entity_id=user["_id"], details={"provider": "google", "client": "mobile", "platform": "app",
                             "os": detect_platform(request)["os"]})
    return await issue_session(db, user, response, request=request)
