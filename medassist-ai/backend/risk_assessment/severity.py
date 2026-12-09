from dataclasses import dataclass
from . import config


@dataclass
class Severity:
    level: str   # MILD | MODERATE | SEVERE | UNKNOWN
    basis: list[str]


def evaluate(symptoms, history) -> Severity:
    if not symptoms:
        return Severity("UNKNOWN", ["No symptoms were reported."])
    known = [s.intensity for s in symptoms if s.intensity is not None]
    if not known:
        return Severity("UNKNOWN", ["Symptom intensity was not reported, so severity cannot be assessed."])
    top = max(known)
    basis = [f"Highest reported intensity was {top}/10."]
    level = "SEVERE" if top >= config.INTENSITY_SEVERE_MIN else "MODERATE" if top >= config.INTENSITY_MODERATE_MIN else "MILD"
    if level == "MILD" and len(symptoms) >= config.MANY_SYMPTOMS:
        level = "MODERATE"; basis.append(f"{len(symptoms)} symptoms were reported together.")
    if level == "MILD" and config.HISTORY_UPGRADES_MILD and any(h.category == "chronic" and h.status == "active" for h in history or []):
        level = "MODERATE"; basis.append("An active chronic condition is on record.")
    return Severity(level, basis)
