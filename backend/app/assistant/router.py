"""Saige AI assistant: a chat that knows your job search (profile, jobs, applications, inbox, contacts).

With ANTHROPIC_API_KEY set it answers with Claude, grounded in a summary of your own records; without
it, a built-in assistant answers the common questions from the same data. Either way it never invents
facts about you: anything not in your verified profile is described as unknown.
"""

import logging
import re
import traceback

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field
from pymongo import DESCENDING

from app.assistant import voice as v
from app.auth.deps import db_dep, get_current_user
from app.database import collections as c
from app.profiles.service import completeness, get_profile
from app.services.rate_limit import RateLimiter
from app.utils import utcnow

router = APIRouter(prefix="/assistant", tags=["assistant"])
limiter = RateLimiter(max_calls=30, window_seconds=60)


class Msg(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=4000)


class ChatIn(BaseModel):
    messages: list[Msg] = Field(min_length=1, max_length=30)
    language: str = Field(default="en", pattern="^(en|hi|te|ta|kn|ml)$")
    voice: bool = False  # speakable reply: short, no markdown


async def context(db: AsyncIOMotorDatabase, uid: str) -> dict:
    p = await get_profile(db, uid)
    apps: dict[str, int] = {}
    async for a in db[c.APPLICATIONS].find({"user_id": uid}, {"status": 1}):
        apps[a["status"]] = apps.get(a["status"], 0) + 1
    feed = await db[c.JOB_FEED].find_one({"_id": uid}, {"items": {"$slice": 8}, "country": 1, "roles": 1}) or {}
    upcoming = [i async for i in db[c.INTERVIEWS].find({"user_id": uid, "scheduled_at": {"$gte": utcnow()}},
                                                        {"company": 1, "role": 1, "scheduled_at": 1}).sort("scheduled_at", 1).limit(5)]
    emails = [e async for e in db[c.EMAILS].find({"user_id": uid, "hidden": {"$ne": True}}, {"subject": 1, "category": 1, "sender": 1})
              .sort("received_at", DESCENDING).limit(8)]
    drafts = await db[c.OUTREACH].count_documents({"user_id": uid, "status": "draft"})
    now = utcnow()
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    emails_today = await db[c.EMAILS].count_documents({"user_id": uid, "hidden": {"$ne": True}, "received_at": {"$gte": day}})
    replies_today = await db[c.EMAILS].count_documents({"user_id": uid, "hidden": {"$ne": True}, "received_at": {"$gte": day},
                                                        "category": {"$in": ["Offer", "Rejection", "Interview Invitation", "Interview Reschedule",
                                                                  "Coding Test", "Assessment", "Recruiter Outreach", "Follow-up"]}})
    followups_due = await db[c.FOLLOWUPS].count_documents({"user_id": uid, "status": {"$in": ["scheduled", "due"]}, "due_at": {"$lte": now}})
    score, missing = completeness(p.model_dump(mode="json"))
    sized = await db[c.JOB_FEED].aggregate([{"$match": {"_id": uid}}, {"$project": {"n": {"$size": {"$ifNull": ["$items", []]}}}}]).to_list(1)
    return {
        "profile": {"name": p.personal.name, "role": p.personal.current_designation, "years": p.personal.total_experience_years,
                    "location": p.personal.current_location, "country": p.personal.country,
                    "notice_days": p.personal.notice_period_days, "target_roles": p.preferences.target_roles,
                    "skills": list(p.skills.all())[:25]},
        "applications": apps,
        "top_jobs": [{"title": i.get("title"), "company": i.get("company"), "score": i.get("score"), "location": i.get("location"),
                      "url": i.get("url")} for i in feed.get("items", [])],
        "upcoming_interviews": [{"company": i.get("company"), "role": i.get("role"), "at": i["scheduled_at"].isoformat()} for i in upcoming],
        "recent_emails": [{"subject": e["subject"][:100], "category": e["category"]} for e in emails],
        "reply_drafts_waiting": drafts,
        "jobs_total": sized[0]["n"] if sized else 0,
        "emails_today": emails_today, "replies_today": replies_today, "followups_due": followups_due,
        "completeness": score, "missing": missing[:5],
    }


SYSTEM_STYLE = ("Talk like a warm, natural human assistant: conversational, friendly, concise, address the user by first name "
                "sometimes, no robotic phrasing. ")
SYSTEM = """You are Saige, the AI career assistant inside Saige AI, helping one job seeker.
Use ONLY the facts in <records> about the user. Never invent skills, employers, numbers or results; if something
isn't in the records, say you don't know and suggest where to add it (Profile). Be concise, warm and practical.
When useful, point to the right place in the app: Jobs (Jobs for you, auto-applier), Applications (Ready to approve),
Resumes (ATS scorer, Resume health), Recruiters (contacts, templates, Find people), Inbox, LinkedIn & Naukri,
Settings (Alerts & templates, Integrations, Agent). You can draft messages, interview answers and plans, but you
cannot send anything or apply yourself: the user approves actions in the app.
<records>
{records}
</records>"""

ACTIONS = {
    "jobs": ("Open Jobs for you", "/jobs"), "apply": ("Ready to approve", "/applications"), "resume": ("Resume health & ATS", "/resumes"),
    "recruiters": ("Recruiters", "/recruiters"), "people": ("Find people", "/recruiters?tab=find"), "inbox": ("Inbox", "/inbox"),
    "profile": ("Profile", "/profile"), "whatsapp": ("Alerts & templates", "/alerts"), "templates": ("Templates", "/alerts"),
    "linkedin": ("LinkedIn & Naukri", "/profiles"), "interviews": ("Interviews", "/interviews"),
}


def actions_for(text: str) -> list[dict]:
    t = text.lower()
    keys = [k for k, words in {
        "jobs": ("job", "role", "opening", "match"), "apply": ("apply", "application"), "resume": ("resume", "cv", "ats"),
        "people": ("recruiter", "hr", "referral", "manager", "contact"), "inbox": ("email", "mail", "inbox"),
        "templates": ("template", "message", "whatsapp"), "linkedin": ("linkedin", "naukri", "headline"),
        "interviews": ("interview",), "profile": ("profile", "skill", "ctc", "notice"),
    }.items() if any(w in t for w in words)]
    return [{"label": ACTIONS[k][0], "href": ACTIONS[k][1]} for k in keys[:3]]


def builtin(question: str, ctx: dict) -> str:
    """Answers without an LLM, from the same records."""
    q = question.lower()
    p = ctx["profile"]
    if re.search(r"\b(job|jobs|match|opening|role)s?\b", q) and ctx["top_jobs"]:
        lines = [f"• {j['title']} at {j['company']} — {j['score']}% match ({j.get('location') or 'location n/a'})" for j in ctx["top_jobs"][:5]]
        return "Your best matches right now:\n" + "\n".join(lines) + "\n\nSelect them in Jobs → Jobs for you and click Auto-apply."
    if "interview" in q:
        if not ctx["upcoming_interviews"]:
            return "No upcoming interviews yet. When an invite arrives in Gmail, Saige adds it to Interviews automatically."
        rows = [f"• {i['company']} · {i['role']} · {i['at'][:16].replace('T', ' ')}" for i in ctx["upcoming_interviews"]]
        return "Upcoming interviews:\n" + "\n".join(rows)
    if "application" in q or "applied" in q or "status" in q:
        if not ctx["applications"]:
            return "You have no applications yet. Pick jobs in Jobs for you and click Auto-apply to prepare them."
        return "Your applications by stage:\n" + "\n".join(f"• {k.replace('_', ' ').title()}: {v}" for k, v in ctx["applications"].items())
    if re.search(r"\b(ctc|salary|notice)\b", q):
        return (f"From your profile: notice period {p['notice_days'] if p['notice_days'] is not None else 'not set'} days. "
                "Add current and expected CTC in Profile so replies to recruiters can include them.")
    if "email" in q or "mail" in q or "inbox" in q:
        if not ctx["recent_emails"]:
            return "No emails imported yet. Connect Gmail in Settings → Integrations; Saige syncs every minute while it's open."
        return "Latest job emails:\n" + "\n".join(f"• [{e['category']}] {e['subject']}" for e in ctx["recent_emails"][:6])
    if "skill" in q:
        return f"Your verified skills: {', '.join(p['skills']) or 'none yet'}. Add more in Profile (only ones you can back up)."
    return (f"Hi {(p['name'] or 'there').split()[0]}! I can show your best job matches, application status, upcoming interviews, "
            "latest recruiter emails and your skills, and point you to the right tool. Ask me e.g. “What are my best jobs today?”. "
            "For drafted messages and interview prep, the full AI mode turns on when the server has an Anthropic API key.")


_IV_RX = re.compile(r"interview|इंटरव्यू|ఇంటర్వ్యూ|நேர்காணல்|ಸಂದರ್ಶನ|ಇಂಟರ್ವ್ಯೂ|അഭിമുഖം|ഇന്റർവ്യൂ|meeting|call scheduled", re.I)
_MAIL_RX = re.compile(r"gmail|mail|inbox|email|check|scan|today|tomorrow|aaj|ఈరోజు|இன்று|ಇಂದು|ഇന്ന്|आज", re.I)


async def interview_brief(db: AsyncIOMotorDatabase, uid: str, check_mail: bool) -> dict:
    """Interviews from the Interviews list plus interview emails (after an optional fresh Gmail scan), split into today / upcoming."""
    from datetime import datetime, timedelta

    from app.email.router import INTERVIEW_CATEGORIES, scan_interview_mail

    scanned = None
    if check_mail:
        try:
            scanned = await scan_interview_mail(db, uid)
        except Exception:  # noqa: BLE001 - Gmail errors shouldn't break the chat
            scanned = None
    now = utcnow()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    items: list[dict] = []
    async for i in db[c.INTERVIEWS].find({"user_id": uid, "scheduled_at": {"$gte": start}, "status": {"$in": ["upcoming", "rescheduled"]}}):
        items.append({"company": i.get("company") or "", "role": i.get("role") or "", "at": i["scheduled_at"], "link": i.get("meeting_url"),
                      "source": "interviews"})
    q = {"user_id": uid, "hidden": {"$ne": True}, "category": {"$in": INTERVIEW_CATEGORIES}}
    async for e in db[c.EMAILS].find(q).sort("received_at", -1).limit(60):
        at = (e.get("extracted") or {}).get("interview_at")
        try:
            when = datetime.fromisoformat(at) if at else None
        except ValueError:
            when = None
        if when and when.tzinfo:
            when = when.replace(tzinfo=None)
        if when and when >= start:
            items.append({"company": (e.get("extracted") or {}).get("sender_name") or e.get("sender", ""), "role": e.get("subject", ""), "at": when,
                          "link": (e.get("extracted") or {}).get("meeting_url"), "source": "gmail"})
    seen, uniq = set(), []
    for it in sorted(items, key=lambda x: x["at"]):
        key = (it["at"].strftime("%Y%m%d%H%M"), (it["company"] or "")[:12].lower())
        if key not in seen:
            seen.add(key)
            uniq.append(it)
    end = start + timedelta(days=1)
    return {"scanned": scanned, "today": [x for x in uniq if x["at"] < end], "upcoming": [x for x in uniq if x["at"] >= end][:5]}


def _iv_reply(b: dict, first: str) -> str:
    """Friendly, conversational English answer about today's interviews."""
    hi = f"Sure {first}, " if first else "Sure, "
    checked = "I just checked your Gmail. " if b["scanned"] is not None else ""
    if b["scanned"] is not None and b["scanned"].get("interview_emails"):
        checked = f"I just checked your Gmail and found {b['scanned']['interview_emails']} new interview email(s). "
    fmt = lambda x: f"{x['company'] or 'a company'} at {x['at'].strftime('%I:%M %p').lstrip('0')}"  # noqa: E731
    if b["today"]:
        rows = "; ".join(fmt(x) for x in b["today"])
        more = " There's a meeting link in the Interviews tab." if any(x.get("link") for x in b["today"]) else ""
        return f"{hi}{checked}You have {len(b['today'])} interview(s) today: {rows}.{more} Good luck, you've got this!"
    nxt = b["upcoming"][0] if b["upcoming"] else None
    tail = f" Your next one is with {nxt['company'] or 'a company'} on {nxt['at'].strftime('%a %d %b at %I:%M %p')}." if nxt else ""
    if b["scanned"] is None:
        checked = "Gmail isn't connected (or sync is paused), so I only checked your Interviews list. "
    return f"{hi}{checked}Nothing is scheduled for today.{tail}"


def _llm_hint(err: str | None) -> str:
    """A short, honest note when Claude was configured but did not answer."""
    e = (err or "").lower()
    if "credit balance" in e or "billing" in e:
        return "Claude is set up but the Anthropic account has no credit. Add funds at platform.claude.com, then try again."
    if "authentication" in e or "invalid x-api-key" in e or " 401" in e:
        return "Claude is set up but the API key was rejected. Check ANTHROPIC_API_KEY in Vercel."
    if "timeout" in e:
        return "Claude took too long to answer this time. Try a shorter question, or ask again."
    if "ratelimit" in e or " 429" in e:
        return "Claude is busy (rate limit). Try again in a minute."
    if "not_found" in e or " 404" in e:
        return "Claude is set up but the model name isn't available to this key. Check LLM_MODEL."
    return f"Claude is set up but didn't answer this time ({(err or 'unknown error')[:120]})."


@router.post("/chat", dependencies=[Depends(limiter.dependency("assistant"))])
async def chat(body: ChatIn, user: dict = Depends(get_current_user), db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        return await _chat(body, user, db)
    except Exception as exc:  # noqa: BLE001 - the chat must always answer; show the cause so it can be fixed
        logging.getLogger(__name__).error("assistant chat failed: %s", traceback.format_exc())
        where = traceback.extract_tb(exc.__traceback__)[-1]
        return {"reply": f"Sorry, something went wrong on my side ({type(exc).__name__}: {str(exc)[:160]} at "
                         f"{where.filename.rsplit(chr(47), 1)[-1].rsplit(chr(92), 1)[-1]}:{where.lineno}). Please send this to support.",
                "engine": "error", "actions": []}


async def _chat(body: ChatIn, user: dict, db: AsyncIOMotorDatabase):
    import json

    from app.agents.llm import get_provider

    ctx = await context(db, user["_id"])  # only this user's records
    question = body.messages[-1].content
    brief = None
    if _IV_RX.search(question):  # "any interviews today? check my gmail" -> scan the mailbox first
        brief = await interview_brief(db, user["_id"], check_mail=bool(_MAIL_RX.search(question)))
        ctx["interviews_today"] = [{**x, "at": x["at"].isoformat()} for x in brief["today"]]
        ctx["gmail_checked_now"] = brief["scanned"] is not None
    provider = get_provider()
    reply, engine = None, "builtin"
    system = SYSTEM_STYLE + SYSTEM.format(records=json.dumps(ctx, default=str)[:12000])
    if body.language != "en":
        system += f"\nAlways reply in {v.LANG_NAMES[body.language]}, in its native script."
    if body.voice:
        system += "\nYour reply will be spoken aloud: plain sentences only, no markdown, lists or links, at most 3 short sentences."
    llm_note = None
    if provider is not None and hasattr(provider, "chat"):
        msgs = [m.model_dump() for m in body.messages[-16:]]
        while msgs and msgs[0].get("role") != "user":  # the API requires the first message to be the user's (the UI starts with a greeting)
            msgs.pop(0)
        reply = await provider.chat(system=system, messages=msgs) if msgs else None
        engine = ("gemini" if getattr(provider, "name", "") == "gemini" else "claude") if reply else engine
        if not reply:
            llm_note = _llm_hint(getattr(provider, "last_error", None))
    if not reply and brief is not None and body.language == "en":
        first = ((await get_profile(db, user["_id"])).personal.name or "").split(" ")[0]
        reply = _iv_reply(brief, first)
    if not reply:
        intent = v.detect_intent(question) if (body.voice or body.language != "en") else None
        reply = v.answer(intent or "help", ctx, body.language) if (intent or body.language != "en") else builtin(question, ctx)
    if llm_note and not body.voice:
        reply = reply + "\n\n_" + llm_note + "_"
    if body.voice:
        reply = v.speakable(reply)
    return {"reply": reply, "engine": engine, "actions": actions_for(question + " " + reply)}
