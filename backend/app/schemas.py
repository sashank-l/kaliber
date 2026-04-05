"""
Pydantic schemas for request/response validation.
"""
import uuid
from typing import List, Optional
from datetime import datetime

from pydantic import BaseModel, EmailStr


# ──────────── Job ────────────

class JobCreate(BaseModel):
    title: str
    description: str
    required_skills: List[str]
    experience_years: int = 0
    education_requirement: str = ""


class JobOut(BaseModel):
    id: uuid.UUID
    title: str
    description: str
    required_skills: List[str]
    experience_years: int
    education_requirement: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ──────────── Candidate ────────────

class CandidateOut(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    name: str
    email: str
    phone: str
    resume_filename: str
    parsed_skills: List[str]
    screening_score: float
    interview_score: float
    final_score: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ShortlistRequest(BaseModel):
    candidate_ids: List[uuid.UUID]


# ──────────── Interview ────────────

class InterviewOut(BaseModel):
    id: uuid.UUID
    candidate_id: uuid.UUID
    status: str
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    transcript: List[dict]
    video_s3_keys: List[str]

    class Config:
        from_attributes = True


# ──────────── Score / Report ────────────

class ScoreOut(BaseModel):
    id: uuid.UUID
    candidate_id: uuid.UUID
    question_scores: List[dict]
    communication_score: float
    depth_score: float
    culture_fit_score: float
    strengths: List[str]
    weaknesses: List[str]
    recommendation: str
    created_at: datetime

    class Config:
        from_attributes = True


class CandidateReport(BaseModel):
    candidate: CandidateOut
    interview: Optional[InterviewOut]
    score: Optional[ScoreOut]
    video_urls: List[str]  # presigned S3 URLs
