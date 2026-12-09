from . import config


def _factor_values(symptoms, severity_level, history):
    """Return ({key: value 0..1}, {key: reason unavailable})."""
    v, missing = {}, {}
    if severity_level in config.SEVERITY_VALUE:
        v["symptom_severity"] = config.SEVERITY_VALUE[severity_level]
    else:
        missing["symptom_severity"] = "Severity could not be assessed (intensity not reported)."
    if symptoms:
        v["symptom_count"] = min(len(symptoms), config.COUNT_CAP) / config.COUNT_CAP
    else:
        missing["symptom_count"] = "No symptoms were reported."
    days = [s.duration_days for s in symptoms if s.duration_days is not None]
    if days:
        d = max(days)
        v["duration"] = next((val for ub, val in config.DURATION_STEPS if d <= ub), 1.0)
    else:
        missing["duration"] = "Symptom duration was not reported."
    if history:
        total = sum((config.HISTORY_ACTIVE_CHRONIC if h.category == "chronic" else config.HISTORY_ACTIVE_OTHER)
                    for h in history if h.status == "active" and h.category not in ("allergy", "immunization"))
        v["medical_history"] = min(1.0, total)
    else:
        missing["medical_history"] = "No medical history on file; treated as unknown, not as healthy."
    return v, missing


def compute(symptoms, severity_level, history):
    """Weighted average over AVAILABLE factors only, scaled to 0-100. Returns (score|None, contributing, unavailable)."""
    values, missing = _factor_values(symptoms, severity_level, history)
    avail = sum(config.WEIGHTS[k] for k in values)
    unavailable = [{"key": k, "label": config.FACTORS[k][0], "reason": r} for k, r in missing.items()]
    if any(k not in values for k in config.REQUIRED_FACTORS) or avail == 0 or avail / sum(config.WEIGHTS.values()) * 100 < config.MIN_AVAILABLE_WEIGHT:
        return None, [], unavailable
    contributing = [{"key": k, "label": config.FACTORS[k][0], "weight": config.WEIGHTS[k], "value": round(val, 2),
                     "contribution": round(val * config.WEIGHTS[k] / avail * 100, 1), "rationale": config.FACTORS[k][1]}
                    for k, val in values.items()]
    contributing.sort(key=lambda f: -f["contribution"])
    score = int(sum(f["contribution"] for f in contributing) + 0.5)
    return max(0, min(100, score)), contributing, unavailable


def categorize(score: int | None) -> str:
    """Separate from scoring: maps a score to a category using config.THRESHOLDS."""
    if score is None:
        return "UNKNOWN"
    return next(name for name, lo, hi in config.THRESHOLDS if lo <= score <= hi)
