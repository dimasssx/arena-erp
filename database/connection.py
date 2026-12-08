"""Gerenciamento de conexao e transacoes com o PostgreSQL (Supabase)."""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine


def _resolve_database_url() -> str:
    """Resolve DATABASE_URL via st.secrets ou variavel de ambiente."""
    url: str | None = None
    try:
        if "DATABASE_URL" in st.secrets:
            url = str(st.secrets["DATABASE_URL"]).strip()
    except Exception:
        url = None

    if not url:
        url = os.getenv("DATABASE_URL", "").strip()

    if not url:
        raise RuntimeError(
            "DATABASE_URL nao configurada. Defina em `.streamlit/secrets.toml` "
            "(ou nos Secrets do Streamlit Cloud) ou na variavel de ambiente DATABASE_URL."
        )

    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif url.startswith("postgresql://") and "+psycopg2" not in url:
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)

    return url


@st.cache_resource(show_spinner=False)
def get_engine() -> Engine:
    """Cria e faz cache do Engine SQLAlchemy 2.0 com pool resiliente."""
    database_url = _resolve_database_url()
    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=300,
        future=True,
    )


@contextmanager
def get_transaction() -> Iterator[Connection]:
    """Abre uma transacao atomica (commit automatico ou rollback em erro)."""
    engine = get_engine()
    with engine.begin() as conn:
        yield conn


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Abre uma conexao para consultas de leitura."""
    engine = get_engine()
    with engine.connect() as conn:
        yield conn


def check_connection() -> tuple[bool, str]:
    """Testa a conectividade com o banco de dados."""
    try:
        with get_connection() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Conexao com PostgreSQL (Supabase) estabelecida com sucesso."
    except Exception as exc:
        return False, f"Erro ao conectar ao banco de dados: {exc}"
