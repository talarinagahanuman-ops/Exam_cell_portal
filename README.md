# Student Examination Cell Portal

A production-quality, modular Django web application for managing official institutional examination schedules, notifications, results, fees, academic calendars, official PDF documents, audit trails, REST APIs, and an anti-hallucination AI Examination Assistant backed by database tools and Retrieval-Augmented Generation (RAG).

---

## Features

- **Role-Based Access Control (RBAC)**: Strict backend enforcement for **Student**, **Examination Cell Staff**, and **Administrator** roles.
- **Public Portal**: Home, About Examination Cell, Public Notifications, Academic Calendar, FAQs, and Contact Inquiry form without exposing any private student records.
- **Student Dashboard**: Personalized overview showing next examination, fee balance, published CGPA/results, unread notifications, academic calendar, and quick AI assistant.
- **Admin & Staff Command Center**: Operational KPIs, interactive Chart.js analytics (students by course, exam types, pass/fail breakdown, fee collection), quick actions, and live audit feed.
- **Examination Timetable**: Search, course/semester/subject/date filtering, CSV export, print-ready view, and publish/unpublish controls.
- **Results Management**: Automated grade, grade-point, SGPA, CGPA, percentage, and backlog computation with `DRAFT` / `PUBLISHED` / `ARCHIVED` states. Draft results are never visible to students.
- **Examination Fee Ledger**: Tracks total fee, paid amount, auto-computed pending amount, due dates, statuses (`PENDING`, `PAID`, `PARTIALLY_PAID`, `OVERDUE`, `CANCELLED`), and transaction references without storing payment credentials.
- **Academic Calendar**: Database-driven monthly grid and list views with category filtering.
- **Official Document Repository**: Secure file upload validation (extension + PDF header check + size cap), authenticated downloads, and automatic PDF text extraction (`pypdf`).
- **AI Examination Assistant (Database + RAG)**:
  - ChatGPT-style conversational interface with persistent conversation history (new, switch, delete, clear).
  - Intent detection + safe, parameterized ORM backend tools (`get_student_profile`, `get_upcoming_exams`, `get_exam_fee_status`, `get_results`, `get_notifications`, `get_calendar_events`, `search_official_documents`).
  - Vector + lexical RAG retrieval over approved PDFs with explicit source citations.
  - Anti-hallucination guard: never fabricates official dates, marks, fees, or rules; supports OpenAI, Gemini, or zero-key deterministic grounded synthesis.
- **Security & Accountability**: Password hashing, CSRF/XSS/Clickjacking protection, CSP headers, brute-force login lockout, rate throttling, and immutable audit logs recording actor, IP, action, old value, and new value.
- **REST API & OpenAPI Docs**: Full DRF endpoints under `/api/` with Session + JWT auth and interactive Swagger UI at `/api/docs/`.

---

## Technology Stack

- **Backend**: Python 3.12, Django 5.1, Django REST Framework, `drf-spectacular`, `djangorestframework-simplejwt`
- **Frontend**: HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, Chart.js 4, Vanilla JS
- **Database**: PostgreSQL 16 (production), SQLite (local development)
- **AI / RAG**: `pypdf`, `numpy` hybrid cosine + lexical vector retrieval, optional OpenAI / Gemini LLM synthesis
- **Deployment**: Gunicorn, Nginx, Docker & Docker Compose, WhiteNoise, Redis

---

## Architecture Overview

```text
Internet -> HTTPS (Nginx) -> Gunicorn (WSGI) -> Django Apps & DRF API -> PostgreSQL / Media Storage
                                                       |
                                      AI Assistant (Intent -> Safe DB Tools + RAG Chunks -> Grounded Answer)
```

### Key Architectural Decisions
1. **Modular `apps/` layout**: Each domain (`accounts`, `students`, `courses`, `semesters`, `subjects`, `exams`, `results`, `fees`, `notifications`, `academic_calendar`, `documents`, `chatbot`, `audit`, `core`) encapsulates its own models, forms, views, and services.
2. **Zero raw-SQL LLM access**: The AI assistant never generates SQL. All database reads pass through authenticated, student-scoped Python functions in `apps/chatbot/tools.py`.
3. **Privacy-by-design**: Phone numbers are masked in student views (`masked_phone`), draft results and unpublished documents are blocked at queryset and view layers, and public pages query only `is_public=True` / `PUBLISHED` records.
4. **Extensible future roadmap**: JWT auth and modular DRF endpoints enable seamless addition of Android mobile apps, online payment gateways, QR hall-ticket generation, email/SMS alerts, and multi-college tenancy.

---

## Local Development Setup

### 1. Create Virtual Environment & Install Dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements/development.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and adjust values (never commit `.env` to Git):
```bash
cp .env.example .env
```

### 3. Initialize Database & Seed Fictional Sample Data
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py seed_data
```

### 4. Create Additional Admin User (Optional)
```bash
python manage.py createsuperuser
```

### 5. Run Development Server
```bash
python manage.py runserver
```
Open `http://127.0.0.1:8000/`.

#### Demo Credentials (from `seed_data`)
- **Student**: `CSE1001` / `Student@123` (Rahul Kumar, B.Tech CSE, Semester 5)
- **Exam Cell Staff**: `examstaff` / `Staff@1234`
- **Administrator**: `admin` / `Admin@1234`

---

## Running Automated Tests

```bash
pytest
```
Or with Django's test runner:
```bash
python manage.py test
```

---

## API Documentation

- **Swagger UI**: `/api/docs/`
- **OpenAPI Schema**: `/api/schema/`
- **Primary Endpoints**:
  - `POST /api/auth/token/` & `POST /api/auth/token/refresh/`
  - `GET /api/auth/me/`
  - `/api/students/`, `/api/courses/`, `/api/subjects/`, `/api/semesters/`
  - `/api/exams/`, `/api/results/`, `/api/fees/`
  - `/api/notifications/`, `/api/calendar/`, `/api/documents/`
  - `/api/chat/conversations/`, `POST /api/chat/ask/`

---

## Chatbot Configuration

Configure in `.env`:
- `AI_PROVIDER=auto` (`auto`, `openai`, `gemini`, or `local_grounded`)
- `AI_API_KEY=` (leave blank to run strictly deterministic local grounded synthesis using DB + RAG without external API costs)
- `AI_MODEL=gpt-4o-mini` / `GEMINI_MODEL=gemini-2.5-flash`

After uploading new PDFs via UI or Admin, chunks are indexed automatically. You can also rebuild the RAG index anytime from **Chatbot Knowledge -> Re-index All Official Documents**.

---

## Production Deployment

### Docker Compose
```bash
cp .env.example .env
# Set strong SECRET_KEY, DB_PASSWORD, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, SSL flags
docker compose up -d --build
docker compose exec web python manage.py seed_data
```

### Linux VM (Nginx + Gunicorn + PostgreSQL)
1. Provision Ubuntu/Debian server with PostgreSQL 16, Nginx, and UFW firewall (`80`, `443`, `22` only).
2. Configure `/opt/exam_cell_portal/.env` with `DJANGO_SETTINGS_MODULE=config.settings.production` and `SECURE_SSL_REDIRECT=True`.
3. Install `requirements/production.txt`, run `migrate` and `collectstatic`.
4. Install `deploy/gunicorn.service` into `/etc/systemd/system/` and `deploy/nginx.conf` into `/etc/nginx/sites-available/`.
5. Obtain TLS certificates using Certbot (`certbot --nginx -d examcell.yourdomain.edu`).

---

## PostgreSQL Backup & Recovery Strategy

- **What is backed up**: Full PostgreSQL logical dump (`exam_cell_db`) + `media/` official documents & student photos.
- **Schedule**: Daily automated dump at 02:00 AM via cron running `deploy/backup_postgres.sh` with 30-day retention and SHA-256 checksums.
- **Off-site Storage**: Sync encrypted `.sql.gz` archives to off-site object storage (e.g., S3 / GCS with versioning & Bucket Lock).
- **Restoration**:
  ```bash
  sha256sum -c exam_cell_db_YYYYMMDD_HHMMSS.sql.gz.sha256
  gunzip -c exam_cell_db_YYYYMMDD_HHMMSS.sql.gz | psql -U examcell_user -d exam_cell_db
  ```
- **Verification**: Perform monthly automated restore drills into an isolated staging PostgreSQL container and run `python manage.py check` + smoke queries.

---

## Troubleshooting

- **`403 Forbidden` on login/POST behind HTTPS proxy**: Ensure `CSRF_TRUSTED_ORIGINS` includes `https://yourdomain.edu` and Nginx forwards `X-Forwarded-Proto $scheme`.
- **Static files missing in production**: Run `python manage.py collectstatic --noinput` and verify Nginx `/static/` volume permissions.
- **RAG returns no document matches**: Verify document `published_status` is `PUBLISHED` and click **Re-index All Official Documents** in Chatbot Knowledge.
