"""Curated preliminary guidance knowledge base.

Safety & Scope Policy:
- Contains ONLY general, non-prescriptive educational guidance (no medication names, dosages, or clinical diagnosis).
- Covers verified broad condition groups (respiratory, gastrointestinal, febrile/infectious, cardiometabolic,
  musculoskeletal, dermatological/allergic) plus general/uncertain/emergency safety fallbacks.
- Does NOT claim condition-specific clinical curation for all 41 dataset labels; unmapped labels safely use
  the general preliminary care profile with an explicit uncertainty notice.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import RecommendationKnowledgeBase

# Maps cleaned SVM disease labels (lowercase) to verified guidance categories.
# Conditions not listed here intentionally fall back to "general_preliminary".
DISEASE_TO_GROUP: dict[str, str] = {
    # Respiratory
    "common cold": "respiratory",
    "bronchial asthma": "respiratory",
    "pneumonia": "respiratory",
    "tuberculosis": "respiratory",
    # Gastrointestinal / Hepatic
    "gerd": "gastrointestinal",
    "gastroenteritis": "gastrointestinal",
    "peptic ulcer diseae": "gastrointestinal",
    "chronic cholestasis": "gastrointestinal",
    "jaundice": "gastrointestinal",
    "hepatitis a": "gastrointestinal",
    "hepatitis b": "gastrointestinal",
    "hepatitis c": "gastrointestinal",
    "hepatitis d": "gastrointestinal",
    "hepatitis e": "gastrointestinal",
    "alcoholic hepatitis": "gastrointestinal",
    # Febrile / Vector-borne / Systemic Infection
    "dengue": "febrile_infectious",
    "malaria": "febrile_infectious",
    "typhoid": "febrile_infectious",
    "chicken pox": "febrile_infectious",
    # Cardiometabolic / Endocrine
    "hypertension": "cardiometabolic",
    "diabetes": "cardiometabolic",
    "hypoglycemia": "cardiometabolic",
    "hypothyroidism": "cardiometabolic",
    "hyperthyroidism": "cardiometabolic",
    # Musculoskeletal / Neurological
    "arthritis": "musculoskeletal",
    "osteoarthristis": "musculoskeletal",
    "cervical spondylosis": "musculoskeletal",
    "migraine": "neurological_headache",
    "(vertigo) paroymsal positional vertigo": "neurological_headache",
    # Dermatological / Allergic
    "allergy": "dermatological_allergic",
    "fungal infection": "dermatological_allergic",
    "acne": "dermatological_allergic",
    "psoriasis": "dermatological_allergic",
    "impetigo": "dermatological_allergic",
    "drug reaction": "dermatological_allergic",
    # Urinary
    "urinary tract infection": "urinary",
}

SEED_ENTRIES: list[dict] = [
    # --- EMERGENCY ---
    {
        "condition_name": "emergency",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Seek immediate emergency medical evaluation or contact local emergency services. Do not attempt to self-manage potential emergency symptoms.",
        "source": "WHO / CDC Emergency Warning Signs Guidance",
    },
    {
        "condition_name": "emergency",
        "recommendation_type": "follow_up",
        "lifestyle_category": None,
        "recommendation_text": "Have someone stay with you or assist you in reaching the nearest urgent care or emergency department right away.",
        "source": "CDC / MedlinePlus Emergency Care Guidance",
    },

    # --- RESPIRATORY ---
    {
        "condition_name": "respiratory",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Monitor breathing comfort, cough frequency, and body temperature regularly.",
        "source": "CDC Respiratory Illnesses Guidance",
    },
    {
        "condition_name": "respiratory",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Maintain adequate fluid intake with water or warm clear liquids to help keep airways hydrated.",
        "source": "NHS / MedlinePlus Respiratory Self-Care Guidance",
    },
    {
        "condition_name": "respiratory",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Avoid exposure to tobacco smoke, dust, strong fumes, and other airborne irritants.",
        "source": "WHO / CDC Respiratory Health Guidance",
    },
    {
        "condition_name": "respiratory",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Practice frequent handwashing and cover coughs or sneezes to reduce respiratory transmission.",
        "source": "CDC Hygiene & Respiratory Prevention Guidelines",
    },
    {
        "condition_name": "respiratory",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Ensure indoor living spaces are well ventilated and discuss routine respiratory vaccinations with a clinician.",
        "source": "WHO / CDC Preventive Care Guidance",
    },
    {
        "condition_name": "respiratory",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "sleep",
        "recommendation_text": "Prioritize restful sleep and avoid strenuous exertion while respiratory symptoms are active.",
        "source": "NHS General Recovery Guidance",
    },
    {
        "condition_name": "respiratory",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "diet",
        "recommendation_text": "Consume warm, easily digestible meals alongside regular hydration throughout the day.",
        "source": "MedlinePlus Patient Education",
    },

    # --- GASTROINTESTINAL ---
    {
        "condition_name": "gastrointestinal",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Take small, frequent sips of water or oral rehydration fluids to prevent dehydration.",
        "source": "WHO / CDC Diarrheal & GI Care Guidance",
    },
    {
        "condition_name": "gastrointestinal",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Avoid alcohol, very spicy, greasy, or heavily acidic foods until digestive symptoms settle.",
        "source": "NHS / MedlinePlus Digestive Health Guidance",
    },
    {
        "condition_name": "gastrointestinal",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Wash hands thoroughly with soap and water before preparing or eating food and after using the restroom.",
        "source": "WHO Five Keys to Safer Food",
    },
    {
        "condition_name": "gastrointestinal",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "diet",
        "recommendation_text": "Eat smaller, bland meals (such as rice, toast, bananas, or clear broths) as appetite returns.",
        "source": "MedlinePlus Bland Diet Guidance",
    },
    {
        "condition_name": "gastrointestinal",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "sleep",
        "recommendation_text": "Allow adequate physical rest and avoid lying flat immediately after meals if reflux symptoms occur.",
        "source": "NHS Acid Reflux & GI Guidance",
    },

    # --- FEBRILE / INFECTIOUS ---
    {
        "condition_name": "febrile_infectious",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Keep a written log of temperature readings, fluid intake, and any new symptoms to share with a doctor.",
        "source": "CDC Fever & Symptom Monitoring Guidance",
    },
    {
        "condition_name": "febrile_infectious",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Drink plenty of fluids (water, oral rehydration solution, clear soups) to replace fluids lost during fever.",
        "source": "WHO / NHS Fever Care Guidance",
    },
    {
        "condition_name": "febrile_infectious",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Use mosquito protection (repellents, screens, nets) and eliminate standing water if vector-borne illness is possible.",
        "source": "WHO / CDC Vector-Borne Disease Prevention",
    },
    {
        "condition_name": "febrile_infectious",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "sleep",
        "recommendation_text": "Rest in a cool, comfortable, well-ventilated room and wear light, breathable clothing.",
        "source": "NHS Fever Comfort Guidance",
    },

    # --- CARDIOMETABOLIC ---
    {
        "condition_name": "cardiometabolic",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Schedule a consultation with a qualified healthcare provider to review vital signs, blood pressure, or metabolic markers.",
        "source": "WHO / CDC Chronic Condition Guidance",
    },
    {
        "condition_name": "cardiometabolic",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Attend regular preventive health screenings and keep an updated record of blood pressure or glucose checks.",
        "source": "CDC Preventive Care Recommendations",
    },
    {
        "condition_name": "cardiometabolic",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Avoid tobacco use and limit alcohol intake to support long-term cardiovascular and metabolic health.",
        "source": "WHO Noncommunicable Disease Prevention",
    },
    {
        "condition_name": "cardiometabolic",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "diet",
        "recommendation_text": "Follow a balanced eating pattern rich in vegetables, whole grains, lean proteins, and reduced sodium and added sugars.",
        "source": "WHO Healthy Diet Guidelines",
    },
    {
        "condition_name": "cardiometabolic",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "physical_activity",
        "recommendation_text": "Engage in regular, moderate physical activity cleared by a healthcare professional and break up prolonged sitting.",
        "source": "WHO Physical Activity Guidelines",
    },

    # --- MUSCULOSKELETAL ---
    {
        "condition_name": "musculoskeletal",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Avoid heavy lifting or repetitive movements that aggravate joint, neck, or back discomfort.",
        "source": "NHS Musculoskeletal Self-Care Guidance",
    },
    {
        "condition_name": "musculoskeletal",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Maintain ergonomic posture during desk work and gradually warm up before physical activity.",
        "source": "MedlinePlus Ergonomics & Joint Health",
    },
    {
        "condition_name": "musculoskeletal",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "physical_activity",
        "recommendation_text": "Incorporate gentle, low-impact mobility or stretching exercises as tolerated without forcing painful movements.",
        "source": "CDC Arthritis & Mobility Guidance",
    },

    # --- NEUROLOGICAL / HEADACHE ---
    {
        "condition_name": "neurological_headache",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Rest in a quiet, dimly lit room, stay hydrated, and track potential triggers such as missed meals or screen strain.",
        "source": "NHS / MedlinePlus Headache & Vertigo Guidance",
    },
    {
        "condition_name": "neurological_headache",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Change positions slowly (especially when standing up from bed) if dizziness or balance symptoms are present.",
        "source": "MedlinePlus Dizziness Safety Guidance",
    },
    {
        "condition_name": "neurological_headache",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "sleep",
        "recommendation_text": "Keep consistent sleep and wake times and avoid excessive caffeine or late-night screen exposure.",
        "source": "CDC Sleep Hygiene Guidance",
    },

    # --- DERMATOLOGICAL / ALLERGIC ---
    {
        "condition_name": "dermatological_allergic",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Keep affected skin clean and dry, avoid scratching, and discontinue any suspected new cosmetic or topical irritant.",
        "source": "NHS / MedlinePlus Skin & Allergy Care",
    },
    {
        "condition_name": "dermatological_allergic",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Identify and avoid known environmental or food allergens and wear loose, breathable cotton clothing.",
        "source": "CDC / MedlinePlus Allergy Prevention",
    },
    {
        "condition_name": "dermatological_allergic",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "wellness",
        "recommendation_text": "Maintain gentle personal hygiene with mild, fragrance-free cleansers and avoid sharing towels.",
        "source": "CDC Skin Hygiene Guidance",
    },

    # --- URINARY ---
    {
        "condition_name": "urinary",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Increase daily water intake to help flush the urinary tract and consult a healthcare professional for proper testing.",
        "source": "NHS / CDC Urinary Tract Health Guidance",
    },
    {
        "condition_name": "urinary",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Do not delay urination when needed and maintain good personal hygiene practices.",
        "source": "MedlinePlus Urinary Health Guidance",
    },

    # --- GENERAL PRELIMINARY (Fallback & Baseline Wellness) ---
    {
        "condition_name": "general_preliminary",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Track how your symptoms change over time (severity, frequency, and duration) to share accurately with a doctor.",
        "source": "MedlinePlus Preparing for Your Doctor Appointment",
    },
    {
        "condition_name": "general_preliminary",
        "recommendation_type": "healthcare",
        "lifestyle_category": None,
        "recommendation_text": "Maintain steady hydration with clean drinking water and avoid self-medicating without professional advice.",
        "source": "WHO General Health Guidance",
    },
    {
        "condition_name": "general_preliminary",
        "recommendation_type": "preventive_care",
        "lifestyle_category": None,
        "recommendation_text": "Schedule routine health check-ups and keep your personal medical history and allergy records up to date.",
        "source": "CDC Preventive Health Guidance",
    },
    {
        "condition_name": "general_preliminary",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "diet",
        "recommendation_text": "Eat a balanced diet including fresh fruits, vegetables, adequate water, and minimal ultra-processed foods.",
        "source": "WHO Healthy Diet Fact Sheet",
    },
    {
        "condition_name": "general_preliminary",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "physical_activity",
        "recommendation_text": "Maintain gentle, appropriate movement when feeling well, while avoiding prolonged inactivity.",
        "source": "WHO Physical Activity Guidelines",
    },
    {
        "condition_name": "general_preliminary",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "sleep",
        "recommendation_text": "Aim for 7–9 hours of regular, uninterrupted sleep to support immune and physical recovery.",
        "source": "CDC Sleep and Health Guidance",
    },
    {
        "condition_name": "general_preliminary",
        "recommendation_type": "lifestyle",
        "lifestyle_category": "wellness",
        "recommendation_text": "Maintain good personal hygiene and monitor for any new or worsening symptoms.",
        "source": "CDC Healthy Habits Guidance",
    },

    # --- RISK-LEVEL FOLLOW-UP GUIDANCE ---
    {
        "condition_name": "followup_low",
        "recommendation_type": "follow_up",
        "lifestyle_category": None,
        "recommendation_text": "Continue monitoring your symptoms at home for the next 24–48 hours and maintain supportive self-care.",
        "source": "NHS / MedlinePlus Symptom Triage Guidance",
    },
    {
        "condition_name": "followup_low",
        "recommendation_type": "follow_up",
        "lifestyle_category": None,
        "recommendation_text": "Consult a healthcare professional if symptoms persist beyond a few days or begin to worsen.",
        "source": "MedlinePlus Patient Guidance",
    },
    {
        "condition_name": "followup_moderate",
        "recommendation_type": "follow_up",
        "lifestyle_category": None,
        "recommendation_text": "Schedule an appointment with a qualified doctor or clinic within the next 1–3 days for proper clinical evaluation.",
        "source": "NHS / MedlinePlus Outpatient Care Guidance",
    },
    {
        "condition_name": "followup_moderate",
        "recommendation_type": "follow_up",
        "lifestyle_category": None,
        "recommendation_text": "Bring a record of your reported symptoms, duration, and active medical history to your appointment.",
        "source": "MedlinePlus Doctor Visit Checklist",
    },
    {
        "condition_name": "followup_high",
        "recommendation_type": "follow_up",
        "lifestyle_category": None,
        "recommendation_text": "Seek prompt medical evaluation from a healthcare professional within 24 hours; do not rely solely on automated guidance.",
        "source": "WHO / CDC Clinical Escalation Guidance",
    },
    {
        "condition_name": "followup_high",
        "recommendation_type": "follow_up",
        "lifestyle_category": None,
        "recommendation_text": "If any severe warning signs develop (such as chest pain, trouble breathing, or confusion), seek emergency care immediately.",
        "source": "CDC Emergency Warning Signs Guidance",
    },
    {
        "condition_name": "followup_unknown",
        "recommendation_type": "follow_up",
        "lifestyle_category": None,
        "recommendation_text": "Complete your symptom intensity and duration details or consult a healthcare professional for an accurate in-person assessment.",
        "source": "MedAssist AI Clinical Safety Policy",
    },
]


def ensure_seeded(db: Session) -> None:
    """Idempotently populate the knowledge base if empty."""
    exists = db.execute(select(RecommendationKnowledgeBase.recommendation_id).limit(1)).first()
    if exists:
        return
    for entry in SEED_ENTRIES:
        db.add(RecommendationKnowledgeBase(**entry, is_active=True))
    db.commit()