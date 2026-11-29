"""
Standalone verification script for Module 3 Disease Prediction endpoint & service.
Run inside backend/ with:
    .\\venv\\Scripts\\python.exe test_prediction.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath("."))

from app.database import SessionLocal
from app.models import User
from app.routers.prediction_router import predict_disease
from app.schemas_prediction import PredictionRequest


def run_test():
    print("Testing Module 3 Disease Prediction (router + Module 2 context + Random Forest)...")
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.role == "patient").first() or db.query(User).first()
        if not user:
            print("No user found in database. Start the backend once to seed the default user.")
            return

        payload = PredictionRequest(
            fever=True,
            cough=True,
            fatigue=True,
            difficulty_breathing=True,
            blood_pressure="High",
            cholesterol_level="High",
        )

        result = predict_disease(payload=payload, user=user, db=db)

        assert len(result["predictions"]) == 3, "Expected Top-3 predictions"
        assert "confidence" in result and "disclaimer" in result

        print(f"User: {user.full_name} (role={user.role})")
        print(f"Algorithm: {result['algorithm']}")
        print("Top-3 Predictions:")
        for item in result["predictions"]:
            print(f"  #{item['rank']} {item['disease']} -> {item['probability'] * 100:.2f}%")
        print("Confidence:", result["confidence"])
        print("Patient Context Used:", result["patient_context_used"])
        print("\nVerification SUCCESSFUL!")
    finally:
        db.close()


if __name__ == "__main__":
    run_test()
