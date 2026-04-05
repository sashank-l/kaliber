import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Text, Float, Integer, Boolean,
    DateTime, ForeignKey, Enum as SAEnum, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


# ─────────────────────────── Enums ────────────────────────────

class CandidateStatus(str, enum.Enum):
    PENDING = "pending"
    SCREENING = "screening"
    SHORTLISTED = "shortlisted"
    INVITED = "invited"
    INTERVIEWED = "interviewed"
    EVALUATED = "evaluated"
    REJECTED = "rejected"


class InterviewStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    EXPIRED = "expired"


# ─────────────────────────── Models ───────────────────────────

class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    required_skills = Column(JSON, nullable=False, default=list)  # ["Python", "FastAPI", ...]
    experience_years = Column(Integer, default=0)
    education_requirement = Column(String(100), default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    candidates = relationship("Candidate", back_populates="job", cascade="all, delete-orphan")


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)

    # Personal info
    name = Column(String(255), default="")
    email = Column(String(255), default="")
    phone = Column(String(50), default="")

    # Resume
    resume_s3_key = Column(String(500), default="")
    resume_filename = Column(String(255), default="")

    # Parsed by Claude
    parsed_skills = Column(JSON, default=list)       # ["Python", "React", ...]
    parsed_experience = Column(JSON, default=list)   # [{title, company, years}, ...]
    parsed_education = Column(JSON, default=list)    # [{degree, institution, year}, ...]

    # Scores
    screening_score = Column(Float, default=0.0)     # 0–100
    interview_score = Column(Float, default=0.0)     # 0–100
    final_score = Column(Float, default=0.0)         # Resume 40% + Interview 60%

    status = Column(SAEnum(CandidateStatus), default=CandidateStatus.PENDING)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    job = relationship("Job", back_populates="candidates")
    interviews = relationship("Interview", back_populates="candidate", cascade="all, delete-orphan")
    scores = relationship("Score", back_populates="candidate", cascade="all, delete-orphan")


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id"), nullable=False)

    # JWT token for candidate access (single-use interview link)
    token = Column(String(500), unique=True, nullable=False)

    status = Column(SAEnum(InterviewStatus), default=InterviewStatus.SCHEDULED)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)

    # Stored transcript
    transcript = Column(JSON, default=list)  # [{role, text, timestamp}, ...]

    # Video chunks in S3
    video_s3_keys = Column(JSON, default=list)  # list of S3 keys

    created_at = Column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="interviews")
    scores = relationship("Score", back_populates="interview", cascade="all, delete-orphan")


class Score(Base):
    __tablename__ = "scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id"), nullable=False)
    interview_id = Column(UUID(as_uuid=True), ForeignKey("interviews.id"), nullable=True)

    # Per-answer scoring
    question_scores = Column(JSON, default=list)  # [{question, answer, score, rubric_notes}, ...]

    # Trait analysis
    communication_score = Column(Float, default=0.0)  # 0–10
    depth_score = Column(Float, default=0.0)          # 0–10
    culture_fit_score = Column(Float, default=0.0)    # 0–10

    # Summary
    strengths = Column(JSON, default=list)
    weaknesses = Column(JSON, default=list)
    recommendation = Column(Text, default="")

    created_at = Column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="scores")
    interview = relationship("Interview", back_populates="scores")
