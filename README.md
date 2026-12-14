# TA Interview Portal

A web portal for the TA team to track candidates arriving for interviews and leaving again. TA checks a candidate in, starts the interview timer, and checks them out. The portal keeps every visit on record.

- **2-hour interview limit.** The timer starts when the interview starts, not at check-in.
- **Two automatic 15-minute extensions.** Each one emails the candidate a reminder. If the email fails, the extension still applies and the live view flags the visit as "reminder not delivered".
- **Automatic checkout** after the second extension runs out, even if the interview is not finished.
- **Full history.** Every visit is kept forever and can be searched by date, candidate, interviewer, role and outcome.
- **Three roles.** Admins manage TA accounts, TA members run the day, interviewers see only their own candidates.

The original requirements are in [requirements.md](requirements.md). Per-module specs, plans and UI designs are in [specs/](specs/README.md).

## Screens

### Sign in and passwords

Everyone signs in with email and password. After 5 wrong passwords in a row the account is locked for 15 minutes. New accounts get an invite email with a link to set a password, and anyone can request a reset link from the sign-in page. Links expire after 24 hours.

| Sign in | Reset password | Set password |
|---|---|---|
| ![Sign in](docs/screenshots/01-login.png) | ![Reset password](docs/screenshots/02-forgot-password.png) | ![Set password](docs/screenshots/03-set-password.png) |

### Check in

TA enters the candidate's email, name, phone and role. A returning candidate's name and phone are filled in from their last visit. The interviewer can be picked now or while the candidate waits. Checking in someone who is already on site is refused.

![Check in](docs/screenshots/04-check-in.png)

### Live view

Everyone currently on site, split into waiting and in interview. The page refreshes every 3 seconds. In-interview rows show the time remaining, extensions used, and a red flag when a reminder email did not go out. An interview cannot be started until an interviewer is recorded, and the interviewer is locked once it starts.

![Live view](docs/screenshots/05-live-view.png)

### Interviewers

TA keeps the interviewer list. Adding an interviewer creates their account and sends an invite. Interviewers are deactivated, never deleted, so history always shows who took an interview.

![Interviewers](docs/screenshots/06-interviewers.png)

<img src="docs/screenshots/07-add-interviewer.png" alt="Add interviewer dialog" width="320">

### Visit history

Past visits, filtered by check-in date range, candidate, role, interviewer and outcome. "Details" opens the full record. After checkout, a TA member can correct the candidate's name, phone, role and interviewer. Everything else on a closed visit is fixed.

![Visit history](docs/screenshots/08-history.png)

| Visit details | Edit visit |
|---|---|
| ![Visit details](docs/screenshots/09-visit-detail.png) | ![Edit visit](docs/screenshots/10-edit-visit.png) |

### Candidate history

Click a candidate's name in any list to see all of their visits, newest first.

![Candidate history](docs/screenshots/11-candidate-history.png)

### Interviewer history

Which candidates an interviewer took over a day or date range. Visits that ended with "left before the interview started" are not counted.

![Interviewer history](docs/screenshots/12-interviewer-history.png)

### TA members (admin only)

Admins add, deactivate and reactivate TA accounts, and can send a user a password reset link. A deactivated user is logged out immediately.

![TA members](docs/screenshots/13-ta-members.png)

<img src="docs/screenshots/14-add-ta-member.png" alt="Add TA member dialog" width="320">

### Interviewer screens

Interviewers see only their own candidates and never see a candidate's email or phone number. "Mark finished" checks the candidate out.

![My candidates](docs/screenshots/15-my-candidates.png)

![My past candidates](docs/screenshots/16-my-past-candidates.png)

## Roles

| | Admin | TA member | Interviewer |
|---|:-:|:-:|:-:|
| Check in, start interview, check out | yes | yes | own interview only (mark finished) |
| Live view | all visits | all visits | own visits |
| Interviewer list | yes | yes | no |
| Visit, candidate and interviewer history | yes | yes | own past candidates |
| Manage TA members | yes | no | no |

Admins exist only if created at setup with `create_admin`. They cannot be created or deactivated inside the portal. Each email has exactly one account and one role.

Sessions end after 2 hours of inactivity, and for everyone at midnight in the office time zone.

## Visit lifecycle

```text
 Checked in (waiting) --checkout--> Checked out ("left before the interview started")
 Checked in (waiting) --start interview--> In interview --checkout--> Checked out
                                              |
                                  2h limit -> extension 1 (15 min, reminder email)
                                  limit    -> extension 2 (15 min, reminder email)
                                  limit    -> automatic checkout by "system"
```

The outcome is set by the portal, never chosen by TA: finished within the 2 hours, finished during an extension, checked out automatically, or left before the interview started.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12, Django 5.2, django-ninja |
| Database | PostgreSQL 16 |
| Auth | Django sessions, Argon2 password hashing |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, TanStack Query and Table, React Router 7 |
| Serving | Gunicorn behind Caddy (automatic HTTPS); WhiteNoise serves the built frontend |

Django serves the built React app and the API from one origin, so there is no CORS setup.

```text
backend/    Django project: accounts, visits, interview_timer, checkout, live_view, history
frontend/   React app, organised by feature under src/features
specs/      Requirements broken into six modules, each with spec, plan, tasks and design
Dockerfile, docker-compose.prod.yml, Caddyfile, .env.example   production deployment
```

## Run it locally

You need Python 3.12+, Node 22+ and Docker (for Postgres).

```powershell
docker compose up -d db          # Postgres on 127.0.0.1:5433
```

Backend, in `backend/`:

```powershell
python -m venv .venv
.venv\Scripts\pip install "Django>=5.2,<6.0" "django-ninja>=1.4" "psycopg[binary]>=3.2" "argon2-cffi>=23.1" "whitenoise>=6.7" "gunicorn>=23" pytest pytest-django ruff
$env:DJANGO_DEBUG = "1"; $env:DB_PORT = "5433"; $env:DB_PASSWORD = "portal"
python manage.py migrate
python manage.py create_admin
python manage.py runserver
```

In a second terminal with the same environment variables, start the timer worker. Extensions, reminders and automatic checkout only happen while it runs.

```powershell
python manage.py run_timer_worker
```

Frontend, in `frontend/`:

```powershell
npm ci
npm run dev                      # http://localhost:5173, proxies /api to port 8000
```

In debug mode emails print to the console instead of being sent.

To fill history with synthetic data (5 years by default, dev databases only), set a password for the test accounts it creates:

```powershell
$env:SEED_PASSWORD = "choose-a-password-1"
python manage.py seed_history --years 1 --visits-per-month 45
```

### Tests

```powershell
cd backend; pytest               # needs the dev Postgres running
cd frontend; npm test
```

## Deploy to production

One server running Docker is enough. The stack is `docker-compose.prod.yml`:

| Service | Role |
|---|---|
| `caddy` | Terminates HTTPS on ports 80 and 443, gets and renews the TLS certificate, proxies to `web` |
| `web` | Gunicorn with 3 workers serving the API and the built frontend |
| `worker` | `run_timer_worker`: polls every 15 seconds for due extensions, reminders and automatic checkouts |
| `migrate` | Runs migrations once before `web` and `worker` start |
| `db` | Postgres 16 with data in the `pgdata` volume |

### Before you start

- A server with Docker and the Compose plugin.
- A DNS record for your hostname pointing at the server, and ports 80 and 443 open. Caddy cannot issue a certificate without both.
- An SMTP account. Invite, reset and candidate reminder emails all depend on it.

### Steps

1. Copy the repository to the server and create the settings file.

   ```bash
   cp .env.example .env
   ```

2. Fill in `.env`. Never commit it.

   | Variable | Meaning |
   |---|---|
   | `PORTAL_DOMAIN` | Public hostname, for example `portal.example.com` |
   | `PORTAL_BASE_URL` | `https://` plus the hostname; used for links in emails |
   | `DJANGO_SECRET_KEY` | Generate with `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
   | `DJANGO_ALLOWED_HOSTS` | Same hostname as `PORTAL_DOMAIN` |
   | `OFFICE_TIME_ZONE` | IANA name such as `Asia/Kolkata`. Every time in the portal and the midnight logout use it |
   | `DB_PASSWORD` | Any strong password. Used by both Postgres and the app |
   | `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Your SMTP server |
   | `DEFAULT_FROM_EMAIL` | The TA team's address, shown as the sender of reminders |

   The app refuses to start without `DJANGO_SECRET_KEY`.

3. Build and start everything.

   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```

4. Create the first admin. This is the only way admins are created.

   ```bash
   docker compose -f docker-compose.prod.yml run --rm web python manage.py create_admin
   ```

5. Open `https://<your hostname>` and sign in. From there the admin adds TA members, and TA adds interviewers.

### Checks after deploying

```bash
docker compose -f docker-compose.prod.yml ps               # all services up; migrate shows Exited (0)
docker compose -f docker-compose.prod.yml logs -f worker   # no repeated "Timer worker step failed"
```

Send a password reset to yourself to confirm SMTP works. A failed reminder is not retried; the visit is flagged in the live view instead.

### Updating

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

Migrations run automatically before the new `web` and `worker` start.

### Backups

Visit records are kept forever, so back up the database. Nightly is a reasonable start.

```bash
docker compose -f docker-compose.prod.yml exec -T db pg_dump -U portal portal | gzip > portal-$(date +%F).sql.gz
```

Restore into an empty database with `gunzip -c <file> | docker compose -f docker-compose.prod.yml exec -T db psql -U portal portal`. Copy dumps off the server. The `pgdata` volume is the only place the data lives.

### Operational notes

- **Keep the worker running.** Timers, reminder emails and automatic checkout run in `worker`, not in `web`, and keep going when nobody is logged in. If `worker` is down, interviews past their limit are not extended or checked out until it returns.
- **Run one worker.** Extensions are guarded against double-application, but one is enough for this workload.
- **Cookies are HTTPS-only** when `DJANGO_DEBUG` is off. Do not put the stack behind a proxy that serves it over plain HTTP.
- **Do not set `DJANGO_DEBUG=1` in production.** It disables secure cookies and prints emails to the console.
- **Changing the time zone** changes how times display and when the midnight logout happens. Stored times are UTC and are not rewritten.
- **`.env` is not copied into the image** (see `.dockerignore`). Compose reads it at start-up.
