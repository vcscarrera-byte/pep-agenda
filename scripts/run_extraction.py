#!/usr/bin/env python3
"""CLI for PEP Pacientes data extraction (v2 simplified)."""

import sys
from datetime import date, datetime, timedelta
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import typer
from rich.console import Console
from rich.table import Table

from config.settings import settings
from core.repository import PatientRepository
from scraper.orchestrator import ExtractionOrchestrator

app = typer.Typer(help="PEP Pacientes - Extracao de dados do Oncologia D'Or")
console = Console()


@app.command()
def extract(
    force: bool = typer.Option(False, help="Re-extrair pacientes ja extraidos"),
    limit: int = typer.Option(0, help="Limitar numero de pacientes (0 = todos)"),
    start_date: str = typer.Option(
        None, help="Data inicio (dd/mm/yyyy). Default: hoje"
    ),
    end_date: str = typer.Option(
        None, help="Data fim (dd/mm/yyyy). Default: 2 anos atras"
    ),
):
    """Extrair dados de pacientes do PEP Oncologia D'Or."""
    sd = None
    ed = None

    def _parse_date(s: str) -> date:
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(s, fmt).date()
            except ValueError:
                continue
        raise typer.BadParameter(f"Data invalida: {s}. Use YYYY-MM-DD ou DD/MM/YYYY")

    if start_date:
        sd = _parse_date(start_date)
    if end_date:
        ed = _parse_date(end_date)

    # Ensure sd (start) is the most recent and ed (end) is the oldest,
    # since the crawler iterates backwards from start_date
    if sd and ed and sd < ed:
        sd, ed = ed, sd

    console.print("[bold]PEP Pacientes v2 - Extracao Simplificada[/bold]")
    console.print(f"  URL: {settings.base_url}")
    console.print(f"  Medico ID: {settings.medico_id}")
    console.print(f"  Delay: {settings.request_delay}s")
    console.print(f"  PDF dir: {settings.pdf_dir}")
    if limit:
        console.print(f"  Limite: {limit} pacientes")
    console.print()

    orchestrator = ExtractionOrchestrator(settings)
    orchestrator.run(
        force=force,
        limit=limit,
        start_date=sd,
        end_date=ed,
    )


@app.command()
def status():
    """Mostrar estatisticas da extracao."""
    repo = PatientRepository()

    total = repo.get_patient_count()
    success = repo.get_success_count()
    errors = repo.get_error_count()
    last_run = repo.get_last_run()

    console.print("\n[bold]PEP Pacientes v2 - Status[/bold]\n")

    table = Table(show_header=False)
    table.add_column("Metrica", style="cyan")
    table.add_column("Valor", style="bold")

    table.add_row("Total pacientes", str(total))
    table.add_row("Extraidos com sucesso", str(success))
    table.add_row("Com erro", str(errors))

    if last_run:
        table.add_row("Ultima execucao", str(last_run.started_at))
        table.add_row("Status", last_run.status)

    console.print(table)

    # Field completeness
    if total > 0:
        df = repo.get_all_as_dataframe()
        console.print("\n[bold]Completude dos campos:[/bold]\n")

        fields = [
            ("nome", "Nome"),
            ("telefone_celular", "Telefone"),
            ("email", "Email"),
            ("pdf_path", "PDF Consulta"),
        ]

        comp_table = Table()
        comp_table.add_column("Campo", style="cyan")
        comp_table.add_column("Preenchido", style="green")
        comp_table.add_column("%", style="bold")

        for field, label in fields:
            if field in df.columns:
                filled = df[field].notna().sum()
                pct = f"{filled / total * 100:.0f}%"
                comp_table.add_row(label, f"{filled}/{total}", pct)

        console.print(comp_table)


@app.command()
def parse_pdfs(
    limit: int = typer.Option(0, help="Limitar numero de PDFs (0 = todos)"),
):
    """Parsear PDFs de consulta e extrair dados clínicos estruturados."""
    from core.pdf_parser import parse_pdf
    from pathlib import Path
    import re as _re

    repo = PatientRepository()
    pdf_dir = Path(settings.pdf_dir)
    pdf_files = sorted(pdf_dir.glob("*.pdf"))

    if not pdf_files:
        console.print("[yellow]Nenhum PDF encontrado.[/yellow]")
        return

    if limit > 0:
        pdf_files = pdf_files[:limit]

    console.print(f"[bold]Parseando {len(pdf_files)} PDFs...[/bold]\n")

    success = 0
    partial = 0
    errors = 0

    for i, pdf_file in enumerate(pdf_files):
        m = _re.match(r"(\d+)_", pdf_file.name)
        pid = m.group(1) if m else None

        try:
            data = parse_pdf(str(pdf_file), paciente_id=pid)
            repo.upsert_clinical_data(data)

            if data.parse_status == "success":
                success += 1
            elif data.parse_status == "partial":
                partial += 1
            else:
                errors += 1
                console.print(f"[yellow]  {pdf_file.name}: {data.parse_notes}[/yellow]")

        except Exception as e:
            errors += 1
            console.print(f"[red]  {pdf_file.name}: {e}[/red]")

        if (i + 1) % 50 == 0:
            console.print(f"[dim]  ... {i+1}/{len(pdf_files)} processados[/dim]")

    console.print(f"\n[bold green]Parse concluído![/bold green]")
    console.print(f"  Success: {success}")
    console.print(f"  Partial: {partial}")
    console.print(f"  Errors:  {errors}")


if __name__ == "__main__":
    app()
