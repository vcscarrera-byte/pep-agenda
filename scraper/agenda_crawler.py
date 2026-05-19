import time
from datetime import date, timedelta

from playwright.sync_api import Page
from rich.console import Console
from rich.progress import Progress

from config.settings import Settings
from scraper.interceptor import RestInterceptor

console = Console()


class AgendaPatient:
    """Basic patient info from the agenda list."""

    def __init__(
        self,
        paciente_id: str,
        nome: str,
        data_nasc: str | None = None,
        convenio: str | None = None,
        data_consulta: date | None = None,
        telefone_celular: str | None = None,
        prontuario: str | None = None,
        idade: str | None = None,
    ):
        self.paciente_id = paciente_id
        self.nome = nome
        self.data_nasc = data_nasc
        self.convenio = convenio
        self.data_consulta = data_consulta
        self.telefone_celular = telefone_celular
        self.prontuario = prontuario
        self.idade = idade


class AgendaCrawler:
    """Crawls the agenda day by day to collect unique patient IDs."""

    DATE_INPUT_SELECTOR = 'input[placeholder="dd/mm/aaaa"]'

    def __init__(self, page: Page, interceptor: RestInterceptor, settings: Settings):
        self.page = page
        self.interceptor = interceptor
        self.settings = settings
        self._on_agenda_page = False

    def crawl(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 0,
        skip_initial_nav: bool = False,
    ) -> list[AgendaPatient]:
        """Crawl agenda from start_date back to end_date.

        Args:
            start_date: First day to crawl (default: today)
            end_date: Last day to crawl (default: years_back from start)
            limit: Max unique patients to collect (0 = unlimited).
                   Returns early when limit is reached.
            skip_initial_nav: If True, assumes we're already on the agenda page
                              (e.g., auth.ensure_logged_in() already navigated there).

        Returns list of unique AgendaPatient objects.
        """
        if start_date is None:
            start_date = date.today()
        if end_date is None:
            end_date = start_date - timedelta(days=365 * self.settings.years_back)

        seen_ids: set[str] = set()
        unique_patients: list[AgendaPatient] = []
        current = start_date
        total_days = max((start_date - end_date).days + 1, 1)

        console.print(
            f"[cyan]Crawling agenda de {start_date.strftime('%d/%m/%Y')} "
            f"ate {end_date.strftime('%d/%m/%Y')} ({total_days} dias)[/cyan]"
        )
        if limit > 0:
            console.print(f"[cyan]Limite: {limit} pacientes unicos[/cyan]")

        # Navigate to agenda page ONCE (or skip if already there)
        if skip_initial_nav:
            console.print("[dim]  Pulando navegacao inicial (ja na agenda)[/dim]")
            self._on_agenda_page = True
            # Wait for the SPA to fully render the date input
            self._wait_for_date_input()
        else:
            self._navigate_to_agenda()

        with Progress() as progress:
            task = progress.add_task("Agenda...", total=total_days)

            while current >= end_date:
                patients = self._fetch_day(current)
                for p in patients:
                    if p.paciente_id not in seen_ids:
                        seen_ids.add(p.paciente_id)
                        p.data_consulta = current
                        unique_patients.append(p)

                        # Early exit when limit is reached
                        if limit > 0 and len(unique_patients) >= limit:
                            console.print(
                                f"[green]Limite de {limit} pacientes atingido![/green]"
                            )
                            return unique_patients

                current -= timedelta(days=1)
                progress.advance(task)

        console.print(
            f"[green]Agenda completa: {len(unique_patients)} pacientes unicos "
            f"encontrados[/green]"
        )
        return unique_patients

    def _wait_for_date_input(self, timeout: int = 30000) -> bool:
        """Wait for the date input to appear on the page. Returns True if found."""
        try:
            self.page.wait_for_selector(self.DATE_INPUT_SELECTOR, timeout=timeout)
            return True
        except Exception:
            # Try progressively longer waits — the Angular SPA can be slow
            console.print("[yellow]  Date input nao encontrado, aguardando SPA...[/yellow]")
            for extra_wait in [3, 5, 10]:
                time.sleep(extra_wait)
                try:
                    locator = self.page.locator(self.DATE_INPUT_SELECTOR)
                    if locator.count() > 0 and locator.first.is_visible(timeout=2000):
                        console.print("[green]  Date input encontrado![/green]")
                        return True
                except Exception:
                    continue
            console.print("[red]  Date input NAO encontrado apos todas as tentativas[/red]")
            return False

    def _navigate_to_agenda(self) -> None:
        """Navigate to agenda page once."""
        url = f"{self.settings.base_url}/atendimento/agenda"
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            console.print(f"[yellow]Navegacao para agenda: {e}[/yellow]")

        # Wait for the SPA to render the date input
        self._wait_for_date_input()
        self._on_agenda_page = True

    def _fetch_day(self, day: date) -> list[AgendaPatient]:
        """Fetch agenda for a single day by updating the date input and searching."""
        date_str = day.strftime("%d/%m/%Y")

        self.interceptor.clear()

        # If not on agenda page (e.g. after navigation away), go back
        if not self._on_agenda_page:
            self._navigate_to_agenda()

        # Clear and set date in the input field
        date_input = self.page.locator(self.DATE_INPUT_SELECTOR)
        try:
            date_input.click(timeout=5000)
            # Triple-click to select all text, then type to replace
            date_input.click(click_count=3, timeout=2000)
            time.sleep(0.2)
            date_input.fill("")
            time.sleep(0.1)
            date_input.type(date_str, delay=50)
            time.sleep(0.3)
        except Exception:
            # Page may have navigated away, re-navigate
            console.print(f"[yellow]  Re-navegando para agenda (input nao encontrado)[/yellow]")
            self._navigate_to_agenda()
            date_input = self.page.locator(self.DATE_INPUT_SELECTOR)
            date_input.click(timeout=5000)
            date_input.click(click_count=3, timeout=2000)
            time.sleep(0.2)
            date_input.fill("")
            time.sleep(0.1)
            date_input.type(date_str, delay=50)
            time.sleep(0.3)

        # Click search and wait for API response simultaneously using
        # page.expect_response() — this properly integrates with Playwright's
        # event loop (unlike time.sleep-based polling which blocks event processing)
        agenda_data = None
        try:
            with self.page.expect_response(
                lambda r: "agenda/list" in r.url and r.status == 200,
                timeout=20000,
            ) as response_info:
                # Click search button inside the expect_response context
                try:
                    submit_btn = self.page.locator('button[type="submit"]')
                    if submit_btn.count() > 0:
                        submit_btn.first.click()
                    else:
                        date_input.press("Enter")
                except Exception as e:
                    console.print(f"[yellow]  Botao submit: {e}, tentando Enter[/yellow]")
                    date_input.press("Enter")

            # Response was received — parse its JSON body
            response = response_info.value
            try:
                agenda_data = response.json()
                console.print(f"[dim]  {date_str}: API response captured via expect_response[/dim]")
            except Exception as e:
                console.print(f"[yellow]  {date_str}: API response not JSON: {e}[/yellow]")

        except Exception as e:
            console.print(f"[yellow]  {date_str}: expect_response timeout: {e}[/yellow]")
            # Fallback: check interceptor (response may have been captured asynchronously)
            time.sleep(2)
            agenda_data = self.interceptor.get("agenda/list")

        if agenda_data:
            # Brief debug: show total and count
            if isinstance(agenda_data, dict):
                total = agenda_data.get("total", "?")
                data_list = agenda_data.get("data", [])
                data_len = len(data_list) if isinstance(data_list, list) else 0
                console.print(f"[dim]  {date_str}: {data_len} agendamentos (total={total})[/dim]")
            elif isinstance(agenda_data, list):
                console.print(f"[dim]  {date_str}: {len(agenda_data)} agendamentos[/dim]")

            parsed = self._parse_api_response(agenda_data, day)
            return parsed

        # Fallback: parse DOM
        console.print(f"[dim]  {date_str}: API nao interceptada, usando DOM fallback[/dim]")
        dom_patients = self._parse_dom(day)
        console.print(f"[dim]  DOM: {len(dom_patients)} pacientes encontrados[/dim]")
        return dom_patients

    @staticmethod
    def _get_field(item: dict, *keys: str) -> str | None:
        """Get first matching field from dict, trying both original and uppercase keys."""
        for key in keys:
            # Try exact key first
            val = item.get(key)
            if val is not None and str(val).strip():
                return str(val).strip()
            # Try uppercase
            val = item.get(key.upper())
            if val is not None and str(val).strip():
                return str(val).strip()
        return None

    def _parse_api_response(
        self, data: dict | list, day: date
    ) -> list[AgendaPatient]:
        """Parse the agenda/list API JSON response.

        The API returns: {data: [...], total, limit, offset}
        Field names can be either lowercase or UPPERCASE (Tasy uses UPPERCASE).
        """
        patients = []
        items = (
            data
            if isinstance(data, list)
            else data.get("data", data.get("items", []))
        )
        if isinstance(items, dict):
            items = [items]
        if not isinstance(items, list):
            console.print(f"[yellow]  items is not a list: {type(items)}[/yellow]")
            return patients

        for item in items:
            if not isinstance(item, dict):
                continue

            paciente_id = self._get_field(
                item, "cd_paciente", "paciente", "id", "idPaciente",
                "id_paciente", "pacienteId", "nr_paciente", "codigo"
            )
            nome = self._get_field(
                item, "nm_paciente", "nome", "paciente_nome", "nomePaciente",
                "nome_paciente", "ds_paciente", "nomeCompleto"
            )
            data_nasc = self._get_field(
                item, "dt_nasc", "dt_nascimento", "data_nascimento",
                "dataNascimento", "nascimento", "dtNascimento"
            )
            convenio = self._get_field(
                item, "ds_convenio", "nm_convenio", "convenio",
                "nomeConvenio", "plano"
            )

            # Also grab telefone and prontuario from agenda (bonus data)
            telefone = self._get_field(
                item, "nr_telefone_celular", "telefone_celular", "celular"
            )
            prontuario = self._get_field(
                item, "nr_prontuario", "prontuario"
            )
            idade = self._get_field(
                item, "ds_idade", "idade"
            )

            if paciente_id and nome:
                patients.append(
                    AgendaPatient(
                        paciente_id=paciente_id,
                        nome=nome,
                        data_nasc=data_nasc,
                        convenio=convenio,
                        data_consulta=day,
                        telefone_celular=telefone,
                        prontuario=prontuario,
                        idade=idade,
                    )
                )

        return patients

    def _parse_dom(self, day: date) -> list[AgendaPatient]:
        """Fallback: parse patient list from the DOM table."""
        patients = []
        try:
            rows = self.page.locator("table tbody tr").all()
        except Exception:
            return patients

        for row in rows:
            try:
                # Find the link with the patient name
                link = row.locator("td a").first
                if not link.is_visible(timeout=1000):
                    continue
                nome = link.inner_text().strip()
                href = link.get_attribute("href") or ""

                # Extract patient ID from href like:
                # /atendimento/paciente/ultimos-atendimentos/642877/530052?...
                parts = href.split("?")[0].split("/")
                paciente_id = None
                for i, part in enumerate(parts):
                    if part == "ultimos-atendimentos" and i + 1 < len(parts):
                        paciente_id = parts[i + 1]
                        break

                if not paciente_id or not nome:
                    continue

                # Find which cell has the link, then data_nasc is +1, convenio is +2
                cells = row.locator("td").all()
                data_nasc = None
                convenio = None

                # Find the cell index containing the link
                link_cell_idx = None
                for idx, cell in enumerate(cells):
                    if cell.locator("a").count() > 0:
                        link_cell_idx = idx
                        break

                if link_cell_idx is not None:
                    nasc_idx = link_cell_idx + 1
                    conv_idx = link_cell_idx + 2
                    if nasc_idx < len(cells):
                        data_nasc = cells[nasc_idx].inner_text().strip() or None
                    if conv_idx < len(cells):
                        convenio = cells[conv_idx].inner_text().strip() or None

                patients.append(
                    AgendaPatient(
                        paciente_id=paciente_id,
                        nome=nome,
                        data_nasc=data_nasc,
                        convenio=convenio,
                        data_consulta=day,
                    )
                )
            except Exception:
                continue

        return patients
