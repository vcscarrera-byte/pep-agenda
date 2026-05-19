import os
import json
import urllib.request
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config.settings import settings


def _send_via_mailer(subject: str, body: str):
    """Envia pelo serviço mailer central. Retorna True/False se tentou,
    ou None se o mailer não está configurado (cai no SMTP de fallback)."""
    url = os.environ.get("MAILER_URL")
    token = os.environ.get("MAILER_TOKEN")
    if not (url and token and settings.notify_email_to):
        return None
    data = json.dumps({
        "to": settings.notify_email_to,
        "subject": subject,
        "body": body,
        "from_name": "pep-agenda",
    }).encode()
    req = urllib.request.Request(
        url.rstrip("/") + "/send",
        data=data,
        headers={"Content-Type": "application/json", "X-Mailer-Token": token},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            ok = r.status == 200
            print(f"[Email] via mailer: {'OK' if ok else 'HTTP '+str(r.status)}")
            return ok
    except Exception as e:
        print(f"[Email] mailer falhou ({e}); tentando SMTP direto")
        return None


def send_email(subject: str, body: str) -> bool:
    via = _send_via_mailer(subject, body)
    if via is not None:
        return via

    # ---- fallback SMTP (comportamento original) ----
    if not all([settings.notify_smtp_user, settings.notify_smtp_password, settings.notify_email_to]):
        print("[Email] Não configurado — pulando.")
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.notify_smtp_user
        msg["To"] = settings.notify_email_to
        msg.attach(MIMEText(body, "plain", "utf-8"))
        with smtplib.SMTP(settings.notify_smtp_host, settings.notify_smtp_port) as server:
            server.starttls()
            server.login(settings.notify_smtp_user, settings.notify_smtp_password)
            server.sendmail(settings.notify_smtp_user, settings.notify_email_to, msg.as_string())
        return True
    except Exception as e:
        print(f"[Email] Erro: {e}")
        return False
