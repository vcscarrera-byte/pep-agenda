"""Export page - CSV and Excel export with full clinical data."""

import io
from datetime import datetime

import streamlit as st

from dashboard.data_layer import load_merged_df, n_amostral
from dashboard.components.filters import apply_sidebar_filters
from dashboard.components.alerts import compute_alerts

st.header("Exportar Dados")

df = load_merged_df()

if df.empty:
    st.warning("Nenhum paciente extraido ainda. Execute a extracao primeiro.")
    st.stop()

# --- Sidebar Filters (EXP-03: export respects filters) ---
filtered_df = apply_sidebar_filters(df)
filtered_df = compute_alerts(filtered_df)

total = len(df)
export_count = len(filtered_df)

st.markdown(f"**{export_count}** pacientes serao exportados")
st.caption(n_amostral(export_count, total))

# --- Exclude internal alert boolean columns from export ---
export_cols = [c for c in filtered_df.columns
               if not c.startswith("alert_") and c not in ("has_alert", "alertas")]
export_df = filtered_df[export_cols]

# --- Pre-compute both formats (avoid re-render issues) ---
timestamp = datetime.now().strftime("%Y%m%d_%H%M")

csv_bytes = export_df.to_csv(index=False).encode("utf-8")

excel_buffer = io.BytesIO()
export_df.to_excel(excel_buffer, index=False, engine="openpyxl")
excel_bytes = excel_buffer.getvalue()

# --- Download buttons (EXP-01, EXP-02) ---
col1, col2 = st.columns(2)
with col1:
    st.download_button(
        "Download CSV",
        data=csv_bytes,
        file_name=f"pacientes_{timestamp}.csv",
        mime="text/csv",
        key="download_csv",
    )
with col2:
    st.download_button(
        "Download Excel",
        data=excel_bytes,
        file_name=f"pacientes_{timestamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="download_excel",
    )

# --- Column preview ---
with st.expander("Colunas incluidas na exportacao"):
    st.write(", ".join(export_cols))
