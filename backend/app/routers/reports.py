"""
Reports router — Phase 5: Output
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.database import get_db
from app.models import Candidate, Interview, Score, Job
from app.schemas import CandidateReport, CandidateOut, InterviewOut, ScoreOut
from app.services import s3 as s3_service

router = APIRouter()


@router.get("/{candidate_id}/report", response_model=CandidateReport)
async def get_candidate_report(candidate_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")

    # Latest interview
    interview_result = await db.execute(
        select(Interview)
        .where(Interview.candidate_id == candidate_id)
        .order_by(desc(Interview.created_at))
        .limit(1)
    )
    interview = interview_result.scalars().first()

    # Latest score
    score_result = await db.execute(
        select(Score)
        .where(Score.candidate_id == candidate_id)
        .order_by(desc(Score.created_at))
        .limit(1)
    )
    score = score_result.scalars().first()

    # Generate presigned video URLs
    video_urls = []
    if interview and interview.video_s3_keys:
        video_urls = [s3_service.generate_presigned_url(k) for k in interview.video_s3_keys]

    return CandidateReport(
        candidate=CandidateOut.model_validate(candidate),
        interview=InterviewOut.model_validate(interview) if interview else None,
        score=ScoreOut.model_validate(score) if score else None,
        video_urls=video_urls,
    )


@router.get("/jobs/{job_id}/shortlist", response_model=list[CandidateOut])
async def get_shortlist(job_id: uuid.UUID, top_n: int = 5, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Candidate)
        .where(Candidate.job_id == job_id)
        .order_by(desc(Candidate.final_score))
        .limit(top_n)
    )
    return result.scalars().all()
