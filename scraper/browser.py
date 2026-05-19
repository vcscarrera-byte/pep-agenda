from playwright.sync_api import BrowserContext, Page, sync_playwright

from config.settings import Settings


class TasyBrowser:
    """Manages Playwright browser with persistent context for session reuse."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._playwright = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    def launch(self) -> Page:
        self.settings.browser_data_dir.mkdir(parents=True, exist_ok=True)
        self._playwright = sync_playwright().start()
        self._context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.settings.browser_data_dir),
            headless=self.settings.headless,
            viewport={"width": 1920, "height": 1080},
            locale="pt-BR",
            accept_downloads=True,
        )
        self._page = (
            self._context.pages[0]
            if self._context.pages
            else self._context.new_page()
        )
        return self._page

    @property
    def page(self) -> Page:
        if self._page is None:
            raise RuntimeError("Browser not launched. Call launch() first.")
        return self._page

    def close(self):
        if self._context:
            self._context.close()
        if self._playwright:
            self._playwright.stop()
        self._context = None
        self._page = None
        self._playwright = None

    def __enter__(self):
        self.launch()
        return self

    def __exit__(self, *args):
        self.close()
