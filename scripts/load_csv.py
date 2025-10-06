import os
import sys
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(ROOT)

from app.db import SessionLocal, engine, Base
from app.models.meal import Meal
from app.models.report import Report
from app.models.user import User


def load_csv(csv_path: str):
    Base.metadata.create_all(bind=engine)
    df = pd.read_csv(csv_path)

    # Normalize column names for robust matching
    df.columns = [str(c).strip().lower() for c in df.columns]

    # Expected columns mapping with fallbacks (after lowercase normalization)
    column_map = {
        "name": ["name", "recipe", "title", "meal", "item", "food", "dish"],
        "description": ["description", "desc"],
        "calories": ["calories", "calorie"],
        "sugar": ["sugarcontent", "sugar"],
        "sodium": ["sodiumcontent", "sodium", "salt"],
        "protein": ["proteincontent", "protein"],
        "fat": ["fatcontent", "fat", "total_fat"],
        "carbs": ["carbohydratecontent", "carbs", "carbohydrates"],
        "fiber": ["fibercontent", "fiber"],
        "cholesterol": ["cholesterolcontent", "cholesterol"],
    }

    resolved_cols = {}
    for target, candidates in column_map.items():
        for c in candidates:
            if c in df.columns:
                resolved_cols[target] = c
                break

    missing = [k for k in ["name"] if k not in resolved_cols]
    if missing:
        print(f"Warning: CSV missing recommended columns: {missing}. Proceeding with defaults.")

    session = SessionLocal()
    try:
        for _, row in df.iterrows():
            meal = Meal(
                name=str(row.get(resolved_cols.get("name"), "Unnamed Meal")),
                description=str(row.get(resolved_cols.get("description"), "")) if resolved_cols.get("description") else None,
                calories=_num(row.get(resolved_cols.get("calories"))),
                sugar=_num(row.get(resolved_cols.get("sugar"))),
                sodium=_num(row.get(resolved_cols.get("sodium"))),
                protein=_num(row.get(resolved_cols.get("protein"))),
                fat=_num(row.get(resolved_cols.get("fat"))),
                carbs=_num(row.get(resolved_cols.get("carbs"))),
                fiber=_num(row.get(resolved_cols.get("fiber"))),
                cholesterol=_num(row.get(resolved_cols.get("cholesterol"))),
            )
            session.add(meal)
        session.commit()
        print(f"Imported {len(df)} meals from {csv_path}")
    finally:
        session.close()


def _num(val):
    try:
        if pd.isna(val):
            return None
        return float(val)
    except Exception:
        return None


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/load_csv.py <path_to_csv>")
        sys.exit(1)
    load_csv(sys.argv[1])

