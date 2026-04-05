"""
Celery worker: Screen candidates against JD, send invite emails.
"""
import uuid
import json

import anthropic

from app.config import settings
from app.workers.celery_app import celery_app
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sync_engine = create_engine(settings.sync_database_url)
SyncSession = sessionmaker(sync_engine)

claude = anthropic.Anthropic(api_key=settings.anthropic_api_key)

SCORING_PROMPT = """You are a recruiting assistant. Score how well a candidate matches a job description.

Job Requirements:
- Required skills: {required_skills}
- Experience required: {experience_years} years
- Education: {education_requirement}
- Job description: {jd}

Candidate Profile:
- Skills: {candidate_skills}
- Experience: {candidate_experience}
- Education: {candidate_education}

Return ONLY a JSON object:
{{
  "score": <0-100 integer>,
  "matched_skills": [...],
  "missing_skills": [...],
  "reasoning": "brief explanation"
}}
"""


@celery_app.task(name="workers.screening.screen_candidate", bind=True, max_retries=3)
def screen_candidate(self, candidate_id: str):
    from app.models import Candidate, Job, CandidateStatus

    try:
        with SyncSession() as db:
            candidate = db.get(Candidate, uuid.UUID(candidate_id))
            if not candidate:
                return

            job = db.get(Job, candidate.job_id)

            prompt = SCORING_PROMPT.format(
                required_skills=", ".join(job.required_skills),
                experience_years=job.experience_years,
                education_requirement=job.education_requirement,
                jd=job.description[:3000],
                candidate_skills=", ".join(candidate.parsed_skills),
                candidate_experience=json.dumps(candidate.parsed_experience),
                candidate_education=json.dumps(candidate.parsed_education),
            )

            response = claude.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=512,
                messages=[{"role": "user", "content": prompt}],
            )
            content = response.content[0].text
            start = content.find("{")
            end = content.rfind("}") + 1
            result = json.loads(content[start:end])

            candidate.screening_score = float(result.get("score", 0))
            candidate.status = CandidateStatus.SHORTLISTED
            db.commit()

    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="workers.screening.send_interview_invite", bind=True, max_retries=3)
def send_interview_invite(self, candidate_id: str):
    """Create interview record + send email invite with magic-link token."""
    import os

    from app.models import Candidate, Interview, CandidateStatus
    from app.auth import create_interview_token
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail

    try:
        with SyncSession() as db:
            candidate = db.get(Candidate, uuid.UUID(candidate_id))
            if not candidate:
                return

            token = create_interview_token(str(candidate.id), str(candidate.job_id))
            interview = Interview(
                candidate_id=candidate.id,
                token=token,
            )
            db.add(interview)
            candidate.status = CandidateStatus.INVITED
            db.commit()

            interview_url = f"{settings.frontend_url}/interview/{token}"
            message = Mail(
                from_email=settings.email_from,
                to_emails=candidate.email,
                subject="Your Kaliber AI Interview Invitation",
                html_content=f"""
                <h2>Hi {candidate.name},</h2>
                <p>You've been shortlisted! Click below to start your 15-minute AI interview.</p>
                <a href="{interview_url}" style="padding:12px 24px;background:#6366f1;color:white;border-radius:8px;text-decoration:none;">
                  Start Interview
                </a>
                <p>This link expires in 30 days.</p>
                """,
            )
            sg = SendGridAPIClient(settings.sendgrid_api_key)
            sg.send(message)

    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)
