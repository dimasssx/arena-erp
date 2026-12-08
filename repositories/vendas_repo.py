"""Repositorio do Modulo de Vendas (Bar / Comandas / Loja)."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def create_venda(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO vendas (
                    cliente_id, reserva_id, origem, valor_total,
                    forma_pagamento, status, created_by
                )
                VALUES (
                    :cliente_id, :reserva_id, :origem, 0,
                    NULL, 'ABERTA', :created_by
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def get_venda_by_id(conn: Connection, venda_id: int, for_update: bool = False) -> dict[str, Any] | None:
    lock = "FOR UPDATE" if for_update else ""
    row = conn.execute(
        text(
            f"""
            SELECT v.id, v.cliente_id, c.nome AS cliente_nome, c.tipo AS cliente_tipo,
                   c.dia_vencimento_mensalidade,
                   v.reserva_id, v.origem, v.valor_total, v.forma_pagamento,
                   v.status, v.created_at, v.created_by
            FROM vendas v
            LEFT JOIN clientes c ON c.id = v.cliente_id
            WHERE v.id = :id
            {lock}
            """
        ),
        {"id": venda_id},
    ).mappings().first()
    return dict(row) if row else None


def list_vendas(
    conn: Connection,
    status: str | None = None,
    origem: str | None = None,
    forma_pagamento: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: dict[str, Any] = {}

    if status and status != "TODOS":
        clauses.append("v.status = :status")
        params["status"] = status
    if origem and origem != "TODOS":
        clauses.append("v.origem = :origem")
        params["origem"] = origem
    if forma_pagamento and forma_pagamento != "TODOS":
        clauses.append("v.forma_pagamento = :forma_pagamento")
        params["forma_pagamento"] = forma_pagamento
    if data_inicio:
        clauses.append("v.created_at::date >= :data_inicio")
        params["data_inicio"] = data_inicio
    if data_fim:
        clauses.append("v.created_at::date <= :data_fim")
        params["data_fim"] = data_fim

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    rows = conn.execute(
        text(
            f"""
            SELECT v.id, v.cliente_id, c.nome AS cliente_nome,
                   v.reserva_id, v.origem, v.valor_total, v.forma_pagamento,
                   v.status, v.created_at, v.created_by,
                   (SELECT COUNT(*) FROM venda_itens vi WHERE vi.venda_id = v.id) AS qtd_itens
            FROM vendas v
            LEFT JOIN clientes c ON c.id = v.cliente_id
            {where_sql}
            ORDER BY v.created_at DESC, v.id DESC
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]


def list_venda_itens(conn: Connection, venda_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT vi.id, vi.venda_id, vi.produto_id, p.nome AS produto_nome,
                   p.unidade, p.estoque_atual,
                   vi.quantidade, vi.preco_unitario, vi.custo_unitario_momento, vi.subtotal
            FROM venda_itens vi
            JOIN produtos p ON p.id = vi.produto_id
            WHERE vi.venda_id = :venda_id
            ORDER BY vi.id ASC
            """
        ),
        {"venda_id": venda_id},
    ).mappings().all()
    return [dict(r) for r in rows]


def add_venda_item(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO venda_itens (
                    venda_id, produto_id, quantidade, preco_unitario,
                    custo_unitario_momento, subtotal
                )
                VALUES (
                    :venda_id, :produto_id, :quantidade, :preco_unitario,
                    :custo_unitario_momento, :subtotal
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def delete_venda_item(conn: Connection, item_id: int, venda_id: int) -> None:
    conn.execute(
        text("DELETE FROM venda_itens WHERE id = :id AND venda_id = :venda_id"),
        {"id": item_id, "venda_id": venda_id},
    )


def update_venda_item_custo(conn: Connection, item_id: int, custo_unitario_momento: float) -> None:
    conn.execute(
        text("UPDATE venda_itens SET custo_unitario_momento = :custo WHERE id = :id"),
        {"id": item_id, "custo": custo_unitario_momento},
    )


def recalculate_venda_total(conn: Connection, venda_id: int) -> float:
    total = conn.execute(
        text(
            """
            UPDATE vendas
            SET valor_total = COALESCE((
                SELECT SUM(subtotal) FROM venda_itens WHERE venda_id = :venda_id
            ), 0)
            WHERE id = :venda_id
            RETURNING valor_total
            """
        ),
        {"venda_id": venda_id},
    ).scalar_one()
    return float(total or 0)


def update_venda_finalizacao(
    conn: Connection,
    venda_id: int,
    forma_pagamento: str,
    cliente_id: int | None,
) -> None:
    conn.execute(
        text(
            """
            UPDATE vendas
            SET status = 'FINALIZADA',
                forma_pagamento = :forma_pagamento,
                cliente_id = COALESCE(:cliente_id, cliente_id)
            WHERE id = :id
            """
        ),
        {
            "id": venda_id,
            "forma_pagamento": forma_pagamento,
            "cliente_id": cliente_id,
        },
    )


def update_venda_status(conn: Connection, venda_id: int, status: str) -> None:
    conn.execute(
        text("UPDATE vendas SET status = :status WHERE id = :id"),
        {"id": venda_id, "status": status},
    )
