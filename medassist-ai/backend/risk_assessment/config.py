"""Module 4 configuration.

EVERY number in this file is a PROTOTYPE PLACEHOLDER. Weights, thresholds and emergency rules have NOT been clinically
validated or medically reviewed. Change them here (and bump METHODOLOGY_VERSION); no engine code needs to change.
"""
METHODOLOGY_VERSION = "proto-0.1.0"
VALIDATION_STATUS = ("Prototype: weights, thresholds and emergency rules are placeholders and have not been clinically "
                     "validated or medically reviewed.")

# Illustrative ranges from the project document (not clinically validated). CRITICAL == "Very High".
THRESHOLDS = (("LOW", 0, 30), ("MODERATE", 31, 60), ("HIGH", 61, 80), ("CRITICAL", 81, 100))

# Severity rules (symptom intensity is a 1-10 self-report)
INTENSITY_SEVERE_MIN = 7
INTENSITY_MODERATE_MIN = 4
MANY_SYMPTOMS = 5            # this many symptoms together lifts MILD to MODERATE
HISTORY_UPGRADES_MILD = True  # an active chronic condition lifts MILD to MODERATE

# Score factors: weight (relative importance). Weights of unavailable factors are dropped and the rest re-normalised.
WEIGHTS = {"symptom_severity": 40, "symptom_count": 15, "duration": 15, "medical_history": 30}
REQUIRED_FACTORS = ("symptom_severity",)  # no score without these: history alone must not produce a symptom risk score
MIN_AVAILABLE_WEIGHT = 40     # below this share of total weight no score is produced (assessment is "incomplete")
SEVERITY_VALUE = {"MILD": 0.25, "MODERATE": 0.6, "SEVERE": 1.0}
COUNT_CAP = 8                 # 8+ symptoms = full value
DURATION_STEPS = ((2, 0.1), (7, 0.3), (14, 0.6))  # (<= days, value); longer than the last step = 1.0
HISTORY_ACTIVE_CHRONIC = 0.4  # per active chronic condition
HISTORY_ACTIVE_OTHER = 0.2    # per other active condition (allergies/immunizations excluded); total capped at 1.0

FACTORS = {
    "symptom_severity": ("Symptom severity", "Higher reported intensity indicates greater potential seriousness."),
    "symptom_count": ("Number of symptoms", "Several simultaneous symptoms can indicate a wider problem."),
    "duration": ("Symptom duration", "Symptoms that persist for longer are less likely to be short-lived."),
    "medical_history": ("Active medical history", "Existing active conditions can raise the impact of new symptoms."),
}

# Emergency warning rules. Independent of the ML prediction. mode "always": any report triggers.
# mode "intensity": triggers at intensity >= INTENSITY_SEVERE_MIN, or when intensity was NOT reported (conservative).
# Starting list taken from the project brief; NOT an exhaustive triage protocol and NOT yet medically reviewed.
EMERGENCY_RULES = (
    {"id": "severe_breathing_difficulty", "label": "Severe difficulty breathing", "mode": "intensity",
     "symptoms": ("difficulty_breathing", "shortness_of_breath", "trouble_breathing")},
    {"id": "severe_chest_pain", "label": "Severe chest pain", "mode": "intensity", "symptoms": ("chest_pain",)},
    {"id": "loss_of_consciousness", "label": "Loss of consciousness", "mode": "always",
     "symptoms": ("loss_of_consciousness", "unconsciousness", "fainting")},
    {"id": "stroke_warning_signs", "label": "Sudden facial drooping or difficulty speaking", "mode": "always",
     "symptoms": ("facial_drooping", "difficulty_speaking", "slurred_speech")},
    {"id": "uncontrolled_bleeding", "label": "Severe uncontrolled bleeding", "mode": "always",
     "symptoms": ("severe_bleeding", "uncontrolled_bleeding")},
)

DISCLAIMER = ("This is an automated, preliminary estimate, not a diagnosis. It cannot replace a qualified healthcare professional.")


def _validate() -> None:
    assert THRESHOLDS[0][1] == 0 and THRESHOLDS[-1][2] == 100
    assert all(THRESHOLDS[i][2] + 1 == THRESHOLDS[i + 1][1] for i in range(len(THRESHOLDS) - 1)), "thresholds must be contiguous"
    assert set(WEIGHTS) == set(FACTORS)


_validate()
