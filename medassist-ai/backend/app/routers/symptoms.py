import csv
import logging
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import SymptomAssessment, User
from ..schemas import SymptomAssessmentOut, SymptomOption, SymptomSubmit, SymptomSubmitResult
from ..symptom_catalog import SYMPTOMS, SYMPTOM_SET, label

log = logging.getLogger("medassist.symptoms")

router = APIRouter(prefix="/api/symptoms", tags=["Symptom Analysis"])

# Maps Module 2 catalog names to dataset column spellings so correlation works across both.
_CATALOG_TO_DATASET: dict[str, tuple[str, ...]] = {
    "fever": ("high_fever", "mild_fever"),
    "diarrhea": ("diarrhoea",),
    "shortness_of_breath": ("breathlessness",),
    "blurred_vision": ("blurred_and_distorted_vision",),
}

_DATASET_TO_CATALOG: dict[str, str] = {
    "high_fever": "fever",
    "mild_fever": "fever",
    "diarrhoea": "diarrhea",
    "breathlessness": "shortness_of_breath",
    "blurred_and_distorted_vision": "blurred_vision",
}


class CorrelatedSymptomOut(BaseModel):
    name: str
    label: str
    co_occurrence_pct: float
    matched_with: list[str]


class SymptomCorrelationResponse(BaseModel):
    selected_symptoms: list[str]
    correlated_symptoms: list[CorrelatedSymptomOut]
    source: str


def _clean_ds_token(raw: str) -> str:
    text = str(raw).strip().lower()
    if not text or text == "nan":
        return ""
    text = re.sub(r"\s*_\s*", "_", text)
    text = re.sub(r"\s+", "_", text)
    return _DATASET_TO_CATALOG.get(text, text)


@lru_cache(maxsize=1)
def _load_dataset_cooccurrence() -> tuple[dict[str, Counter[str]], Counter[str]]:
    """Build pairwise co-occurrence counts from datasets/DiseaseAndSymptoms.csv (cached once)."""
    pair_counts: dict[str, Counter[str]] = {s: Counter() for s in SYMPTOM_SET}
    single_counts: Counter[str] = Counter()

    # backend/app/routers/symptoms.py -> parents[3] is project root
    csv_path = Path(__file__).resolve().parents[3] / "datasets" / "DiseaseAndSymptoms.csv"
    if not csv_path.is_file():
        log.warning("Dataset not found at %s; symptom correlation will use database records only.", csv_path)
        return pair_counts, single_counts

    seen_rows: set[tuple[str, tuple[str, ...]]] = set()
    try:
        with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f)
            symptom_cols = [c for c in (reader.fieldnames or []) if c.strip().startswith("Symptom_")]
            for row in reader:
                disease = " ".join(str(row.get("Disease") or "").split())
                if not disease:
                    continue
                catalog_syms = sorted(
                    {
                        tok
                        for col in symptom_cols
                        if (tok := _clean_ds_token(row.get(col) or "")) in SYMPTOM_SET
                    }
                )
                if not catalog_syms:
                    continue
                sig = (disease, tuple(catalog_syms))
                if sig in seen_rows:
                    continue
                seen_rows.add(sig)

                for s in catalog_syms:
                    single_counts[s] += 1
                    for other in catalog_syms:
                        if other != s:
                            pair_counts[s][other] += 1
    except Exception as exc:
        log.warning("Could not parse dataset for symptom correlation: %s", exc)

    return pair_counts, single_counts


@router.get("", response_model=List[SymptomOption])
def list_symptoms(search: str = Query(default="", max_length=50), _: User = Depends(get_current_user)):
    """Supported symptoms; optional ?search=text filters them."""
    q = search.strip().lower().replace(" ", "_")
    return [{"name": s, "label": label(s)} for s in SYMPTOMS if q in s]


@router.get("/correlations", response_model=SymptomCorrelationResponse)
def get_symptom_correlations(
    selected: str = Query(default="", max_length=500, description="Comma-separated symptom names"),
    limit: int = Query(default=6, ge=1, le=15),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return symptoms most frequently co-occurring with the currently selected symptoms."""
    raw_tokens = [t.strip().lower().replace(" ", "_") for t in selected.split(",") if t.strip()]
    valid_selected = list(dict.fromkeys(t for t in raw_tokens if t in SYMPTOM_SET))

    if not valid_selected:
        return SymptomCorrelationResponse(
            selected_symptoms=[],
            correlated_symptoms=[],
            source="dataset+history",
        )

    ds_pairs, ds_singles = _load_dataset_cooccurrence()

    # Blend with historical SymptomAssessment submissions in the database
    db_pairs: dict[str, Counter[str]] = {s: Counter() for s in SYMPTOM_SET}
    db_singles: Counter[str] = Counter()
    past_lists = db.execute(select(SymptomAssessment.selected_symptoms)).scalars().all()
    for sym_list in past_lists:
        if not isinstance(sym_list, list):
            continue
        clean_row = sorted({str(s) for s in sym_list if str(s) in SYMPTOM_SET})
        for s in clean_row:
            db_singles[s] += 1
            for other in clean_row:
                if other != s:
                    db_pairs[s][other] += 1

    selected_set = set(valid_selected)
    candidate_scores: dict[str, list[tuple[str, float]]] = {}

    for sel in valid_selected:
        denom = ds_singles[sel] + db_singles[sel]
        if denom == 0:
            continue
        combined_counter = ds_pairs[sel] + db_pairs[sel]
        for cand, co_count in combined_counter.items():
            if cand in selected_set or co_count <= 0:
                continue
            pct = (co_count / denom) * 100.0
            candidate_scores.setdefault(cand, []).append((sel, pct))

    ranked: list[CorrelatedSymptomOut] = []
    for cand, matches in candidate_scores.items():
        # Rank by average co-occurrence across selected symptoms, boosted slightly when matched with multiple selected symptoms
        avg_pct = sum(p for _, p in matches) / len(valid_selected)
        matched_names = [m for m, _ in sorted(matches, key=lambda x: -x[1])]
        ranked.append(
            CorrelatedSymptomOut(
                name=cand,
                label=label(cand),
                co_occurrence_pct=round(min(100.0, avg_pct), 1),
                matched_with=matched_names,
            )
        )

    ranked.sort(key=lambda item: (-len(item.matched_with), -item.co_occurrence_pct, item.name))

    return SymptomCorrelationResponse(
        selected_symptoms=valid_selected,
        correlated_symptoms=ranked[:limit],
        source="DiseaseAndSymptoms dataset & assessment history",
    )


@router.post("/assessments", response_model=SymptomSubmitResult, status_code=status.HTTP_201_CREATED)
def submit_symptoms(data: SymptomSubmit, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Save a validated symptom selection for the logged-in user."""
    unique = list(dict.fromkeys(data.symptoms))  # removes duplicates, keeps the order
    removed = len(data.symptoms) - len(unique)

    assessment = SymptomAssessment(user_id=user.id, selected_symptoms=unique)
    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    message = "Symptoms saved."
    if removed:
        message += f" {removed} duplicate(s) removed."
    return SymptomSubmitResult(
        assessment=SymptomAssessmentOut.model_validate(assessment),
        duplicates_removed=removed,
        message=message,
    )


@router.get("/assessments", response_model=List[SymptomAssessmentOut])
def my_assessments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The logged-in user's own past assessments, newest first."""
    q = (
        select(SymptomAssessment)
        .where(SymptomAssessment.user_id == user.id)
        .order_by(SymptomAssessment.created_at.desc())
    )
    return db.execute(q).scalars().all()