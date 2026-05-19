from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    String,
    Text,
    create_engine,
    text,
)
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config.settings import settings


class Base(DeclarativeBase):
    pass


class PatientDB(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paciente_id = Column(String, unique=True, index=True, nullable=False)
    prontuario = Column(String)
    uuid = Column(String)
    nome = Column(String, nullable=False, index=True)
    telefone_celular = Column(String)
    email = Column(String)
    pdf_path = Column(String)
    pdf_downloaded_at = Column(DateTime)
    data_consulta_pdf = Column(String)
    data_ultima_consulta = Column(String)
    extracted_at = Column(DateTime)
    extraction_status = Column(String, default="success")
    extraction_notes = Column(Text)


class ClinicalDataDB(Base):
    __tablename__ = "clinical_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paciente_id = Column(String, unique=True, index=True, nullable=False)
    pdf_path = Column(String)
    nome = Column(String)
    data_nascimento = Column(String)
    idade = Column(String)
    prontuario = Column(String)
    convenio = Column(String)
    data_consulta = Column(String)
    tipo_consulta = Column(String)
    cid_codigo = Column(String)
    cid_descricao = Column(String)
    historico_resumo = Column(Text)
    estadiamento = Column(String)
    gleason = Column(String)
    antecedentes_pessoais = Column(Text)
    antecedentes_familiares = Column(Text)  # JSON
    ocupacao = Column(String)
    tabagismo = Column(String)
    etilismo = Column(String)
    alergias = Column(Text)
    medicamentos_em_uso = Column(Text)
    evolucao = Column(Text)
    ecog = Column(String)
    karnofsky = Column(String)
    peso = Column(String)
    altura = Column(String)
    imc = Column(String)
    pas = Column(String)
    pad = Column(String)
    exames_lab = Column(Text)  # JSON
    exames_imagem = Column(Text)  # JSON
    impressao = Column(Text)
    conduta = Column(Text)
    parse_status = Column(String, default="pending")
    parse_notes = Column(Text)


class ExtractionRunDB(Base):
    __tablename__ = "extraction_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    total_patients = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    status = Column(String, default="running")


def get_engine():
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{settings.db_path}", echo=False)


def init_db():
    engine = get_engine()
    Base.metadata.create_all(engine)
    # Migration: ensure unique index exists for existing databases
    with engine.connect() as conn:
        conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_clinical_data_paciente_id_unique ON clinical_data (paciente_id)"))
        # Migration: add data_ultima_consulta to patients for existing DBs (SQLite-safe, idempotent)
        try:
            conn.execute(text("ALTER TABLE patients ADD COLUMN data_ultima_consulta TEXT"))
        except Exception:
            pass
        conn.commit()
    return engine


def get_session_factory():
    engine = init_db()
    return sessionmaker(bind=engine)
