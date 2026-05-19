#!/bin/bash
# PEP — Agenda diária (06:30 todos os dias)
# Para testar manualmente: bash scripts/run_daily_agenda.sh

set -euo pipefail

PROJ="/Users/vcscarrera/dev/PEP_pacientes"
PYTHON="/opt/anaconda3/bin/python"
LOG_DIR="$PROJ/logs"
LOG_FILE="$LOG_DIR/daily_agenda_$(date +%Y%m%d).log"

mkdir -p "$LOG_DIR"

{
  echo "=== PEP Daily Agenda — $(date) ==="
  echo ""

  cd "$PROJ"

  export PEP_HEADLESS=true
  "$PYTHON" scripts/notify_daily_agenda.py

  echo ""
  echo "=== Concluído — $(date) ==="

} 2>&1 | tee -a "$LOG_FILE"
