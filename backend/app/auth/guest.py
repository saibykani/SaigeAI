"""Guest login for judges and visitors: one click, no sign-up.

Each click creates a fresh, private demo account with a clearly fictional sample candidate, so guests never see
each other's (or a real user's) data. Guests can explore every screen and generate resumes, but nothing leaves Saige:
email, outreach and applications are blocked by `is_guest_user` (checked in automation.service.is_allowed).
Guest accounts are deleted after GUEST_TTL by `purge_expired`.
"""

import secrets
from datetime import timedelta

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database import collections as c
from app.utils import utcnow

GUEST_DOMAIN = "guest.saige-ai.app"
GUEST_TTL = timedelta(hours=24)
BLOCKED_FOR_GUESTS = {"emails", "recruiter_outreach", "applications", "profile_updates"}

DEMO_PROFILE = {
    "personal": {"name": "Demo Candidate (sample data)", "current_designation": "Senior QA Automation Engineer",
                 "total_experience_years": 5, "notice_period_days": 30, "current_location": "Hyderabad", "country": "India",
                 "ctc_currency": "INR"},
    "skills": {"programming_languages": ["Java", "Python", "SQL"], "automation": ["Selenium", "Playwright", "TestNG"],
               "api_testing": ["Rest Assured", "Postman"], "ci_cd": ["Jenkins", "GitHub Actions"],
               "performance_testing": ["JMeter"]},
    "preferences": {"target_roles": ["SDET", "QA Automation Engineer"], "preferred_locations": ["Hyderabad", "Bangalore"],
                    "salary_currency": "INR"},
    "knowledge": {"domains": ["Fintech", "E-commerce"], "education": [{"degree": "B.Tech", "institution": "Sample University"}]},
}


def is_guest_email(email: str | None) -> bool:
    return bool(email) and email.lower().endswith("@" + GUEST_DOMAIN)


async def is_guest_user(db: AsyncIOMotorDatabase, user_id: str) -> bool:
    u = await db[c.USERS].find_one({"_id": user_id}, {"is_guest": 1})
    return bool(u and u.get("is_guest"))


async def create_guest(db: AsyncIOMotorDatabase) -> dict:
    from app.auth.service import create_user
    from app.profiles.service import update_profile
    from app.schemas.profile import ProfileUpdate

    await purge_expired(db)
    user = await create_user(db, email=f"guest-{secrets.token_hex(6)}@{GUEST_DOMAIN}", name="Guest (demo)",
                             password=secrets.token_urlsafe(24))
    await db[c.USERS].update_one({"_id": user["_id"]}, {"$set": {"is_guest": True, "guest_expires_at": utcnow() + GUEST_TTL}})
    await update_profile(db, user["_id"], ProfileUpdate.model_validate(DEMO_PROFILE), source="user")
    return {**user, "is_guest": True}


async def purge_expired(db: AsyncIOMotorDatabase, limit: int = 20) -> int:
    """Delete expired guest accounts and everything they created (best effort, a few per call)."""
    n = 0
    async for u in db[c.USERS].find({"is_guest": True, "guest_expires_at": {"$lt": utcnow()}}, {"_id": 1}).limit(limit):
        try:
            for coll in c.USER_SCOPED:
                await db[coll].delete_many({"user_id": u["_id"]})
            await db[c.USERS].delete_one({"_id": u["_id"]})
            n += 1
        except Exception:  # noqa: BLE001, S112 - cleanup must never block a guest sign-in
            continue
    return n
