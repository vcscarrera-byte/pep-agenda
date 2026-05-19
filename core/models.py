from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ExtractionStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    PARTIAL = "partial"
    ERROR = "error"


class Patient(BaseModel):
    """Patient record extracted from PEP Oncologia D'Or (simplified v2)."""

    paciente_id: str  # Tasy numeric ID (e.g. "642877")
    prontuario: Optional[str] = None
    uuid: Optional[str] = None

    # Core fields
    nome: str
    telefone_celular: Optional[str] = None
    email: Optional[str] = None

    # PDF da última consulta
    pdf_path: Optional[str] = None
    pdf_downloaded_at: Optional[datetime] = None
    data_consulta_pdf: Optional[str] = None  # DD/MM/YYYY from the consultation row
    data_ultima_consulta: Optional[str] = None  # DD/MM/YYYY refreshed from PEP (non-contact)

    # Extraction metadata
    extracted_at: datetime = Field(default_factory=datetime.now)
    extraction_status: ExtractionStatus = ExtractionStatus.SUCCESS
    extraction_notes: Optional[str] = None


class ExtractionRun(BaseModel):
    """Metadata for a single extraction session."""

    id: Optional[int] = None
    started_at: datetime = Field(default_factory=datetime.now)
    finished_at: Optional[datetime] = None
    total_patients: int = 0
    success_count: int = 0
    error_count: int = 0
    status: str = "running"
