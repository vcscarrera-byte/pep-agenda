import time

from playwright.sync_api import Page
from rich.console import Console

from config.selectors import PatientPageSelectors
from config.settings import Settings

console = Console()


class TasyAuth:
    """Handles automated login with credentials from .env."""

    def __init__(self, page: Page, settings: Settings):
        self.page = page
        self.settings = settings

    def ensure_logged_in(self) -> None:
        """Navigate to agenda and ensure user is logged in."""
        url = f"{self.settings.base_url}/atendimento/agenda"
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(5)
        except Exception as e:
            console.print(f"[yellow]Navegacao lenta: {e}. Aguardando...[/yellow]")
            time.sleep(8)

        if self._is_logged_in():
            console.print("[green]Sessao ativa - ja logado.[/green]")
            time.sleep(3)
            return

        # Attempt automated login
        if self.settings.username and self.settings.password:
            console.print("[cyan]Fazendo login automatico...[/cyan]")
            self._auto_login()
        else:
            self._wait_manual_login()

    def _auto_login(self) -> None:
        """Automated login: user + password + PIN."""
        # Go to login page (or we may already be there after redirect)
        current = self.page.url
        if "/login" not in current:
            self.page.goto(
                f"{self.settings.base_url}/login",
                wait_until="domcontentloaded",
                timeout=30000,
            )
        time.sleep(3)

        # Step 1: Wait for and fill username and password
        usuario_input = self.page.locator('input[name="usuario"]')
        usuario_input.wait_for(state="visible", timeout=15000)
        usuario_input.fill(self.settings.username)
        password_input = self.page.locator('input[name="password"]')
        password_input.wait_for(state="visible", timeout=15000)
        password_input.fill(self.settings.password)
        self.page.click("#m_login_signin_submit")
        time.sleep(4)

        # Step 2: Fill PIN (second password)
        if self.settings.password2:
            try:
                pin_input = self.page.locator('input[name="password_pin"]')
                pin_input.wait_for(state="visible", timeout=8000)
                pin_input.fill(self.settings.password2)
                self.page.click("#m_login_signin_submit")
            except Exception:
                console.print(
                    "[yellow]Campo PIN nao apareceu - tentando sem ele.[/yellow]"
                )

        # Wait for login to complete
        time.sleep(8)

        if self._is_logged_in():
            console.print("[green]Login automatico bem-sucedido![/green]")
            # Navigate to agenda
            self.page.goto(
                f"{self.settings.base_url}/atendimento/agenda",
                wait_until="domcontentloaded",
                timeout=60000,
            )
            time.sleep(5)
        else:
            console.print(
                "[yellow]Login automatico falhou. Tentando login manual...[/yellow]"
            )
            self._wait_manual_login()

    def _wait_manual_login(self) -> None:
        """Fallback: wait for manual login."""
        console.print(
            "[yellow]Por favor, faca login no navegador que abriu.[/yellow]"
        )
        console.print(
            "[yellow]Aguardando login... (pressione Ctrl+C para cancelar)[/yellow]"
        )
        while not self._is_logged_in():
            time.sleep(2)
        console.print("[green]Login detectado! Iniciando extracao.[/green]")
        time.sleep(5)

    def _is_logged_in(self) -> bool:
        try:
            locator = self.page.locator(PatientPageSelectors.LOGGED_IN)
            return locator.is_visible(timeout=3000)
        except Exception:
            return False

    def check_session(self) -> bool:
        """Check if session is still valid (not expired)."""
        return self._is_logged_in()
