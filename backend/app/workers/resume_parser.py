"""
Celery worker: Parse resume with Claude → store structured data in DB.
"""
import io
import uuid
import boto3

import anthropic

from app.config import settings
from app.workers.celery_app import celery_app
from app.database import Base
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

# Sync engine for Celery workers
sync_engine = create_engine(settings.sync_database_url)
SyncSession = sessionmaker(sync_engine)

s3 = boto3.client(
    "s3",
    aws_access_key_id=settings.aws_access_key_id,
    aws_secret_access_key=settings.aws_secret_access_key,
    region_name=settings.aws_region,
)

claude = anthropic.Anthropic(api_key=settings.anthropic_api_key)

PARSE_PROMPT = """You are a resume parser. Extract structured information from the following resume text.
Return ONLY valid JSON with these fields:
{
  "name": "Full Name",
  "email": "email@example.com",
  "phone": "+1234567890",
  "skills": ["Python", "React", ...],
  "experience": [{"title": "...", "company": "...", "years": 2}, ...],
  "education": [{"degree": "BS Computer Science", "institution": "MIT", "year": 2020}]
}

Resume text:
"""


@celery_app.task(name="workers.resume_parser.parse_resume", bind=True, max_retries=3)
def parse_resume(self, candidate_id: str, s3_key: str):
    """Download resume from S3, parse with Claude, update candidate record."""
    import json

    # Import here to avoid circular import at module level
    from app.models import Candidate, CandidateStatus

    try:
        # Download from S3
        obj = s3.get_object(Bucket=settings.s3_bucket, Key=s3_key)
        raw_bytes = obj["Body"].read()

        # Simple text extraction — for PDFs use PyMuPDF / pdfplumber in prod
        # For now send bytes as base64 to Claude if it's a PDF
        try:
            text = raw_bytes.decode("utf-8", errors="ignore")
        except Exception:
            text = repr(raw_bytes[:3000])

        # Call Claude
        response = claude.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            messages=[{"role": "user", "content": PARSE_PROMPT + text[:8000]}],
        )
        content = response.content[0].text

        # Parse JSON from response
        start = content.find("{")
        end = content.rfind("}") + 1
        parsed = json.loads(content[start:end])

        # Update DB
        with SyncSession() as db:
            candidate = db.get(Candidate, uuid.UUID(candidate_id))
            if candidate:
                candidate.name = parsed.get("name", "")
                candidate.email = parsed.get("email", "")
                candidate.phone = parsed.get("phone", "")
                candidate.parsed_skills = parsed.get("skills", [])
                candidate.parsed_experience = parsed.get("experience", [])
                candidate.parsed_education = parsed.get("education", [])
                candidate.status = CandidateStatus.SCREENING
                db.commit()

    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)
