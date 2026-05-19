from datetime import datetime
from typing import Optional

import pandas as pd
from sqlalchemy import select

from core.database import ClinicalDataDB, ExtractionRunDB, PatientDB, get_session_factory
from core.models import ExtractionRun, Patient


class PatientRepository:
    def __init__(self):
        self._session_factory = get_session_factory()

    def upsert_patient(self, patient: Patient) -> None:
        """Insert or update a patient by paciente_id."""
        with self._session_factory() as session:
            existing = session.execute(
                select(PatientDB).where(
                    PatientDB.paciente_id == patient.paciente_id
                )
            ).scalar_one_or_none()

            if existing:
                for field in [
                    "prontuario", "uuid", "nome", "telefone_celular", "email",
                    "pdf_path", "pdf_downloaded_at", "data_consulta_pdf",
                    "extracted_at", "extraction_status", "extraction_notes",
                ]:
                    value = getattr(patient, field)
                    if value is not None:
                        db_value = value.value if hasattr(value, "value") else value
                        setattr(existing, field, db_value)
            else:
                db_patient = PatientDB(
                    paciente_id=patient.paciente_id,
                    prontuario=patient.prontuario,
                    uuid=patient.uuid,
                    nome=patient.nome,
                    telefone_celular=patient.telefone_celular,
                    email=patient.email,
                    pdf_path=patient.pdf_path,
                    pdf_downloaded_at=patient.pdf_downloaded_at,
                    data_consulta_pdf=patient.data_consulta_pdf,
                    extracted_at=patient.extracted_at,
                    extraction_status=patient.extraction_status.value,
                    extraction_notes=patient.extraction_notes,
                )
                session.add(db_patient)

            session.commit()

    def patient_exists(self, paciente_id: str) -> bool:
        with self._session_factory() as session:
            result = session.execute(
                select(PatientDB.extraction_status).where(
                    PatientDB.paciente_id == paciente_id
                )
            ).scalar_one_or_none()
            return result == "success"

    def get_all_as_dataframe(self) -> pd.DataFrame:
        with self._session_factory() as session:
            patients = session.execute(select(PatientDB)).scalars().all()
            if not patients:
                return pd.DataFrame()
            records = []
            for p in patients:
                records.append({
                    "paciente_id": p.paciente_id,
                    "prontuario": p.prontuario,
                    "nome": p.nome,
                    "telefone_celular": p.telefone_celular,
                    "email": p.email,
                    "pdf_path": p.pdf_path,
                    "data_consulta_pdf": p.data_consulta_pdf,
                    "extracted_at": p.extracted_at,
                    "extraction_status": p.extraction_status,
                    "extraction_notes": p.extraction_notes,
                })
            return pd.DataFrame(records)

    def get_patient_count(self) -> int:
        with self._session_factory() as session:
            return session.query(PatientDB).count()

    def get_success_count(self) -> int:
        with self._session_factory() as session:
            return (
                session.query(PatientDB)
                .filter(PatientDB.extraction_status == "success")
                .count()
            )

    def get_error_count(self) -> int:
        with self._session_factory() as session:
            return (
                session.query(PatientDB)
                .filter(PatientDB.extraction_status == "error")
                .count()
            )

    # Extraction runs

    def create_run(self) -> ExtractionRun:
        run = ExtractionRun()
        with self._session_factory() as session:
            db_run = ExtractionRunDB(
                started_at=run.started_at,
                status=run.status,
            )
            session.add(db_run)
            session.commit()
            run.id = db_run.id
        return run

    def update_run(self, run: ExtractionRun) -> None:
        with self._session_factory() as session:
            db_run = session.get(ExtractionRunDB, run.id)
            if db_run:
                db_run.finished_at = run.finished_at
                db_run.total_patients = run.total_patients
                db_run.success_count = run.success_count
                db_run.error_count = run.error_count
                db_run.status = run.status
                session.commit()

    # --- Clinical data ---

    def upsert_clinical_data(self, data) -> None:
        """Insert or update clinical data by paciente_id."""
        from dataclasses import asdict
        d = asdict(data)
        with self._session_factory() as session:
            existing = session.execute(
                select(ClinicalDataDB).where(
                    ClinicalDataDB.paciente_id == d["paciente_id"]
                )
            ).scalar_one_or_none()

            if existing:
                for field, value in d.items():
                    if value is not None and field != "paciente_id":
                        setattr(existing, field, value)
            else:
                db_record = ClinicalDataDB(**{
                    k: v for k, v in d.items() if v is not None
                })
                session.add(db_record)
            session.commit()

    def get_clinical_data_as_dataframe(self) -> pd.DataFrame:
        """Return all clinical data as DataFrame."""
        with self._session_factory() as session:
            records = session.execute(select(ClinicalDataDB)).scalars().all()
            if not records:
                return pd.DataFrame()
            rows = []
            for r in records:
                rows.append({
                    c.name: getattr(r, c.name)
                    for c in ClinicalDataDB.__table__.columns
                })
            return pd.DataFrame(rows)

    def get_clinical_count(self) -> int:
        with self._session_factory() as session:
            return session.query(ClinicalDataDB).count()

    def get_last_run(self) -> Optional[ExtractionRun]:
        with self._session_factory() as session:
            db_run = (
                session.query(ExtractionRunDB)
                .order_by(ExtractionRunDB.id.desc())
                .first()
            )
            if not db_run:
                return None
            return ExtractionRun(
                id=db_run.id,
                started_at=db_run.started_at,
                finished_at=db_run.finished_at,
                total_patients=db_run.total_patients,
                success_count=db_run.success_count,
                error_count=db_run.error_count,
                status=db_run.status,
            )
