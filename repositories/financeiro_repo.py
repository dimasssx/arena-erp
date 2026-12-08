"""Repositorio do Modulo Financeiro (Contas a Receber, Contas a Pagar e Fluxo de Caixa)."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def sync_overdue_lancamentos(conn: Connection) -> int:
    """Atualiza lancamentos PENDENTE com vencimento anterior a hoje para ATRASADO."""
    res = conn.execute(
        text(
            """
            UPDATE lancamentos_financeiros
            SET status = 'ATRASADO'
            WHERE status = 'PENDENTE'
              AND data_vencimento < CURRENT_DATE
            """
        )
    )
    return int(res.rowcount or 0)


def create_lancamento(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO lancamentos_financeiros (
                    tipo, categoria, descricao, origem_modulo, origem_id,
                    cliente_id, fornecedor_id, valor, data_vencimento,
                    data_pagamento, status, forma_pagamento, created_by
                )
                VALUES (
                    :tipo, :categoria, :descricao, :origem_modulo, :origem_id,
                    :cliente_id, :fornecedor_id, :valor, :data_vencimento,
                    :data_pagamento, :status, :forma_pagamento, :created_by
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def get_cliente_inadimplencia(conn: Connection, cliente_id: int) -> dict[str, Any]:
    """Verifica titulos vencidos e nao pagos de um cliente."""
    row = conn.execute(
        text(
            """
            SELECT COUNT(*) AS qtd_titulos,
                   COALESCE(SUM(valor), 0) AS total_aberto
            FROM lancamentos_financeiros
            WHERE cliente_id = :cliente_id
              AND tipo = 'RECEITA'
              AND status IN ('PENDENTE', 'ATRASADO')
              AND data_vencimento < CURRENT_DATE
            """
        ),
        {"cliente_id": cliente_id},
    ).mappings().one()
    return {
        "qtd_titulos": int(row["qtd_titulos"] or 0),
        "total_aberto": float(row["total_aberto"] or 0),
    }


def list_lancamentos(
    conn: Connection,
    tipo: str | None = None,
    status: str | None = None,
    cliente_id: int | None = None,
    fornecedor_id: int | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: dict[str, Any] = {}

    if tipo and tipo != "TODOS":
        clauses.append("lf.tipo = :tipo")
        params["tipo"] = tipo
    if status and status != "TODOS":
        clauses.append("lf.status = :status")
        params["status"] = status
    if cliente_id:
        clauses.append("lf.cliente_id = :cliente_id")
        params["cliente_id"] = cliente_id
    if fornecedor_id:
        clauses.append("lf.fornecedor_id = :fornecedor_id")
        params["fornecedor_id"] = fornecedor_id
    if data_inicio:
        clauses.append("lf.data_vencimento >= :data_inicio")
        params["data_inicio"] = data_inicio
    if data_fim:
        clauses.append("lf.data_vencimento <= :data_fim")
        params["data_fim"] = data_fim

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    rows = conn.execute(
        text(
            f"""
            SELECT lf.id, lf.tipo, lf.categoria, lf.descricao,
                   lf.origem_modulo, lf.origem_id,
                   lf.cliente_id, c.nome AS cliente_nome,
                   lf.fornecedor_id, f.razao_social AS fornecedor_nome,
                   lf.valor, lf.data_vencimento, lf.data_pagamento,
                   lf.status, lf.forma_pagamento, lf.created_at, lf.created_by
            FROM lancamentos_financeiros lf
            LEFT JOIN clientes c ON c.id = lf.cliente_id
            LEFT JOIN fornecedores f ON f.id = lf.fornecedor_id
            {where_sql}
            ORDER BY lf.data_vencimento ASC, lf.id DESC
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]


def get_lancamento_by_id(conn: Connection, lancamento_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        text("SELECT * FROM lancamentos_financeiros WHERE id = :id"),
        {"id": lancamento_id},
    ).mappings().first()
    return dict(row) if row else None


def baixar_lancamento(
    conn: Connection,
    lancamento_id: int,
    data_pagamento: date,
    forma_pagamento: str,
) -> None:
    conn.execute(
        text(
            """
            UPDATE lancamentos_financeiros
            SET status = 'PAGO',
                data_pagamento = :data_pagamento,
                forma_pagamento = :forma_pagamento
            WHERE id = :id
              AND status IN ('PENDENTE', 'ATRASADO')
            """
        ),
        {
            "id": lancamento_id,
            "data_pagamento": data_pagamento,
            "forma_pagamento": forma_pagamento,
        },
    )


def cancelar_lancamento(conn: Connection, lancamento_id: int) -> None:
    conn.execute(
        text(
            """
            UPDATE lancamentos_financeiros
            SET status = 'CANCELADO'
            WHERE id = :id AND status IN ('PENDENTE', 'ATRASADO')
            """
        ),
        {"id": lancamento_id},
    )


def cancelar_lancamentos_por_origem(
    conn: Connection,
    origem_modulo: str,
    origem_id: int,
    tipo: str | None = None,
) -> int:
    extra_tipo = "AND tipo = :tipo" if tipo else ""
    params: dict[str, Any] = {"origem_modulo": origem_modulo, "origem_id": origem_id}
    if tipo:
        params["tipo"] = tipo
    res = conn.execute(
        text(
            f"""
            UPDATE lancamentos_financeiros
            SET status = 'CANCELADO'
            WHERE origem_modulo = :origem_modulo
              AND origem_id = :origem_id
              AND status IN ('PENDENTE', 'ATRASADO')
              {extra_tipo}
            """
        ),
        params,
    )
    return int(res.rowcount or 0)


def get_fluxo_caixa_resumo(
    conn: Connection,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> dict[str, float]:
    clauses = ["status <> 'CANCELADO'"]
    params: dict[str, Any] = {}
    if data_inicio:
        clauses.append("COALESCE(data_pagamento, data_vencimento) >= :data_inicio")
        params["data_inicio"] = data_inicio
    if data_fim:
        clauses.append("COALESCE(data_pagamento, data_vencimento) <= :data_fim")
        params["data_fim"] = data_fim

    where_sql = f"WHERE {' AND '.join(clauses)}"

    row = conn.execute(
        text(
            f"""
            SELECT
                COALESCE(SUM(CASE WHEN tipo = 'RECEITA' AND status = 'PAGO' THEN valor ELSE 0 END), 0) AS receitas_realizadas,
                COALESCE(SUM(CASE WHEN tipo = 'DESPESA' AND status = 'PAGO' THEN valor ELSE 0 END), 0) AS despesas_realizadas,
                COALESCE(SUM(CASE WHEN tipo = 'RECEITA' AND status IN ('PENDENTE', 'ATRASADO') THEN valor ELSE 0 END), 0) AS a_receber,
                COALESCE(SUM(CASE WHEN tipo = 'DESPESA' AND status IN ('PENDENTE', 'ATRASADO') THEN valor ELSE 0 END), 0) AS a_pagar
            FROM lancamentos_financeiros
            {where_sql}
            """
        ),
        params,
    ).mappings().one()

    receitas = float(row["receitas_realizadas"] or 0)
    despesas = float(row["despesas_realizadas"] or 0)
    return {
        "receitas_realizadas": receitas,
        "despesas_realizadas": despesas,
        "saldo_liquido": receitas - despesas,
        "a_receber": float(row["a_receber"] or 0),
        "a_pagar": float(row["a_pagar"] or 0),
    }


def list_lancamentos_fluxo_caixa(
    conn: Connection,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[dict[str, Any]]:
    """Lista lancamentos do Fluxo de Caixa usando o mesmo criterio temporal dos cards."""
    clauses = ["lf.status <> 'CANCELADO'"]
    params: dict[str, Any] = {}
    if data_inicio:
        clauses.append("COALESCE(lf.data_pagamento, lf.data_vencimento) >= :data_inicio")
        params["data_inicio"] = data_inicio
    if data_fim:
        clauses.append("COALESCE(lf.data_pagamento, lf.data_vencimento) <= :data_fim")
        params["data_fim"] = data_fim

    where_sql = f"WHERE {' AND '.join(clauses)}"

    rows = conn.execute(
        text(
            f"""
            SELECT lf.id, lf.tipo, lf.categoria, lf.descricao,
                   lf.origem_modulo, lf.origem_id,
                   c.nome AS cliente_nome, f.razao_social AS fornecedor_nome,
                   lf.valor, lf.data_vencimento, lf.data_pagamento,
                   lf.status, lf.forma_pagamento
            FROM lancamentos_financeiros lf
            LEFT JOIN clientes c ON c.id = lf.cliente_id
            LEFT JOIN fornecedores f ON f.id = lf.fornecedor_id
            {where_sql}
            ORDER BY COALESCE(lf.data_pagamento, lf.data_vencimento) DESC, lf.id DESC
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]
