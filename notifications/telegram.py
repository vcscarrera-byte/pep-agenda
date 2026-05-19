import requests
from config.settings import settings


def send_telegram(message: str) -> bool:
    if not settings.notify_telegram_token or not settings.notify_telegram_chat_id:
        print("[Telegram] Não configurado — pulando.")
        return False
    url = f"https://api.telegram.org/bot{settings.notify_telegram_token}/sendMessage"
    try:
        resp = requests.post(url, json={
            "chat_id": settings.notify_telegram_chat_id,
            "text": message,
            "parse_mode": "HTML",
        }, timeout=15)
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"[Telegram] Erro: {e}")
        return False
