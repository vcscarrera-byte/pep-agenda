"""WhatsApp Business API (Meta) sender.

Envia mensagens de texto simples. Funciona dentro da janela de 24h de conversa ativa.
Para envios automáticos fora da janela, use um template aprovado pela Meta e ajuste
o payload para type='template'.
"""
import requests
from config.settings import settings

_API_VERSION = "v21.0"


def send_whatsapp(message: str) -> bool:
    if not all([settings.notify_whatsapp_phone_id,
                settings.notify_whatsapp_token,
                settings.notify_whatsapp_to]):
        print("[WhatsApp] Não configurado — pulando.")
        return False
    url = f"https://graph.facebook.com/{_API_VERSION}/{settings.notify_whatsapp_phone_id}/messages"
    headers = {
        "Authorization": f"Bearer {settings.notify_whatsapp_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": settings.notify_whatsapp_to,
        "type": "text",
        "text": {"body": message},
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"[WhatsApp] Erro: {e}")
        return False
