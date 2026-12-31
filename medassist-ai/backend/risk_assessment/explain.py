from . import config

_GUIDE = {
    "LOW": "Monitor your symptoms and rest. See a healthcare professional if they persist or get worse.",
    "MODERATE": "Consider booking an appointment with a healthcare professional in the coming days.",
    "HIGH": "Contact a healthcare professional soon, ideally within a day.",
    "CRITICAL": "Seek urgent medical care today.",
    "UNKNOWN": "Add more detail (symptom intensity and duration) and run the assessment again.",
}


def build(severity, score, category, reasons, contributing, unavailable, pred_result):
    p = []
    if reasons:
        p.append("Your reported symptoms include possible warning signs: " + "; ".join(sorted({r["label"] for r in reasons}))
                 + ". This warning comes from a fixed safety checklist and is separate from the score below.")
    p.append(f"Symptom severity was assessed as {severity.level.lower()}. " + " ".join(severity.basis))
    if score is None:
        p.append("A risk score could not be calculated because there was not enough information. Missing: "
                 + "; ".join(u["label"].lower() for u in unavailable) + ".")
    else:
        top = ", ".join(f"{f['label'].lower()} ({f['contribution']:.0f} points)" for f in contributing[:2])
        p.append(f"The estimated risk score is {score}/100, which falls in the {category.lower()} range. Largest contributors: {top}.")
        if unavailable:
            p.append("Not included because the information was unavailable: " + "; ".join(u["label"].lower() for u in unavailable) + ".")
    st = pred_result.status
    if st == "available" and pred_result.prediction.score_kind != "probability":
        p.append("A disease-prediction model ranked conditions that its training data associates with your symptoms. The values are "
                 "raw model scores, not probabilities and not a diagnosis, and they were not used in the risk score.")
    elif st == "available":
        p.append("A disease-prediction result was received for reference. Its confidence is a model output, not your health risk, "
                 "and was not used in the score.")
    elif st == "unavailable":
        p.append("No disease-prediction result was included in this assessment.")
    else:
        p.append("A disease-prediction result was received but failed validation, so it was ignored.")
    p.append(f"Methodology {config.METHODOLOGY_VERSION} is a prototype and has not been clinically validated. " + config.DISCLAIMER)
    guidance = []
    if reasons:
        guidance.append("Seek immediate medical attention or call your local emergency number now.")
    guidance.append(_GUIDE[category])
    if not reasons:
        guidance.append("No emergency warning was triggered, but this does not mean there is no danger. "
                        "Seek care if you feel unwell or your symptoms change.")
    return " ".join(p), guidance
