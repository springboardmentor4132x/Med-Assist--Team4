"""Rule-based Treatment Recommendation Engine (Module 5).

Combines:
- Module 4 Risk Assessment (emergency_flag, risk_category, severity_level, risk_score)
- Module 3 Prediction Summary embedded in Module 4 (top SVM decision scores, prediction_status)
- Module 1 Active Medical History (chronic conditions, allergies)

Safety Rules:
1. Emergency / Critical risk overrides normal condition guidance and directs immediate medical care.
2. Raw SVM decision scores are treated strictly as ranking values, never probabilities or confirmed diagnoses.
3. Low-margin or unavailable predictions trigger explicit uncertainty communication.
4. No medication prescriptions or dosages are ever generated.
"""

from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.orm import Session

from .knowledge_base import DISEASE_TO_GROUP
from .models import RecommendationKnowledgeBase

ENGINE_VERSION = "m5-1.0.0"

MEDICAL_DISCLAIMER = (
    "Preliminary educational guidance only. MedAssist AI does not diagnose medical conditions or prescribe "
    "medications. Always consult a qualified healthcare professional for medical evaluation and treatment."
)

# Thresholds on raw LinearSVC decision_function scores for flagging high ranking uncertainty
MIN_TOP_DECISION_SCORE = 0.25
MIN_TOP_MARGIN = 0.20


@dataclass
class EngineOutput:
    primary_condition: str | None
    condition_group: str
    prediction_uncertain: bool
    uncertainty_note: str | None
    emergency_priority: bool
    top_predictions: list[dict]
    structured: dict
    matched_kb_ids: list[int]


def _evaluate_prediction_uncertainty(risk_row) -> tuple[str | None, str, bool, str | None, list[dict]]:
    """Inspect Module 3's output stored inside RiskAssessment without treating SVM scores as probabilities."""
    summary = risk_row.prediction_summary or {}
    top = summary.get("top") if isinstance(summary, dict) else None
    top_list = top if isinstance(top, list) else []

    if risk_row.prediction_status != "available" or not top_list:
        return (
            None,
            "general_preliminary",
            True,
            "No validated disease prediction was available for this assessment. General preliminary care and "
            "professional medical evaluation are recommended.",
            [],
        )

    top_entry = top_list[0]
    primary_disease = str(top_entry.get("disease", "")).strip() or None
    score_type = summary.get("score_type", "svm_decision_function")

    # Determine uncertainty from raw SVM decision scores (or probability if another model is ever plugged in)
    uncertain = False
    reason_parts = []

    if score_type == "svm_decision_function":
        s1 = top_entry.get("score")
        s2 = top_list[1].get("score") if len(top_list) > 1 else None
        if isinstance(s1, (int, float)) and s1 < MIN_TOP_DECISION_SCORE:
            uncertain = True
            reason_parts.append("the model's top ranking score is weak")
        if isinstance(s1, (int, float)) and isinstance(s2, (int, float)) and (s1 - s2) < MIN_TOP_MARGIN:
            uncertain = True
            reason_parts.append("multiple conditions scored very closely")
    else:
        c1 = top_entry.get("confidence")
        if isinstance(c1, (int, float)) and c1 < 0.60:
            uncertain = True
            reason_parts.append("model confidence is below 60%")

    norm_key = primary_disease.lower() if primary_disease else ""
    mapped_group = DISEASE_TO_GROUP.get(norm_key, "general_preliminary")

    if mapped_group == "general_preliminary" and primary_disease:
        uncertain = True
        reason_parts.append(
            f"'{primary_disease}' does not have a dedicated condition-specific care protocol in this prototype"
        )

    if uncertain:
        detail = f" ({'; '.join(reason_parts)})" if reason_parts else ""
        note = (
            f"Prediction uncertainty notice: The ML model ranked '{primary_disease}' highest{detail}. "
            "Model scores are ranking indicators from an educational dataset—not a confirmed diagnosis. "
            "Please consult a qualified healthcare professional for accurate evaluation."
        )
    else:
        note = (
            f"Preliminary association: '{primary_disease}' was the highest-ranked pattern in the educational ML model. "
            "This is not a medical diagnosis; use the guidance below alongside professional medical advice."
        )

    return primary_disease, mapped_group, uncertain, note, top_list


def _fetch_kb_items(db: Session, condition_names: list[str]) -> list[RecommendationKnowledgeBase]:
    q = (
        select(RecommendationKnowledgeBase)
        .where(
            RecommendationKnowledgeBase.is_active.is_(True),
            RecommendationKnowledgeBase.condition_name.in_(condition_names),
        )
        .order_by(RecommendationKnowledgeBase.recommendation_id.asc())
    )
    return list(db.execute(q).scalars().all())


def generate(db: Session, risk_row, active_history: list[dict]) -> EngineOutput:
    """Build categorized, non-redundant recommendations from Module 3 + Module 4 + Module 1 history."""
    is_emergency = bool(risk_row.emergency_flag) or risk_row.risk_category == "CRITICAL"

    if is_emergency:
        kb_items = _fetch_kb_items(db, ["emergency"])
        healthcare = []
        follow_up = []
        matched_ids = []
        for item in kb_items:
            matched_ids.append(item.recommendation_id)
            entry = {
                "recommendation_id": item.recommendation_id,
                "category": item.recommendation_type,
                "sub_category": item.lifestyle_category,
                "text": item.recommendation_text,
                "source": item.source,
            }
            if item.recommendation_type == "healthcare":
                healthcare.append(entry)
            elif item.recommendation_type == "follow_up":
                follow_up.append(entry)

        return EngineOutput(
            primary_condition=None,
            condition_group="emergency",
            prediction_uncertain=True,
            uncertainty_note="Emergency or critical risk indicators took priority over automated disease prediction.",
            emergency_priority=True,
            top_predictions=[],
            structured={
                "healthcare_recommendations": healthcare,
                "preventive_care": [],
                "lifestyle_advice": [],
                "follow_up_guidance": follow_up,
            },
            matched_kb_ids=matched_ids,
        )

    primary_disease, group, uncertain, uncertainty_note, top_list = _evaluate_prediction_uncertainty(risk_row)

    risk_cat = (risk_row.risk_category or "UNKNOWN").upper()
    followup_key = {
        "LOW": "followup_low",
        "MODERATE": "followup_moderate",
        "HIGH": "followup_high",
        "CRITICAL": "followup_high",
    }.get(risk_cat, "followup_unknown")

    # Query condition-specific + general baseline + risk-appropriate follow-up
    target_conditions = list(dict.fromkeys([group, "general_preliminary", followup_key]))
    kb_items = _fetch_kb_items(db, target_conditions)

    healthcare, preventive, lifestyle, follow_up = [], [], [], []
    seen_texts: set[str] = set()
    matched_ids: list[int] = []

    # Prioritize condition-specific entries before general fallback entries
    ordered_items = sorted(
        kb_items,
        key=lambda x: (0 if x.condition_name == group else 1, x.recommendation_id),
    )

    for item in ordered_items:
        if item.recommendation_text in seen_texts:
            continue
        seen_texts.add(item.recommendation_text)
        matched_ids.append(item.recommendation_id)

        entry = {
            "recommendation_id": item.recommendation_id,
            "category": item.recommendation_type,
            "sub_category": item.lifestyle_category,
            "text": item.recommendation_text,
            "source": item.source,
        }

        if item.recommendation_type == "healthcare":
            healthcare.append(entry)
        elif item.recommendation_type == "preventive_care":
            preventive.append(entry)
        elif item.recommendation_type == "lifestyle":
            lifestyle.append(entry)
        elif item.recommendation_type == "follow_up":
            follow_up.append(entry)

    # Contextual personalization from Module 1 active medical history (without prescribing)
    chronic_or_active = [
        h for h in active_history if h.get("status") in ("active", "chronic")
    ]
    if chronic_or_active:
        titles = ", ".join(h["title"] for h in chronic_or_active[:3])
        follow_up.insert(
            0,
            {
                "recommendation_id": None,
                "category": "follow_up",
                "sub_category": None,
                "text": (
                    f"Because you have active/chronic medical records on file ({titles}), inform your healthcare "
                    "provider about these existing conditions when discussing new symptoms."
                ),
                "source": "MedAssist AI Medical History Integration",
            },
        )

    return EngineOutput(
        primary_condition=primary_disease,
        condition_group=group,
        prediction_uncertain=uncertain,
        uncertainty_note=uncertainty_note,
        emergency_priority=False,
        top_predictions=top_list,
        structured={
            "healthcare_recommendations": healthcare,
            "preventive_care": preventive,
            "lifestyle_advice": lifestyle,
            "follow_up_guidance": follow_up,
        },
        matched_kb_ids=matched_ids,
    )