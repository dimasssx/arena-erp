"""Repositorio do Modulo Operacional (Reservas, Historico, Materiais e Manutencoes)."""

from __future__ import annotations

from datetime import date, time
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


# ---------------------------------------------------------------------------
# VALIDACOES DE CONFLITO E DISPONIBILIDADE
# ---------------------------------------------------------------------------
def find_conflicting_reservas(
    conn: Connection,
    campo_id: int,
    data_reserva: date,
    hora_inicio: time,
    hora_fim: time,
    exclude_reserva_id: int | None = None,
) -> list[dict[str, Any]]:
    extra = "AND r.id <> :exclude_id" if exclude_reserva_id else ""
    params: dict[str, Any] = {
        "campo_id": campo_id,
        "data_reserva": data_reserva,
        "hora_inicio": hora_inicio,
        "hora_fim": hora_fim,
    }
    if exclude_reserva_id:
        params["exclude_id"] = exclude_reserva_id

    rows = conn.execute(
        text(
            f"""
            SELECT r.id, r.data_reserva, r.hora_inicio, r.hora_fim, r.status, c.nome AS cliente_nome
            FROM reservas r
            JOIN clientes c ON c.id = r.cliente_id
            WHERE r.campo_id = :campo_id
              AND r.data_reserva = :data_reserva
              AND r.status IN ('AGENDADA', 'EM_ANDAMENTO')
              AND r.hora_inicio < :hora_fim
              AND r.hora_fim > :hora_inicio
              {extra}
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]


def find_conflicting_manutencoes(
    conn: Connection,
    campo_id: int,
    data_reserva: date,
    hora_inicio: time,
    hora_fim: time,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT id, data_inicio, hora_inicio, data_fim, hora_fim, descricao, status
            FROM manutencoes
            WHERE campo_id = :campo_id
              AND status IN ('AGENDADA', 'EM_EXECUCAO')
              AND (data_inicio + hora_inicio) < (CAST(:data_reserva AS DATE) + CAST(:hora_fim AS TIME))
              AND (data_fim + hora_fim) > (CAST(:data_reserva AS DATE) + CAST(:hora_inicio AS TIME))
            """
        ),
        {
            "campo_id": campo_id,
            "data_reserva": data_reserva,
            "hora_inicio": hora_inicio,
            "hora_fim": hora_fim,
        },
    ).mappings().all()
    return [dict(r) for r in rows]


def find_reservas_conflitantes_com_manutencao(
    conn: Connection,
    campo_id: int,
    data_inicio: date,
    hora_inicio: time,
    data_fim: date,
    hora_fim: time,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT r.id, r.data_reserva, r.hora_inicio, r.hora_fim, c.nome AS cliente_nome
            FROM reservas r
            JOIN clientes c ON c.id = r.cliente_id
            WHERE r.campo_id = :campo_id
              AND r.status IN ('AGENDADA', 'EM_ANDAMENTO')
              AND (r.data_reserva + r.hora_inicio) < (CAST(:data_fim AS DATE) + CAST(:hora_fim AS TIME))
              AND (r.data_reserva + r.hora_fim) > (CAST(:data_inicio AS DATE) + CAST(:hora_inicio AS TIME))
            ORDER BY r.data_reserva ASC, r.hora_inicio ASC
            """
        ),
        {
            "campo_id": campo_id,
            "data_inicio": data_inicio,
            "hora_inicio": hora_inicio,
            "data_fim": data_fim,
            "hora_fim": hora_fim,
        },
    ).mappings().all()
    return [dict(r) for r in rows]


def list_manutencoes_por_data(conn: Connection, data_ref: date) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT m.id, cp.nome AS campo_nome, m.data_inicio, m.hora_inicio,
                   m.data_fim, m.hora_fim, m.descricao, m.status
            FROM manutencoes m
            JOIN campos cp ON cp.id = m.campo_id
            WHERE m.status IN ('AGENDADA', 'EM_EXECUCAO')
              AND :data_ref BETWEEN m.data_inicio AND m.data_fim
            ORDER BY m.hora_inicio ASC
            """
        ),
        {"data_ref": data_ref},
    ).mappings().all()
    return [dict(r) for r in rows]


def get_material_reserved_qty(
    conn: Connection,
    material_id: int,
    data_reserva: date,
    hora_inicio: time,
    hora_fim: time,
) -> int:
    val = conn.execute(
        text(
            """
            SELECT COALESCE(SUM(rm.quantidade), 0)
            FROM reserva_materiais rm
            JOIN reservas r ON r.id = rm.reserva_id
            WHERE rm.material_id = :material_id
              AND r.data_reserva = :data_reserva
              AND r.status IN ('AGENDADA', 'EM_ANDAMENTO')
              AND r.hora_inicio < :hora_fim
              AND r.hora_fim > :hora_inicio
            """
        ),
        {
            "material_id": material_id,
            "data_reserva": data_reserva,
            "hora_inicio": hora_inicio,
            "hora_fim": hora_fim,
        },
    ).scalar_one()
    return int(val or 0)


# ---------------------------------------------------------------------------
# RESERVAS
# ---------------------------------------------------------------------------
def create_reserva(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO reservas (
                    campo_id, cliente_id, data_reserva, hora_inicio, hora_fim,
                    tipo_reserva, valor_campo, valor_materiais, valor_total,
                    status, observacao, created_by
                )
                VALUES (
                    :campo_id, :cliente_id, :data_reserva, :hora_inicio, :hora_fim,
                    :tipo_reserva, :valor_campo, :valor_materiais, :valor_total,
                    'AGENDADA', :observacao, :created_by
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def add_reserva_material(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO reserva_materiais (reserva_id, material_id, quantidade, valor_unitario)
                VALUES (:reserva_id, :material_id, :quantidade, :valor_unitario)
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def insert_reserva_historico(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO reserva_historico_status (
                    reserva_id, status_anterior, status_novo, observacao, created_by
                )
                VALUES (
                    :reserva_id, :status_anterior, :status_novo, :observacao, :created_by
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def get_reserva_by_id(conn: Connection, reserva_id: int, for_update: bool = False) -> dict[str, Any] | None:
    lock = "FOR UPDATE" if for_update else ""
    row = conn.execute(
        text(
            f"""
            SELECT r.id, r.campo_id, cp.nome AS campo_nome,
                   r.cliente_id, cl.nome AS cliente_nome,
                   r.data_reserva, r.hora_inicio, r.hora_fim,
                   r.tipo_reserva, r.valor_campo, r.valor_materiais, r.valor_total,
                   r.status, r.observacao, r.created_at, r.created_by
            FROM reservas r
            JOIN campos cp ON cp.id = r.campo_id
            JOIN clientes cl ON cl.id = r.cliente_id
            WHERE r.id = :id
            {lock}
            """
        ),
        {"id": reserva_id},
    ).mappings().first()
    return dict(row) if row else None


def list_reservas(
    conn: Connection,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    campo_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: dict[str, Any] = {}

    if data_inicio:
        clauses.append("r.data_reserva >= :data_inicio")
        params["data_inicio"] = data_inicio
    if data_fim:
        clauses.append("r.data_reserva <= :data_fim")
        params["data_fim"] = data_fim
    if campo_id:
        clauses.append("r.campo_id = :campo_id")
        params["campo_id"] = campo_id
    if status and status != "TODOS":
        clauses.append("r.status = :status")
        params["status"] = status

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    rows = conn.execute(
        text(
            f"""
            SELECT r.id, r.campo_id, cp.nome AS campo_nome,
                   r.cliente_id, cl.nome AS cliente_nome, cl.tipo AS cliente_tipo,
                   r.data_reserva, r.hora_inicio, r.hora_fim,
                   r.tipo_reserva, r.valor_campo, r.valor_materiais, r.valor_total,
                   r.status, r.observacao, r.created_at, r.created_by
            FROM reservas r
            JOIN campos cp ON cp.id = r.campo_id
            JOIN clientes cl ON cl.id = r.cliente_id
            {where_sql}
            ORDER BY r.data_reserva DESC, r.hora_inicio ASC
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]


def list_reservas_ativas_para_comanda(conn: Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT r.id, r.campo_id, cp.nome AS campo_nome,
                   r.cliente_id, cl.nome AS cliente_nome,
                   r.data_reserva, r.hora_inicio, r.hora_fim, r.status
            FROM reservas r
            JOIN campos cp ON cp.id = r.campo_id
            JOIN clientes cl ON cl.id = r.cliente_id
            WHERE r.status IN ('AGENDADA', 'EM_ANDAMENTO')
            ORDER BY r.data_reserva ASC, r.hora_inicio ASC
            """
        )
    ).mappings().all()
    return [dict(r) for r in rows]


def update_reserva_status(conn: Connection, reserva_id: int, novo_status: str) -> None:
    conn.execute(
        text("UPDATE reservas SET status = :status WHERE id = :id"),
        {"id": reserva_id, "status": novo_status},
    )


def list_reserva_materiais(conn: Connection, reserva_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT rm.id, rm.material_id, m.nome AS material_nome,
                   rm.quantidade, rm.valor_unitario,
                   (rm.quantidade * rm.valor_unitario) AS subtotal
            FROM reserva_materiais rm
            JOIN materiais_aluguel m ON m.id = rm.material_id
            WHERE rm.reserva_id = :reserva_id
            ORDER BY rm.id ASC
            """
        ),
        {"reserva_id": reserva_id},
    ).mappings().all()
    return [dict(r) for r in rows]


def list_reserva_historico(conn: Connection, reserva_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT id, reserva_id, status_anterior, status_novo, observacao, created_at, created_by
            FROM reserva_historico_status
            WHERE reserva_id = :reserva_id
            ORDER BY created_at DESC, id DESC
            """
        ),
        {"reserva_id": reserva_id},
    ).mappings().all()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# MANUTENCOES
# ---------------------------------------------------------------------------
def create_manutencao(conn: Connection, data: dict[str, Any]) -> int:
    return int(
        conn.execute(
            text(
                """
                INSERT INTO manutencoes (
                    campo_id, data_inicio, hora_inicio, data_fim, hora_fim,
                    descricao, custo, status, created_by
                )
                VALUES (
                    :campo_id, :data_inicio, :hora_inicio, :data_fim, :hora_fim,
                    :descricao, :custo, :status, :created_by
                )
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
    )


def list_manutencoes(
    conn: Connection,
    campo_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: dict[str, Any] = {}
    if campo_id:
        clauses.append("m.campo_id = :campo_id")
        params["campo_id"] = campo_id
    if status and status != "TODOS":
        clauses.append("m.status = :status")
        params["status"] = status

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    rows = conn.execute(
        text(
            f"""
            SELECT m.id, m.campo_id, cp.nome AS campo_nome,
                   m.data_inicio, m.hora_inicio, m.data_fim, m.hora_fim,
                   m.descricao, m.custo, m.status, m.created_at, m.created_by
            FROM manutencoes m
            JOIN campos cp ON cp.id = m.campo_id
            {where_sql}
            ORDER BY m.data_inicio DESC, m.hora_inicio DESC
            """
        ),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]


def update_manutencao_status(conn: Connection, manutencao_id: int, status: str) -> None:
    conn.execute(
        text("UPDATE manutencoes SET status = :status WHERE id = :id"),
        {"id": manutencao_id, "status": status},
    )
