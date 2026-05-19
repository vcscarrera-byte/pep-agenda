from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # PEP Oncologia D'Or
    base_url: str = "https://pep.oncologiador.com.br"
    api_url: str = "https://pep-api.oncologiador.com.br"
    medico_id: str = "530052"

    # Rate limiting
    request_delay: float = 1.5  # seconds between patient extractions

    # Database
    db_path: Path = Path("data/pep_pacientes.db")

    # PDF downloads
    pdf_dir: Path = Path("data/pdfs")

    # Browser
    headless: bool = False
    browser_data_dir: Path = Path("data/browser_profile")

    # Credentials (from .env only)
    username: str = ""
    password: str = ""
    password2: str = ""

    # Extraction
    years_back: int = 2

    # Notifications — WhatsApp Business API (Meta)
    notify_whatsapp_phone_id: str = ""   # phone_number_id da Meta
    notify_whatsapp_token: str = ""      # permanent access token
    notify_whatsapp_to: str = ""         # número destino com DDI (ex: 5521999999999)

    # Notifications — Telegram Bot
    notify_telegram_token: str = ""      # token do bot (@BotFather)
    notify_telegram_chat_id: str = ""    # chat_id ou channel_id (ex: -100123456789)

    # Notifications — Email (SMTP)
    notify_email_to: str = ""
    notify_smtp_host: str = "smtp.gmail.com"
    notify_smtp_port: int = 587
    notify_smtp_user: str = ""           # remetente (ex: ai.vinicius.carrera@mavimedi.com.br)
    notify_smtp_password: str = ""       # app password do Google Workspace

    model_config = {"env_file": ".env", "env_prefix": "PEP_", "extra": "ignore"}


settings = Settings()
