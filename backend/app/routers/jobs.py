"""
Jobs router — Phase 1: Intake
"""
import uuid
from io import BytesIO

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import Job, Candidate, CandidateStatus
from app.schemas import JobCreate, JobOut, CandidateOut
from app.services import s3
from app.workers.celery_app import celery_app

router = APIRouter()


@router.post("/", response_model=JobOut, status_code=201)
async def create_job(payload: JobCreate, db: AsyncSession = Depends(get_db)):
    job = Job(
        title=payload.title,
        description=payload.description,
        required_skills=payload.required_skills,
        experience_years=payload.experience_years,
        education_requirement=payload.education_requirement,
    )
    db.add(job)
    await db.flush()
    await db.refresh(job)
    return job


@router.get("/", response_model=list[JobOut])
async def list_jobs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Job).where(Job.is_active == True))
    return result.scalars().all()


@router.get("/{job_id}", response_model=JobOut)
async def get_job(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    job = await db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.post("/{job_id}/resumes", response_model=list[CandidateOut], status_code=202)
async def upload_resumes(
    job_id: uuid.UUID,
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
):
    job = await db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")

    created = []
    for file in files:
        # Upload raw file to S3
        s3_key = f"resumes/{job_id}/{uuid.uuid4()}_{file.filename}"
        content = await file.read()
        s3.upload_bytes(content, s3_key, content_type=file.content_type or "application/pdf")

        # Create candidate record
        candidate = Candidate(
            job_id=job_id,
            resume_s3_key=s3_key,
            resume_filename=file.filename,
            status=CandidateStatus.PENDING,
        )
        db.add(candidate)
        await db.flush()
        await db.refresh(candidate)
        created.append(candidate)

        # Enqueue parsing task
        celery_app.send_task(
            "workers.resume_parser.parse_resume",
            args=[str(candidate.id), s3_key],
        )

    return created
