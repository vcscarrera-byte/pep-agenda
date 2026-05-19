import time
from datetime import date, datetime

from rich.console import Console
from rich.progress import BarColumn, Progress, TextColumn, TimeRemainingColumn

from config.settings import Settings
from core.models import ExtractionStatus
from core.repository import PatientRepository
from scraper.agenda_crawler import AgendaCrawler, AgendaPatient
from scraper.auth import TasyAuth
from scraper.browser import TasyBrowser
from scraper.interceptor import RestInterceptor
from scraper.patient_extractor import PatientExtractor

console = Console()


class ExtractionOrchestrator:
    """Orchestrates the full extraction pipeline."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.repo = PatientRepository()

    def run(
        self,
        force: bool = False,
        limit: int = 0,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> None:
        """Run the full extraction pipeline."""
        run = self.repo.create_run()

        with TasyBrowser(self.settings) as browser:
            page = browser.page
            auth = TasyAuth(page, self.settings)
            interceptor = RestInterceptor(page)
            interceptor.start()

            # Ensure pdf_dir exists
            self.settings.pdf_dir.mkdir(parents=True, exist_ok=True)

            # Capture JWT token via route interception during login
            jwt_token = [None]

            def _capture_jwt(route, request):
                if "pep-api" in request.url:
                    auth_h = request.headers.get("authorization", "")
                    if auth_h.startswith("Bearer"):
                        jwt_token[0] = auth_h
                route.continue_()

            page.route("**/*", _capture_jwt)

            # Step 1: Ensure logged in (JWT will be captured here)
            auth.ensure_logged_in()

            page.unroute("**/*", _capture_jwt)

            if jwt_token[0]:
                console.print("[green]JWT token capturado.[/green]")
            else:
                console.print("[yellow]JWT token nao capturado — email pode falhar.[/yellow]")

            # Step 2: Crawl agenda to find unique patients
            # auth.ensure_logged_in() already navigated to the agenda page,
            # so skip the redundant navigation in the crawler
            crawler = AgendaCrawler(page, interceptor, self.settings)
            agenda_patients = crawler.crawl(
                start_date=start_date,
                end_date=end_date,
                limit=limit,
                skip_initial_nav=True,
            )

            run.total_patients = len(agenda_patients)
            self.repo.update_run(run)

            console.print(
                f"\n[cyan]Iniciando extracao detalhada de "
                f"{len(agenda_patients)} pacientes[/cyan]\n"
            )

            # Step 3: Extract detailed data for each patient
            extractor = PatientExtractor(
                page, interceptor, self.settings, jwt_token=jwt_token[0]
            )

            progress = Progress(
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("{task.completed}/{task.total}"),
                TimeRemainingColumn(),
            )

            with progress:
                task = progress.add_task(
                    "Extraindo...", total=len(agenda_patients)
                )

                for i, ap in enumerate(agenda_patients):
                    # Resumability: skip if already extracted
                    if not force and self.repo.patient_exists(ap.paciente_id):
                        progress.update(
                            task,
                            description=f"[dim]Skip: {ap.nome[:30]}[/dim]",
                        )
                        progress.advance(task)
                        continue

                    progress.update(
                        task,
                        description=f"[cyan]{ap.nome[:30]}...[/cyan]",
                    )

                    try:
                        # Check session periodically
                        if i > 0 and i % 20 == 0:
                            if not auth.check_session():
                                console.print(
                                    "\n[yellow]Sessao expirou. "
                                    "Fazendo re-login...[/yellow]"
                                )
                                auth.ensure_logged_in()

                        patient = extractor.extract(ap)
                        self.repo.upsert_patient(patient)

                        if patient.extraction_status == ExtractionStatus.SUCCESS:
                            run.success_count += 1
                        elif patient.extraction_status == ExtractionStatus.PARTIAL:
                            run.success_count += 1  # count partial as success
                        else:
                            run.error_count += 1

                    except Exception as e:
                        console.print(
                            f"\n[red]Erro em {ap.nome}: {e}[/red]"
                        )
                        run.error_count += 1

                    progress.advance(task)

                    # Rate limiting
                    time.sleep(self.settings.request_delay)

            # Finalize run
            run.finished_at = datetime.now()
            run.status = "completed"
            self.repo.update_run(run)

            interceptor.stop()

        # Summary
        console.print("\n" + "=" * 50)
        console.print("[bold green]Extracao concluida![/bold green]")
        console.print(f"  Total pacientes: {run.total_patients}")
        console.print(f"  Sucesso: {run.success_count}")
        console.print(f"  Erros: {run.error_count}")
        console.print("=" * 50)
