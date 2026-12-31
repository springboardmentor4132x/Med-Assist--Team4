"""Emergency detection. Deliberately takes ONLY symptoms: independent of any prediction, history or score."""
from . import config
from .types import Symptom, norm, sanitize


def detect(symptoms: tuple[Symptom, ...]) -> tuple[bool, list[dict]]:
    reasons = []
    for s in sanitize(symptoms):   # self-protecting: never trusts the caller to have cleaned intensity values
        n = norm(s.name)
        for rule in config.EMERGENCY_RULES:
            # whole-word match, so "severe_chest_pain" still matches "chest_pain". Deliberately conservative: also matches
            # phrases like "no chest pain" (a false alarm is safer than a miss; symptom lists should not contain negations).
            if not any(f"_{k}_" in f"_{n}_" for k in rule["symptoms"]):
                continue
            if rule["mode"] == "always":
                basis = "This symptom is on the emergency warning list."
            elif s.intensity is None:
                basis = "Intensity was not reported; treated as possibly severe for safety."
            elif s.intensity >= config.INTENSITY_SEVERE_MIN:
                basis = f"Reported intensity {s.intensity}/10 is severe."
            else:
                continue
            reasons.append({"rule_id": rule["id"], "label": rule["label"], "symptom": n, "basis": basis})
    return bool(reasons), reasons
