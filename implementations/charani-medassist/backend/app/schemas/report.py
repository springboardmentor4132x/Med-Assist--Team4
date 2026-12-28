from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ReportOut(BaseModel):
    id: int
    patient_id: int
    title: str
    summary: Optional[str] = None
    report_data: Optional[str] = None
    generated_at: datetime

    model_config = {"from_attributes": True}
