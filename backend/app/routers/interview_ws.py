"""
WebSocket interview router — Phase 3: AI Interview

Session flow:
  1. Client connects with ?token=<JWT>
  2. Server validates token, loads candidate + job + interview
  3. AI sends intro question as TTS audio
  4. Client sends binary video chunks (saved to S3) + JSON events
  5. For each Deepgram transcript event, Claude generates next question
  6. Session auto-closes after 15 min or CLOSE_SESSION message
  7. Evaluation task is enqueued on close
"""
import asyncio
import json
import time
import uuid
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.auth import decode_token
import app.services.claude_interviewer as interviewer
import app.services.tts as tts_service
from app.services.s3 import upload_bytes

sync_engine = create_engine(settings.sync_database_url)
SyncSession = sessionmaker(sync_engine)

router = APIRouter()

SESSION_DURATION = 15 * 60  # 15 minutes in seconds
MAX_QUESTIONS = 8


@router.websocket("/ws/interview/{token}")
async def interview_websocket(websocket: WebSocket, token: str):
    await websocket.accept()

    # ── Auth ────────────────────────────────────────────────────────────────
    try:
        payload = decode_token(token)
        candidate_id = uuid.UUID(payload["sub"])
        job_id = uuid.UUID(payload["job_id"])
    except Exception:
        await websocket.send_json({"type": "error", "message": "Invalid token"})
        await websocket.close(code=4001)
        return

    # ── Load DB records ─────────────────────────────────────────────────────
    from app.models import Candidate, Job, Interview, InterviewStatus

    with SyncSession() as db:
        candidate = db.get(Candidate, candidate_id)
        job = db.get(Job, job_id)
        interview = db.query(Interview).filter_by(token=token).first()

        if not all([candidate, job, interview]):
            await websocket.send_json({"type": "error", "message": "Session not found"})
            await websocket.close(code=4004)
            return

        interview.status = InterviewStatus.IN_PROGRESS
        interview.started_at = datetime.utcnow()
        db.commit()
        interview_id = str(interview.id)

    # ── Session state ────────────────────────────────────────────────────────
    transcript = []
    video_keys = []
    chunk_index = 0
    question_count = 0
    phase = "INTRO"
    session_start = time.time()

    # ── Send intro question via TTS ──────────────────────────────────────────
    intro_text = interviewer.get_intro()
    transcript.append({"role": "ai", "text": intro_text, "timestamp": time.time()})
    await websocket.send_json({"type": "question", "text": intro_text, "phase": phase})

    try:
        audio_bytes = await asyncio.get_event_loop().run_in_executor(
            None, tts_service.synthesize, intro_text
        )
        await websocket.send_bytes(b"AUDIO:" + audio_bytes)
    except Exception:
        pass  # TTS failure is non-fatal

    # ── Main session loop ────────────────────────────────────────────────────
    try:
        while True:
            elapsed = time.time() - session_start
            if elapsed >= SESSION_DURATION:
                phase = "CLOSING"
                break

            try:
                data = await asyncio.wait_for(websocket.receive(), timeout=30)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
                continue

            # Binary frame = video chunk
            if "bytes" in data and data["bytes"]:
                s3_key = f"videos/{interview_id}/chunk_{chunk_index:05d}.webm"
                await asyncio.get_event_loop().run_in_executor(
                    None, upload_bytes, data["bytes"], s3_key, "video/webm"
                )
                video_keys.append(s3_key)
                chunk_index += 1
                continue

            # Text frame = JSON event
            if "text" not in data:
                continue

            try:
                event = json.loads(data["text"])
            except json.JSONDecodeError:
                continue

            event_type = event.get("type")

            # ── Transcript from Deepgram ──────────────────────────────────
            if event_type == "transcript":
                answer_text = event.get("text", "").strip()
                if not answer_text:
                    continue

                transcript.append({"role": "candidate", "text": answer_text, "timestamp": time.time()})
                await websocket.send_json({"type": "transcript_ack"})

                # Determine phase
                question_count += 1
                if question_count >= MAX_QUESTIONS or elapsed >= SESSION_DURATION - 120:
                    phase = "CLOSING"
                elif question_count > 1:
                    phase = "QUESTIONING"

                # Generate next question
                next_q = await asyncio.get_event_loop().run_in_executor(
                    None,
                    interviewer.generate_next_question,
                    transcript,
                    job.title,
                    job.required_skills,
                    phase,
                )
                transcript.append({"role": "ai", "text": next_q, "timestamp": time.time()})
                await websocket.send_json({"type": "question", "text": next_q, "phase": phase})

                try:
                    audio_bytes = await asyncio.get_event_loop().run_in_executor(
                        None, tts_service.synthesize, next_q
                    )
                    await websocket.send_bytes(b"AUDIO:" + audio_bytes)
                except Exception:
                    pass

                if phase == "CLOSING":
                    break

            elif event_type == "close_session":
                break

    except WebSocketDisconnect:
        pass

    # ── Persist session and enqueue evaluation ───────────────────────────────
    with SyncSession() as db:
        interview_obj = db.get(Interview, uuid.UUID(interview_id))
        if interview_obj:
            interview_obj.transcript = transcript
            interview_obj.video_s3_keys = video_keys
            interview_obj.ended_at = datetime.utcnow()
            interview_obj.status = InterviewStatus.COMPLETED
            db.commit()

    from app.workers.celery_app import celery_app
    celery_app.send_task("workers.evaluation.evaluate_interview", args=[interview_id])

    await websocket.send_json({"type": "session_end", "message": "Interview complete. Thank you!"})
    await websocket.close()
