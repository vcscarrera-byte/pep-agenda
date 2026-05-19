"""Simplified patient extractor v2: nome + telefone + email + PDF da última consulta."""

import re
import time
from datetime import datetime
from typing import Any

from playwright.sync_api import Page
from rich.console import Console

from config.settings import Settings
from core.models import ExtractionStatus, Patient
from scraper.agenda_crawler import AgendaPatient
from scraper.interceptor import RestInterceptor

console = Console()


def _get_field(data: dict, *keys: str) -> Any | None:
    """Get first matching field from dict, trying original, UPPER, and lower keys."""
    for key in keys:
        for variant in (key, key.upper(), key.lower()):
            val = data.get(variant)
            if val is not None and str(val).strip():
                return val
    return None


class PatientExtractor:
    """Extracts patient data from PEP: nome, telefone, email, PDF consulta."""

    def __init__(
        self,
        page: Page,
        interceptor: RestInterceptor,
        settings: Settings,
        jwt_token: str | None = None,
    ):
        self.page = page
        self.interceptor = interceptor
        self.settings = settings
        self.jwt_token = jwt_token  # Bearer token for API calls

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    def extract(self, agenda_patient: AgendaPatient) -> Patient:
        """Extract simplified data for a single patient."""
        pid = agenda_patient.paciente_id
        notes: list[str] = []

        patient = Patient(
            paciente_id=pid,
            nome=agenda_patient.nome,
        )

        # Pre-populate from agenda data
        if agenda_patient.telefone_celular:
            patient.telefone_celular = re.sub(r"[^\d]", "", agenda_patient.telefone_celular)
        if agenda_patient.prontuario:
            patient.prontuario = agenda_patient.prontuario

        try:
            # Step 1: Navigate to patient page
            self._navigate_to_patient(pid)

            # Step 2: Extract UUID from cabecalho API (lightweight)
            self._extract_uuid(patient)

            # Step 3: Try to get email (3 strategies)
            self._extract_email(patient, pid, notes)

            # Step 4: Download PDF da última consulta
            self._download_last_consultation_pdf(patient, pid, notes)

            # Determine status
            if patient.telefone_celular and patient.email and patient.pdf_path:
                patient.extraction_status = ExtractionStatus.SUCCESS
            elif patient.nome:
                patient.extraction_status = ExtractionStatus.PARTIAL
            else:
                patient.extraction_status = ExtractionStatus.ERROR

        except Exception as e:
            notes.append(f"Error: {e}")
            if patient.nome:
                patient.extraction_status = ExtractionStatus.PARTIAL
            else:
                patient.extraction_status = ExtractionStatus.ERROR

        if notes:
            patient.extraction_notes = "; ".join(notes)

        return patient

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _close_extra_pages(self) -> None:
        """Close all popup/tab pages except the main one."""
        try:
            pages = self.page.context.pages
            for p in pages:
                if p != self.page and not p.is_closed():
                    p.close()
        except Exception:
            pass

    def _handle_motivo_acesso(self) -> bool:
        """Handle 'Motivo do Acesso' modal that appears for non-primary patients."""
        try:
            # Check if the modal with "Motivo do Acesso" is visible
            modal = self.page.locator("text=Motivo do Acesso:")
            if not modal.is_visible(timeout=2000):
                return False

            console.print("[dim]    Modal 'Motivo do Acesso' detectado — preenchendo...[/dim]")

            # Select "Assistência ao paciente" from the dropdown
            select = self.page.locator("select, .form-control").filter(has_text="Selecione")
            if select.count() == 0:
                # Try broader selector for the dropdown near "Motivo do Acesso"
                select = self.page.locator("select").first

            if select.count() > 0:
                select.first.select_option(label="Assistência ao paciente")
                time.sleep(0.5)
            else:
                # Try clicking the dropdown and selecting the option
                dropdown = self.page.locator("[class*='select'], [class*='dropdown']").filter(
                    has_text="Selecione"
                )
                if dropdown.count() > 0:
                    dropdown.first.click()
                    time.sleep(0.5)
                    option = self.page.locator("text=Assistência ao paciente")
                    if option.count() > 0:
                        option.first.click()
                        time.sleep(0.5)

            # Click "Salvar"
            salvar_btn = self.page.locator("button:has-text('Salvar')")
            if salvar_btn.count() > 0:
                salvar_btn.first.click(timeout=5000)
                time.sleep(2)
                console.print("[dim]    Modal 'Motivo do Acesso' preenchido.[/dim]")
                return True

        except Exception:
            # If anything fails, try to close the modal
            try:
                cancelar = self.page.locator("button:has-text('Cancelar')")
                if cancelar.count() > 0:
                    cancelar.first.click(timeout=2000)
                    time.sleep(1)
            except Exception:
                pass
        return False

    def _dismiss_overlays(self) -> None:
        """Dismiss any modal overlay that might be blocking interactions."""
        # First check for "Motivo do Acesso" modal (non-primary doctor)
        self._handle_motivo_acesso()

        try:
            modals = self.page.locator("ngb-modal-window, .modal.show, [role='dialog']")
            for i in range(modals.count()):
                modal = modals.nth(i)
                if modal.is_visible(timeout=1000):
                    close_btn = modal.locator(
                        "button.close, button:has-text('Fechar'), "
                        "button:has-text('×'), button[aria-label='Close'], "
                        ".btn-close"
                    )
                    if close_btn.count() > 0:
                        close_btn.first.click(timeout=2000)
                        time.sleep(0.5)
                    else:
                        self.page.keyboard.press("Escape")
                        time.sleep(0.5)
        except Exception:
            try:
                self.page.keyboard.press("Escape")
                time.sleep(0.5)
            except Exception:
                pass

    def _navigate_to_patient(self, paciente_id: str) -> None:
        """Navigate to patient's main page (últimos atendimentos)."""
        self.interceptor.clear()
        url = (
            f"{self.settings.base_url}/atendimento/paciente/"
            f"ultimos-atendimentos/{paciente_id}/{self.settings.medico_id}"
        )
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(3)
            try:
                self.page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:
                time.sleep(3)
        except Exception:
            time.sleep(5)

        self._dismiss_overlays()

    # ------------------------------------------------------------------
    # Step 2: UUID from cabecalho
    # ------------------------------------------------------------------

    def _extract_uuid(self, patient: Patient) -> None:
        """Extract UUID and nome from cabecalho API (lightweight)."""
        cabecalho = self.interceptor.get("cabecalho/dados")
        if not cabecalho or not isinstance(cabecalho, dict):
            return

        pac_obj = cabecalho.get("paciente", {})
        if isinstance(pac_obj, dict) and pac_obj:
            # UUID
            uid = pac_obj.get("uid")
            if uid:
                patient.uuid = str(uid)

            # Prontuario
            prontuario = _get_field(pac_obj, "prontuario", "nr_prontuario")
            if prontuario and not patient.prontuario:
                patient.prontuario = str(prontuario)

            # Nome (better quality from cabecalho)
            pf = pac_obj.get("pessoa_fisica", {})
            if isinstance(pf, dict):
                nome = _get_field(pf, "nome", "nm_paciente")
                if nome:
                    patient.nome = str(nome)

    # ------------------------------------------------------------------
    # Step 3: Email extraction (3 strategies)
    # ------------------------------------------------------------------

    def _extract_email(self, patient: Patient, paciente_id: str, notes: list[str]) -> None:
        """Extract email and telefone via API call with JWT token."""

        # Strategy 1: Direct API call using JWT token (most reliable)
        if self.jwt_token:
            try:
                api_url = (
                    f"{self.settings.api_url}/api/tasy/paciente/"
                    f"{paciente_id}/dadosInfoPaciente"
                )
                resp = self.page.request.get(
                    api_url,
                    headers={"Authorization": self.jwt_token},
                )
                if resp.ok:
                    data = resp.json()
                    email = _get_field(data, "ds_email", "email", "e_mail")
                    if email and "@" in str(email):
                        patient.email = str(email).strip()
                        console.print(f"[dim]    Email via API: {patient.email}[/dim]")

                    tel = _get_field(data, "nr_telefone_celular", "telefone_celular")
                    if tel and not patient.telefone_celular:
                        patient.telefone_celular = re.sub(r"[^\d]", "", str(tel))
                        console.print(f"[dim]    Telefone via API: {patient.telefone_celular}[/dim]")

                    if patient.email:
                        return
                else:
                    console.print(f"[dim]    API dadosInfoPaciente: {resp.status}[/dim]")
            except Exception as e:
                console.print(f"[dim]    API call falhou: {e}[/dim]")

        # Strategy 2: Check intercepted dadosPaciente (loaded during page navigation)
        dados_pac = self.interceptor.get("dadosPaciente")
        if dados_pac and isinstance(dados_pac, dict):
            email = _get_field(dados_pac, "ds_email", "email", "e_mail")
            if email and "@" in str(email):
                patient.email = str(email).strip()
                console.print(f"[dim]    Email via dadosPaciente: {patient.email}[/dim]")
                return

            tel = _get_field(dados_pac, "nr_telefone_celular", "telefone_celular",
                             "celular", "nr_fone_celular")
            if tel and not patient.telefone_celular:
                patient.telefone_celular = re.sub(r"[^\d]", "", str(tel))

        if not patient.email:
            notes.append("Email: nao encontrado nas APIs")

    # ------------------------------------------------------------------
    # Step 4: PDF download da última consulta
    # ------------------------------------------------------------------

    def _download_last_consultation_pdf(
        self, patient: Patient, paciente_id: str, notes: list[str]
    ) -> None:
        """Download PDF of last consultation by profissional Vinicius Carrera.

        The PEP system uses ngx-datatable (not standard <table>).
        Each row is a `datatable-row-wrapper` with `datatable-body-cell` cells.
        The last cell contains action buttons as `app-btn` components.
        The PDF button uses icon="la-file-pdf-o".
        """
        self._dismiss_overlays()

        try:
            # Wait for ngx-datatable to render
            datatable = self.page.locator("ngx-datatable")
            try:
                datatable.first.wait_for(state="visible", timeout=10000)
                # Extra wait for rows to render (virtualized)
                time.sleep(2)
            except Exception:
                notes.append("PDF: ngx-datatable nao encontrada")
                console.print("[dim]    ngx-datatable nao encontrada[/dim]")
                return

            # Get all row wrappers
            rows = self.page.locator("datatable-row-wrapper")
            row_count = rows.count()
            if row_count == 0:
                # Retry after a longer wait (virtualized table may be slow)
                time.sleep(3)
                row_count = rows.count()

            if row_count == 0:
                notes.append("PDF: tabela sem linhas")
                console.print("[dim]    ngx-datatable sem linhas[/dim]")
                return

            console.print(f"[dim]    Tabela: {row_count} atendimentos encontrados[/dim]")

            # Find row with "Vinicius Carrera" (case-insensitive)
            target_row = None
            target_row_text = ""
            for i in range(row_count):
                row = rows.nth(i)
                try:
                    text = row.inner_text(timeout=3000)
                    if re.search(r"vinicius\s+carrera", text, re.IGNORECASE):
                        target_row = row
                        target_row_text = text
                        console.print(f"[dim]    Consulta Vinicius Carrera (linha {i+1})[/dim]")
                        break
                except Exception:
                    continue

            # Fallback: use first row
            if target_row is None:
                target_row = rows.first
                try:
                    target_row_text = target_row.inner_text(timeout=3000)
                except Exception:
                    target_row_text = ""
                notes.append("PDF: Vinicius Carrera nao encontrado, usando primeira linha")
                console.print("[dim]    Vinicius Carrera nao encontrado, usando primeira linha[/dim]")

            # Extract date from row text for filename and record
            date_match = re.search(r"(\d{2}/\d{2}/\d{4})", target_row_text)
            if date_match:
                patient.data_consulta_pdf = date_match.group(1)
                data_consulta = date_match.group(1).replace("/", "-")
            else:
                data_consulta = "sem-data"

            # Click on the row to select it — this reveals the action buttons
            # (they are hidden by CSS until the row is selected/hovered)
            try:
                target_row.locator("datatable-body-cell").nth(1).click(timeout=5000)
                time.sleep(1)
            except Exception:
                target_row.click(timeout=5000)
                time.sleep(1)

            # Find the PDF button inside the target row
            # The button has icon class "la-file-pdf-o" inside the last cell
            pdf_btn = target_row.locator('app-btn[icon="la-file-pdf-o"] button')
            if pdf_btn.count() == 0:
                # Broader: any button with pdf-related icon in the row
                pdf_btn = target_row.locator(
                    'button:has(i.la-file-pdf-o), '
                    'button:has(i[class*="pdf"]), '
                    'app-btn:first-of-type button'
                )

            if pdf_btn.count() == 0:
                # Last resort: find the last cell's first button
                last_cell = target_row.locator("datatable-body-cell").last
                pdf_btn = last_cell.locator("button").first

            if pdf_btn.count() == 0:
                notes.append("PDF: botao PDF nao encontrado na linha")
                console.print("[dim]    Botao PDF nao encontrado na linha[/dim]")
                return

            console.print(f"[dim]    Clicando botao PDF ({pdf_btn.count()} encontrado(s))[/dim]")

            # Prepare PDF directory and filename
            self.settings.pdf_dir.mkdir(parents=True, exist_ok=True)
            nome_clean = re.sub(r"[^\w\s-]", "", patient.nome)
            nome_clean = re.sub(r"\s+", "_", nome_clean.strip())[:50]
            pdf_filename = f"{paciente_id}_{nome_clean}_{data_consulta}.pdf"
            pdf_path = self.settings.pdf_dir / pdf_filename

            downloaded = False

            # PEP behavior: the PDF button uses ngbTooltip with triggers="click:blur".
            # First click shows the tooltip "Relatório da Consulta".
            # Second click opens a new tab (popup) with the PDF URL:
            #   /app/atendimento/relatorio/consulta/{uuid}/{atendimento_id}
            # So we need: click once (tooltip), then click again with expect_popup.

            # Click 1: activate tooltip
            pdf_btn.first.click(timeout=5000)
            time.sleep(1)

            # Click 2: open PDF in new tab
            popup = None
            try:
                with self.page.context.expect_page(timeout=15000) as new_page_info:
                    pdf_btn.first.click(timeout=5000)
                popup = new_page_info.value
                popup.wait_for_load_state("domcontentloaded", timeout=30000)
                time.sleep(3)

                popup_url = popup.url
                console.print(f"[dim]    PDF popup: {popup_url[:100]}[/dim]")

                # The popup opens the report URL — try to save as PDF
                # Strategy A: Use page.request to download from the URL
                if popup_url and "relatorio" in popup_url.lower():
                    try:
                        api_resp = self.page.request.get(popup_url)
                        if api_resp and api_resp.ok:
                            body = api_resp.body()
                            if body and len(body) > 100:
                                pdf_path.write_bytes(body)
                                downloaded = True
                                console.print(
                                    f"[green]    PDF baixado via API request: "
                                    f"{pdf_filename} ({len(body)} bytes)[/green]"
                                )
                    except Exception:
                        pass

                # Strategy B: Print the popup page to PDF (Playwright)
                if not downloaded:
                    try:
                        pdf_bytes = popup.pdf()
                        if pdf_bytes and len(pdf_bytes) > 100:
                            pdf_path.write_bytes(pdf_bytes)
                            downloaded = True
                            console.print(
                                f"[green]    PDF via popup.pdf(): "
                                f"{pdf_filename} ({len(pdf_bytes)} bytes)[/green]"
                            )
                    except Exception as e:
                        console.print(f"[dim]    popup.pdf() falhou: {e}[/dim]")

                # Strategy C: Use evaluate to fetch the content
                if not downloaded and popup_url and not popup_url.startswith("blob:"):
                    try:
                        pdf_data = popup.evaluate("""
                            async () => {
                                try {
                                    const resp = await fetch(window.location.href, {credentials: 'include'});
                                    const blob = await resp.blob();
                                    const reader = new FileReader();
                                    return new Promise((resolve) => {
                                        reader.onload = () => resolve(reader.result);
                                        reader.readAsDataURL(blob);
                                    });
                                } catch(e) { return null; }
                            }
                        """)
                        if pdf_data and pdf_data.startswith("data:"):
                            import base64
                            # Remove "data:...;base64," prefix
                            b64_data = pdf_data.split(",", 1)[1]
                            raw_bytes = base64.b64decode(b64_data)
                            if len(raw_bytes) > 100:
                                pdf_path.write_bytes(raw_bytes)
                                downloaded = True
                                console.print(
                                    f"[green]    PDF via fetch+base64: "
                                    f"{pdf_filename} ({len(raw_bytes)} bytes)[/green]"
                                )
                    except Exception as e:
                        console.print(f"[dim]    fetch+base64 falhou: {e}[/dim]")

            except Exception as e:
                console.print(f"[dim]    Popup nao abriu: {e}[/dim]")
                # Fallback: try clicking once more with expect_download
                try:
                    with self.page.expect_download(timeout=15000) as dl_info:
                        pdf_btn.first.click(timeout=5000)
                    download = dl_info.value
                    download.save_as(str(pdf_path))
                    downloaded = True
                    console.print(f"[green]    PDF via download: {pdf_filename}[/green]")
                except Exception:
                    pass
            finally:
                # Always close popup tabs to avoid accumulation
                self._close_extra_pages()

            if downloaded:
                patient.pdf_path = str(pdf_path)
                patient.pdf_downloaded_at = datetime.now()
            else:
                notes.append("PDF: todas as estrategias de download falharam")
                console.print("[yellow]    Todas estrategias de download falharam[/yellow]")

        except Exception as e:
            notes.append(f"PDF: {e}")
            console.print(f"[dim]    PDF erro: {e}[/dim]")
