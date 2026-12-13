"""Guest login: one click, private sample account, nothing can be sent, expired guests are purged."""

from datetime import timedelta

from app.auth import guest
from app.automation.service import is_allowed
from app.database import collections as c
from app.utils import utcnow

CSRF = {"X-Requested-With": "saige"}


async def test_guest_login_creates_a_private_demo_account(client, db):
    r = await client.post("/api/auth/guest", headers=CSRF)
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    me = (await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})).json()
    assert me["is_guest"] and guest.is_guest_email(me["email"])
    prof = (await client.get("/api/profile", headers={"Authorization": f"Bearer {token}"})).json()
    assert "sample" in prof["personal"]["name"].lower() and prof["skills"]["automation"]
    setup = (await client.get("/api/profile/setup-status", headers={"Authorization": f"Bearer {token}"})).json()
    assert not setup["needs_setup"]  # guests land straight on the dashboard
    # two clicks = two separate accounts
    r2 = await client.post("/api/auth/guest", headers=CSRF)
    assert r2.json()["access_token"] != token
    assert await db[c.USERS].count_documents({"is_guest": True}) == 2


async def test_guests_can_never_send(client, db):
    await client.post("/api/auth/guest", headers=CSRF)
    uid = (await db[c.USERS].find_one({"is_guest": True}))["_id"]
    for cap in ("emails", "recruiter_outreach", "applications"):
        assert not await is_allowed(db, uid, cap)
    assert await is_allowed(db, uid, "job_discovery")


async def test_expired_guests_are_purged(client, db):
    await client.post("/api/auth/guest", headers=CSRF)
    u = await db[c.USERS].find_one({"is_guest": True})
    await db[c.USERS].update_one({"_id": u["_id"]}, {"$set": {"guest_expires_at": utcnow() - timedelta(minutes=1)}})
    assert await guest.purge_expired(db) == 1
    assert not await db[c.USERS].find_one({"_id": u["_id"]})
    assert not await db[c.CANDIDATE_PROFILES].find_one({"user_id": u["_id"]})


async def test_guest_gets_sample_jobs_and_applications(client, db):
    await client.post("/api/auth/guest", headers=CSRF)
    uid = (await db[c.USERS].find_one({"is_guest": True}))["_id"]
    assert await db[c.JOBS].count_documents({"user_id": uid}) == 4
    statuses = {a["status"] async for a in db[c.APPLICATIONS].find({"user_id": uid})}
    assert statuses == {"APPLIED", "INTERVIEW_SCHEDULED", "RECRUITER_REPLIED"}
