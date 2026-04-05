# Kaliber — AI Hiring Platform

> End-to-end automated hiring: resume parsing → AI screening → live AI video interview → ranked shortlist.

---

## How It Works

```
┌─────────────────────────────────────────────────────────────────────┐
│  INTAKE                                                             │
│  Job created (JD + skills) → Resume upload (PDF/DOCX → S3)         │
│  → Claude 3.5 Sonnet parses: skills, experience, education → PG     │
└────────────────────────┬────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────────────────┐
│  SCREENING                                                          │
│  Claude scores each candidate vs JD (0–100)                        │
│  → Rank top N → Interview link sent via email (JWT magic token)     │
└────────────────────────┬────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────────────────┐
│  AI INTERVIEW  (WebSocket session · 15 min)                        │
│                                                                     │
│  AI speaks ──► Candidate answers ──► Deepgram STT (real-time)      │
│  (Claude → TTS)   (camera + mic via WebRTC)        ↓               │
│       ↑                                    Claude adapts next Q     │
│       └──────────────────────────────────── (full transcript ctx)  │
│                                                                     │
│  Video chunks → S3 in parallel (MediaRecorder API)                 │
└────────────────────────┬────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────────────────┐
│  EVALUATION                                                         │
│  Answer scoring (Claude + rubric per Q) → Trait analysis           │
│  → Final score: Resume 40% + Interview 60%                         │
└────────────────────────┬────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────────────────┐
│  OUTPUT                                                             │
│  Ranked shortlist (top 3–5) → Candidate report                     │
│  (score breakdown + full transcript + video clips) → Human decides  │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 14 (App Router) · TypeScript · Tailwind CSS · shadcn/ui |
| **Real-time** | WebSocket (native) · WebRTC (MediaRecorder API) |
| **Backend** | FastAPI (Python 3.11) · Uvicorn |
| **Task Queue** | Celery · Redis |
| **Database** | PostgreSQL 16 · SQLAlchemy (async) · Asyncpg |
| **File Storage** | AWS S3 |
| **AI — LLM** | Anthropic Claude 3.5 Sonnet (parsing · questions · scoring) |
| **AI — TTS** | ElevenLabs (primary) · AWS Polly (fallback) |
| **AI — STT** | Deepgram Nova-2 (browser real-time streaming) |
| **Email** | SendGrid |
| **Auth** | JWT (python-jose) · magic-link interview tokens |
| **Container** | Docker · Docker Compose |
| **Reverse Proxy** | Nginx (WS upgrade + SSL termination) |
| **CI/CD** | GitHub Actions → Amazon ECR → AWS ECS (Fargate) |
| **Monitoring** | Sentry · CloudWatch |

---

## Project Structure

```
kaliber/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app + startup
│   │   ├── config.py                # Pydantic settings
│   │   ├── database.py              # Async SQLAlchemy engine
│   │   ├── models.py                # ORM models
│   │   ├── schemas.py               # Pydantic I/O
│   │   ├── auth.py                  # JWT utilities
│   │   ├── routers/
│   │   │   ├── jobs.py              # POST /jobs, resume upload
│   │   │   ├── screening.py         # Rank, shortlist, invite
│   │   │   ├── reports.py           # Candidate report + shortlist
│   │   │   └── interview_ws.py      # WS /ws/interview/{token}
│   │   ├── services/
│   │   │   ├── s3.py                # Upload + presigned URLs
│   │   │   ├── tts.py               # ElevenLabs / Polly
│   │   │   └── claude_interviewer.py # Adaptive question gen
│   │   └── workers/
│   │       ├── celery_app.py        # Celery + queue routing
│   │       ├── resume_parser.py     # Claude PDF → DB
│   │       ├── screening.py         # Score + email invite
│   │       └── evaluation.py        # Score answers + composite
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── app/
│   │   ├── page.tsx                 # Landing page
│   │   ├── dashboard/
│   │   │   ├── page.tsx             # Job list
│   │   │   ├── jobs/new/            # Create job
│   │   │   ├── jobs/[id]/           # Candidate ranked list
│   │   │   ├── jobs/[id]/upload/    # Resume upload
│   │   │   └── candidates/[id]/     # Report (scores + video)
│   │   └── interview/[token]/       # AI interview UI
│   ├── Dockerfile
│   └── .env.example
├── nginx/nginx.conf
├── docker-compose.yml
└── .github/workflows/deploy.yml
```

---

## Quick Start

### Prerequisites
- Docker + Docker Compose
- API keys: Anthropic, Deepgram, ElevenLabs, SendGrid, AWS

### 1. Configure environment
```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
# Edit both files and fill in your API keys
```

### 2. Start the stack
```bash
docker compose up --build
```

| Service | URL |
|---|---|
| Dashboard | http://localhost:3000 |
| API (Swagger) | http://localhost:8000/docs |

### 3. Workflow
1. **Create a job** → `http://localhost:3000/dashboard/jobs/new`
2. **Upload resumes** → drag & drop PDF/DOCX files
3. **Run AI Screening** → candidates are scored and ranked
4. **Invite top candidates** → they receive an email with an interview link
5. **Candidate completes AI Interview** → 15-min WebSocket session
6. **View report** → scores, transcript, and video clips

---

## Scoring Model

```
Final Score = (Resume/Screening Score × 0.40) + (Interview Score × 0.60)
```

**Interview score** is the average of per-question rubric scores (0–10 each), scaled to 0–100.

**Trait scores** (extracted by Claude from the full transcript):
- Communication
- Technical Depth
- Culture Fit

---

## API Overview

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/jobs/` | Create a job posting |
| `POST` | `/jobs/{id}/resumes` | Upload resumes (multipart) |
| `POST` | `/jobs/{id}/screen` | Trigger AI screening |
| `GET` | `/jobs/{id}/candidates` | Ranked candidate list |
| `POST` | `/jobs/{id}/shortlist` | Invite selected candidates |
| `GET` | `/candidates/{id}/report` | Full report + video URLs |
| `WS` | `/ws/interview/{token}` | Live AI interview session |

---

## Deployment (AWS)

```bash
# Configure GitHub Secrets:
# AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, ANTHROPIC_API_KEY

# Push to main → GitHub Actions runs:
# 1. pytest
# 2. docker build + push to ECR
# 3. aws ecs update-service (force new deployment)
```

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description |
|---|---|
| `DATABASE_URL` | Async PostgreSQL connection string |
| `REDIS_URL` | Redis broker URL |
| `AWS_ACCESS_KEY_ID` / `SECRET` | S3 + Polly access |
| `S3_BUCKET` | Bucket for resumes and video |
| `ANTHROPIC_API_KEY` | Claude API key |
| `DEEPGRAM_API_KEY` | STT (server-side if needed) |
| `ELEVENLABS_API_KEY` | TTS voice synthesis |
| `SENDGRID_API_KEY` | Interview email invites |
| `JWT_SECRET` | Token signing secret |

### Frontend (`frontend/.env.local`)

| Variable | Description |
|---|---|
| `NEXT_PUBLIC_API_URL` | Backend REST base URL |
| `NEXT_PUBLIC_WS_URL` | WebSocket base URL |
| `NEXT_PUBLIC_DEEPGRAM_KEY` | Deepgram browser API key |

---

## License

MIT
