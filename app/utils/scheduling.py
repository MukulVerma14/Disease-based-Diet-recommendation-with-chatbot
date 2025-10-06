from __future__ import annotations

from datetime import timedelta


def next_report_interval_minutes(disease: str) -> int:
    key = (disease or "").lower()
    if "diabetes" in key:
        return int(timedelta(hours=4).total_seconds() // 60)  # after meals
    if "hypertension" in key:
        return int(timedelta(days=1).total_seconds() // 60)
    if "thyroid" in key:
        return int(timedelta(days=7).total_seconds() // 60)
    if "obesity" in key:
        return int(timedelta(days=7).total_seconds() // 60)
    return int(timedelta(days=7).total_seconds() // 60)

