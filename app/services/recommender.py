from __future__ import annotations

from typing import Optional
from sqlalchemy.orm import Session

from ..models.meal import Meal
from ..models.report import Report
from ..models.user import User


DISEASE_KEYS = {
    "diabetes": "diabetes",
    "hypertension": "hypertension",
    "anemia": "anemia",
    "obesity": "obesity",
    "cholesterol": "cholesterol",
    "general": "general",
}


def normalize_disease(name: str) -> str:
    key = (name or "").strip().lower()
    for k in DISEASE_KEYS:
        if k in key:
            return k
    return "general"


def recommend_next_meals(db: Session, user: User, limit: int = 10) -> list[Meal]:
    disease = normalize_disease(user.disease)
    last_report: Optional[Report] = (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.created_at.desc())
        .first()
    )

    query = db.query(Meal)

    # Enhanced rule-based filters with better variety
    if disease == "diabetes":
        # Prioritize low sugar, low carbs, high fiber
        query = query.filter(
            (Meal.sugar.is_(None)) | (Meal.sugar <= 15),
            (Meal.carbs.is_(None)) | (Meal.carbs <= 60)
        ).order_by(
            Meal.sugar.asc().nulls_last(),
            Meal.carbs.asc().nulls_last(),
            Meal.fiber.desc().nulls_last()
        )
        if last_report and last_report.blood_sugar and last_report.blood_sugar > 140:
            # Stricter filtering for high blood sugar
            query = query.filter(
                (Meal.sugar.is_(None)) | (Meal.sugar <= 10),
                (Meal.carbs.is_(None)) | (Meal.carbs <= 40)
            )
    elif disease == "hypertension":
        # Prioritize low sodium, high potassium (fiber), moderate protein
        query = query.filter(
            (Meal.sodium.is_(None)) | (Meal.sodium <= 400)
        ).order_by(
            Meal.sodium.asc().nulls_last(),
            Meal.fiber.desc().nulls_last(),
            Meal.protein.desc().nulls_last()
        )
        if last_report and last_report.systolic_bp and last_report.systolic_bp > 130:
            # Stricter sodium limit for high BP
            query = query.filter((Meal.sodium.is_(None)) | (Meal.sodium <= 300))
    elif disease == "anemia":
        # Prioritize high protein, iron-rich foods (high fiber often indicates iron)
        query = query.filter(
            (Meal.protein.is_(None)) | (Meal.protein >= 8)
        ).order_by(
            Meal.protein.desc().nulls_last(),
            Meal.fiber.desc().nulls_last(),
            Meal.calories.asc().nulls_last()
        )
    elif disease == "obesity":
        # Prioritize low calorie, high fiber, moderate protein
        query = query.filter(
            (Meal.calories.is_(None)) | (Meal.calories <= 500),
            (Meal.fiber.is_(None)) | (Meal.fiber >= 3)
        ).order_by(
            Meal.calories.asc().nulls_last(),
            Meal.fiber.desc().nulls_last(),
            Meal.protein.desc().nulls_last()
        )
    elif disease == "cholesterol":
        # Prioritize low cholesterol, low saturated fat, high fiber
        query = query.filter(
            (Meal.cholesterol.is_(None)) | (Meal.cholesterol <= 100),
            (Meal.fat.is_(None)) | (Meal.fat <= 20)
        ).order_by(
            Meal.cholesterol.asc().nulls_last(),
            Meal.fat.asc().nulls_last(),
            Meal.fiber.desc().nulls_last()
        )
    else:  # general
        # Balanced approach: high fiber, moderate protein, reasonable calories
        query = query.filter(
            (Meal.calories.is_(None)) | (Meal.calories <= 600)
        ).order_by(
            Meal.fiber.desc().nulls_last(),
            Meal.protein.desc().nulls_last(),
            Meal.calories.asc().nulls_last()
        )

    # Pull a larger candidate set
    candidates = query.limit(limit * 10).all()

    # Re-rank using per-user preferences (weights on nutrients)
    prefs = user.preferences or {}
    weights = {
        "sugar": float(prefs.get("w_sugar", 1.0 if disease == "diabetes" else 0.5)),
        "sodium": float(prefs.get("w_sodium", 1.0 if disease == "hypertension" else 0.5)),
        "calories": float(prefs.get("w_calories", 1.0 if disease == "obesity" else 0.3)),
        "fiber": float(prefs.get("w_fiber", 0.8 if disease in ("general", "obesity") else 0.3)),
        "protein": float(prefs.get("w_protein", 0.6 if disease in ("anemia", "general") else 0.3)),
        "cholesterol": float(prefs.get("w_cholesterol", 1.0 if disease == "cholesterol" else 0.3)),
        "fat": float(prefs.get("w_fat", 0.5)),
        "carbs": float(prefs.get("w_carbs", 0.5)),
    }

    def score(meal: Meal) -> float:
        # Lower score is better
        s = 0.0
        s += weights["sugar"] * ((meal.sugar or 0.0))
        s += weights["sodium"] * ((meal.sodium or 0.0))
        s += weights["calories"] * ((meal.calories or 0.0))
        s += weights["cholesterol"] * ((meal.cholesterol or 0.0))
        s += weights["fat"] * ((meal.fat or 0.0))
        s += weights["carbs"] * ((meal.carbs or 0.0))
        s -= weights["fiber"] * ((meal.fiber or 0.0))
        s -= weights["protein"] * ((meal.protein or 0.0))
        return s

    ranked = sorted(candidates, key=score)
    return ranked[:limit]

