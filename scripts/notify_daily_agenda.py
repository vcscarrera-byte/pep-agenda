"""Agenda diária — lista pacientes do dia e envia via Telegram e WhatsApp.

Uso: python scripts/notify_daily_agenda.py [--date DD/MM/YYYY]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import argparse
import os
from datetime import date, datetime

from scraper.agenda_crawler import AgendaCrawler, AgendaPatient
from scraper.auth import TasyAuth
from scraper.browser import TasyBrowser
from scraper.interceptor import RestInterceptor
from notifications.telegram import send_telegram
from notifications.whatsapp import send_whatsapp
from config.settings import Settings

_DIAS_PT = {
    "Monday": "segunda-feira",
    "Tuesday": "terça-feira",
    "Wednesday": "quarta-feira",
    "Thursday": "quinta-feira",
    "Friday": "sexta-feira",
    "Saturday": "sábado",
    "Sunday": "domingo",
}


def _format_message(patients: list[AgendaPatient], target_date: date) -> str:
    dia_semana = _DIAS_PT.get(target_date.strftime("%A"), target_date.strftime("%A"))
    data_str = f"{target_date.strftime('%d/%m/%Y')} ({dia_semana})"
    total = len(patients)

    lines = [
        f"Agenda — {data_str}",
        f"Total: {total} paciente{'s' if total != 1 else ''}",
        "",
    ]

    if total == 0:
        lines.append("Nenhum paciente agendado.")
    else:
        for i, p in enumerate(patients, 1):
            nome = (p.nome or "—")[:40]
            idade = f", {p.idade}" if p.idade else ""
            conv = f" | {p.convenio[:25]}" if p.convenio else ""
            lines.append(f"{i}. {nome}{idade}{conv}")

    return "\n".join(lines)


def run(target_date: date | None = None) -> None:
    if target_date is None:
        target_date = date.today()

    os.environ["PEP_HEADLESS"] = "true"
    settings = Settings()

    print(f"[daily_agenda] Buscando agenda de {target_date.strftime('%d/%m/%Y')}...")

    try:
        with TasyBrowser(settings) as browser:
            page = browser.page
            auth = TasyAuth(page, settings)
            interceptor = RestInterceptor(page)
            interceptor.start()

            auth.ensure_logged_in()

            crawler = AgendaCrawler(page, interceptor, settings)
            patients = crawler.crawl(
                start_date=target_date,
                end_date=target_date,
                skip_initial_nav=True,
            )

            interceptor.stop()
    except Exception as e:
        error_msg = f"[daily_agenda] Erro ao acessar PEP: {e}"
        print(error_msg)
        send_telegram(f"ERRO agenda diária: {e}")
        sys.exit(1)

    message = _format_message(patients, target_date)

    print("\n--- AGENDA ---")
    print(message)
    print("--------------\n")

    ok_tg = send_telegram(message)
    ok_wa = send_whatsapp(message)

    print(f"  Telegram: {'OK' if ok_tg else 'FALHOU'}")
    print(f"  WhatsApp: {'OK' if ok_wa else 'FALHOU ou não configurado'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Envia agenda do dia via Telegram e WhatsApp")
    parser.add_argument(
        "--date",
        help="Data no formato DD/MM/YYYY (padrão: hoje)",
        default=None,
    )
    args = parser.parse_args()

    target = None
    if args.date:
        target = datetime.strptime(args.date, "%d/%m/%Y").date()

    run(target_date=target)
