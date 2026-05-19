"""CSS selectors for PEP Oncologia D'Or pages.

All Tasy-specific selectors are isolated here.
If the UI changes, only this file needs updating.
"""


class AgendaSelectors:
    DATE_INPUT = 'input[placeholder="dd/mm/aaaa"]'
    SEARCH_BUTTON = 'button[type="submit"]'
    PATIENT_ROWS = "table tbody tr"
    PATIENT_NAME_LINK = "td a"  # link inside table cell with patient name


class PatientPageSelectors:
    # Header
    HEADER_PRONTUARIO = "text=Prontuário:"
    HEADER_PACIENTE = "text=Paciente:"
    HEADER_DATA_NASCIMENTO = "text=Data de Nascimento:"
    HEADER_DIAGNOSTICO = "text=Diagnóstico:"
    HEADER_ULT_TERAPIA = "text=Últ. terapia:"

    # Photo (click to open modal) - alt text discovered from live exploration
    PATIENT_PHOTO = 'img[alt*="Paciente"], img[alt*="paciente"], img.foto-paciente'

    # Sidebar menu links
    MENU_SUMARIO = 'a[href*="historico"]'
    MENU_TERAPIA = 'a[href*="terapia-antineoplasica"]'
    MENU_DIAGNOSTICOS = 'a[href*="diagnostico"]'

    # Sumário Clínico section
    SUMARIO_HISTORICO = "textarea, .historico-texto, div.historico"
    SUMARIO_PRIMEIRA_CONSULTA = "text=Primeira Consulta:"
    SUMARIO_ULTIMA_CONSULTA = "text=Última Consulta:"

    # Modal Dados Pessoais
    MODAL_DIALOG = ".modal-dialog, .modal-content, [role='dialog']"
    MODAL_TELEFONE = "text=Telefone Celular:"
    MODAL_EMAIL = "text=Email:"
    MODAL_CLOSE = "button:has-text('Fechar')"

    # Logged in indicator
    LOGGED_IN = "text=Olá,"
