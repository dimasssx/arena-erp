"""Entry point do ERP - Complexo Desportivo (Futebol Society + Bar/Loja)."""

from __future__ import annotations

import os
from dotenv import load_dotenv
import streamlit as st

load_dotenv()

st.set_page_config(
    page_title="ArenaERP | Complexo Desportivo",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _is_dev_mode() -> bool:
    return os.getenv("DEV_MODE", "false").strip().lower() in ("1", "true", "yes")


def _get_allowed_emails() -> set[str]:
    """Retorna o conjunto de e-mails autorizados configurados em ALLOWED_EMAILS (Secrets ou env)."""
    raw = None
    try:
        if "ALLOWED_EMAILS" in st.secrets:
            raw = st.secrets["ALLOWED_EMAILS"]
        elif "auth" in st.secrets:
            auth_sec = st.secrets["auth"]
            if "ALLOWED_EMAILS" in auth_sec:
                raw = auth_sec["ALLOWED_EMAILS"]
            elif "google" in auth_sec and "ALLOWED_EMAILS" in auth_sec["google"]:
                raw = auth_sec["google"]["ALLOWED_EMAILS"]
    except Exception:
        raw = None

    if raw is None:
        raw = os.getenv("ALLOWED_EMAILS", "").strip()

    if not raw:
        return set()

    if isinstance(raw, str):
        items = [e.strip().lower() for e in raw.split(",") if e.strip()]
    else:
        items = [str(e).strip().lower() for e in raw if str(e).strip()]

    return set(items)


def _authenticate() -> bool:
    """Garante autenticacao via Google OAuth (st.login) ou fallback DEV_MODE local."""
    # Modo de desenvolvimento local (desativado por padrao em producao)
    if _is_dev_mode():
        if st.session_state.get("dev_logged_in"):
            return True

        st.markdown(
            """
            <div style="max-width:520px;margin:60px auto;padding:32px;border-radius:16px;
                        background:#ffffff;border:1px solid #e2e8f0;box-shadow:0 8px 24px rgba(15,23,42,0.06);">
                <h2 style="margin-top:0;color:#1B7A43;">⚽ ArenaERP — Modo Desenvolvimento</h2>
                <p style="color:#475569;">Variavel <code>DEV_MODE=true</code> ativa. Informe um e-mail para testes locais.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        col_l, col_c, col_r = st.columns([1, 2, 1])
        with col_c:
            with st.form("dev_login_form"):
                dev_name = st.text_input("Nome", value="Administrador Local")
                dev_email = st.text_input("E-mail (usado em created_by)", value="admin@complexo.local")
                if st.form_submit_button("Entrar em Modo DEV", type="primary", use_container_width=True):
                    st.session_state["dev_logged_in"] = True
                    st.session_state["user_name"] = dev_name.strip() or "Admin Local"
                    st.session_state["user_email"] = dev_email.strip() or "admin@complexo.local"
                    st.rerun()
        return False

    # Autenticacao obrigatoria com Google via Streamlit OIDC
    try:
        is_logged = bool(getattr(st.user, "is_logged_in", False))
    except Exception:
        is_logged = False

    if is_logged:
        user_email = str(getattr(st.user, "email", None) or "").strip().lower()
        user_name = getattr(st.user, "name", None) or "Usuario"
        allowed_emails = _get_allowed_emails()

        if allowed_emails and user_email not in allowed_emails:
            st.session_state.pop("user_name", None)
            st.session_state.pop("user_email", None)
            col_l, col_c, col_r = st.columns([1, 2, 1])
            with col_c:
                st.markdown(
                    f"""
                    <div style="margin-top:64px;padding:36px;border-radius:16px;text-align:center;
                                background:#ffffff;border:1px solid #fecaca;box-shadow:0 10px 30px rgba(15,23,42,0.06);">
                        <div style="font-size:3rem;">🚫</div>
                        <h2 style="margin:8px 0 6px 0;color:#991B1B;">Acesso Restrito</h2>
                        <p style="color:#475569;font-size:1rem;">
                            A conta <strong>{user_email or 'desconhecida'}</strong> nao tem permissao para acessar o ArenaERP.
                        </p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.write("")
                if st.button("Sair e trocar de conta", type="primary", use_container_width=True):
                    st.logout()
            return False

        st.session_state["user_name"] = user_name
        st.session_state["user_email"] = user_email or "usuario@google.com"
        return True

    # Tela de boas-vindas limpa antes do login
    col_l, col_c, col_r = st.columns([1, 2, 1])
    with col_c:
        st.markdown(
            """
            <div style="margin-top:64px;padding:36px;border-radius:16px;text-align:center;
                        background:#ffffff;border:1px solid #e2e8f0;box-shadow:0 10px 30px rgba(15,23,42,0.06);">
                <div style="font-size:3rem;">⚽</div>
                <h1 style="margin:8px 0 4px 0;color:#0F172A;">ArenaERP</h1>
                <p style="color:#475569;font-size:1.02rem;margin-bottom:24px;">
                    Sistema Integrado de Gestao para Complexo Desportivo de Futebol Society, Bar e Loja.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        if st.button("🔐 Entrar com Google", type="primary", use_container_width=True):
            try:
                st.login("google")
            except Exception as exc:
                st.error(
                    f"Erro ao iniciar autenticacao Google. Verifique `[auth]` e `[auth.google]` "
                    f"no `.streamlit/secrets.toml` (ou Secrets do Streamlit Cloud). Detalhe: {exc}"
                )
    return False


def _render_sidebar_user() -> None:
    with st.sidebar:
        st.markdown("### ⚽ ArenaERP")
        st.caption("Complexo Desportivo • Society + Bar/Loja")
        st.divider()
        st.markdown(f"**{st.session_state.get('user_name', 'Usuario')}**")
        st.caption(st.session_state.get("user_email", ""))
        if _is_dev_mode():
            st.caption("🧪 Ambiente: DEV_MODE")
            if st.button("Sair (DEV)", use_container_width=True):
                st.session_state.pop("dev_logged_in", None)
                st.session_state.pop("user_name", None)
                st.session_state.pop("user_email", None)
                st.rerun()
        else:
            if st.button("Sair da Conta", use_container_width=True):
                st.logout()
        st.divider()


if not _authenticate():
    st.stop()

_render_sidebar_user()

pages = [
    st.Page("ui/pages/01_cadastros.py", title="Cadastros Base", icon="🗂️", default=True),
    st.Page("ui/pages/02_compras.py", title="Compras", icon="🛒"),
    st.Page("ui/pages/03_estoque.py", title="Estoque", icon="📦"),
    st.Page("ui/pages/04_operacional.py", title="Reservas & Campos", icon="🏟️"),
    st.Page("ui/pages/05_vendas_bar.py", title="Vendas Bar & Loja", icon="🍻"),
    st.Page("ui/pages/06_financeiro.py", title="Financeiro", icon="💰"),
]

pg = st.navigation(pages)
pg.run()
