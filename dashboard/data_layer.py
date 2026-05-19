"""Centralized cached data access for all dashboard pages.

All pages import from here. No page should instantiate PatientRepository
or run SQL directly.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st
from sqlalchemy import text

from core.database import get_engine


@st.cache_resource
def _get_engine():
    """Singleton engine - safe to cache as resource (stateless connection pool)."""
    from core.database import init_db
    return init_db()


@st.cache_data(ttl=300)
def load_merged_df() -> pd.DataFrame:
    """Load patients LEFT JOIN clinical_data. Single source of truth for all pages.

    Returns one row per patient. Clinical fields are NULL for patients without parsed PDFs.
    Cached for 5 minutes (ttl=300).
    """
    engine = _get_engine()
    query = text("""
        SELECT p.paciente_id, p.prontuario, p.nome, p.telefone_celular, p.email,
               p.pdf_path, p.data_consulta_pdf, p.extraction_status,
               cd.cid_codigo, cd.cid_descricao, cd.estadiamento, cd.gleason,
               cd.ecog, cd.karnofsky, cd.convenio, cd.data_consulta,
               cd.peso, cd.altura, cd.imc, cd.pas, cd.pad,
               cd.medicamentos_em_uso, cd.evolucao, cd.conduta, cd.impressao,
               cd.exames_lab, cd.exames_imagem,
               cd.parse_status, cd.parse_notes,
               cd.historico_resumo, cd.data_nascimento, cd.idade, cd.tipo_consulta,
               cd.antecedentes_pessoais, cd.antecedentes_familiares,
               cd.tabagismo, cd.etilismo, cd.alergias, cd.ocupacao
        FROM patients p
        LEFT JOIN clinical_data cd ON p.paciente_id = cd.paciente_id
    """)
    return pd.read_sql(query, engine)


def clear_all_cache():
    """Called by 'Recarregar dados' button. Clears all @st.cache_data entries."""
    st.cache_data.clear()


def n_amostral(count: int, total: int) -> str:
    """Format sample size indicator for transparency: 'N=523/851'."""
    return f"N={count}/{total}"
