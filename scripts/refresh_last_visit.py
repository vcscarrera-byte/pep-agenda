"""Refresh patients.data_ultima_consulta by reading last real consultation from PEP.

For each patient, navigates to the "ultimos atendimentos" page, picks the first row where
medico_resp contains "Vinicius Carrera" AND tipo is NOT "Observacao Contato" (Seguimento,
Inicial, Retorno are accepted). Extracts the date (dd/mm/yyyy) and updates the column.

Does NOT modify data_consulta_pdf or any other field. Does NOT download PDFs.
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import typer
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from rich.console import Console
from rich.progress import BarColumn, Progress, TextColumn, TimeRemainingColumn
from sqlalchemy import select, update

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import settings
from core.database import PatientDB, get_session_factory
from scraper.auth import TasyAuth
from scraper.browser import TasyBrowser

console = Console()
app = typer.Typer(add_completion=False)

CONTATO_TIPO = "Observação Contato"
ACCEPTED_TIPOS = {"Seguimento", "Inicial", "Retorno", "Consulta", "Primeira Vez"}

ROW_SCRIPT = """() => {
  const rows = document.querySelectorAll('datatable-row-wrapper');
  return Array.from(rows).map(r => {
    const cells = r.querySelectorAll('datatable-body-cell');
    return {
      data: cells[1]?.innerText.trim() || '',
      tipo: cells[4]?.innerText.trim() || '',
      medico_resp: cells[6]?.innerText.trim() || '',
    };
  });
}"""

DATE_RE = re.compile(r"(\d{2}/\d{2}/\d{4})")


def select_date_from_rows(rows: list[dict]) -> tuple[str | None, str | None, list[str]]:
    """Return (date, tipo_chosen, unexpected_tipos_seen)."""
    unexpected: list[str] = []
    for row in rows:
        medico = row.get("medico_resp", "")
        tipo = row.get("tipo", "")
        data = row.get("data", "")
        if "Vinicius Carrera" not in medico:
            continue
        if tipo == CONTATO_TIPO:
            continue
        if tipo and tipo not in ACCEPTED_TIPOS:
            unexpected.append(tipo)
        m = DATE_RE.search(data)
        if m:
            return m.group(1), tipo, unexpected
    return None, None, unexpected


@app.command()
def run(
    force: bool = typer.Option(False, "--force", help="Refresh even if already populated"),
    limit: int = typer.Option(0, "--limit", help="Limit number of patients (0=all)"),
    session_recheck: int = typer.Option(20, "--recheck", help="Session recheck interval"),
):
    factory = get_session_factory()
    with factory() as session:
        query = select(PatientDB.paciente_id, PatientDB.nome, PatientDB.data_ultima_consulta).order_by(PatientDB.id)
        all_patients = session.execute(query).all()

    pending = [p for p in all_patients if force or not p.data_ultima_consulta]
    if limit > 0:
        pending = pending[:limit]

    total = len(pending)
    already = len(all_patients) - total if not force else 0
    console.print(f"[cyan]Total pacientes:[/cyan] {len(all_patients)}  [cyan]a processar:[/cyan] {total}  [dim]ja com data: {already}[/dim]")

    if total == 0:
        console.print("[green]Nada para fazer (use --force para reprocessar).[/green]")
        return

    updated = 0
    no_match = 0
    errors = 0
    unexpected_tipos: dict[str, int] = {}

    with TasyBrowser(settings) as browser:
        page = browser.page
        auth = TasyAuth(page, settings)
        auth.ensure_logged_in()

        with Progress(
            TextColumn("[bold blue]{task.description}"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeRemainingColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Refreshing", total=total)

            for idx, p in enumerate(pending, start=1):
                if idx > 1 and (idx - 1) % session_recheck == 0:
                    if not auth.check_session():
                        console.print("[yellow]Sessao expirou, relogando...[/yellow]")
                        auth.ensure_logged_in()

                url = (
                    f"{settings.base_url}/atendimento/paciente/ultimos-atendimentos/"
                    f"{p.paciente_id}/{settings.medico_id}?origemAcesso=B"
                )
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    try:
                        page.locator("ngx-datatable").first.wait_for(state="visible", timeout=15000)
                    except PlaywrightTimeout:
                        pass
                    time.sleep(2.5)

                    rows = page.evaluate(ROW_SCRIPT)
                    if not rows:
                        time.sleep(3.0)
                        rows = page.evaluate(ROW_SCRIPT)
                    date, tipo, unexpected = select_date_from_rows(rows)
                    for t in unexpected:
                        unexpected_tipos[t] = unexpected_tipos.get(t, 0) + 1

                    if date:
                        with factory() as session:
                            session.execute(
                                update(PatientDB)
                                .where(PatientDB.paciente_id == p.paciente_id)
                                .values(data_ultima_consulta=date)
                            )
                            session.commit()
                        updated += 1
                        progress.console.print(
                            f"[green]{idx:>4}/{total}[/green] {p.nome[:40]:40s} {date}  [dim]({tipo})[/dim]"
                        )
                    else:
                        no_match += 1
                        progress.console.print(
                            f"[yellow]{idx:>4}/{total}[/yellow] {p.nome[:40]:40s} sem consulta do Vinicius  [dim]({len(rows)} linhas)[/dim]"
                        )
                except Exception as e:
                    errors += 1
                    progress.console.print(f"[red]{idx:>4}/{total}[/red] {p.nome[:40]:40s} erro: {e}")

                progress.advance(task)

    console.print()
    console.print(f"[bold]Atualizados:[/bold] {updated}  [yellow]sem match:[/yellow] {no_match}  [red]erros:[/red] {errors}")
    if unexpected_tipos:
        console.print(f"[yellow]Tipos nao catalogados encontrados:[/yellow] {unexpected_tipos}")


if __name__ == "__main__":
    app()
