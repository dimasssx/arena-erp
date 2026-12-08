"""Componentes reutilizaveis de UI, formatacao R$, badges e helpers de usuario."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import streamlit as st


def format_brl(value: float | int | None) -> str:
    """Formata valor numerico no padrao monetario brasileiro (R$ 1.234,56)."""
    if value is None:
        return "R$ 0,00"
    num = float(value)
    formatted = f"{num:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def format_date_br(value: date | datetime | str | None) -> str:
    if value is None:
        return "-"
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y %H:%M")
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    return str(value)


def get_current_user_email() -> str:
    """Retorna o e-mail do usuario autenticado para auditoria (created_by)."""
    email = st.session_state.get("user_email")
    if email:
        return str(email)
    try:
        if getattr(st.user, "is_logged_in", False) and getattr(st.user, "email", None):
            return str(st.user.email)
    except Exception:
        pass
    return "sistema@complexo.local"


STATUS_COLORS: dict[str, tuple[str, str]] = {
    "ATIVO": ("#DCFCE7", "#166534"),
    "PAGO": ("#DCFCE7", "#166534"),
    "RECEBIDA": ("#DCFCE7", "#166534"),
    "CONCLUIDA": ("#DCFCE7", "#166534"),
    "FINALIZADA": ("#DCFCE7", "#166534"),
    "PENDENTE": ("#FEF3C7", "#92400E"),
    "AGENDADA": ("#DBEAFE", "#1E40AF"),
    "ABERTA": ("#DBEAFE", "#1E40AF"),
    "EM_ANDAMENTO": ("#E0E7FF", "#3730A3"),
    "EM_EXECUCAO": ("#E0E7FF", "#3730A3"),
    "MANUTENCAO": ("#FFEDD5", "#9A3412"),
    "ATRASADO": ("#FEE2E2", "#991B1B"),
    "CANCELADA": ("#F1F5F9", "#475569"),
    "CANCELADO": ("#F1F5F9", "#475569"),
    "INATIVO": ("#F1F5F9", "#475569"),
    "NO_SHOW": ("#FCE7F3", "#9D174D"),
}


def render_status_badge(status: str) -> str:
    """Retorna HTML de um badge colorido para status."""
    bg, fg = STATUS_COLORS.get(status, ("#E2E8F0", "#334155"))
    return (
        f"<span style='background:{bg};color:{fg};padding:2px 10px;"
        f"border-radius:999px;font-size:0.78rem;font-weight:600;'>{status}</span>"
    )


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(f"## {title}")
    st.caption(subtitle)
    st.divider()


def render_kpi_card(label: str, value: str, delta: str | None = None, help_text: str | None = None) -> None:
    st.metric(label=label, value=value, delta=delta, help=help_text)


def handle_exception(exc: Exception, prefix: str = "Erro") -> None:
    """Exibe mensagens de erro amigaveis na interface."""
    from services import BusinessRuleError

    if isinstance(exc, BusinessRuleError):
        st.warning(f"⚠️ {exc}")
    else:
        st.error(f"❌ {prefix}: {exc}")


def show_flash_message(key: str = "flash_success") -> None:
    msg = st.session_state.pop(key, None)
    if msg:
        st.success(msg)


def set_flash_message(message: str, key: str = "flash_success") -> None:
    st.session_state[key] = message
