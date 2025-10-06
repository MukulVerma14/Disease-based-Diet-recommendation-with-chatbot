from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
import os
import httpx
import asyncio

from ..db import get_db
from ..models.user import User
from ..models.report import Report
from ..models.meallog import MealLog
from ..models.meal import Meal


router = APIRouter()


class AskPayload(BaseModel):
    user_id: int


@router.post("/ask")
def ask(payload: AskPayload, db: Session = Depends(get_db)):
    user = db.get(User, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    last_report = (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.created_at.desc())
        .first()
    )
    last_meal = (
        db.query(MealLog)
        .filter(MealLog.user_id == user.id)
        .order_by(MealLog.created_at.desc())
        .first()
    )

    prompts = []
    if last_report:
        prompts.append("Was your last reading on target?")
    else:
        prompts.append("Please submit your first health report.")

    if not last_meal:
        prompts.append("What did you eat most recently?")
    else:
        prompts.append("Did you eat anything else since your last meal log?")

    return {"user_id": user.id, "questions": prompts}


class FeedbackPayload(BaseModel):
    user_id: int
    on_target: bool | None = None
    adjust: dict | None = None  # e.g., {"w_sugar": 1.2}


@router.post("/feedback")
def feedback(payload: FeedbackPayload, db: Session = Depends(get_db)):
    user = db.get(User, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Update latest report's on_target if provided
    if payload.on_target is not None:
        last_report = (
            db.query(Report)
            .filter(Report.user_id == user.id)
            .order_by(Report.created_at.desc())
            .first()
        )
        if last_report:
            last_report.on_target = 1 if payload.on_target else 0
            db.add(last_report)

    # Adjust preferences
    if payload.adjust:
        prefs = dict(user.preferences or {})
        for k, v in payload.adjust.items():
            try:
                prefs[k] = float(v)
            except Exception:
                continue
        user.preferences = prefs
        db.add(user)

    db.commit()
    return {"status": "ok", "preferences": user.preferences}


class ChatPayload(BaseModel):
    user_id: int
    message: str
    metrics: dict | None = None  # optional health readings provided ad-hoc
    history: list[dict] | None = None  # [{"role": "user"|"model", "text": "..."}]
    selected_meal_ids: list[int] | None = None
    profile: dict | None = None  # optional profile info from steps 1-2 (disease, goal, etc.)


def _compose_user_context(user: User, db: Session) -> str:
    last_report = (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.created_at.desc())
        .first()
    )
    last_meal = (
        db.query(MealLog)
        .filter(MealLog.user_id == user.id)
        .order_by(MealLog.created_at.desc())
        .first()
    )

    parts: list[str] = []
    parts.append(f"User disease/condition: {user.disease or 'unknown'}.")
    if last_report:
        readings: list[str] = []
        for key in (
            "blood_sugar",
            "systolic_bp",
            "diastolic_bp",
            "cholesterol_level",
            "weight",
        ):
            val = getattr(last_report, key, None)
            if val is not None:
                readings.append(f"{key}={val}")
        if readings:
            parts.append("Latest report: " + ", ".join(readings) + ".")
    if last_meal:
        parts.append(
            f"Last meal logged at {last_meal.created_at}: meal_id={last_meal.meal_id}, quantity={last_meal.quantity}."
        )
    if user.preferences:
        prefs_str = ", ".join(f"{k}={v}" for k, v in (user.preferences or {}).items())
        parts.append(f"Preference weights: {prefs_str}.")
    return "\n".join(parts)


@router.post("/chat")
async def chat(payload: ChatPayload, db: Session = Depends(get_db)):
    user = db.get(User, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Embedded API key with optional env override. Be aware: hardcoding secrets is insecure.
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or "AIzaSyCcGEzpXdg7g0CnpYjj8DWeEJd2-e8W22Q"

    system_instruction = (
        "You are a friendly diet assistant. Personalize advice for the user's condition. "
        "Ask clarifying questions about meals and health when appropriate. Keep answers concise and actionable. "
        "Do NOT use Markdown formatting; respond in plain sentences or short bullet lines without symbols."
    )

    context = _compose_user_context(user, db)
    if payload.metrics:
        metrics_str = ", ".join(f"{k}={v}" for k, v in payload.metrics.items())
        context += f"\nUser provided new readings: {metrics_str}."
    if payload.profile:
        try:
            pf = payload.profile
            profile_bits = []
            for k in ("name", "email", "disease", "goal"):
                if pf.get(k) is not None and str(pf.get(k)).strip() != "":
                    profile_bits.append(f"{k}={pf.get(k)}")
            if profile_bits:
                context += "\nProfile: " + ", ".join(profile_bits) + "."
        except Exception:
            pass

    # Attach selected meal details, if any
    if payload.selected_meal_ids:
        meals: list[Meal] = (
            db.query(Meal).filter(Meal.id.in_(payload.selected_meal_ids)).all()
        )
        if meals:
            lines: list[str] = [
                "Selected meals:",
            ]
            for m in meals:
                lines.append(
                    f"- {m.id}: {m.name} (cal={m.calories or 'n/a'}, sugar={m.sugar or 'n/a'}g, carbs={m.carbs or 'n/a'}g, protein={m.protein or 'n/a'}g, fat={m.fat or 'n/a'}g, fiber={m.fiber or 'n/a'}g, sodium={m.sodium or 'n/a'}mg, chol={m.cholesterol or 'n/a'}mg)"
                )
            context += "\n" + "\n".join(lines)
    else:
        # Lightweight retrieval: try to find up to 5 meals relevant to the user's message keywords
        try:
            tokens = [t for t in (payload.message or "").lower().split() if len(t) >= 4]
            seen: set[int] = set()
            retrieved: list[Meal] = []
            for tok in tokens[:5]:
                q = db.query(Meal).filter(Meal.name.ilike(f"%{tok}%")).limit(3).all()
                for m in q:
                    if m.id not in seen:
                        seen.add(m.id)
                        retrieved.append(m)
                if len(retrieved) >= 5:
                    break
            if retrieved:
                lines: list[str] = ["Related meals from dataset (by your message):"]
                for m in retrieved[:5]:
                    lines.append(
                        f"- {m.id}: {m.name} (cal={m.calories or 'n/a'}, sugar={m.sugar or 'n/a'}g, carbs={m.carbs or 'n/a'}g, protein={m.protein or 'n/a'}g, fat={m.fat or 'n/a'}g)"
                    )
                context += "\n" + "\n".join(lines)
        except Exception:
            pass

    # Gemini requires roles: "user" or "model". Provide systemInstruction separately.
    # Build conversation contents including short context and prior turns
    contents: list[dict] = []
    if payload.history:
        for turn in payload.history[-10:]:  # include last 10 turns for brevity
            role = turn.get("role", "user")
            text = str(turn.get("text", ""))
            contents.append({"role": role, "parts": [{"text": text}]})

    # Add context primer as a lightweight user message so the model has profile data
    contents.append({"role": "user", "parts": [{"text": f"Profile context:\n{context}"}]})
    # Current user message
    contents.append({"role": "user", "parts": [{"text": payload.message}]})

    body = {
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": contents
    }

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.0-flash:generateContent"
    )
    headers = {"Content-Type": "application/json", "X-goog-api-key": GEMINI_API_KEY}

    # Simple retry logic for transient failures
    last_err_text = None
    data = None
    async with httpx.AsyncClient(timeout=30) as client:
        for attempt in range(2):
            r = await client.post(url, headers=headers, json=body)
            if r.status_code < 500:
                if r.status_code >= 400:
                    raise HTTPException(status_code=502, detail=f"Gemini error: {r.text}")
                data = r.json()
                break
            last_err_text = r.text
            await asyncio.sleep(0.5)
    if data is None:
        raise HTTPException(status_code=502, detail=f"Gemini upstream unavailable: {last_err_text or 'unknown error'}")

    # Extract first text response safely
    text_response = ""
    try:
        candidates = data.get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            if parts and "text" in parts[0]:
                text_response = parts[0]["text"]
    except Exception:
        text_response = ""

    return {"reply": text_response or "I'm here to help with your diet questions."}


class IntervalResponse(BaseModel):
    minutes: int


@router.get("/next-interval/{user_id}", response_model=IntervalResponse)
def next_interval(user_id: int, db: Session = Depends(get_db)):
    from ..utils.scheduling import next_report_interval_minutes

    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    minutes = next_report_interval_minutes(user.disease or "")
    return {"minutes": minutes}


