"""Repositorio do Modulo de Compras."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def create_compra(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO compras (
                    fornecedor_id, data_compra, data_vencimento_pagamento,
                    valor_total, status, observacao, created_by
                )
                VALUES (
                    :fornecedor_id, :data_compra, :data_vencimento_pagamento,
                    :valor_total, 'PENDENTE', :observacao, :created_by
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def add_compra_item(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO compra_itens (compra_id, produto_id, quantidade, custo_unitario, subtotal)
                VALUES (:compra_id, :produto_id, :quantidade, :custo_unitario, :subtotal)
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def list_compras(conn: Connection, status: str | None = None) -> list[dict[str, Any]]:
    where = ""
    params: dict[str, Any] = {}
    if status and status != "TODOS":
        where = "WHERE c.status = :status"
        params["status"] = status

    rows = conn.execute(
        text(
            f"""
            SELECT c.id, c.fornecedor_id, f.razao_social AS fornecedor_nome,
                   c.data_compra, c.data_vencimento_pagamento, c.valor_total,
                   c.status, c.observacao, c.created_at, c.created_by
            FROM compras c
            JOIN fornecedores f ON f.id = c.fornecedor_id
            {where}
            ORDER BY c.created_at DESC
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]


def get_compra_by_id(conn: Connection, compra_id: int, for_update: bool = False) -> dict[str, Any] | None:
    lock = "FOR UPDATE" if for_update else ""
    row = conn.execute(
        text(
            f"""
            SELECT c.id, c.fornecedor_id, f.razao_social AS fornecedor_nome,
                   c.data_compra, c.data_vencimento_pagamento, c.valor_total,
                   c.status, c.observacao, c.created_at, c.created_by
            FROM compras c
            JOIN fornecedores f ON f.id = c.fornecedor_id
            WHERE c.id = :id
            {lock}
            """
        ),
        {"id": compra_id},
    ).mappings().first()
    return dict(row) if row else None


def list_compra_itens(conn: Connection, compra_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT ci.id, ci.compra_id, ci.produto_id, p.nome AS produto_nome,
                   p.unidade, ci.quantidade, ci.custo_unitario, ci.subtotal
            FROM compra_itens ci
            JOIN produtos p ON p.id = ci.produto_id
            WHERE ci.compra_id = :compra_id
            ORDER BY ci.id ASC
            """
        ),
        {"compra_id": compra_id},
    ).mappings().all()
    return [dict(r) for r in rows]


def update_compra_status(conn: Connection, compra_id: int, status: str) -> None:
    conn.execute(
        text("UPDATE compras SET status = :status WHERE id = :id"),
        {"id": compra_id, "status": status},
    )
