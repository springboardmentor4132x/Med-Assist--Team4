from dataclasses import dataclass, field


import re


def norm(name: str) -> str:
    """Lowercase; any run of non-alphanumerics becomes one underscore ('Chest-pain!' -> 'chest_pain')."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


@dataclass(frozen=True)
class Symptom:
    name: str
    intensity: int | None = None       # 1-10; None = not reported (never treated as "none")
    duration_days: int | None = None


@dataclass(frozen=True)
class SymptomAssessment:
    id: str
    user_id: int
    symptoms: tuple[Symptom, ...]


@dataclass(frozen=True)
class HistoryItem:
    name: str
    category: str
    status: str


SCORE_PROBABILITY = "probability"                    # items hold a 0-1 probability/confidence
SCORE_SVM_DECISION = "svm_decision_function"         # items hold raw SVM decision scores: NOT probabilities


@dataclass(frozen=True)
class Prediction:
    prediction_id: str
    symptom_assessment_id: str
    items: tuple[tuple[str, float], ...]        # (disease, value), best first. What `value` means is given by score_kind.
    model_version: str | None = None
    is_fixture: bool = False
    score_kind: str = SCORE_PROBABILITY
    used_symptoms: tuple[str, ...] = ()         # symptoms the model actually received
    ignored_symptoms: tuple[str, ...] = ()      # symptoms the model does not know (not used)


@dataclass(frozen=True)
class PredictionResult:
    status: str                      # available | unavailable | invalid | mismatched
    prediction: Prediction | None = None
    error: str | None = None


@dataclass
class Assessment:
    severity_level: str
    severity_basis: list[str]
    risk_score: int | None
    risk_category: str
    emergency_flag: bool
    emergency_reasons: list[dict]
    contributing: list[dict]
    unavailable: list[dict]
    explanation: str
    guidance: list[str]
    prediction_status: str
    prediction_summary: dict | None
    assessment_status: str
    methodology_version: str = ""
    extra: dict = field(default_factory=dict)


def sanitize(symptoms) -> tuple[Symptom, ...]:
    """Drop nameless entries; treat out-of-range intensity (not 1-10) or negative duration as NOT REPORTED."""
    out = []
    for s in symptoms:
        if not norm(s.name):
            continue
        i = s.intensity if isinstance(s.intensity, int) and not isinstance(s.intensity, bool) and 1 <= s.intensity <= 10 else None
        d = s.duration_days if isinstance(s.duration_days, int) and not isinstance(s.duration_days, bool) and s.duration_days >= 0 else None
        out.append(Symptom(s.name, i, d))
    return tuple(out)


def dedupe(symptoms) -> tuple[Symptom, ...]:
    """One entry per symptom name (highest known intensity and longest duration win) so repeats don't inflate the count."""
    best: dict[str, Symptom] = {}
    for s in symptoms:
        k = norm(s.name); b = best.get(k)
        if b is None:
            best[k] = s
        else:
            pick = lambda x, y: y if x is None else x if y is None else max(x, y)
            best[k] = Symptom(b.name, pick(b.intensity, s.intensity), pick(b.duration_days, s.duration_days))
    return tuple(best.values())
