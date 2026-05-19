"""PEP Pacientes Dashboard - Router."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from dashboard.data_layer import clear_all_cache

st.set_page_config(page_title="PEP Pacientes", page_icon="🏥", layout="wide")

# Sidebar: reload button (DATA-01 cache invalidation)
if st.sidebar.button("Recarregar dados"):
    clear_all_cache()
    st.rerun()

# Page registration with grouped sidebar (NAV-01 + NAV-02)
pages = {
    "Pacientes": [
        st.Page("dashboard/pages/patient_list.py", title="Lista", icon="📋", default=True),
        st.Page("dashboard/pages/patient_detail.py", title="Detalhe", icon="🩺"),
    ],
    "Analise": [
        st.Page("dashboard/pages/analytics.py", title="Analytics", icon="📊"),
    ],
    "Dados": [
        st.Page("dashboard/pages/export.py", title="Export", icon="💾"),
    ],
}

pg = st.navigation(pages)
pg.run()
