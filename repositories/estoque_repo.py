"""Repositorio do Modulo de Estoque (append-only movimentacoes_estoque)."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def insert_movimentacao(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO movimentacoes_estoque (
                    produto_id, tipo, quantidade, saldo_anterior, saldo_novo,
                    referencia_modulo, referencia_id, motivo, created_by
                )
                VALUES (
                    :produto_id, :tipo, :quantidade, :saldo_anterior, :saldo_novo,
                    :referencia_modulo, :referencia_id, :motivo, :created_by
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def list_inventario(conn: Connection, somente_ativos: bool = True) -> list[dict[str, Any]]:
    where = "WHERE ativo = TRUE" if somente_ativos else ""
    rows = conn.execute(
        text(
            f"""
            SELECT id, nome, categoria, unidade, custo_unitario, preco_venda,
                   estoque_atual, estoque_minimo,
                   (estoque_atual <= estoque_minimo) AS alerta_ruptura,
                   (estoque_atual * custo_unitario) AS valor_estoque_custo,
                   ativo
            FROM produtos
            {where}
            ORDER BY (estoque_atual <= estoque_minimo) DESC, nome ASC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


def list_movimentacoes(
    conn: Connection,
    produto_id: int | None = None,
    tipo: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    limit: int = 500,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit}

    if produto_id:
        clauses.append("m.produto_id = :produto_id")
        params["produto_id"] = produto_id
    if tipo and tipo != "TODOS":
        clauses.append("m.tipo = :tipo")
        params["tipo"] = tipo
    if data_inicio:
        clauses.append("m.created_at::date >= :data_inicio")
        params["data_inicio"] = data_inicio
    if data_fim:
        clauses.append("m.created_at::date <= :data_fim")
        params["data_fim"] = data_fim

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    rows = conn.execute(
        text(
            f"""
            SELECT m.id, m.produto_id, p.nome AS produto_nome, p.unidade,
                   m.tipo, m.quantidade, m.saldo_anterior, m.saldo_novo,
                   m.referencia_modulo, m.referencia_id, m.motivo,
                   m.created_at, m.created_by
            FROM movimentacoes_estoque m
            JOIN produtos p ON p.id = m.produto_id
            {where_sql}
            ORDER BY m.created_at DESC, m.id DESC
            LIMIT :limit
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]
