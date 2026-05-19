"""Migrate PEP patients → MAVI prontuário system.

Creates patients, encounters with clinical notes, clinical backgrounds,
and copies PDF attachments into MAVI's storage.

Usage:
    python scripts/migrate_to_mavi.py [--dry-run]
"""

import json
import os
import shutil
import sqlite3
import sys
import uuid
from datetime import datetime, date
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn

console = Console()

# Paths
PEP_ROOT = Path(__file__).resolve().parent.parent
PEP_DB = PEP_ROOT / "data" / "pep_pacientes.db"
MAVI_BACKEND = Path.home() / "dev" / "MAVI" / "backend"
MAVI_DB = MAVI_BACKEND / "mavi_dev.db"
MAVI_ATTACHMENTS = MAVI_BACKEND / "app" / "data" / "attachments"

DOCTOR_NAME = "Vinicius Carrera"
DOCTOR_USERNAME = "vinicius"
DOCTOR_CRM = "530052"


def parse_date_br(date_str: str | None) -> str | None:
    """Parse DD/MM/YYYY → YYYY-MM-DD for SQLite date storage."""
    if not date_str:
        return None
    try:
        parts = date_str.strip().split("/")
        if len(parts) == 3:
            return f"{parts[2]}-{parts[1]}-{parts[0]}"
    except Exception:
        pass
    return None


def generate_storage_key(ext: str = "pdf") -> str:
    """Generate MAVI-style storage key: YYYY/MM/DD/uuid.ext"""
    now = datetime.now()
    short_uuid = uuid.uuid4().hex[:12]
    return f"{now.year}/{now.month:02d}/{now.day:02d}/{short_uuid}.{ext}"


def build_sections(row: dict) -> str:
    """Build ClinicalNote sections JSON from PEP clinical data."""
    sections = {}

    if row.get("historico_resumo"):
        sections["historia_clinica"] = row["historico_resumo"]

    if row.get("evolucao"):
        sections["evolucao"] = row["evolucao"]

    if row.get("impressao"):
        sections["impressao"] = row["impressao"]

    if row.get("conduta"):
        sections["plano"] = row["conduta"]

    # Vital signs as formatted exam
    vitals = []
    if row.get("peso"):
        vitals.append(f"Peso: {row['peso']} kg")
    if row.get("altura"):
        vitals.append(f"Altura: {row['altura']}")
    if row.get("imc"):
        vitals.append(f"IMC: {row['imc']}")
    if row.get("pas") and row.get("pad"):
        vitals.append(f"PA: {row['pas']}/{row['pad']} mmHg")
    if row.get("ecog"):
        vitals.append(f"ECOG: {row['ecog']}")
    if row.get("karnofsky"):
        vitals.append(f"Karnofsky: {row['karnofsky']}")
    if vitals:
        sections["exame_fisico"] = "\n".join(vitals)

    # Staging
    staging_parts = []
    if row.get("estadiamento"):
        staging_parts.append(f"Estadiamento: {row['estadiamento']}")
    if row.get("gleason"):
        staging_parts.append(f"Gleason: {row['gleason']}")
    if staging_parts:
        sections["estadiamento"] = "\n".join(staging_parts)

    # Lab exams
    if row.get("exames_lab"):
        try:
            labs = json.loads(row["exames_lab"])
            if isinstance(labs, list) and labs:
                formatted = []
                for lab in labs:
                    data = lab.get("data", "")
                    resultado = lab.get("resultado", "")
                    formatted.append(f"[{data}] {resultado}")
                sections["exames_laboratoriais"] = "\n\n".join(formatted)
        except (json.JSONDecodeError, TypeError):
            sections["exames_laboratoriais"] = str(row["exames_lab"])

    # Imaging exams
    if row.get("exames_imagem"):
        try:
            imgs = json.loads(row["exames_imagem"])
            if isinstance(imgs, list) and imgs:
                formatted = []
                for img in imgs:
                    data = img.get("data", "")
                    resultado = img.get("resultado", "")
                    formatted.append(f"[{data}] {resultado}")
                sections["exames_imagem"] = "\n\n".join(formatted)
        except (json.JSONDecodeError, TypeError):
            sections["exames_imagem"] = str(row["exames_imagem"])

    return json.dumps(sections, ensure_ascii=False)


def build_habits(row: dict) -> str | None:
    """Build habits text from tabagismo + etilismo."""
    parts = []
    if row.get("tabagismo"):
        parts.append(f"Tabagismo: {row['tabagismo']}")
    if row.get("etilismo"):
        parts.append(f"Etilismo: {row['etilismo']}")
    if row.get("ocupacao"):
        parts.append(f"Ocupação: {row['ocupacao']}")
    return "\n".join(parts) if parts else None


def build_allergies_json(row: dict) -> str | None:
    """Build allergies JSONB from text field."""
    alergias = row.get("alergias")
    if not alergias or alergias.lower() in ("nenhuma", "nega", "não", "nao"):
        return None
    return json.dumps([{"substance": alergias, "reaction": None, "severity": None}],
                      ensure_ascii=False)


def build_medications_json(row: dict) -> str | None:
    """Build current_medications JSONB from text field."""
    meds = row.get("medicamentos_em_uso")
    if not meds or meds.lower() in ("não", "nao", "sim", "nega"):
        return None
    return json.dumps([{"name": meds, "dose": None, "frequency": None, "since": None}],
                      ensure_ascii=False)


def create_tables(mavi_conn: sqlite3.Connection):
    """Create missing tables in MAVI dev.db."""
    mavi_conn.executescript("""
        CREATE TABLE IF NOT EXISTS encounters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL REFERENCES doctors(id),
            patient_id INTEGER NOT NULL REFERENCES patients(id),
            conversation_id INTEGER REFERENCES conversations(id),
            appointment_id INTEGER REFERENCES appointments(id),
            transcription_id INTEGER REFERENCES transcriptions(id),
            source VARCHAR(20) NOT NULL DEFAULT 'manual',
            encounter_type VARCHAR(20) NOT NULL DEFAULT 'consulta',
            status VARCHAR(20) NOT NULL DEFAULT 'rascunho',
            title VARCHAR(300) DEFAULT '',
            ai_summary TEXT,
            encounter_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS ix_encounters_doctor_id ON encounters(doctor_id);
        CREATE INDEX IF NOT EXISTS ix_encounters_patient_id ON encounters(patient_id);

        CREATE TABLE IF NOT EXISTS clinical_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            encounter_id INTEGER NOT NULL REFERENCES encounters(id),
            doctor_id INTEGER NOT NULL REFERENCES doctors(id),
            template_id INTEGER,
            patient_id INTEGER REFERENCES patients(id),
            specialty_id INTEGER,
            note_type VARCHAR(20) DEFAULT 'initial',
            status VARCHAR(20) DEFAULT 'draft',
            sections TEXT NOT NULL DEFAULT '{}',
            raw_transcription_id INTEGER,
            raw_transcript TEXT,
            ai_confidence_flags TEXT,
            signed_at DATETIME,
            signed_by INTEGER,
            cid10_codes TEXT,
            ai_generated BOOLEAN DEFAULT 0,
            ai_model VARCHAR(100),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS ix_clinical_notes_encounter_id ON clinical_notes(encounter_id);
        CREATE INDEX IF NOT EXISTS ix_clinical_notes_doctor_id ON clinical_notes(doctor_id);

        CREATE TABLE IF NOT EXISTS patient_clinical_backgrounds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL REFERENCES doctors(id),
            patient_id INTEGER NOT NULL REFERENCES patients(id),
            personal_history TEXT,
            comorbidities TEXT,
            previous_surgeries TEXT,
            current_medications TEXT,
            allergies TEXT,
            family_history TEXT,
            habits TEXT,
            specialty_history TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(doctor_id, patient_id)
        );

        CREATE INDEX IF NOT EXISTS ix_pcb_doctor_id ON patient_clinical_backgrounds(doctor_id);
        CREATE INDEX IF NOT EXISTS ix_pcb_patient_id ON patient_clinical_backgrounds(patient_id);
    """)
    console.print("[green]Tables created/verified[/green]")


def ensure_doctor(mavi_conn: sqlite3.Connection) -> int:
    """Find or create doctor Vinicius Carrera. Returns doctor_id."""
    cur = mavi_conn.execute(
        "SELECT id FROM doctors WHERE lower(name) LIKE ?",
        (f"%{DOCTOR_NAME.lower().split()[0]}%",)
    )
    row = cur.fetchone()
    if row:
        console.print(f"[cyan]Doctor found: id={row[0]}[/cyan]")
        return row[0]

    mavi_conn.execute(
        """INSERT INTO doctors (name, username, specialty, doctor_crm, password_hash,
           whatsapp_phone, admin_phone, clinic_email, doctor_email,
           consultation_price_cents, stripe_onboarding_complete,
           greeting_name, timezone, is_active, is_admin,
           n8n_bot_enabled, dp_teleconsulta_enabled, dp_transcricao_enabled,
           dp_receita_enabled, dp_exames_enabled, dp_conversas_enabled,
           created_at)
           VALUES (?, ?, ?, ?, 'placeholder', '', '', '', '',
           0, 0, ?, 'America/Bahia', 1, 0,
           0, 1, 1, 1, 1, 1, CURRENT_TIMESTAMP)""",
        (DOCTOR_NAME, DOCTOR_USERNAME, "Oncologia", DOCTOR_CRM, DOCTOR_NAME)
    )
    mavi_conn.commit()
    cur = mavi_conn.execute("SELECT last_insert_rowid()")
    doctor_id = cur.fetchone()[0]
    console.print(f"[green]Doctor created: id={doctor_id}, name={DOCTOR_NAME}[/green]")
    return doctor_id


def migrate(dry_run: bool = False):
    """Run the full migration."""
    if not PEP_DB.exists():
        console.print(f"[red]PEP database not found: {PEP_DB}[/red]")
        sys.exit(1)
    if not MAVI_DB.exists():
        console.print(f"[red]MAVI database not found: {MAVI_DB}[/red]")
        sys.exit(1)

    pep_conn = sqlite3.connect(str(PEP_DB))
    pep_conn.row_factory = sqlite3.Row
    mavi_conn = sqlite3.connect(str(MAVI_DB))

    # Step 1: Create missing tables
    create_tables(mavi_conn)

    # Step 2: Ensure doctor exists
    if dry_run:
        cur = mavi_conn.execute(
            "SELECT id FROM doctors WHERE lower(name) LIKE ?",
            (f"%{DOCTOR_NAME.lower().split()[0]}%",)
        )
        row = cur.fetchone()
        doctor_id = row[0] if row else 1
        console.print(f"[yellow]DRY RUN — would use/create doctor id={doctor_id}[/yellow]")
    else:
        doctor_id = ensure_doctor(mavi_conn)

    # Step 3: Load PEP data
    patients = pep_conn.execute("""
        SELECT p.*, cd.data_nascimento, cd.idade, cd.convenio, cd.data_consulta,
               cd.tipo_consulta, cd.cid_codigo, cd.cid_descricao, cd.historico_resumo,
               cd.estadiamento, cd.gleason, cd.antecedentes_pessoais,
               cd.antecedentes_familiares, cd.ocupacao, cd.tabagismo, cd.etilismo,
               cd.alergias, cd.medicamentos_em_uso, cd.evolucao, cd.ecog, cd.karnofsky,
               cd.peso, cd.altura, cd.imc, cd.pas, cd.pad,
               cd.exames_lab, cd.exames_imagem, cd.impressao, cd.conduta,
               cd.parse_status, cd.parse_notes
        FROM patients p
        LEFT JOIN clinical_data cd ON p.paciente_id = cd.paciente_id
    """).fetchall()

    console.print(f"\n[bold]PEP patients to migrate: {len(patients)}[/bold]")

    # Step 4: Load existing MAVI patients for idempotency check
    existing = set()
    for row in mavi_conn.execute(
        "SELECT name FROM patients WHERE doctor_id = ?", (doctor_id,)
    ).fetchall():
        existing.add(row[0])

    counters = {
        "patients_created": 0, "patients_skipped": 0,
        "encounters_created": 0, "backgrounds_created": 0,
        "documents_created": 0, "errors": 0
    }

    MAVI_ATTACHMENTS.mkdir(parents=True, exist_ok=True)

    with Progress(
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TimeRemainingColumn(),
    ) as progress:
        task = progress.add_task("Migrating...", total=len(patients))

        for p in patients:
            p = dict(p)
            nome = p.get("nome", "").strip()

            if not nome:
                counters["errors"] += 1
                progress.advance(task)
                continue

            # Skip if already migrated (by name match for this doctor)
            if nome in existing:
                counters["patients_skipped"] += 1
                progress.advance(task)
                continue

            if dry_run:
                counters["patients_created"] += 1
                progress.advance(task)
                continue

            try:
                # 4a. Create MAVI patient
                phone = p.get("telefone_celular") or f"+550000{p['paciente_id'][-6:]}"
                birth_date = parse_date_br(p.get("data_nascimento"))

                mavi_conn.execute(
                    """INSERT INTO patients (doctor_id, name, phone, email, birth_date,
                       created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)""",
                    (doctor_id, nome, phone, p.get("email"), birth_date)
                )
                mavi_patient_id = mavi_conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                existing.add(nome)
                counters["patients_created"] += 1

                # 4b. Create encounter + clinical note (if clinical data exists)
                has_clinical = p.get("parse_status") in ("success", "partial")
                if has_clinical:
                    encounter_date = parse_date_br(p.get("data_consulta")) or \
                                     parse_date_br(p.get("data_consulta_pdf"))

                    mavi_conn.execute(
                        """INSERT INTO encounters (doctor_id, patient_id, source,
                           encounter_type, status, title, encounter_date,
                           created_at, updated_at)
                           VALUES (?, ?, 'manual', 'consulta', 'finalizado', ?, ?,
                           CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)""",
                        (doctor_id, mavi_patient_id,
                         f"Consulta PEP — {nome}",
                         encounter_date or datetime.now().isoformat())
                    )
                    encounter_id = mavi_conn.execute("SELECT last_insert_rowid()").fetchone()[0]

                    # CID codes
                    cid_codes = None
                    if p.get("cid_codigo"):
                        cid_codes = p["cid_codigo"]

                    sections_json = build_sections(p)

                    mavi_conn.execute(
                        """INSERT INTO clinical_notes (encounter_id, doctor_id, patient_id,
                           note_type, status, sections, cid10_codes, ai_generated,
                           created_at, updated_at)
                           VALUES (?, ?, ?, 'initial', 'signed', ?, ?, 0,
                           CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)""",
                        (encounter_id, doctor_id, mavi_patient_id,
                         sections_json, cid_codes)
                    )
                    counters["encounters_created"] += 1

                    # 4c. Create clinical background
                    family_hist = p.get("antecedentes_familiares")
                    if family_hist:
                        try:
                            fh = json.loads(family_hist)
                            if isinstance(fh, list):
                                family_hist = "\n".join(
                                    f"- {item.get('diagnostico', '')} ({item.get('parentesco', '')})"
                                    for item in fh if isinstance(item, dict)
                                )
                        except (json.JSONDecodeError, TypeError):
                            pass

                    habits = build_habits(p)
                    allergies_json = build_allergies_json(p)
                    meds_json = build_medications_json(p)

                    mavi_conn.execute(
                        """INSERT OR IGNORE INTO patient_clinical_backgrounds
                           (doctor_id, patient_id, personal_history, family_history,
                            current_medications, allergies, habits,
                            created_at, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?,
                           CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)""",
                        (doctor_id, mavi_patient_id,
                         p.get("antecedentes_pessoais"),
                         family_hist,
                         meds_json,
                         allergies_json,
                         habits)
                    )
                    counters["backgrounds_created"] += 1

                # 4d. Copy PDF and create document
                pdf_rel = p.get("pdf_path")
                if pdf_rel:
                    pdf_src = PEP_ROOT / pdf_rel
                    if pdf_src.exists():
                        storage_key = generate_storage_key("pdf")
                        pdf_dest = MAVI_ATTACHMENTS / storage_key
                        pdf_dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(str(pdf_src), str(pdf_dest))

                        consulta_date = p.get("data_consulta") or p.get("data_consulta_pdf") or ""
                        title = f"Consulta PEP — {consulta_date}" if consulta_date else "Consulta PEP"

                        mavi_conn.execute(
                            """INSERT INTO patient_documents
                               (patient_id, doctor_id, category, title, storage_key,
                                original_filename, mime_type, size_bytes, source,
                                visible_to_patient, uploaded_at, created_at)
                               VALUES (?, ?, 'laudo', ?, ?, ?, 'application/pdf', ?,
                               'clinic', 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)""",
                            (mavi_patient_id, doctor_id, title, storage_key,
                             pdf_src.name, pdf_src.stat().st_size)
                        )
                        counters["documents_created"] += 1

                # Commit every 50 patients for safety
                if counters["patients_created"] % 50 == 0:
                    mavi_conn.commit()

            except Exception as e:
                console.print(f"[red]Error on {nome}: {e}[/red]")
                counters["errors"] += 1

            progress.advance(task)

    if not dry_run:
        mavi_conn.commit()

    pep_conn.close()
    mavi_conn.close()

    # Summary
    console.print("\n[bold green]═══ Migration Complete ═══[/bold green]")
    console.print(f"  Patients created:    {counters['patients_created']}")
    console.print(f"  Patients skipped:    {counters['patients_skipped']}")
    console.print(f"  Encounters created:  {counters['encounters_created']}")
    console.print(f"  Backgrounds created: {counters['backgrounds_created']}")
    console.print(f"  Documents (PDFs):    {counters['documents_created']}")
    console.print(f"  Errors:              {counters['errors']}")
    if dry_run:
        console.print("\n[yellow]DRY RUN — no changes written[/yellow]")


if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    migrate(dry_run=dry)
