"""
Screening router — Phase 2
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.database import get_db
from app.models import Candidate, CandidateStatus
from app.schemas import CandidateOut, ShortlistRequest
from app.workers.celery_app import celery_app

router = APIRouter()


@router.get("/{job_id}/candidates", response_model=list[CandidateOut])
async def list_candidates(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Candidate)
        .where(Candidate.job_id == job_id)
        .order_by(desc(Candidate.screening_score))
    )
    return result.scalars().all()


@router.post("/{job_id}/screen")
async def trigger_screening(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Manually trigger screening for all parsed candidates in a job."""
    result = await db.execute(
        select(Candidate).where(
            Candidate.job_id == job_id,
            Candidate.status == CandidateStatus.PENDING,
        )
    )
    candidates = result.scalars().all()
    if not candidates:
        raise HTTPException(404, "No pending candidates to screen")

    for c in candidates:
        celery_app.send_task(
            "workers.screening.screen_candidate",
            args=[str(c.id)],
        )

    return {"queued": len(candidates)}


@router.post("/{job_id}/shortlist")
async def shortlist_candidates(
    job_id: uuid.UUID,
    payload: ShortlistRequest,
    db: AsyncSession = Depends(get_db),
):
    """Recruiter confirms top-N candidates; send interview invite emails."""
    for cid in payload.candidate_ids:
        candidate = await db.get(Candidate, cid)
        if not candidate or str(candidate.job_id) != str(job_id):
            continue
        celery_app.send_task(
            "workers.screening.send_interview_invite",
            args=[str(candidate.id)],
        )
        candidate.status = CandidateStatus.INVITED

    return {"invited": len(payload.candidate_ids)}
