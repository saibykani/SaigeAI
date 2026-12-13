# Deploying Saige AI

Saige AI has three parts, and each runs on its own service:

| Part | Where | Why |
|---|---|---|
| Frontend (Next.js, `frontend/`) | **Vercel** | Serves the UI and proxies `/api/*` to the backend, so the login cookie stays first-party |
| Backend (FastAPI, `backend/`) | **Render**, Railway, Fly.io or any container host | Long-running Python API; Vercel is not a good fit for it |
| Database | **MongoDB Atlas** | Already set up |

The frontend cannot work on Vercel until the backend is deployed somewhere and `BACKEND_URL` points at it.

## 1a. Backend on Vercel (simplest if you already use Vercel)

1. Vercel → **Add New… → Project** → import the same GitHub repo again.
2. Name it `saige-ai-api` and set **Root Directory** to `backend`. Vercel reads
   `backend/vercel.json` and `backend/index.py`.
3. Under **Environment Variables**, add:

   | Key | Value |
   |---|---|
   | `MONGODB_URI` | your Atlas connection string (from `.env`) |
   | `JWT_SECRET` | a new random secret, generated with `python -c "import secrets;print(secrets.token_urlsafe(64))"` |
   | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | from `.env` |
   | `FRONTEND_URL`, `CORS_ORIGINS` | `https://saige-ai.vercel.app` |
   | `GOOGLE_REDIRECT_URI` | `https://saige-ai.vercel.app/api/auth/google/callback` |
   | `ENVIRONMENT` | `production` |
   | `COOKIE_SECURE` | `true` |
   | `MAX_UPLOAD_MB` | `4`, because Vercel limits request bodies to 4.5 MB |

4. Click **Deploy**. When it's live, open `https://saige-ai-api.vercel.app/api/health`. It
   should return `{"status":"ok","database":true}`.
5. In the **frontend** project, add `BACKEND_URL=https://saige-ai-api.vercel.app` and
   **Redeploy**. The `/api` proxy address is fixed when the frontend is built, so the redeploy
   is required.
6. Atlas → **Network Access**: allow `0.0.0.0/0`, because Vercel has no fixed IP addresses.

## 1b. Backend on Render (alternative)

1. Go to https://render.com, sign in with GitHub, then click **New → Blueprint** and pick this repo.
   `render.yaml` at the repo root creates the `saige-ai-api` web service.
2. When Render asks for the secret values, copy them from your local `.env`:
   `MONGODB_URI`, `JWT_SECRET`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and optionally
   `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` (optional; Gemini is used first when set, model via `GEMINI_MODEL`, default `gemini-2.5-flash`). Use a new, different `JWT_SECRET` for production.
3. Set these once you know your Vercel domain (step 2), e.g. `https://saige-ai.vercel.app`:
   - `FRONTEND_URL=https://saige-ai.vercel.app`
   - `CORS_ORIGINS=https://saige-ai.vercel.app`
   - `GOOGLE_REDIRECT_URI=https://saige-ai.vercel.app/api/auth/google/callback`
4. **Atlas network access:** cloud hosts don't have fixed IP addresses. In Atlas, go to
   **Network Access → Add IP Address → Allow access from anywhere** (`0.0.0.0/0`). The database
   is still protected by its username and password.
5. When the deploy finishes, open `https://<your-service>.onrender.com/api/health`. It should
   return `{"status":"ok","database":true}`.

## 2. Frontend on Vercel

1. Open the Vercel project → **Settings → General → Root Directory** and set it to `frontend`.
   The framework preset should show **Next.js**.
2. **Settings → Environment Variables**: add
   `BACKEND_URL=https://<your-service>.onrender.com` for Production.
3. Redeploy.

### "Deployment Blocked: commit author did not have contributing access"

On the Hobby plan, Vercel only builds commits whose author email belongs to the Vercel
account's linked GitHub user. Commit with that identity:

```bash
git config --global user.email "saibykani07@gmail.com"   # the email on the GitHub account linked to Vercel
```

Also make sure that email is added and verified on GitHub (**Settings → Emails**). Vercel checks
the latest commit, so the next push with the correct author deploys.

## 3. Google sign-in in production

Google Cloud Console → **APIs & Services → Credentials** → your OAuth client:

- **Authorized JavaScript origins:** add `https://saige-ai.vercel.app`
- **Authorized redirect URIs:** add `https://saige-ai.vercel.app/api/auth/google/callback`

While the consent screen is in **Testing**, only the listed test users can sign in with Google.

## 4. Gmail (Phase 5)

Gmail uses the same OAuth client and callback address as Google sign-in, so you don't need a new
redirect URI. Two one-time steps in Google Cloud Console:

1. **APIs & Services → Library → Gmail API → Enable.**
2. **Google Auth Platform → Data access → Add or remove scopes**, then add
   `https://www.googleapis.com/auth/gmail.readonly` and save.

While the app is in Testing mode, only listed test users can connect Gmail. Publishing an app
that uses the restricted Gmail scope requires Google's verification.

### Gmail without Google verification: App Password

Integrations → Connect Gmail → **Option 1** connects over Gmail IMAP with a Google App Password
(myaccount.google.com/apppasswords, requires 2-Step Verification). It needs no Google Cloud setup or
review. The password is encrypted at rest, mail is read with `BODY.PEEK` (never marked read), and
the user can revoke it in their Google account at any time.

### Admin dashboard: SUPER_ADMIN_EMAIL

Set `SUPER_ADMIN_EMAIL` in the backend project (`saige-ai-api`) to the owner's sign-in email. That account always
has admin rights (sidebar **Admin**, `/admin`, `/api/admin/*`) and is the only one that can promote or demote admins.
`SUPER_ADMIN_EMAIL` accepts a comma-separated list and defaults to the owner (`saibykani07@gmail.com`), so the owner is
super admin even before the variable is set. Super admins also get the separate **Super Admin** console (`/super-admin`,
`/api/superadmin/*`): users, audit log + CSV, feature usage, system health (feature flags shown as configured yes/no, never values)
and announcements. Other admins can switch users between jobseeker and recruiter and disable or enable non-admin accounts.

### Saige sender for job digests: SAIGE_MAIL_USER, SAIGE_MAIL_APP_PASSWORD

Job digests (career portals, Job Match Radar) are emails Saige sends *to* the user. By default they go out through the
user's own connected Gmail, so they appear "from" the user's personal address. To send them from a Saige mailbox instead:

1. Create a Gmail account for Saige (for example `saige.noreply@gmail.com`) and turn on 2-Step Verification.
2. In that account, create an App Password (Google Account → Security → App passwords).
3. In the **backend** Vercel project (`saige-ai-api`) add `SAIGE_MAIL_USER=<that address>`,
   `SAIGE_MAIL_APP_PASSWORD=<the 16-character app password>` and optionally `SAIGE_MAIL_FROM_NAME=Saige AI`, then redeploy.

Recruiter outreach, applications and thank-you emails always use the user's own Gmail, because the user is the sender.

Sender order for job digests (best inbox placement first):
1. **Resend with Saige's own domain** — `RESEND_API_KEY` + `RESEND_FROM` (e.g. `noreply@saige-ai.in`). Sign up at
   resend.com, add the domain, add the DNS records it shows (SPF/DKIM), create an API key, and set both variables in
   `saige-ai-api`. This is the permanent fix: verified-domain mail lands in the inbox for every user.
2. **The user's own connected Gmail**, sending to themselves (Gmail never spams your own mail to yourself).
3. **Saige's Gmail mailbox** (`SAIGE_MAIL_*`) for users without a connected Gmail. A new @gmail.com sender often lands
   in spam, so treat this as a fallback only.

### Daily scheduler: CRON_SECRET

Vercel calls `GET /api/cron/daily` once a day (Hobby plan limit; `backend/vercel.json`). The endpoint only runs
when the request carries `Authorization: Bearer <CRON_SECRET>`, which Vercel adds automatically once the variable exists:

1. vercel.com → project **saige-ai-api** → Settings → Environment Variables.
2. Add `CRON_SECRET` with a long random value (e.g. `python -c "import secrets;print(secrets.token_urlsafe(32))"`),
   for Production (and Preview if you like). Save.
3. Deployments → latest → ⋯ → Redeploy, so the running functions see it.
4. Check: Settings → Cron Jobs lists `/api/cron/daily`; after the next run, Saige shows the scheduler history.

### Every-15-minutes tick: job refresh + "best-fit roles" emails (`/api/cron/tick`)

Vercel Hobby cron only runs daily, so a free external scheduler calls `GET` or `POST /api/cron/tick` every 15 minutes
with `Authorization: Bearer <CRON_SECRET>` (same secret as above). Each call has a ~45 s budget: it refreshes the job
feed and a slice of career portals for the most overdue active users (signed in within 30 days, not paused), then emails
each user their best new roles every `careers.alert_hours` hours (default 4; 2/3/4/6/12/24 or 0 = off; quiet hours
22:00-07:00 in the user's timezone, IST by default; nothing is sent when nothing is new). A lock document in `cron_locks`
makes overlapping calls safe.

**Option A: GitHub Actions (workflow already in `.github/workflows/cron-tick.yml`)**
1. GitHub repo `saibykani/SaigeAI` → Settings → Secrets and variables → Actions → **New repository secret**.
2. Name: `CRON_SECRET`. Value: exactly the `CRON_SECRET` set in the `saige-ai-api` Vercel project. Save.
3. Actions tab → **cron-tick** → Run workflow once to test (expect a JSON reply with `refreshed`, `digests_sent`).
   GitHub may delay scheduled runs by several minutes and pauses them after 60 days without repo activity.

**Option B: cron-job.org (more punctual)**
1. Create a free account, **Create cronjob**: URL `https://saige-ai-api.vercel.app/api/cron/tick`, every 15 minutes.
2. Advanced → Request method `POST` (or GET), add header `Authorization` = `Bearer <CRON_SECRET>`.
3. Timeout 60 s. Save and use "Test run": the response must be HTTP 200.

More frequent updates come from the app itself: while it is open, `POST /api/live/tick` runs every 3 minutes.

### LinkedIn Posts (daily posting agent)

Posts are always written, designed (image card or PDF carousel) and tracked. To publish them
automatically through LinkedIn's official API:

1. https://www.linkedin.com/developers/apps → **Create app** (any company page you manage; a personal
   one is fine).
2. **Products** tab → add **Sign In with LinkedIn using OpenID Connect** and **Share on LinkedIn**
   (both self-serve, approved instantly).
3. **Auth** tab → Authorized redirect URL: `https://saige-ai.vercel.app/api/linkedin/callback`
   (and `http://localhost:3100/api/linkedin/callback` for local).
4. Copy the Client ID and Client Secret into the `saige-ai-api` project as `LINKEDIN_CLIENT_ID` and
   `LINKEDIN_CLIENT_SECRET`, then redeploy. Optional: `LINKEDIN_API_VERSION` (default `202509`).
5. In Saige: LinkedIn & Naukri → Daily posts → **Connect LinkedIn**.

LinkedIn tokens last 60 days; Saige asks you to reconnect when one expires. Reading comments and post
analytics needs LinkedIn partner access, so comment replies are drafted by the browser extension.

### Jobs for you (no keys needed)

Jobs → **Jobs for you** (`GET /api/jobs/feed`, `backend/app/jobs/feed.py`) fetches every job for the
user's target roles and country with no API keys:

- Himalayas (country filter), Remotive, Jobicy and Arbeitnow job APIs,
- the public Greenhouse / Lever / Ashby career pages in `feed.CAREER_BOARDS`, plus boards the user follows,
- LinkedIn / Naukri / Indeed / other portal **job-alert emails** in the user's Gmail (`jobs/alerts.py`,
  read during Gmail sync).

The feed is cached per user for 6 hours (`job_feed` collection) and rebuilt by the daily `job_discovery`
scheduler job, which then runs the auto-applier (`jobs/auto_apply.py`) for users who turned it on.

Adzuna is optional and off by default. Only set `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` if you have a working key.

**Jooble (optional, any role):** get a free key at https://jooble.org/api/about and set `JOOBLE_API_KEY`. Jobs for you then also
searches Jooble's official API.

**Telegram alerts (optional):** create a bot with @BotFather, then set `TELEGRAM_BOT_TOKEN` (the token) and
`TELEGRAM_BOT_USERNAME` (without @). Users connect from Settings → Integrations → Telegram alerts.

**Saige on WhatsApp (optional, two-way):** in Meta for Developers create an app (type Business), add the WhatsApp product and a
phone number, then set `WHATSAPP_TOKEN` (a permanent System User token with `whatsapp_business_messaging`), `WHATSAPP_PHONE_NUMBER_ID`,
`WHATSAPP_APP_SECRET` (App settings → Basic) and `WHATSAPP_VERIFY_TOKEN` (any random string you choose). In WhatsApp → Configuration set
the callback URL to `https://saige-ai-api.vercel.app/api/whatsapp/webhook` with the same verify token and subscribe to `messages`.
Users link their number from Integrations (a 6-digit code is sent; they reply with it or type it in the app). Commands: jobs,
apply N (then yes/no), status, digest, pause, resume, help. Without these vars the card shows "not configured".

**Google Drive backup:** the Google sign-in now also asks for `drive.file` (only files Saige creates). In Google Cloud, enable the
**Google Drive API** and add the `.../auth/drive.file` scope under Data access. Users who already connected Gmail sign in again once.

**Portfolio sites:** public pages are served at `/p/<slug>` on the frontend (a rewrite to the backend's `/api/p/<slug>`). No env var.

### WhatsApp alerts

These are set up entirely in the app (Integrations → WhatsApp notifications) using the user's own
CallMeBot key. No server configuration is needed.

## 5. Daily scheduler (Phase 6)

`backend/vercel.json` registers a Vercel Cron job that calls `/api/cron/daily` every day at
02:30 UTC (08:00 IST). It runs, per user and in each user's timezone:
- the LinkedIn & Naukri optimisation;
- the Naukri daily freshness micro-edit;
- the job board sync;
- the Gmail sync;
- the follow-up check;
- the morning report.

1. Generate a secret: `python -c "import secrets;print(secrets.token_urlsafe(32))"`.
2. In the **backend** Vercel project (`saige-ai-api`), add `CRON_SECRET=<that value>` and redeploy.
   Vercel sends it automatically as `Authorization: Bearer <secret>`. Without it, the endpoint
   answers 503.
3. Optional, for runs more often than daily (Hobby allows one cron a day): create a job on
   https://cron-job.org that calls `https://saige-ai-api.vercel.app/api/cron/daily` hourly, with the
   header `Authorization: Bearer <secret>`. Each job still runs at most once per user per day.

## 6. "Access blocked: has not completed the Google verification process"

Your Google Cloud project is in **Testing** mode, so only listed test users can sign in. Pick one:

- **Quick (private use):** Google Auth Platform → **Audience** → **Test users** → **Add users**. Add every
  Google account that should sign in (up to 100).
- **Public:** Google Auth Platform → **Audience** → **Publish app**. Sign-in uses only `openid email profile`,
  which needs no review. For **Branding**, set:
  - the home page to `https://saige-ai.vercel.app/login`;
  - the privacy policy to `https://saige-ai.vercel.app/privacy`;
  - the terms to `https://saige-ai.vercel.app/terms`.

  Gmail's `gmail.readonly` is a *restricted* scope. Until Google verifies it (a review plus a CASA
  security assessment), people who connect Gmail see an "unverified app" warning, and the app is capped at 100 users.
  The privacy policy already includes the required Limited Use disclosure.

## Production checklist

- `ENVIRONMENT=production`: turns off the `/api/docs` page and enables HSTS.
- `COOKIE_SECURE=true`: required on HTTPS.
- Use a different `JWT_SECRET` from development.
- Change the Atlas password and the Google client secret if they were ever shared.
- Every write request is rate-limited to 180 per minute per session (or per client address), and feature
  limits are stricter. Limits are in-memory per instance: move them to Redis if you scale out.

**Phone notifications / installable app (optional):** generate VAPID keys from `backend/` with

```
python -c "import base64;from py_vapid import Vapid02 as V;from cryptography.hazmat.primitives import serialization as s;v=V();v.generate_keys();b=lambda x:base64.urlsafe_b64encode(x).decode().rstrip(chr(61));print('VAPID_PUBLIC_KEY='+b(v.public_key.public_bytes(s.Encoding.X962,s.PublicFormat.UncompressedPoint)));print('VAPID_PRIVATE_KEY='+b(v.private_key.private_numbers().private_value.to_bytes(32,'big')))"
```

Set `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` and `VAPID_SUBJECT=mailto:info.saigeai@gmail.com` on the `saige-ai-api` Vercel project. Users enable it in Settings > Integrations > Phone notifications. See `docs/ANDROID_APP.md` for the Android APK.
