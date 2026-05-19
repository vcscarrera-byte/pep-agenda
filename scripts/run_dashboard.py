#!/usr/bin/env python3
"""Convenience launcher for the Streamlit dashboard."""

import subprocess
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
dashboard_path = project_root / "dashboard" / "app.py"

subprocess.run(
    [sys.executable, "-m", "streamlit", "run", str(dashboard_path)],
    cwd=str(project_root),
)
