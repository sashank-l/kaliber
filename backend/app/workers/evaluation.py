"""
Celery worker: Evaluate interview — per-answer scoring + trait analysis → composite score.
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

ANSWER_SCORING_PROMPT = """You are a technical interviewer evaluating a candidate's answers.

Job context: {job_description}

For each Q&A pair, score the answer 0-10 and provide rubric notes.
Return ONLY JSON:
{{
  "question_scores": [
    {{"question": "...", "answer": "...", "score": 8, "rubric_notes": "..."}}
  ],
  "communication_score": 7.5,
  "depth_score": 8.0,
  "culture_fit_score": 7.0,
  "strengths": ["..."],
  "weaknesses": ["..."],
  "recommendation": "Strong candidate with good technical depth..."
}}

Transcript:
{transcript}
"""


@celery_app.task(name="workers.evaluation.evaluate_interview", bind=True, max_retries=3)
def evaluate_interview(self, interview_id: str):
    from app.models import Interview, Candidate, Job, Score, CandidateStatus, InterviewStatus

    try:
        with SyncSession() as db:
            interview = db.get(Interview, uuid.UUID(interview_id))
            if not interview:
                return

            candidate = db.get(Candidate, interview.candidate_id)
            job = db.get(Job, candidate.job_id)

            # Format transcript for Claude
            transcript_text = "\n".join(
                f"{t['role'].upper()}: {t['text']}"
                for t in (interview.transcript or [])
            )

            prompt = ANSWER_SCORING_PROMPT.format(
                job_description=job.description[:2000],
                transcript=transcript_text[:10000],
            )

            response = claude.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}],
            )
            content = response.content[0].text
            start = content.find("{")
            end = content.rfind("}") + 1
            result = json.loads(content[start:end])

            # Create Score record
            score = Score(
                candidate_id=candidate.id,
                interview_id=interview.id,
                question_scores=result.get("question_scores", []),
                communication_score=result.get("communication_score", 0),
                depth_score=result.get("depth_score", 0),
                culture_fit_score=result.get("culture_fit_score", 0),
                strengths=result.get("strengths", []),
                weaknesses=result.get("weaknesses", []),
                recommendation=result.get("recommendation", ""),
            )
            db.add(score)

            # Interview score = average of question scores
            q_scores = [q["score"] for q in result.get("question_scores", []) if "score" in q]
            interview_score = (sum(q_scores) / len(q_scores) * 10) if q_scores else 0  # 0-100

            candidate.interview_score = interview_score
            # Final composite: Resume 40% + Interview 60%
            candidate.final_score = (candidate.screening_score * 0.4) + (interview_score * 0.6)
            candidate.status = CandidateStatus.EVALUATED
            interview.status = InterviewStatus.COMPLETED

            db.commit()

    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)
