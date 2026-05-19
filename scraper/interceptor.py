import json
from typing import Any

from playwright.sync_api import Page, Response
from rich.console import Console

console = Console()


class RestInterceptor:
    """Intercepts REST API responses from pep-api.oncologiador.com.br.

    Registers response handlers that capture JSON data when the browser
    makes API calls, allowing direct access to structured data without
    DOM scraping.
    """

    def __init__(self, page: Page):
        self.page = page
        self._captured: dict[str, Any] = {}
        self._listening = False

    def start(self) -> None:
        """Start intercepting API responses."""
        if self._listening:
            return
        self.page.on("response", self._handle_response)
        self._listening = True

    def stop(self) -> None:
        """Stop intercepting (removes handler)."""
        if self._listening:
            self.page.remove_listener("response", self._handle_response)
            self._listening = False

    def clear(self) -> None:
        """Clear all captured data."""
        self._captured.clear()

    def get(self, url_pattern: str) -> Any | None:
        """Get captured JSON for a URL pattern."""
        for url, data in self._captured.items():
            if url_pattern in url:
                return data
        return None

    def wait_for(self, url_pattern: str, timeout: float = 10.0) -> Any | None:
        """Wait for a specific API response to be captured."""
        import time

        start = time.time()
        while time.time() - start < timeout:
            result = self.get(url_pattern)
            if result is not None:
                return result
            time.sleep(0.2)
        return None

    def _handle_response(self, response: Response) -> None:
        """Handler called for every network response."""
        url = response.url
        if "pep-api" not in url:
            return
        if response.status not in (200, 201):
            return
        try:
            content_type = response.headers.get("content-type", "")
            if "json" in content_type:
                body = response.json()
                self._captured[url] = body
        except Exception:
            pass
