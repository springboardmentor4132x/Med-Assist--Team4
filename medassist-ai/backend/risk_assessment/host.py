"""The ONLY place Module 4 touches the host application's shared code.
Point these imports at your repository's equivalents; nothing else in risk_assessment/ needs to change."""
from app.database import Base, get_db                       # SQLAlchemy declarative Base; request-scoped Session dependency
from app.deps import get_current_user                       # FastAPI dependency -> object with .id (int) and .role ("patient", ...)
from app.models import SymptomAssessment as SymptomAssessmentRow  # Module 2's table (read-only here)

__all__ = ["Base", "get_db", "get_current_user", "SymptomAssessmentRow"]
